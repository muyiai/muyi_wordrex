"""Compact, auditable, lossless storage and importer for external original Wordrex SVG packs.

External scenes delivered via Contract A (`scenes.jsonl` + `bindings.tsv`) are factored into
plain-text, diffable JSON packs under `pipeline/tw/art/packs/`:
1. Exact `ink.paper(tone)` + optional card ground shadow prefix stripping (saves ~2.3 KB/scene).
2. Exact repeated XML element / attribute macro dictionary per pack (`$0;`, `$1;`, ... with `$$` escape).
3. Strict XML safety, offline `resvg_py` 640x400 render check, byte-exact round-trip check,
   and strict protection of the 844 core scenes and 908 pilot bindings.
"""

from __future__ import annotations

import concurrent.futures as cf
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree

import resvg_py
from PIL import Image

from .art.ink import PAPERS, fade, oval, paper, svg
from .paths import BUILD_DIR, CONFIG, PIPELINE

PACKS_DIR = PIPELINE / "tw" / "art" / "packs"
ALLOWED_SVG_TAGS = {"svg", "defs", "linearGradient", "stop", "clipPath", "g", "path", "rect", "ellipse"}
SCENE_NAME_RE = re.compile(r"^[a-z0-9_]+$")
_PAPER_PREFIXES: list[tuple[str, str]] = [
    *((tone, paper(tone, decor=True)) for tone in PAPERS),
    *((f"{tone}0", paper(tone, decor=False)) for tone in PAPERS),
]
_PAPER_MAP: dict[str, str] = dict(_PAPER_PREFIXES)
_SHADOW_RE = re.compile(
    r'^<g opacity="0\.55"><ellipse cx="0" cy="(-?\d+(?:\.\d+)?)" rx="(\d+(?:\.\d+)?)" ry="7" '
    r'fill="(#[0-9a-fA-F]{6})" stroke="none" stroke-width="3\.4"/></g>'
)
_ELEMENT_RE = re.compile(r"<(?:path|ellipse|rect)\b[^>]+/>")
_STYLE_RE = re.compile(r'fill="[^"]+" stroke="[^"]+" stroke-width="[^"]+"')
_MACRO_REF_RE = re.compile(r"\$(\$|(\d+);)")


def _strip_outer_svg(raw: str) -> str:
    s = raw.strip()
    if s.startswith("<svg"):
        m = re.match(r"^<svg\b[^>]*>(.*)</svg>$", s, re.S)
        if not m:
            raise ValueError("无法剥离外层 <svg> 壳")
        s = m.group(1).strip()
        # Strip standard canvas clipPath wrapper if caller included ink.svg() shell
        m2 = re.match(
            r'^<defs><clipPath id="canvas"><rect x="-160" y="-100" width="320" height="200" rx="15"/></clipPath></defs>'
            r'<g clip-path="url\(#canvas\)">(.*)</g>$',
            s,
            re.S,
        )
        if m2:
            s = m2.group(1)
    return s


def validate_svg_fragment(scene: str, body: str, *, render_check: bool = True) -> None:
    if not SCENE_NAME_RE.match(scene):
        raise ValueError(f"非法画稿名（仅允许 [a-z0-9_]）: {scene!r}")
    full = svg(body, 640)
    try:
        doc = ElementTree.fromstring(full)
    except ElementTree.ParseError as exc:
        raise ValueError(f"画稿 {scene} SVG XML 解析失败: {exc}") from exc
    for node in doc.iter():
        tag = node.tag.rsplit("}", 1)[-1]
        if tag not in ALLOWED_SVG_TAGS:
            raise ValueError(f"画稿 {scene} 包含禁止的 SVG 标签 <{tag}>")
        for attr, val in node.attrib.items():
            if "href" in attr.lower():
                raise ValueError(f"画稿 {scene} 包含禁止属性 {attr}")
            if "://" in str(val):
                raise ValueError(f"画稿 {scene} 包含禁止外部引用 {attr}={val!r}")
    if render_check:
        png = resvg_py.svg_to_bytes(svg_string=full, skip_system_fonts=True)
        with Image.open(io.BytesIO(png)) as im:
            im.load()
            if im.size != (640, 400):
                raise ValueError(f"画稿 {scene} 渲染尺寸错误: {im.size}")
            if im.getpixel((0, 0))[3] != 0:
                raise ValueError(f"画稿 {scene} 圆角外左上角像素非透明")
            if im.getpixel((320, 200))[3] != 255:
                raise ValueError(f"画稿 {scene} 中心像素非不透明")


def _factor_paper(body: str) -> tuple[str | None, list[str] | None, str]:
    for code, prefix in _PAPER_PREFIXES:
        if body.startswith(prefix):
            rest = body[len(prefix) :]
            tone = code.rstrip("0")
            m = _SHADOW_RE.match(rest)
            if m and m.group(3).lower() == PAPERS[tone][2].lower():
                y_s, rx_s = m.group(1), m.group(2)
                expected = fade(oval(0, y_s, rx_s, 7, PAPERS[tone][2], None), 0.55)
                if rest.startswith(expected):
                    return code, [rx_s, y_s], rest[len(expected) :]
            return code, None, rest
    return None, None, body


def _expand_entry(entry: str | dict, macros: list[str]) -> str:
    if isinstance(entry, str):
        raw_body = entry
        prefix = ""
    else:
        pcode = entry.get("p")
        prefix = _PAPER_MAP[pcode] if pcode else ""
        if pcode and entry.get("s"):
            rx_s, y_s = entry["s"]
            tone = pcode.rstrip("0")
            prefix += fade(oval(0, y_s, rx_s, 7, PAPERS[tone][2], None), 0.55)
        raw_body = entry["b"]

    if macros and "$" in raw_body:
        def repl(m: re.Match[str]) -> str:
            if m.group(1) == "$":
                return "$"
            return macros[int(m.group(2))]

        raw_body = _MACRO_REF_RE.sub(repl, raw_body)
    return prefix + raw_body


def pack_group(scenes: dict[str, str], *, max_macros: int = 2048) -> dict:
    """Losslessly compress a group of scene SVG fragments into a readable, diffable pack dict."""
    factored: dict[str, tuple[str | None, list[str] | None, str]] = {}
    counts: Counter[str] = Counter()
    for name in sorted(scenes):
        body = scenes[name]
        pcode, shadow, rest = _factor_paper(body)
        factored[name] = (pcode, shadow, rest)
        for token in _ELEMENT_RE.findall(rest):
            if len(token) >= 20:
                counts[token] += 1
        for token in _STYLE_RE.findall(rest):
            if len(token) >= 24:
                counts[token] += 1

    # Pick repeated fragments that yield real net byte savings
    candidates = [
        (tok, cnt * (len(tok) - 5) - (len(tok) + 4))
        for tok, cnt in counts.items()
        if cnt >= 2 and cnt * (len(tok) - 5) - (len(tok) + 4) > 32
    ]
    candidates.sort(key=lambda x: (-x[1], -len(x[0]), x[0]))
    macros = [tok for tok, _ in candidates[:max_macros]]
    # Replace longest macros first when encoding
    ordered_macros = sorted(enumerate(macros), key=lambda x: (-len(x[1]), x[0]))

    out_scenes: dict[str, str | dict] = {}
    for name in sorted(scenes):
        pcode, shadow, rest = factored[name]
        encoded = rest.replace("$", "$$") if macros else rest
        for idx, tok in ordered_macros:
            if tok in encoded:
                encoded = encoded.replace(tok, f"${idx};")
        if pcode is None:
            out_scenes[name] = encoded
        else:
            rec: dict = {"p": pcode, "b": encoded}
            if shadow is not None:
                rec["s"] = shadow
            out_scenes[name] = rec

    # Assert 100% lossless round-trip for every single scene
    for name, orig in scenes.items():
        rebuilt = _expand_entry(out_scenes[name], macros)
        if rebuilt != orig:
            raise RuntimeError(f"画稿压缩回环校验失败: {name}")

    return {"format": "wordrex-art-pack-v1", "macros": macros, "scenes": out_scenes}


def load_pack(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("format") != "wordrex-art-pack-v1":
        raise ValueError(f"未知画稿包格式: {path}")
    macros = data.get("macros", [])
    return {name: _expand_entry(entry, macros) for name, entry in data.get("scenes", {}).items()}


def load_all(packs_dir: Path = PACKS_DIR) -> dict[str, str]:
    """Load all tracked external art packs in deterministic filename order."""
    if not packs_dir.is_dir():
        return {}
    out: dict[str, str] = {}
    for path in sorted(packs_dir.glob("*.json")):
        part = load_pack(path)
        overlap = out.keys() & part.keys()
        if overlap:
            raise ValueError(f"外部画稿包存在重名画稿 {path.name}: {sorted(overlap)[:5]}")
        out.update(part)
    return out


def import_inbox(
    scenes_jsonl: Path | None,
    bindings_tsv: Path | None,
    *,
    packs_dir: Path = PACKS_DIR,
    plan_path: Path = CONFIG / "illustrations.tsv",
    build_dir: Path = BUILD_DIR,
    pack_name: str | None = None,
    allow_unused: bool = False,
    workers: int = 4,
) -> dict:
    """Import Contract A scenes.jsonl and/or bindings.tsv with full safety & pilot protection."""
    from . import illustrations

    # Snapshot core 844 scenes to guarantee zero collision / overwrite
    core_scenes: set[str] = set()
    for mod in illustrations.GROUPS:
        core_scenes.update(mod.plates().keys())

    existing_ext = load_all(packs_dir)
    by_group: dict[str, dict[str, str]] = defaultdict(dict)
    if packs_dir.is_dir():
        for p in sorted(packs_dir.glob("*.json")):
            by_group[p.stem].update(load_pack(p))

    new_scenes: dict[str, tuple[str, str]] = {}
    changed_groups: set[str] = set()
    raw_bytes_in = 0
    if scenes_jsonl and scenes_jsonl.is_file():
        forced_group = (
            re.sub(r"[^a-z0-9_]+", "_", pack_name.strip().lower()).strip("_")
            if pack_name
            else None
        )
        for lineno, line in enumerate(scenes_jsonl.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            sname = str(obj["scene"]).strip()
            group = forced_group or (
                re.sub(r"[^a-z0-9_]+", "_", str(obj.get("group") or "w2_misc").strip().lower()).strip("_") or "w2_misc"
            )
            body = _strip_outer_svg(str(obj["svg"]))
            if sname in core_scenes:
                raise ValueError(f"{scenes_jsonl}:{lineno} 禁止覆盖核心 844 画稿: {sname}")
            if sname in new_scenes:
                raise ValueError(f"{scenes_jsonl}:{lineno} 批次内画稿名重复: {sname}")
            raw_bytes_in += len(body.encode("utf-8"))
            new_scenes[sname] = (group, body)

        # Parallel XML + offline resvg_py render validation
        with cf.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futs = [pool.submit(validate_svg_fragment, sname, body, render_check=True) for sname, (_, body) in new_scenes.items()]
            for fut in cf.as_completed(futs):
                fut.result()

        # Remove from any previous pack if updating an existing external scene
        for sname, (group, body) in new_scenes.items():
            for gname, gmap in by_group.items():
                if gname != group and sname in gmap:
                    del gmap[sname]
                    changed_groups.add(gname)
            if by_group[group].get(sname) != body:
                by_group[group][sname] = body
                changed_groups.add(group)

    all_available_scenes = core_scenes | {s for gmap in by_group.values() for s in gmap}

    # Load existing illustrations.tsv (strictly preserving pilot 3 books' 908 rows)
    existing_rows: list[dict[str, str]] = []
    existing_keys: dict[tuple[str, str, str, str], str] = {}
    pilot_books = {"ps-pep-3a", "jh-pep-7a", "sh-wy-b1"}
    with plan_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            key = (row["book"], row["unit"], row["id"], row["sense"])
            existing_rows.append(row)
            existing_keys[key] = row["scene"]

    added_bindings = 0
    updated_bindings = 0
    if bindings_tsv and bindings_tsv.is_file():
        # Cache built books as needed for sense + kind validation
        book_index_cache: dict[str, dict[tuple[str, str, str], dict]] = {}

        def get_book_index(bid: str) -> dict[tuple[str, str, str], dict]:
            if bid not in book_index_cache:
                bf = build_dir / "books" / f"{bid}.json"
                if not bf.is_file():
                    raise FileNotFoundError(f"绑定校验失败：缺少已构建教材 {bf}")
                bdata = json.loads(bf.read_text(encoding="utf-8"))
                idx: dict[tuple[str, str, str], dict] = {}
                for u in bdata["units"]:
                    for w in u["words"]:
                        idx[(u["name"], w["id"], illustrations.sense_id(w))] = w
                book_index_cache[bid] = idx
            return book_index_cache[bid]

        new_rows_by_key = {(r["book"], r["unit"], r["id"], r["sense"]): r for r in existing_rows}
        order_keys = [(r["book"], r["unit"], r["id"], r["sense"]) for r in existing_rows]

        with bindings_tsv.open(encoding="utf-8", newline="") as f:
            for lineno, row in enumerate(csv.DictReader(f, delimiter="\t"), 2):
                bid = row["book"].strip()
                unit = row["unit"].strip()
                wid = row["id"].strip()
                sense = row["sense"].strip()
                scene = row["scene"].strip()
                key = (bid, unit, wid, sense)
                if scene not in all_available_scenes:
                    raise ValueError(f"{bindings_tsv}:{lineno} 画稿不存在: {scene}")
                if bid in pilot_books and key in existing_keys and existing_keys[key] != scene:
                    raise ValueError(f"{bindings_tsv}:{lineno} 禁止改写原三册既有映射: {key}")
                bidx = get_book_index(bid)
                word = bidx.get((unit, wid, sense))
                if word is None:
                    raise ValueError(f"{bindings_tsv}:{lineno} 绑定未命中教材词条或 sense 不匹配: {key}")
                if scene.startswith("name_") != (word.get("kind") == "name"):
                    raise ValueError(f"{bindings_tsv}:{lineno} 人名/普通词画稿隔离违规: {key} -> {scene}")
                if key not in new_rows_by_key:
                    new_rows_by_key[key] = {"book": bid, "unit": unit, "id": wid, "sense": sense, "scene": scene}
                    order_keys.append(key)
                    added_bindings += 1
                elif new_rows_by_key[key]["scene"] != scene:
                    new_rows_by_key[key]["scene"] = scene
                    updated_bindings += 1

        existing_rows = [new_rows_by_key[k] for k in order_keys]

    referenced_scenes = {r["scene"] for r in existing_rows}
    if not allow_unused:
        unused = sorted((all_available_scenes - core_scenes) - referenced_scenes)
        if unused:
            raise ValueError(f"存在未被 illustrations.tsv 引用的外部画稿 ({len(unused)} 幅)，如: {unused[:5]}")

    # Write only changed packed JSON files atomically (preserving existing untouched packs byte-for-byte)
    packs_dir.mkdir(parents=True, exist_ok=True)
    packed_bytes = 0
    written_packs = 0
    for gname in sorted(changed_groups):
        gmap = by_group[gname]
        dst = packs_dir / f"{gname}.json"
        if not gmap:
            dst.unlink(missing_ok=True)
            continue
        pack_obj = pack_group(gmap)
        text = json.dumps(pack_obj, ensure_ascii=False, separators=(",", ":")) + "\n"
        packed_bytes += len(text.encode("utf-8"))
        tmp = dst.with_name(f".{dst.name}.tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(dst)
        written_packs += 1

    # Write updated illustrations.tsv atomically
    if bindings_tsv and bindings_tsv.is_file():
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=["book", "unit", "id", "sense", "scene"], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(existing_rows)
        tmp_plan = plan_path.with_name(f".{plan_path.name}.tmp")
        tmp_plan.write_text(buf.getvalue(), encoding="utf-8")
        tmp_plan.replace(plan_path)

    # Clear caches so subsequent in-process calls see newly imported scenes & plan
    illustrations.artwork.cache_clear()
    illustrations.plan.cache_clear()

    return {
        "importedScenes": len(new_scenes),
        "totalExternalScenes": sum(len(m) for m in by_group.values()),
        "packsWritten": written_packs,
        "rawSvgBytesIn": raw_bytes_in,
        "packedJsonBytes": packed_bytes,
        "addedBindings": added_bindings,
        "updatedBindings": updated_bindings,
        "totalBindings": len(existing_rows),
    }

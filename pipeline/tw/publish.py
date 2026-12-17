"""Prepare data and local assets under out/publish, then swap them in together.

Images are rendered solely from Wordrex source drawings. Audio is independent:
- Default distributable publish (out/publish): ONLY verified pinned Word Atlas
  (CC BY 4.0) or forge recordings; strictly forbids local macOS `say` files (`wr-local-*`).
- Opt-in personal local preview (--local-preview -> out/publish-local-preview):
  Physically separated directory that may supplement missing entries from out/local-audio/
  for personal local testing only (macOS Sonoma SLA §2.F); never uploaded.
"""
import hashlib
import json
import math
import os
import re
import shutil
from pathlib import Path

from . import build as build_mod, illustrations, normalize as normalize_mod, pronunciation, qa as qa_mod
from .audio_files import is_local_only_audio, is_valid_audio
from .build import CHUNK_SIZE, chunk_of
from .dicts import VENDOR
from .forge import MEDIA_DIR as FORGE_MEDIA
from .paths import BUILD_DIR, OUT

PUBLISH = OUT / "publish"
PUBLISH_LOCAL_PREVIEW = OUT / "publish-local-preview"
ATLAS_MEDIA = VENDOR / "word-atlas" / "media"
AUDIO_FILES = (("audio/uk", 2), ("audio/us", 4), ("audio/ex", 8))
VERSION_SIG_RE = re.compile(r"-[0-9a-f]{8}$")


def link(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)  # 跨磁盘时退回复制


def sha1(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")


def _catalog_book_ids(catalog: dict) -> list[str]:
    return [
        b["id"]
        for s in catalog.get("stages", [])
        for e in s.get("editions", [])
        for b in e.get("books", [])
    ]


def _merge_catalog(
    build_catalog: dict,
    prev_catalog: dict | None,
    selected_ids: set[str],
    preserved_ids: set[str],
) -> dict:
    """合并目录：选中教材取 build_catalog 元数据，未选中旧册严格保留 prev_catalog 元数据与分组，并保持稳定排序。"""
    entries: dict[str, tuple[dict, dict, dict, bool]] = {}

    def index_catalog(cat: dict | None, allowed: set[str], is_selected: bool):
        if not cat or not allowed:
            return
        for stage in cat.get("stages", []):
            for ed in stage.get("editions", []):
                for book in ed.get("books", []):
                    bid = book["id"]
                    if bid in allowed and bid not in entries:
                        entries[bid] = (stage, ed, book, is_selected)

    index_catalog(build_catalog, selected_ids, True)
    index_catalog(prev_catalog, preserved_ids, False)

    stage_order: list[str] = []
    ed_order: dict[str, list[str]] = {}
    book_order: dict[tuple[str, str], list[str]] = {}

    def record_order(cat: dict | None):
        if not cat:
            return
        for stage in cat.get("stages", []):
            sc = stage["code"]
            if sc not in ed_order:
                stage_order.append(sc)
                ed_order[sc] = []
            for ed in stage.get("editions", []):
                ec = ed["code"]
                if ec not in ed_order[sc]:
                    ed_order[sc].append(ec)
                ekey = (sc, ec)
                book_order.setdefault(ekey, [])
                for book in ed.get("books", []):
                    bid = book["id"]
                    if bid not in book_order[ekey]:
                        book_order[ekey].append(bid)

    record_order(build_catalog)
    record_order(prev_catalog)

    stage_meta: dict[str, tuple[dict, bool]] = {}
    ed_meta: dict[tuple[str, str], tuple[dict, bool]] = {}
    grouped_books: dict[tuple[str, str], list[str]] = {}
    for bid, (st, ed, _book, is_selected) in entries.items():
        sc, ec = st["code"], ed["code"]
        ekey = (sc, ec)
        if sc not in stage_meta or (is_selected and not stage_meta[sc][1]):
            stage_meta[sc] = (st, is_selected)
        if ekey not in ed_meta or (is_selected and not ed_meta[ekey][1]):
            ed_meta[ekey] = (ed, is_selected)
        grouped_books.setdefault(ekey, []).append(bid)

    stages = []
    for sc in stage_order:
        if sc not in stage_meta:
            continue
        st_out = {**stage_meta[sc][0], "editions": []}
        for ec in ed_order.get(sc, []):
            ekey = (sc, ec)
            bids = grouped_books.get(ekey)
            if not bids:
                continue
            bid_set = set(bids)
            ordered_bids = [b for b in book_order.get(ekey, []) if b in bid_set]
            for b in bids:
                if b not in ordered_bids:
                    ordered_bids.append(b)
            ed_out = {**ed_meta[ekey][0], "books": [entries[b][2] for b in ordered_bids]}
            st_out["editions"].append(ed_out)
        if st_out["editions"]:
            stages.append(st_out)

    return {**build_catalog, "stages": stages}


def _content_signature(data_dir: Path) -> str:
    """对发布数据目录下的全部教材与词典 JSON 计算确定性内容指纹（排除 catalog.json 自身）。"""
    h = hashlib.sha1()
    for p in sorted(data_dir.rglob("*.json")):
        rel = str(p.relative_to(data_dir))
        if rel == "catalog.json":
            continue
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()[:8]


def _load_and_validate_preserved_books(pdir: Path, selected_set: set[str]) -> tuple[dict | None, dict[str, tuple[dict, dict]]]:
    """子集重发前严格校验目标目录中未选中旧册的完整性（fail closed，缺文件/目录不符/损坏 JSON 一律报错）。"""
    data_dir = pdir / "data"
    books_dir = data_dir / "books"
    cat_file = data_dir / "catalog.json"
    has_books = books_dir.is_dir() and any(books_dir.glob("*.json"))
    if not cat_file.exists() and not has_books:
        return None, {}
    if not cat_file.is_file():
        raise ValueError(f"既有发布目录缺少 {cat_file}，已中止子集发布以保护原目录")
    try:
        prev_catalog = json.loads(cat_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"既有发布目录 {cat_file} JSON 损坏: {exc}") from exc
    if not isinstance(prev_catalog, dict) or not isinstance(prev_catalog.get("stages"), list):
        raise ValueError(f"既有发布目录 {cat_file} 结构无效")

    prev_cat_ids = set(_catalog_book_ids(prev_catalog))
    disk_book_ids: set[str] = set()
    disk_dict_ids: set[str] = set()
    if books_dir.is_dir():
        for p in sorted(books_dir.glob("*.json")):
            if p.name.endswith(".dict.json"):
                disk_dict_ids.add(p.name[: -len(".dict.json")])
            else:
                disk_book_ids.add(p.stem)

    preserved_books: dict[str, tuple[dict, dict]] = {}
    for other_id in sorted((prev_cat_ids | disk_book_ids | disk_dict_ids) - selected_set):
        if other_id not in prev_cat_ids:
            raise ValueError(f"既有发布目录不一致：未选中教材 {other_id} 缺少 catalog.json 记录")
        if other_id not in disk_book_ids:
            raise ValueError(f"既有发布目录不完整：未选中教材 {other_id} 缺少 data/books/{other_id}.json")
        if other_id not in disk_dict_ids:
            raise ValueError(f"既有发布目录不完整：未选中教材 {other_id} 缺少 data/books/{other_id}.dict.json")
        bf = books_dir / f"{other_id}.json"
        df = books_dir / f"{other_id}.dict.json"
        try:
            obook = json.loads(bf.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(f"既有发布目录损坏：未选中教材 {other_id} 的 {bf.name} 无法解析: {exc}") from exc
        try:
            odict = json.loads(df.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(f"既有发布目录损坏：未选中教材 {other_id} 的 {df.name} 无法解析: {exc}") from exc
        if not isinstance(obook, dict) or not isinstance(obook.get("units"), list):
            raise ValueError(f"既有发布目录损坏：未选中教材 {other_id} 的 {bf.name} 结构无效")
        if not isinstance(odict, dict):
            raise ValueError(f"既有发布目录损坏：未选中教材 {other_id} 的 {df.name} 结构无效")
        preserved_books[other_id] = (obook, odict)

    return prev_catalog, preserved_books


def _plan_by_book() -> dict[str, dict[tuple[str, str, str], str]]:
    """按书返回受控绑定 {(unit, wordId, sense): scene}，与 illustrations.tsv 行顺序无关。"""
    by_book: dict[str, dict[tuple[str, str, str], str]] = {}
    for (bid, uname, wid, sense), scene in illustrations.plan().items():
        by_book.setdefault(bid, {})[(uname, wid, sense)] = scene
    return by_book


def _load_normalized_book(bid: str, normalized_dir: Path | None = None) -> tuple[dict | None, str | None]:
    """读取已核实原书权威源 normalized/<bid>.json（缺失或损坏一律 fail closed，绝不静默跳过）。"""
    ndir = normalized_dir or normalize_mod.NORMALIZED_DIR
    nfile = ndir / f"{bid}.json"
    if not nfile.is_file():
        return None, f"{bid} 缺少已核实原书源文件 {nfile}，禁止发布/上传受控教材"
    try:
        norm = json.loads(nfile.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return None, f"{bid} 已核实原书源文件 {nfile} 损坏或无法解析: {exc}"
    if not isinstance(norm, dict) or not isinstance(norm.get("units"), list) or not norm["units"]:
        return None, f"{bid} 已核实原书源文件 {nfile} 结构无效"
    if norm.get("id") not in (None, bid):
        return None, f"{bid} 已核实原书源文件 {nfile} id={norm.get('id')!r} 与目录不匹配"
    return norm, None


def _validate_book_against_normalized(
    bid: str,
    book: dict,
    norm: dict,
    example_overrides: dict[tuple[str, str, str, str], int],
) -> list[str]:
    """逐单元、逐位置校验发布教材的学习关键字段与已核实原书 normalized/<bid>.json 及受控例句覆写一致。"""
    errors: list[str] = []
    pub_units = book.get("units") or []
    norm_units = norm.get("units") or []
    if len(pub_units) != len(norm_units):
        return [f"{bid} 单元数与已核实原书 normalized 不一致: 实际 {len(pub_units)} != 期望 {len(norm_units)}"]

    flat_idx = 0
    for ui, (pu, nu) in enumerate(zip(pub_units, norm_units)):
        puname = pu.get("name", "")
        nuname = nu.get("name", "")
        if puname != nuname:
            errors.append(f"{bid} 第 {ui} 单元名称与已核实原书 normalized 不一致: 实际 {puname!r} != 期望 {nuname!r}")
            break
        pwords = pu.get("words") or []
        nwords = nu.get("words") or []
        if len(pwords) != len(nwords):
            errors.append(
                f"{bid} 单元 {nuname!r} 词条数与已核实原书 normalized 不一致: 实际 {len(pwords)} != 期望 {len(nwords)}"
            )
            break
        unit_bad = False
        for wi, (pw, nw) in enumerate(zip(pwords, nwords)):
            psense = illustrations.sense_id(pw)
            nsense = illustrations.sense_id(nw)
            if pw.get("id") != nw.get("id") or pw.get("hw") != nw.get("hw") or pw.get("senses") != nw.get("senses"):
                errors.append(
                    f"{bid} 第 {flat_idx} 项顺序/词义与已核实原书 normalized 不一致: "
                    f"实际 {(puname, pw.get('id'), psense)} != 期望 {(nuname, nw.get('id'), nsense)}"
                )
                unit_bad = True
                break
            if not isinstance(pw.get("req"), bool) or pw.get("req") is not bool(nw.get("req")):
                errors.append(
                    f"{bid} 单元 {nuname!r} 第 {wi} 项 {nw.get('id')} 必学标记 req 与已核实原书 normalized 不一致: "
                    f"实际 {pw.get('req')!r} != 期望 {bool(nw.get('req'))!r}"
                )
                unit_bad = True
                break
            if bool(pw.get("core", False)) is not bool(nw.get("core", False)):
                errors.append(
                    f"{bid} 单元 {nuname!r} 第 {wi} 项 {nw.get('id')} 核心标记 core 与已核实原书 normalized 不一致: "
                    f"实际 {bool(pw.get('core', False))!r} != 期望 {bool(nw.get('core', False))!r}"
                )
                unit_bad = True
                break
            if (pw.get("ipa") or "") != (nw.get("ipa") or ""):
                errors.append(
                    f"{bid} 单元 {nuname!r} 第 {wi} 项 {nw.get('id')} 音标 ipa 与已核实原书 normalized 不一致: "
                    f"实际 {pw.get('ipa')!r} != 期望 {nw.get('ipa')!r}"
                )
                unit_bad = True
                break
            if (pw.get("kind") or "word") != (nw.get("kind") or "word"):
                errors.append(
                    f"{bid} 单元 {nuname!r} 第 {wi} 项 {nw.get('id')} 词类 kind 与已核实原书 normalized 不一致: "
                    f"实际 {pw.get('kind')!r} != 期望 {nw.get('kind')!r}"
                )
                unit_bad = True
                break
            exp_ex0 = example_overrides.get((bid, nuname, nw["id"], nsense))
            if pw.get("ex0") != exp_ex0:
                errors.append(
                    f"{bid} 单元 {nuname!r} 第 {wi} 项 {nw.get('id')} 例句覆写 ex0 与受控配置不一致: "
                    f"实际 {pw.get('ex0')!r} != 期望 {exp_ex0!r}"
                )
                unit_bad = True
                break
            flat_idx += 1
        if unit_bad:
            break
    return errors


_EXPECTED_ART_CACHE: dict[str, str] = {}


def _expected_art_id(scene: str) -> str:
    art_id = _EXPECTED_ART_CACHE.get(scene)
    if art_id is None:
        art_id, _ = illustrations.render(scene)
        _EXPECTED_ART_CACHE[scene] = art_id
    return art_id


# 已逐页核实的 8 册原书结构例外（每类均须同时满足对应独立复算 QA 指标约束，绝不把任意丢失总表的教材当核准例外）
NO_INDEX_EXCEPTION_BOOKS = frozenset({
    "sh-hj-b1", "sh-hj-b2", "sh-hj-b3",
    "sh-hj-x1", "sh-hj-x2", "sh-hj-x3",
})
FILLED_UNIT_EXCEPTION_BOOKS = frozenset({"ps-jj-4b"})
OCR_INDEX_EXCEPTION_BOOKS = frozenset({"ps-pep1-1b"})


def _is_strict_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_verified_qa_exception(bid: str, rec: dict) -> bool:
    """基于独立复算 QA 指标核验已逐页确认的原书结构例外（绝不把任意无总表或伪造记录当核准例外）。"""
    if rec.get("pass") is True:
        return True
    # 1) 沪教高中 6 册：原书正文末无字母索引总表（index == 0, coverage is None）
    if bid in NO_INDEX_EXCEPTION_BOOKS and rec.get("index") == 0 and rec.get("coverage") is None:
        return True
    # 2) 冀教四下：主单元表仅列四会词、总表回填且覆盖率 100% 无漏词（cov == 1.0, missing == [], filled/words >= 10%）
    words_n = rec.get("words") if _is_strict_int(rec.get("words")) else 0
    filled_n = rec.get("filled") if _is_strict_int(rec.get("filled")) else 0
    if (
        bid in FILLED_UNIT_EXCEPTION_BOOKS
        and rec.get("coverage") == 1.0
        and isinstance(rec.get("missing"), list)
        and not rec.get("missing")
        and words_n > 0
        and (filled_n / words_n) >= 0.10
    ):
        return True
    # 3) 人教一年级起点一下：扫描版字母总表 OCR 噪声例外（单元主表 45/45 已逐页核准）
    cov = rec.get("coverage")
    if (
        bid in OCR_INDEX_EXCEPTION_BOOKS
        and rec.get("ocr") is True
        and isinstance(cov, (int, float))
        and not isinstance(cov, bool)
        and cov >= 0.85
    ):
        return True
    return False


def _validate_qa_record_shape(bid: str, rec: dict) -> str | None:
    if not isinstance(rec.get("pass"), bool):
        return f"上游 QA 报告 {bid} 缺少布尔 pass 字段"
    for field in ("units", "words", "index", "filled"):
        val = rec.get(field)
        if not _is_strict_int(val) or val < 0:
            return f"上游 QA 报告 {bid} 缺少合法整数指标 {field}={val!r}"
    for field in ("missing", "extra"):
        if not isinstance(rec.get(field), list):
            return f"上游 QA 报告 {bid} 缺少合法列表指标 {field}"
    for field in ("ocr", "indexOnly"):
        if not isinstance(rec.get(field), bool):
            return f"上游 QA 报告 {bid} 缺少合法布尔指标 {field}={rec.get(field)!r}"
    cov = rec.get("coverage")
    if rec["index"] == 0:
        if cov is not None:
            return f"上游 QA 报告 {bid} 无总表但 coverage={cov!r} 非空"
    else:
        if not isinstance(cov, (int, float)) or isinstance(cov, bool) or not (0.0 <= cov <= 1.0):
            return f"上游 QA 报告 {bid} 缺少合法 coverage={cov!r}"
    return None


def _validate_upstream_qa(
    meta_map: dict[str, dict],
    bound_book_stats: dict[str, tuple[int, int]],
    norm_books: dict[str, dict],
    qa_report_path: Path | None = None,
    extract_dir: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    for bid, meta in sorted(meta_map.items()):
        if not isinstance(meta.get("qa"), bool):
            errors.append(f"{bid} catalog.json 缺少合法布尔字段 qa={meta.get('qa')!r}")
    if not bound_book_stats:
        return errors

    qpath = qa_report_path or (qa_mod.QA_DIR / "report.json")
    if not qpath.is_file():
        errors.append(f"缺少上游 QA 报告 {qpath}，禁止发布受控教材")
        return errors
    try:
        raw_report = json.loads(qpath.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        errors.append(f"上游 QA 报告 {qpath} 损坏或无法解析: {exc}")
        return errors
    if not isinstance(raw_report, list) or not raw_report:
        errors.append(f"上游 QA 报告 {qpath} 为空或结构无效")
        return errors

    qa_by_id: dict[str, dict] = {}
    for item in raw_report:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            qa_by_id[item["id"]] = item
    has_non_exception_in_report = any(not _is_verified_qa_exception(b, r) for b, r in qa_by_id.items())
    if has_non_exception_in_report and not any(r.get("pass") is True for r in qa_by_id.values()):
        errors.append(f"上游 QA 报告 {qpath} 全部非例外教材 pass=false（疑似报告异常），禁止发布")
        return errors

    edir = extract_dir or qa_mod.EXTRACT_DIR
    for bid, (actual_units, actual_words) in sorted(bound_book_stats.items()):
        rec = qa_by_id.get(bid)
        if rec is None:
            errors.append(f"上游 QA 报告缺少受控教材 {bid} 的记录")
            continue
        shape_err = _validate_qa_record_shape(bid, rec)
        if shape_err:
            errors.append(shape_err)
            continue
        if rec["units"] != actual_units or rec["words"] != actual_words:
            errors.append(
                f"上游 QA 报告 {bid} 计数已过期（QA units={rec['units']}, words={rec['words']} != 实际 {actual_units}/{actual_words}）"
            )
            continue
        cat_qa = meta_map[bid].get("qa")
        if isinstance(cat_qa, bool) and cat_qa is not rec["pass"]:
            errors.append(f"{bid} catalog.json qa={cat_qa} 与上游 QA 报告 pass={rec['pass']} 不一致")
            continue

        # 独立复算 QA 真值：基于原始 extract/<bid>.json + normalized/<bid>.json 核验，杜绝 QA 报告与 catalog 同步伪造/漂移
        norm = norm_books.get(bid)
        if norm is None:
            continue  # 缺失/损坏 normalized 已在教材校验阶段报错
        efile = edir / f"{bid}.json"
        if not efile.is_file():
            errors.append(f"{bid} 缺少上游提取源文件 {efile}，无法独立复算 QA 真值")
            continue
        try:
            extracted = json.loads(efile.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            errors.append(f"{bid} 上游提取源文件 {efile} 损坏或无法解析: {exc}")
            continue
        truth = qa_mod.check_book(extracted, norm)
        mismatch: list[str] = []
        for key in ("units", "words", "index", "filled", "missing", "ocr", "indexOnly", "pass"):
            if rec.get(key) != truth.get(key):
                mismatch.append(f"{key}: 报告={rec.get(key)!r} != 实算={truth.get(key)!r}")
        if truth["coverage"] is None:
            if rec.get("coverage") is not None:
                mismatch.append(f"coverage: 报告={rec.get('coverage')!r} != 实算=None")
        elif rec.get("coverage") is None or not math.isclose(rec["coverage"], truth["coverage"], rel_tol=1e-9, abs_tol=1e-12):
            mismatch.append(f"coverage: 报告={rec.get('coverage')!r} != 实算={truth['coverage']!r}")
        if isinstance(cat_qa, bool) and cat_qa is not truth["pass"]:
            mismatch.append(f"catalog.qa={cat_qa!r} != 实算 pass={truth['pass']!r}")
        if mismatch:
            errors.append(f"{bid} QA 报告/目录标记与独立复算真值不一致（{'; '.join(mismatch[:3])}），禁止发布")
            continue

        if truth["pass"] is False and not _is_verified_qa_exception(bid, truth):
            errors.append(
                f"{bid} 独立复算 QA 未通过且不属于已核实原书结构例外（cov={truth.get('coverage')}, index={truth.get('index')}），禁止发布"
            )
    return errors


def _validate_manifest(pub_dir: Path) -> list[str]:
    """校验 manifest.json 与目录内全部 data/media 文件的清单集合、大小和 SHA-1 完全一致。"""
    mpath = pub_dir / "manifest.json"
    if not mpath.is_file():
        return [f"缺少 manifest.json: {mpath}"]
    try:
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return [f"manifest.json 无法解析: {exc}"]
    if not isinstance(manifest, dict) or not manifest:
        return ["manifest.json 为空或结构无效"]

    errors: list[str] = []
    disk_files = {
        str(p.relative_to(pub_dir)): p
        for p in pub_dir.rglob("*")
        if p.is_file() and p.relative_to(pub_dir).as_posix() != "manifest.json"
    }
    manifest_keys = set(manifest)
    missing_on_disk = sorted(manifest_keys - set(disk_files))
    extra_on_disk = sorted(set(disk_files) - manifest_keys)
    if missing_on_disk:
        errors.append(f"manifest.json 引用了缺失文件（{len(missing_on_disk)} 处），首项: {missing_on_disk[0]}")
    if extra_on_disk:
        errors.append(f"目录存在未纳入 manifest.json 的文件（{len(extra_on_disk)} 处），首项: {extra_on_disk[0]}")
    for rel in sorted(manifest_keys & set(disk_files)):
        entry = manifest[rel]
        p = disk_files[rel]
        if not isinstance(entry, dict) or not isinstance(entry.get("size"), int) or not isinstance(entry.get("sha1"), str):
            errors.append(f"manifest.json 条目格式无效: {rel}")
            break
        actual_size = p.stat().st_size
        if actual_size != entry["size"]:
            errors.append(f"manifest.json 大小不匹配: {rel} (清单 {entry['size']} != 实际 {actual_size})")
            break
        actual_sha1 = sha1(p)
        if actual_sha1 != entry["sha1"]:
            errors.append(f"manifest.json SHA-1 校验失败: {rel} (清单 {entry['sha1']} != 实际 {actual_sha1})")
            break
    return errors


def _catalog_meta_map(catalog: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for stage in catalog.get("stages", []):
        for edition in stage.get("editions", []):
            for b in edition.get("books", []):
                bid = b.get("id")
                if bid:
                    out[bid] = b
    return out


def validate_publish_dir(
    pub_dir: Path,
    *,
    local_preview: bool = False,
    require_full_catalog: bool = False,
    selected_ids: set[str] | None = None,
    qa_report_path: Path | None = None,
    normalized_dir: Path | None = None,
    extract_dir: Path | None = None,
    controlled_plan: dict[str, dict[tuple[str, str, str], str]] | None = None,
    example_overrides: dict[tuple[str, str, str, str], int] | None = None,
) -> list[str]:
    """强校验发布目录（manifest 哈希、独立复算 QA、全局词典分块、normalized 逐位置学习字段与精确插图映射、音频存在性与单元覆盖一致性）。

    全量与子集通过显式参数 `require_full_catalog` 区分；受控教材判定以受控绑定表为准，绝不通过册数、词数、比例、目录名或文件缺失自动放行。
    测试夹具仅允许由测试入口显式注入 `controlled_plan` / `normalized_dir` / `extract_dir` / `qa_report_path`。
    """
    errors: list[str] = []
    data_dir = pub_dir / "data"
    media_dir = pub_dir / "media"
    cat_file = data_dir / "catalog.json"
    if not cat_file.is_file():
        return [f"缺少 catalog.json: {cat_file}"]
    try:
        catalog = json.loads(cat_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return [f"catalog.json 无法解析: {exc}"]

    meta_map = _catalog_meta_map(catalog)
    cat_ids = set(meta_map)
    if not cat_ids:
        return ["catalog.json 不包含任何教材"]

    errors.extend(_validate_manifest(pub_dir))

    plan_by_book = _plan_by_book() if controlled_plan is None else controlled_plan
    plan_books = set(plan_by_book)
    if require_full_catalog and plan_books:
        missing_books = sorted(plan_books - cat_ids)
        if missing_books:
            errors.append(f"全量发布/上传校验失败：catalog.json 缺少 {len(missing_books)} 册受控教材，如 {', '.join(missing_books[:5])}")

    global_dict: dict[str, dict] = {}
    dict_dir = data_dir / "dict"
    chunks = catalog.get("dictChunks")
    if not isinstance(chunks, int) or chunks <= 0:
        errors.append(f"catalog.json dictChunks 无效: {chunks!r}")
    else:
        for i in range(chunks):
            cf = dict_dir / f"{i}.json"
            if not cf.is_file():
                errors.append(f"缺少全局词典分块 {cf.name}")
                continue
            try:
                chunk_obj = json.loads(cf.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                errors.append(f"全局词典分块 {cf.name} 无法解析: {exc}")
                continue
            if not isinstance(chunk_obj, dict):
                errors.append(f"全局词典分块 {cf.name} 不是有效对象")
                continue
            for wid, entry in chunk_obj.items():
                if chunk_of(wid, chunks) != i:
                    errors.append(f"全局词典分块 {cf.name} 词条 {wid} 路由桶不匹配（期望 {chunk_of(wid, chunks)}）")
                    break
                if not isinstance(entry, dict) or entry.get("id") != wid:
                    errors.append(f"全局词典分块 {cf.name} 词条 {wid} 结构无效")
                    break
                if not local_preview and is_local_only_audio(entry.get("aid") or ""):
                    errors.append(f"可分发包全局词典分块 {cf.name}:{wid} 含有本地音频")
                    break
            global_dict.update(chunk_obj)
        if not global_dict:
            errors.append("全局词典分块 data/dict/*.json 合计为空，缺少全部词条")

    rules = pronunciation.load_rules()
    overrides = build_mod.load_example_overrides() if example_overrides is None else example_overrides
    bound_book_stats: dict[str, tuple[int, int]] = {}
    norm_books: dict[str, dict] = {}
    for bid in sorted(cat_ids):
        meta = meta_map[bid]
        bf = data_dir / "books" / f"{bid}.json"
        df = data_dir / "books" / f"{bid}.dict.json"
        if not bf.is_file():
            errors.append(f"缺少教材文件 books/{bid}.json")
            continue
        if not df.is_file():
            errors.append(f"缺少教材词典 books/{bid}.dict.json")
            continue
        try:
            book = json.loads(bf.read_text(encoding="utf-8"))
            bdict = json.loads(df.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            errors.append(f"{bid} JSON 无法解析: {exc}")
            continue

        if book.get("id") != bid:
            errors.append(f"{bid} 文件内 id={book.get('id')!r} 与目录不一致")
        units = book.get("units")
        if not isinstance(units, list) or not units:
            errors.append(f"{bid} units 为空或无效")
            continue

        actual_units = len(units)
        actual_words = 0
        actual_req = 0
        actual_seq: list[tuple[str, str, str, str]] = []
        missing_dict_ids: list[str] = []
        missing_global_ids: list[str] = []
        missing_art_words: list[str] = []

        for u in units:
            uname = u.get("name", "")
            uwords = u.get("words") or []
            for w in uwords:
                actual_words += 1
                if w.get("req"):
                    actual_req += 1
                wid = w["id"]
                if wid not in bdict:
                    missing_dict_ids.append(wid)
                if wid not in global_dict:
                    missing_global_ids.append(wid)
                art_id = w.get("art") or ""
                actual_seq.append((uname, wid, illustrations.sense_id(w), art_id))
                if art_id:
                    if not (media_dir / "art" / f"{art_id}.webp").is_file():
                        missing_art_words.append(f"{uname}:{wid}(missing webp {art_id})")
                else:
                    missing_art_words.append(f"{uname}:{wid}")

                if isinstance(w.get("m"), int):
                    um = w["m"]
                    uaid = w.get("aid") or ""
                    if not local_preview and is_local_only_audio(uaid):
                        errors.append(f"可分发包 {bid}:{uname}:{wid} 含有本地单元音频 {uaid}")
                    for folder, bit in (("audio/uk", 2), ("audio/us", 4)):
                        if um & bit:
                            if not uaid or not (media_dir / folder / f"{uaid}.mp3").is_file():
                                errors.append(f"{bid}:{uname}:{wid} 缺少单元音频 {folder}/{uaid}.mp3")
                urule = pronunciation.rule_for_unit_word(bid, uname, wid, w.get("hw", ""), rules)
                if urule is not None and not local_preview and urule.action in ("exclude_atlas_word", "skip_audio"):
                    if w.get("m") != 0:
                        errors.append(f"可分发包 {bid}:{uname}:{wid} 单元异读排除未生效 (m={w.get('m')!r})")

        bound_map = plan_by_book.get(bid)
        is_bound_book = bound_map is not None
        if is_bound_book:
            bound_book_stats[bid] = (actual_units, actual_words)
        if meta.get("units") != actual_units:
            errors.append(f"{bid} 目录单元数={meta.get('units')} 与实际 {actual_units} 不一致")
        if meta.get("words") != actual_words:
            errors.append(f"{bid} 目录词条数={meta.get('words')} 与实际 {actual_words} 不一致")
        if is_bound_book:
            if not _is_strict_int(meta.get("req")) or meta.get("req") != actual_req:
                errors.append(f"{bid} 目录必学数={meta.get('req')!r} 与实际 {actual_req} 不一致")
        elif meta.get("req") is not None and meta.get("req") != actual_req:
            errors.append(f"{bid} 目录必学数={meta.get('req')} 与实际 {actual_req} 不一致")
        if missing_dict_ids:
            errors.append(f"{bid} 缺少词典条目: {', '.join(sorted(set(missing_dict_ids))[:10])}")
        if missing_global_ids:
            errors.append(f"{bid} 缺少全局词典分块条目: {', '.join(sorted(set(missing_global_ids))[:10])}")

        for wid, entry in bdict.items():
            bits = entry.get("m") or 0
            aid = entry.get("aid") or ""
            if not local_preview and is_local_only_audio(aid):
                errors.append(f"可分发包 {bid}:{wid} 含有本地音频 aid={aid}")
            for folder, bit in AUDIO_FILES:
                if bits & bit:
                    if not aid or not (media_dir / folder / f"{aid}.mp3").is_file():
                        errors.append(f"{bid}:{wid} 缺少音频文件 {folder}/{aid}.mp3")

        if bound_map is not None:
            if missing_art_words:
                errors.append(f"{bid} 受控教材存在缺图词条（{len(missing_art_words)} 处），首项: {missing_art_words[0]}")
            actual_keys = [(au, awid, asense) for au, awid, asense, _ in actual_seq]
            actual_key_set = set(actual_keys)
            expected_key_set = set(bound_map)
            if len(actual_keys) != len(bound_map) or actual_key_set != expected_key_set:
                missing_b = sorted(expected_key_set - actual_key_set)
                extra_b = sorted(actual_key_set - expected_key_set)
                errors.append(
                    f"{bid} 词条与受控插图绑定不一致（总数 {len(actual_keys)}/{len(bound_map)}，"
                    f"缺 {len(missing_b)} 处，多 {len(extra_b)} 处，"
                    f"首差: {(missing_b or extra_b or [('duplicate', '', '')])[0]}）"
                )
            else:
                # 1) 每条词义绑定必须指向对应的精确画稿 art ID（与 TSV 行顺序无关）
                for au, awid, asense, aart in actual_seq:
                    bscene = bound_map[(au, awid, asense)]
                    exp_art = _expected_art_id(bscene)
                    if aart != exp_art:
                        errors.append(
                            f"{bid} {au}:{awid} 插图映射与受控画稿 {bscene} 不一致: 实际 {aart!r} != 期望 {exp_art!r}"
                        )
                        break

            # 2) 强制按已核实原书 normalized/<bid>.json 校验每单元词序、ID、逐位置 req/core/senses/ipa/kind/ex0（缺失一律报错，绝不跳过）
            norm, norm_err = _load_normalized_book(bid, normalized_dir=normalized_dir)
            if norm_err:
                errors.append(norm_err)
            elif norm is not None:
                norm_books[bid] = norm
                errors.extend(_validate_book_against_normalized(bid, book, norm, overrides))

    errors.extend(
        _validate_upstream_qa(
            meta_map,
            bound_book_stats,
            norm_books,
            qa_report_path=qa_report_path,
            extract_dir=extract_dir,
        )
    )

    if not local_preview:
        errors.extend(pronunciation.validate_distributable_dir(pub_dir))
    return errors


def main(
    book_ids=None,
    build_dir: Path | None = None,
    publish_dir: Path | None = None,
    atlas_media: Path | None = None,
    forge_media: Path | None = None,
    local_preview: bool = False,
    local_audio: Path | None = None,
    *,
    controlled_plan: dict[str, dict[tuple[str, str, str], str]] | None = None,
    normalized_dir: Path | None = None,
    extract_dir: Path | None = None,
    qa_report_path: Path | None = None,
    example_overrides: dict[tuple[str, str, str, str], int] | None = None,
):
    bdir = build_dir or BUILD_DIR
    pdir = publish_dir or (PUBLISH_LOCAL_PREVIEW if local_preview else PUBLISH)
    if local_preview and pdir.resolve() == PUBLISH.resolve():
        raise ValueError("禁止将 --local-preview 本机补读写入默认可分发目录 out/publish，请保持物理隔离")
    amedia = atlas_media or ATLAS_MEDIA
    fmedia = forge_media or FORGE_MEDIA
    laudio = local_audio or pronunciation.LOCAL_AUDIO_DIR

    catalog_file = bdir / "catalog.json"
    if not catalog_file.is_file():
        raise FileNotFoundError(f"未找到打包目录 {catalog_file}，请先运行 build")
    build_catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
    all_build_ids = _catalog_book_ids(build_catalog)

    if book_ids:
        selected_ids = list(dict.fromkeys(book_ids))
        unknown = [bid for bid in selected_ids if bid not in all_build_ids]
        if unknown:
            raise ValueError(f"catalog.json 中不存在以下教材: {', '.join(unknown)}")
    else:
        selected_ids = all_build_ids

    # 子集发布前严格校验未选中既有教材完整性（fail closed，绝不静默删书或改写原目录）
    prev_catalog = None
    preserved_books: dict[str, tuple[dict, dict]] = {}
    if book_ids:
        prev_catalog, preserved_books = _load_and_validate_preserved_books(pdir, set(selected_ids))

    existing_media = pdir / "media"
    audio_sources: dict[tuple[str, bool], Path | None] = {}
    rules = pronunciation.load_rules()
    plan_by_book = _plan_by_book() if controlled_plan is None else controlled_plan
    is_full_publish = (book_ids is None) and bool(plan_by_book)
    missing_local_audio: list[str] = []

    def audio_source(rel: str, preserved: bool) -> Path | None:
        if not local_preview and is_local_only_audio(rel):
            return None
        key = (rel, preserved)
        if key not in audio_sources:
            if is_local_only_audio(rel):
                roots = (existing_media, laudio) if preserved else (laudio, existing_media)
            else:
                roots = (existing_media, amedia, fmedia) if preserved else (amedia, fmedia, existing_media)
            audio_sources[key] = next((root / rel for root in roots if is_valid_audio(root / rel)), None)
        return audio_sources[key]

    staging = pdir.with_name(f".{pdir.name}.{os.getpid()}.staging")
    if staging.exists():
        shutil.rmtree(staging)
    (staging / "data" / "books").mkdir(parents=True)
    (staging / "data" / "dict").mkdir(parents=True)

    try:
        linked_media: dict[str, Path] = {}
        published_audio_bits: dict[str, int] = {}
        word_obs: dict[str, list[tuple[str, dict, str | None, int, bool]]] = {}
        book_reports = []

        # Always rebuild image links from the exact book being kept, never from
        # the newer build of an unselected book or any legacy media folder.
        # Canonical sorted book order ensures full publish and subset republish produce identical global dict chunks.
        for bid in sorted({*preserved_books, *selected_ids}):
            preserved = bid in preserved_books
            if preserved:
                book, bdict = preserved_books[bid]
            else:
                docs = bdir / "books"
                book = json.loads((docs / f"{bid}.json").read_text(encoding="utf-8"))
                bdict = json.loads((docs / f"{bid}.dict.json").read_text(encoding="utf-8"))
            if book.get("id") != bid:
                raise ValueError(f"教材文件与目录不匹配 {bid}")
            report = illustrations.illustrate(book, staging / "media" / "art")
            hws_map = pronunciation.book_word_hws(book)
            word_audio_count = 0

            for wid, entry in bdict.items():
                bits = entry.get("m") or 0
                aid = entry.get("aid")
                hws = hws_map.get(wid, [entry.get("w", "")])
                # 保留册同样必须执行当前规则，防止旧版上游错音与过期本机提示词回流
                rule = pronunciation.rule_for_entry(bid, wid, hws, rules)
                new_m = 0
                final_aid = aid
                ex_src: Path | None = None

                # 默认可分发模式彻底清除来自混用 build / 旧预览目录的本地补读 aid
                if not local_preview and is_local_only_audio(aid or ""):
                    aid = None
                    final_aid = None

                # Preserve valid example audio if present
                if aid and (bits & 8):
                    ex_src = audio_source(f"audio/ex/{aid}.mp3", preserved)

                prompts = (
                    pronunciation.resolve_local_prompts(bid, wid, entry, hws, rules)
                    if local_preview
                    else None
                )

                if local_preview and prompts is not None:
                    # 个人本机试用模式：对需要本机补读（含异读纠音与 7 条提示词更新）的条目，
                    # 严格按当前规则对应 expected_aid 解析（优先保留目录已有已验证文件，其次取当前 local-audio 缓存）
                    expected_aid = pronunciation.local_aid_for(wid, prompts[0], prompts[1])
                    uk_src = audio_source(f"audio/uk/{expected_aid}.mp3", preserved)
                    us_src = audio_source(f"audio/us/{expected_aid}.mp3", preserved)
                    if uk_src is not None or us_src is not None:
                        final_aid = expected_aid
                        if uk_src is not None:
                            linked_media[f"audio/uk/{expected_aid}.mp3"] = uk_src
                            new_m |= 2
                        if us_src is not None:
                            linked_media[f"audio/us/{expected_aid}.mp3"] = us_src
                            new_m |= 4
                        if ex_src is not None:
                            linked_media[f"audio/ex/{expected_aid}.mp3"] = ex_src
                            new_m |= 8
                    else:
                        # 正式受控教材本地试用模式要求所需本地双音缓存完整可用，绝不静默降级为缺音预览包
                        if bid in plan_by_book and (rule is None or rule.action != "skip_audio"):
                            missing_local_audio.append(f"{bid}:{wid}({expected_aid})")
                        # 无当前可信补读缓存：绝不回流过期 wr-local-* 或已排除的 Atlas 错词音，保留合规文字降级与合法非本地例句音
                        if ex_src is not None and aid and not is_local_only_audio(aid):
                            linked_media[f"audio/ex/{aid}.mp3"] = ex_src
                            final_aid = aid
                            new_m = 8
                        else:
                            final_aid = None
                            new_m = 0
                elif (
                    rule is not None
                    and rule.action == "atlas_alias"
                    and rule.atlas_aid
                    and (not preserved or local_preview)
                ):
                    alias_aid = rule.atlas_aid
                    alias_m = 0
                    for folder, bit in (("audio/uk", 2), ("audio/us", 4)):
                        rel = f"{folder}/{alias_aid}.mp3"
                        src = audio_source(rel, preserved)
                        if src is not None:
                            linked_media[rel] = src
                            alias_m |= bit
                    if alias_m:
                        final_aid = alias_aid
                        new_m |= alias_m
                elif aid and not is_local_only_audio(aid):
                    allow_word_bits = not (
                        rule is not None and rule.action in ("exclude_atlas_word", "skip_audio")
                    )
                    for folder, bit in AUDIO_FILES:
                        if not bits & bit:
                            continue
                        if bit in (2, 4) and not allow_word_bits:
                            continue
                        rel = f"{folder}/{aid}.mp3"
                        src = audio_source(rel, preserved)
                        if src is not None:
                            linked_media[rel] = src
                            new_m |= bit
                else:
                    # 无有效来源或已失效的旧 wr-local-* 引用
                    final_aid = None
                    new_m = 0

                if final_aid and new_m:
                    entry["aid"] = final_aid
                    published_audio_bits[final_aid] = published_audio_bits.get(final_aid, 0) | new_m
                elif is_local_only_audio(entry.get("aid") or ""):
                    entry.pop("aid", None)

                if "m" in entry or new_m:
                    entry["m"] = new_m

                if (new_m & 2) and (new_m & 4):
                    word_audio_count += 1

                is_excluded_atlas = bool(
                    rule is not None and rule.action in ("exclude_atlas_word", "skip_audio")
                )
                word_obs.setdefault(wid, []).append((bid, dict(entry), final_aid, new_m, is_excluded_atlas))

            # 处理同册跨单元异读词（pronunciation.tsv 中 book#Unit Name 规则）：
            # 仅在对应单元的 BookWord 上写入 unit-level aid/m，不污染同册另一单元的词典读音，且常规包严格隔离本地音。
            for unit in book.get("units", []):
                uname = unit.get("name", "")
                for w in unit.get("words", []):
                    if not local_preview and is_local_only_audio(w.get("aid") or ""):
                        w.pop("aid", None)
                        w.pop("m", None)
                    urule = pronunciation.rule_for_unit_word(bid, uname, w["id"], w["hw"], rules)
                    if urule is None:
                        continue
                    if local_preview and urule.action in ("exclude_atlas_word", "local_prompt") and urule.local_uk_prompt and urule.local_us_prompt:
                        uaid = pronunciation.local_aid_for(w["id"], urule.local_uk_prompt, urule.local_us_prompt)
                        uk_src = audio_source(f"audio/uk/{uaid}.mp3", preserved)
                        us_src = audio_source(f"audio/us/{uaid}.mp3", preserved)
                        um = 0
                        if uk_src is not None:
                            linked_media[f"audio/uk/{uaid}.mp3"] = uk_src
                            um |= 2
                        if us_src is not None:
                            linked_media[f"audio/us/{uaid}.mp3"] = us_src
                            um |= 4
                        if um == 6:
                            w["aid"] = uaid
                            w["m"] = um
                            published_audio_bits[uaid] = published_audio_bits.get(uaid, 0) | um
                        else:
                            if bid in plan_by_book:
                                missing_local_audio.append(f"{bid}:{uname}:{w['id']}({uaid})")
                            w.pop("aid", None)
                            w["m"] = 0
                    elif urule.action == "atlas_alias" and urule.atlas_aid:
                        um = 0
                        for folder, bit in (("audio/uk", 2), ("audio/us", 4)):
                            rel = f"{folder}/{urule.atlas_aid}.mp3"
                            src = audio_source(rel, preserved)
                            if src is not None:
                                linked_media[rel] = src
                                um |= bit
                        if um:
                            w["aid"] = urule.atlas_aid
                            w["m"] = um
                            published_audio_bits[urule.atlas_aid] = published_audio_bits.get(urule.atlas_aid, 0) | um
                        else:
                            w.pop("aid", None)
                            w["m"] = 0
                    elif urule.action in ("exclude_atlas_word", "skip_audio"):
                        w.pop("aid", None)
                        w["m"] = 0

            _write_json(staging / "data" / "books" / f"{bid}.json", book)
            _write_json(staging / "data" / "books" / f"{bid}.dict.json", bdict)
            book_reports.append((bid, sum(bool(r["art"]) for r in report), len(report), word_audio_count, len(bdict)))

        catalog = _merge_catalog(build_catalog, prev_catalog, set(selected_ids), set(preserved_books))

        # 3. 顺序无关的全局词典归约与统一分块：全量发布与任意子集重发走完全相同的路径、归约规则与序列化顺序
        merged_dict: dict[str, dict] = {}
        for wid, obs in sorted(word_obs.items()):
            base = dict(obs[0][1])
            base.pop("aid", None)
            base.pop("m", None)
            any_excluded = any(excl for (_, _, _, _, excl) in obs)
            word_variants = sorted({(aid, m & 6) for (_, _, aid, m, _) in obs if aid and (m & 6)})
            ex_aids = sorted({aid for (_, _, aid, m, _) in obs if aid and (m & 8)})
            non_local_ex = [a for a in ex_aids if not is_local_only_audio(a)]
            canon_ex_aid = non_local_ex[0] if non_local_ex else (ex_aids[0] if ex_aids else None)

            chosen_aid: str | None = None
            chosen_m = 0
            if not local_preview:
                if not any_excluded and len(word_variants) == 1:
                    w_aid, w_bits = word_variants[0]
                    chosen_aid = w_aid
                    chosen_m = w_bits | (8 if w_aid in ex_aids else 0)
                elif canon_ex_aid:
                    chosen_aid = canon_ex_aid
                    chosen_m = 8
            else:
                distinct_aids = sorted({a for a, _ in word_variants})
                all_local = bool(distinct_aids) and all(is_local_only_audio(a) for a in distinct_aids)
                if len(word_variants) == 1 and not (any_excluded and not all_local):
                    w_aid, w_bits = word_variants[0]
                    chosen_aid = w_aid
                    chosen_m = w_bits | (8 if w_aid in ex_aids else 0)
                elif all_local and not any_excluded:
                    # 非异读词因跨册大小写/标点产生多条 wr-local-*（如 hi / goodbye）：稳定选字典序首条，不静默丢音
                    best_local = sorted(
                        [(a, b) for a, b in word_variants if b == 6] or word_variants
                    )[0]
                    chosen_aid = best_local[0]
                    chosen_m = best_local[1] | (8 if best_local[0] in ex_aids else 0)
                elif canon_ex_aid:
                    # 跨册异读词（混合词光与本地纠音或含 exclude_atlas_word）：全局分块不武断选边，仅保留合法例句音
                    chosen_aid = canon_ex_aid
                    chosen_m = 8

            if not local_preview and is_local_only_audio(chosen_aid or ""):
                chosen_aid = None
                chosen_m = 0
            if chosen_aid and chosen_m:
                base["aid"] = chosen_aid
            if chosen_m or any("m" in e for (_, e, _, _, _) in obs):
                base["m"] = chosen_m
            merged_dict[wid] = base

        chunks = max(1, math.ceil(len(merged_dict) / CHUNK_SIZE))
        buckets = [{} for _ in range(chunks)]
        for wid, entry in sorted(merged_dict.items()):
            buckets[chunk_of(wid, chunks)][wid] = entry
        for n, bucket in enumerate(buckets):
            _write_json(staging / "data" / "dict" / f"{n}.json", bucket)
        catalog["dictChunks"] = chunks

        # 4. 确定性内容版本指纹：既保证重跑幂等，又保证图片/音频/词义变更能刷新小程序按版本缓存
        base_version = VERSION_SIG_RE.sub("", str(catalog.get("version", "")))
        sig = _content_signature(staging / "data")
        catalog["version"] = f"{base_version}-{sig}" if base_version else sig
        _write_json(staging / "data" / "catalog.json", catalog)

        # 5. 链接所有有效媒体到 staging/media/
        for rel, src in sorted(linked_media.items()):
            if not local_preview and is_local_only_audio(rel):
                raise RuntimeError(f"安全拦截：可分发目录禁止写入本地补读音频 {rel}")
            link(src, staging / "media" / rel)

        if local_preview:
            (staging / pronunciation.LOCAL_PREVIEW_MARKER).write_text(
                "Personal local preview bundle only (includes macOS system voice supplements per macOS Sonoma SLA §2.F).\n"
                "Do not commit, redistribute, or upload this directory.\n",
                encoding="utf-8",
            )

        files = sorted(p for p in staging.rglob("*") if p.is_file())
        manifest = {str(p.relative_to(staging)): {"size": p.stat().st_size, "sha1": sha1(p)} for p in files}
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=0), encoding="utf-8")

        if local_preview and missing_local_audio:
            raise ValueError(
                f"本地试用发布缺少 {len(missing_local_audio)} 项有效本机双音缓存（如 {', '.join(missing_local_audio[:5])}），已中止发布且保留原目录"
            )

        integrity_errors = validate_publish_dir(
            staging,
            local_preview=local_preview,
            require_full_catalog=is_full_publish,
            selected_ids=set(selected_ids) if book_ids else None,
            qa_report_path=qa_report_path,
            normalized_dir=normalized_dir,
            extract_dir=extract_dir,
            controlled_plan=plan_by_book,
            example_overrides=example_overrides,
        )
        if integrity_errors:
            raise ValueError(
                f"发布完整性校验失败（{len(integrity_errors)} 项），已中止发布且保留原目录，首项：{integrity_errors[0]}"
            )

        # 6. 完整就绪后再通过备份回滚安全替换目标发布目录，避免部分失败损坏原目录
        backup = pdir.with_name(f".{pdir.name}.{os.getpid()}.old")
        if backup.exists():
            shutil.rmtree(backup)
        moved_old = False
        try:
            if pdir.exists():
                os.replace(pdir, backup)
                moved_old = True
            os.replace(staging, pdir)
        except Exception:
            if moved_old and not pdir.exists() and backup.exists():
                os.replace(backup, pdir)
            raise
        else:
            if moved_old and backup.exists():
                shutil.rmtree(backup, ignore_errors=True)
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)

    total = sum(v["size"] for v in manifest.values())
    data_sz = sum(v["size"] for k, v in manifest.items() if k.startswith("data/"))
    img_count = sum(1 for k in manifest if k.startswith("media/art/"))
    audio_count = sum(1 for k in manifest if k.startswith("media/audio/"))
    mode_tag = " [个人本机试用·禁止分发]" if local_preview else ""
    preserved_note = f"，保留他书 {len(preserved_books)} 册" if preserved_books else ""
    print(
        f"publish{mode_tag}: {len(manifest)} 个文件，{total / 1e6:.1f} MB"
        f"（数据 {data_sz / 1e6:.1f} MB，插画 {img_count} 张，音频 {audio_count} 个{preserved_note}）-> {pdir}"
    )
    for bid, illustrated, total_words, audio_words, unique_words in book_reports:
        print(f"  {bid} 原创插图 {illustrated}/{total_words}，双音词条 {audio_words}/{unique_words}")
    return manifest


def changed(old_manifest: Path, new_manifest: Path | None = None):
    """和上一次发布的清单比，列出新增或变化的文件（只上传这些）。"""
    nm = new_manifest or (PUBLISH / "manifest.json")
    old = json.loads(old_manifest.read_text()) if old_manifest.exists() else {}
    new = json.loads(nm.read_text())
    return sorted(k for k, v in new.items() if old.get(k, {}).get("sha1") != v["sha1"])


UPLOADED = OUT / "uploaded-manifest.json"  # 上一次成功上传的清单
STAGING = OUT / "upload-staging"
CLOUD_PREFIX = "wordrex"  # 云存储里的目录：wordrex/data/…、wordrex/media/…


def upload(env_id, dry_run=False, *, allow_subset: bool | None = None):
    """把 out/publish/ 里新增或变化的文件传到云开发的云存储。
    用 CloudBase CLI，先登录一次：npx -p @cloudbase/cli@3 tcb login

    全量与子集显式区分（不依赖任意册数阈值）：
    - 正式上传（dry_run=False）默认要求完整全量受控目录（require_full_catalog=True），除非显式传 allow_subset=True。
    - 模拟预检（dry_run=True）默认允许合法子集（allow_subset 未指定时对任意规模子集与全量一致执行完整校验），
      传入 allow_subset=False 时在预检阶段同样强制校验完整全量目录。
    """
    import subprocess

    require_full = (not allow_subset) if allow_subset is not None else (not dry_run)
    dist_errors = validate_publish_dir(PUBLISH, local_preview=False, require_full_catalog=require_full)
    if dist_errors:
        raise RuntimeError(f"安全拦截：{PUBLISH} 未通过可分发完整性预检（{len(dist_errors)} 项，如 {dist_errors[0]}），禁止上传")

    todo = changed(UPLOADED)
    size = sum((PUBLISH / k).stat().st_size for k in todo)
    print(f"upload: {len(todo)} 个文件要上传，{size / 1e6:.0f} MB -> 环境 {env_id} 的 {CLOUD_PREFIX}/")
    if dry_run or not todo:
        return
    if STAGING.exists():
        shutil.rmtree(STAGING)
    for k in todo:
        link(PUBLISH / k, STAGING / k)
    subprocess.run(["npx", "-y", "-p", "@cloudbase/cli@3", "tcb", "storage", "upload", str(STAGING), CLOUD_PREFIX,
                    "-e", env_id, "--times", "3"], check=True)
    shutil.copy2(PUBLISH / "manifest.json", UPLOADED)  # 成功了才记下，失败重跑会重新上传
    shutil.rmtree(STAGING)
    print("upload: 完成")

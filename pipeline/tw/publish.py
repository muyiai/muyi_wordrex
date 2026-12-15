"""07 发布：把要上云存储或本机联调的文件整理到 out/publish/，布局和云上一致，小程序按这个布局拼地址。

  out/publish/data/catalog.json、data/books/<id>.json、data/books/<id>.dict.json、data/dict/<n>.json
  out/publish/media/img/<aid>.webp、media/thumb/<aid>.webp、media/audio/{uk,us,ex}/<aid>.mp3
  out/publish/manifest.json  每个文件的大小和 sha1：重新发布时只上传变化的（见 changed()）

媒体只放课本里实际用得到且本地校验有效的文件：词光的（vendor/word-atlas/media）和生成的（out/forge/media）。
发布时会按教材词义核验插画（见 tw/atlas_images.py），并按本地实际有效文件同步修正词条媒体位 m，
避免只装图时暴露不可用音频控件或生成缺音频的听音题，也不破坏已安装真实音频与无媒体模式。
按子集发布（publish [book_id ...]）时若目标目录已有其他已发布教材与资源，会自动保留其他书的数据、
目录项与已有有效媒体，避免误删他书；并基于发布数据内容生成确定性 catalog.version 指纹，确保小程序
运行时按版本号缓存（path@version）在媒体位或插画变化时同步刷新且重复发布保持幂等。
文件用硬链接，不重复占磁盘。上传用 CloudBase CLI，见 README。
"""
import hashlib
import json
import math
import os
import re
import shutil
from pathlib import Path

from . import atlas_images
from .build import CHUNK_SIZE, chunk_of
from .dicts import VENDOR
from .forge import MEDIA_DIR as FORGE_MEDIA
from .paths import BUILD_DIR, OUT

PUBLISH = OUT / "publish"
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
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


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


def _collect_existing_book_media(book: dict, bdict: dict, existing_media: Path,
                                 amedia: Path, fmedia: Path) -> tuple[dict[str, Path], set[str], dict[str, int]]:
    """收集已有已发布教材引用的有效媒体文件，避免子集发布时丢失其他书的图片或音频。"""
    linked: dict[str, Path] = {}
    img_aids: set[str] = set()
    audio_bits: dict[str, int] = {}

    def find_existing(rel: str, is_image: bool) -> Path | None:
        validator = atlas_images.is_valid_webp if is_image else atlas_images.is_valid_audio
        return next((p for p in (existing_media / rel, amedia / rel, fmedia / rel) if validator(p)), None)

    for unit in book.get("units", []):
        for word in unit.get("words", []):
            if word.get("kind") == "name":
                continue
            entry = bdict.get(word["id"])
            if "img" in word:
                aid = word["img"]
            elif entry and entry.get("aid") and ((entry.get("m") or 0) & 1):
                aid = entry["aid"]
            else:
                aid = ""
            if not aid:
                continue
            rel = f"img/{aid}.webp"
            src = find_existing(rel, is_image=True)
            if src is not None:
                linked[rel] = src
                img_aids.add(aid)
                thumb_rel = f"thumb/{aid}.webp"
                thumb_src = find_existing(thumb_rel, is_image=True)
                if thumb_src is not None:
                    linked[thumb_rel] = thumb_src

    for entry in bdict.values():
        aid = entry.get("aid")
        m = entry.get("m") or 0
        if not aid or not m:
            continue
        for folder, bit in AUDIO_FILES:
            if m & bit:
                rel = f"{folder}/{aid}.mp3"
                src = find_existing(rel, is_image=False)
                if src is not None:
                    linked[rel] = src
                    audio_bits[aid] = audio_bits.get(aid, 0) | bit
    return linked, img_aids, audio_bits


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


def media_aids():
    """打包好的词条里用到的媒体：aid -> 媒体位。"""
    entries = json.loads((OUT / "enriched.json").read_text(encoding="utf-8"))
    out = {}
    for e in entries.values():
        if e.get("aid") and e.get("m"):
            out[e["aid"]] = out.get(e["aid"], 0) | e["m"]
    return out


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


def _selected_has_existing_published_images(pdir: Path, selected_ids: list[str]) -> list[str]:
    """检查本次选中的教材在既有发布目录中是否已存在有效配图（缺固定索引时避免静默清空）。"""
    books_dir = pdir / "data" / "books"
    if not books_dir.is_dir():
        return []
    hits = []
    for bid in selected_ids:
        bf = books_dir / f"{bid}.json"
        df = books_dir / f"{bid}.dict.json"
        if not (bf.is_file() and df.is_file()):
            continue
        try:
            book = json.loads(bf.read_text(encoding="utf-8"))
            bdict = json.loads(df.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            continue
        has_img = False
        for unit in book.get("units", []):
            for word in unit.get("words", []):
                if word.get("kind") == "name":
                    continue
                entry = bdict.get(word["id"])
                if entry and entry.get("src") == "gen":
                    continue
                aid = word["img"] if "img" in word else (entry.get("aid") if entry and ((entry.get("m") or 0) & 1) else "")
                if aid:
                    has_img = True
                    break
            if has_img:
                break
        if has_img:
            hits.append(bid)
    return hits


def _has_local_atlas_images(amedia: Path) -> bool:
    img_dir = amedia / "img"
    return img_dir.is_dir() and any(img_dir.glob("*.webp"))


def main(
    book_ids=None,
    build_dir: Path | None = None,
    publish_dir: Path | None = None,
    atlas_media: Path | None = None,
    forge_media: Path | None = None,
    index_path: Path | None = None,
):
    bdir = build_dir or BUILD_DIR
    pdir = publish_dir or PUBLISH
    amedia = atlas_media or ATLAS_MEDIA
    fmedia = forge_media or FORGE_MEDIA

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

    atlas_index = atlas_images.load_image_index(index_path)

    # 缺少有效固定版插画索引时的兼容保护：
    # 1) 若目标发布目录对本次教材已存在合法配图，fail closed 拒绝静默覆盖；
    # 2) 若本地存在旧版词光图片，保守无图回退（绝不配未核验图）并明确提示 --images 迁移命令；
    # 3) 若纯无媒体离线模式（无索引且无本地图），静默正常完成。
    if not atlas_index:
        cmd_hint = (
            f"python run.py vendor --images {' '.join(selected_ids)}"
            if book_ids
            else "python run.py vendor --images [book_id ...]"
        )
        existing_img_books = _selected_has_existing_published_images(pdir, selected_ids)
        if existing_img_books:
            raise ValueError(
                f"缺少固定版本（{atlas_images.ATLAS_IMAGE_COMMIT[:9]}）有效词光插画索引或 IMAGES_COMMIT，"
                f"为防止清空既有已发布配图（{', '.join(existing_img_books)}）已中止发布；"
                f"请先执行 `{cmd_hint}` 再重新 publish。"
            )
        if _has_local_atlas_images(amedia):
            print(
                f"publish: 检测到 {amedia / 'img'} 存在词光图片，但缺少固定版本（{atlas_images.ATLAS_IMAGE_COMMIT[:9]}）"
                f"有效插画索引或 IMAGES_COMMIT；为避免跨义项错图已安全回退为无图。"
                f"请先执行 `{cmd_hint}` 准备固定版索引后再重新 publish。"
            )

    existing_media = pdir / "media"
    media_roots = (amedia, fmedia, existing_media) if existing_media.is_dir() else (amedia, fmedia)
    media_cache: dict[tuple[str, bool], Path | None] = {}

    def find_valid(rel: str, is_image: bool) -> Path | None:
        key = (rel, is_image)
        if key in media_cache:
            return media_cache[key]
        validator = atlas_images.is_valid_webp if is_image else atlas_images.is_valid_audio
        hit = next((p for root in media_roots if validator(p := root / rel)), None)
        media_cache[key] = hit
        return hit

    staging = pdir.with_name(f".{pdir.name}.{os.getpid()}.staging")
    if staging.exists():
        shutil.rmtree(staging)
    (staging / "data" / "books").mkdir(parents=True)
    (staging / "data" / "dict").mkdir(parents=True)

    try:
        linked_media: dict[str, Path] = {}
        published_img_aids: set[str] = set()
        published_audio_bits: dict[str, int] = {}
        missing_images: set[str] = set()
        merged_dict: dict[str, dict] = {}
        book_reports = []

        # 1. 先保留未在本次子集内的既有已发布教材与其引用的有效媒体
        for other_id, (obook, odict) in preserved_books.items():
            olinks, oimgs, oaudio = _collect_existing_book_media(
                obook, odict, pdir / "media", amedia, fmedia
            )
            linked_media.update(olinks)
            published_img_aids |= oimgs
            for aid, bits in oaudio.items():
                published_audio_bits[aid] = published_audio_bits.get(aid, 0) | bits
            for wid, entry in odict.items():
                prev = merged_dict.get(wid)
                if prev is None:
                    merged_dict[wid] = dict(entry)
                else:
                    merged_dict[wid] = {**prev, "m": (prev.get("m") or 0) | (entry.get("m") or 0)}
            _write_json(staging / "data" / "books" / f"{other_id}.json", obook)
            _write_json(staging / "data" / "books" / f"{other_id}.dict.json", odict)

        # 2. 对本次目标教材执行词义对齐、有效文件校验与媒体位同步
        for bid in selected_ids:
            book_file = bdir / "books" / f"{bid}.json"
            dict_file = bdir / "books" / f"{bid}.dict.json"
            book = json.loads(book_file.read_text(encoding="utf-8"))
            bdict = json.loads(dict_file.read_text(encoding="utf-8"))

            entry_aid_used_for_img: set[str] = set()
            occ_total = 0
            occ_aligned = 0
            occ_published_img = 0
            occ_missing_img = 0
            occ_suppressed = 0

            for unit in book.get("units", []):
                for word in unit.get("words", []):
                    occ_total += 1
                    entry = bdict.get(word["id"])
                    aid, _ = atlas_images.resolve_word_image(word, entry, atlas_index, book_id=bid)
                    if aid:
                        occ_aligned += 1
                        rel = f"img/{aid}.webp"
                        src = find_valid(rel, is_image=True)
                        if src is not None:
                            occ_published_img += 1
                            linked_media[rel] = src
                            published_img_aids.add(aid)
                            thumb_rel = f"thumb/{aid}.webp"
                            thumb_src = find_valid(thumb_rel, is_image=True)
                            if thumb_src is not None:
                                linked_media[thumb_rel] = thumb_src
                            if entry and entry.get("aid") == aid:
                                entry_aid_used_for_img.add(word["id"])
                                word.pop("img", None)
                            else:
                                word["img"] = aid
                        else:
                            occ_missing_img += 1
                            missing_images.add(rel)
                            word["img"] = ""
                    else:
                        if entry and entry.get("aid"):
                            occ_suppressed += 1
                            word["img"] = ""
                        else:
                            word.pop("img", None)

            for wid, entry in bdict.items():
                orig_m = entry.get("m") or 0
                aid = entry.get("aid")
                if not aid:
                    if "m" in entry:
                        entry["m"] = 0
                    merged_dict[wid] = dict(entry)
                    continue
                new_m = 0
                if wid in entry_aid_used_for_img and aid in published_img_aids:
                    new_m |= 1
                for folder, bit in AUDIO_FILES:
                    if orig_m & bit:
                        rel = f"{folder}/{aid}.mp3"
                        src = find_valid(rel, is_image=False)
                        if src is not None:
                            linked_media[rel] = src
                            new_m |= bit
                            published_audio_bits[aid] = published_audio_bits.get(aid, 0) | bit
                entry["m"] = new_m
                prev = merged_dict.get(wid)
                if prev is None:
                    merged_dict[wid] = dict(entry)
                else:
                    merged_dict[wid] = {**prev, "m": (prev.get("m") or 0) | new_m}

            _write_json(staging / "data" / "books" / f"{bid}.json", book)
            _write_json(staging / "data" / "books" / f"{bid}.dict.json", bdict)
            book_reports.append({
                "bookId": bid,
                "occurrences": occ_total,
                "aligned": occ_aligned,
                "publishedImages": occ_published_img,
                "missingImages": occ_missing_img,
                "suppressed": occ_suppressed,
            })

        catalog = _merge_catalog(build_catalog, prev_catalog, set(selected_ids), set(preserved_books))

        # 3. 词典分块：全量发布沿用 build/dict 块数并同步 m；子集/合并发布按最终全部词条重新分块
        build_dict_dir = bdir / "dict"
        if not book_ids and not preserved_books and build_dict_dir.is_dir():
            for chunk_file in sorted(build_dict_dir.glob("*.json")):
                chunk = json.loads(chunk_file.read_text(encoding="utf-8"))
                for wid, entry in chunk.items():
                    if wid in merged_dict:
                        entry["m"] = merged_dict[wid].get("m", 0)
                    else:
                        aid = entry.get("aid")
                        orig_m = entry.get("m") or 0
                        if aid:
                            new_m = (1 if (orig_m & 1) and aid in published_img_aids else 0)
                            new_m |= orig_m & published_audio_bits.get(aid, 0)
                            entry["m"] = new_m
                        elif "m" in entry:
                            entry["m"] = 0
                _write_json(staging / "data" / "dict" / chunk_file.name, chunk)
        else:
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
            link(src, staging / "media" / rel)

        files = sorted(p for p in staging.rglob("*") if p.is_file())
        manifest = {str(p.relative_to(staging)): {"size": p.stat().st_size, "sha1": sha1(p)} for p in files}
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=0), encoding="utf-8")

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
    img_count = sum(1 for k in manifest if k.startswith("media/img/"))
    audio_count = sum(1 for k in manifest if k.startswith("media/audio/"))
    preserved_note = f"，保留他书 {len(preserved_books)} 册" if preserved_books else ""
    print(
        f"publish: {len(manifest)} 个文件，{total / 1e6:.1f} MB"
        f"（数据 {data_sz / 1e6:.1f} MB，插画 {img_count} 张，音频 {audio_count} 个{preserved_note}）-> {pdir}"
    )
    for r in book_reports:
        print(
            f"  {r['bookId']}: 词条 {r['occurrences']}，语义对齐 {r['aligned']}，"
            f"已发布有图 {r['publishedImages']}，缺图回退 {r['missingImages']}，语义抑制 {r['suppressed']}"
        )
    if missing_images:
        sample = sorted(missing_images)[:3]
        print(f"publish: 缺或无效 {len(missing_images)} 张插画（已回退为无图），例如 {sample}")
    return manifest


def changed(old_manifest: Path, new_manifest: Path = PUBLISH / "manifest.json"):
    """和上一次发布的清单比，列出新增或变化的文件（只上传这些）。"""
    old = json.loads(old_manifest.read_text()) if old_manifest.exists() else {}
    new = json.loads(new_manifest.read_text())
    return sorted(k for k, v in new.items() if old.get(k, {}).get("sha1") != v["sha1"])


UPLOADED = OUT / "uploaded-manifest.json"  # 上一次成功上传的清单
STAGING = OUT / "upload-staging"
CLOUD_PREFIX = "wordrex"  # 云存储里的目录：wordrex/data/…、wordrex/media/…


def upload(env_id, dry_run=False):
    """把 out/publish/ 里新增或变化的文件传到云开发的云存储。
    用 CloudBase CLI，先登录一次：npx -p @cloudbase/cli@3 tcb login"""
    import subprocess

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

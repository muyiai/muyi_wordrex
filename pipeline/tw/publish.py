"""07 发布：把要上云存储或本机联调的文件整理到 out/publish/，布局和云上一致，小程序按这个布局拼地址。

  out/publish/data/catalog.json、data/books/<id>.json、data/books/<id>.dict.json、data/dict/<n>.json
  out/publish/media/img/<aid>.webp、media/thumb/<aid>.webp、media/audio/{uk,us,ex}/<aid>.mp3
  out/publish/manifest.json  每个文件的大小和 sha1：重新发布时只上传变化的（见 changed()）

媒体只放课本里实际用得到且本地校验有效的文件：词光的（vendor/word-atlas/media）和生成的（out/forge/media）。
发布时会按教材词义核验插画（见 tw/atlas_images.py），并按本地实际有效文件同步修正词条媒体位 m，
避免只装图时暴露不可用音频控件或生成缺音频的听音题，也不破坏已安装真实音频与无媒体模式。
文件用硬链接，不重复占磁盘。上传用 CloudBase CLI，见 README。
"""
import hashlib
import json
import math
import os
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


def _filter_catalog(catalog: dict, selected: set[str]) -> dict:
    stages = []
    for stage in catalog.get("stages", []):
        editions = []
        for ed in stage.get("editions", []):
            books = [b for b in ed.get("books", []) if b["id"] in selected]
            if books:
                editions.append({**ed, "books": books})
        if editions:
            stages.append({**stage, "editions": editions})
    return {**catalog, "stages": stages}


def media_aids():
    """打包好的词条里用到的媒体：aid -> 媒体位。"""
    entries = json.loads((OUT / "enriched.json").read_text(encoding="utf-8"))
    out = {}
    for e in entries.values():
        if e.get("aid") and e.get("m"):
            out[e["aid"]] = out.get(e["aid"], 0) | e["m"]
    return out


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
    catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
    all_book_ids = [
        b["id"]
        for s in catalog.get("stages", [])
        for e in s.get("editions", [])
        for b in e.get("books", [])
    ]

    if book_ids:
        selected_ids = list(dict.fromkeys(book_ids))
        unknown = [bid for bid in selected_ids if bid not in all_book_ids]
        if unknown:
            raise ValueError(f"catalog.json 中不存在以下教材: {', '.join(unknown)}")
        catalog = _filter_catalog(catalog, set(selected_ids))
    else:
        selected_ids = all_book_ids

    atlas_index = atlas_images.load_image_index(index_path)

    media_cache: dict[tuple[str, bool], Path | None] = {}

    def find_valid(rel: str, is_image: bool) -> Path | None:
        key = (rel, is_image)
        if key in media_cache:
            return media_cache[key]
        validator = atlas_images.is_valid_webp if is_image else atlas_images.is_valid_audio
        hit = next((p for p in (amedia / rel, fmedia / rel) if validator(p)), None)
        media_cache[key] = hit
        return hit

    if pdir.exists():
        shutil.rmtree(pdir)
    (pdir / "data" / "books").mkdir(parents=True)
    (pdir / "data" / "dict").mkdir(parents=True)

    linked_media: dict[str, Path] = {}
    published_img_aids: set[str] = set()
    published_audio_bits: dict[str, int] = {}
    missing_images: set[str] = set()
    merged_dict: dict[str, dict] = {}
    book_reports = []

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
                aid, _ = atlas_images.resolve_word_image(word, entry, atlas_index)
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
                merged_dict[wid] = entry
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

        _write_json(pdir / "data" / "books" / f"{bid}.json", book)
        _write_json(pdir / "data" / "books" / f"{bid}.dict.json", bdict)
        book_reports.append({
            "bookId": bid,
            "occurrences": occ_total,
            "aligned": occ_aligned,
            "publishedImages": occ_published_img,
            "missingImages": occ_missing_img,
            "suppressed": occ_suppressed,
        })

    # 词典分块：全量发布沿用 build/dict 块数并同步 m；按书子集发布按子集词条重新分块
    build_dict_dir = bdir / "dict"
    if not book_ids and build_dict_dir.is_dir():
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
            _write_json(pdir / "data" / "dict" / chunk_file.name, chunk)
    else:
        chunks = max(1, math.ceil(len(merged_dict) / CHUNK_SIZE))
        buckets = [{} for _ in range(chunks)]
        for wid, entry in sorted(merged_dict.items()):
            buckets[chunk_of(wid, chunks)][wid] = entry
        for n, bucket in enumerate(buckets):
            _write_json(pdir / "data" / "dict" / f"{n}.json", bucket)
        catalog["dictChunks"] = chunks

    _write_json(pdir / "data" / "catalog.json", catalog)

    for rel, src in sorted(linked_media.items()):
        link(src, pdir / "media" / rel)

    files = sorted(p for p in pdir.rglob("*") if p.is_file())
    manifest = {str(p.relative_to(pdir)): {"size": p.stat().st_size, "sha1": sha1(p)} for p in files}
    (pdir / "manifest.json").write_text(json.dumps(manifest, indent=0), encoding="utf-8")

    total = sum(v["size"] for v in manifest.values())
    data_sz = sum(v["size"] for k, v in manifest.items() if k.startswith("data/"))
    img_count = sum(1 for k in manifest if k.startswith("media/img/"))
    audio_count = sum(1 for k in manifest if k.startswith("media/audio/"))
    print(
        f"publish: {len(manifest)} 个文件，{total / 1e6:.1f} MB"
        f"（数据 {data_sz / 1e6:.1f} MB，插画 {img_count} 张，音频 {audio_count} 个）-> {pdir}"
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

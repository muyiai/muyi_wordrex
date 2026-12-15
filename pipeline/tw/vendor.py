"""下载第三方词典数据到 vendor/。词光词典固定到一个提交，保证重跑结果一致。

--images [book_id ...]：仅按固定插画提交（ATLAS_IMAGE_COMMIT）下载选定教材经词义对齐后的词光 WebP 插画，
  支持断点续传与文件完整性校验，不下载音频；未传 book_id 时覆盖 out/build/ 里的全部教材。
--media：再下载课本用到的全部词光媒体（插画、缩略图、英美音、例句朗读）到 vendor/word-atlas/media/，
  需要先跑过 enrich（按 out/enriched.json 里用到的词光词条取）。约 2 万个文件、340 MB。
"""
import concurrent.futures as cf
import json

import requests

from . import atlas_images
from .dicts import VENDOR
from .paths import OUT

ATLAS_COMMIT = "0f1bae41fe5428f0f44781e60282525407b5ae46"
ATLAS_RAW = f"https://raw.githubusercontent.com/designfuchen/word-atlas/{ATLAS_COMMIT}/"
ATLAS_IMAGE_COMMIT = atlas_images.ATLAS_IMAGE_COMMIT
ATLAS_IMAGE_RAW = atlas_images.ATLAS_IMAGE_RAW
ECDICT_RAW = "https://raw.githubusercontent.com/skywind3000/ECDICT/master/"

FILES = {
    "word-atlas/word-atlas.json": ATLAS_RAW + "data/word-atlas.json",
    "word-atlas/atlas-index.json": ATLAS_RAW + "public/atlas/index.json",
    "word-atlas/CONTENT_LICENSE.md": ATLAS_IMAGE_RAW + "CONTENT_LICENSE.md",
    "word-atlas/LICENSE": ATLAS_RAW + "LICENSE",
    "ecdict/ecdict.csv": ECDICT_RAW + "ecdict.csv",
    "ecdict/lemma.en.txt": ECDICT_RAW + "lemma.en.txt",
    "ecdict/LICENSE": ECDICT_RAW + "LICENSE",
}


def fetch_media(workers=16):
    entries = json.loads((OUT / "enriched.json").read_text(encoding="utf-8"))
    aids = sorted({e["aid"] for e in entries.values() if e["src"] == "atlas"})
    dest = VENDOR / "word-atlas" / "media"
    jobs = [f"{folder}/{aid}.{ext}" for aid in aids
            for folder, ext in (("img", "webp"), ("thumb", "webp"), ("audio/uk", "mp3"), ("audio/us", "mp3"), ("audio/ex", "mp3"))
            if not (dest / f"{folder}/{aid}.{ext}").exists()]
    session = requests.Session()

    def get(rel):
        raw_base = ATLAS_IMAGE_RAW if rel.startswith(("img/", "thumb/")) else ATLAS_RAW
        resp = session.get(raw_base + "public/atlas/" + rel, timeout=60)
        if resp.status_code == 404:
            return False  # 这个词没有这种媒体
        resp.raise_for_status()
        out = dest / rel
        atlas_images._atomic_write(out, resp.content)
        return True

    with cf.ThreadPoolExecutor(workers) as pool:
        got = sum(pool.map(get, jobs))
    print(f"vendor: 词光媒体 {got} 个文件（{len(aids)} 个词）-> {dest}")


def main(refresh=False, media=False, images=False, book_ids=None):
    if images and not media:
        return atlas_images.fetch_images(book_ids=book_ids or None, refresh=refresh)
    session = requests.Session()
    for rel, url in FILES.items():
        dest = VENDOR / rel
        if dest.exists() and not refresh:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        resp = session.get(url, timeout=300)
        resp.raise_for_status()
        dest.write_bytes(resp.content)
        print(f"vendor: {rel} {len(resp.content) / 1e6:.1f} MB")
    (VENDOR / "word-atlas" / "COMMIT").write_text(ATLAS_COMMIT + "\n")
    if media:
        atlas_images.ensure_image_index(refresh=refresh, session=session)
        fetch_media()
    if images:
        return atlas_images.fetch_images(book_ids=book_ids or None, refresh=refresh)

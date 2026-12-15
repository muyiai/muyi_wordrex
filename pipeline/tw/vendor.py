"""Fetch dictionary files and optional MP3 audio. --images is an offline alias."""
import concurrent.futures as cf
import json

import requests

from . import illustrations
from .audio_files import atomic_write
from .dicts import VENDOR
from .paths import OUT

ATLAS_COMMIT = "0f1bae41fe5428f0f44781e60282525407b5ae46"
ATLAS_RAW = f"https://raw.githubusercontent.com/designfuchen/word-atlas/{ATLAS_COMMIT}/"
ECDICT_RAW = "https://raw.githubusercontent.com/skywind3000/ECDICT/master/"

FILES = {
    "word-atlas/word-atlas.json": ATLAS_RAW + "data/word-atlas.json",
    "word-atlas/atlas-index.json": ATLAS_RAW + "public/atlas/index.json",
    "word-atlas/CONTENT_LICENSE.md": "https://raw.githubusercontent.com/designfuchen/word-atlas/7791e1a1d03e1bb314d22c4dc33330f94603c7f9/CONTENT_LICENSE.md",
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
            for folder, ext in (("audio/uk", "mp3"), ("audio/us", "mp3"), ("audio/ex", "mp3"))
            if not (dest / f"{folder}/{aid}.{ext}").exists()]
    session = requests.Session()

    def get(rel):
        resp = session.get(ATLAS_RAW + "public/atlas/" + rel, timeout=60)
        if resp.status_code == 404:
            return False  # 这个词没有这种媒体
        resp.raise_for_status()
        out = dest / rel
        atomic_write(out, resp.content)
        return True

    with cf.ThreadPoolExecutor(workers) as pool:
        got = sum(pool.map(get, jobs))
    print(f"vendor: 词光音频 {got} 个文件（{len(aids)} 个词）-> {dest}")


def main(refresh=False, media=False, images=False, book_ids=None):
    if images and not media:
        return illustrations.main(book_ids)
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
        fetch_media()
    if images:
        return illustrations.main(book_ids)

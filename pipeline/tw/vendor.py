"""Fetch dictionary files and optional MP3 audio. --images is an offline alias."""
import concurrent.futures as cf
import json

import requests

from . import illustrations, pronunciation
from .audio_files import atomic_write, is_valid_audio, is_valid_audio_bytes
from .dicts import VENDOR
from .paths import BUILD_DIR, OUT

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


def _target_atlas_aids(book_ids=None) -> list[str]:
    aids: set[str] = set()
    wids: set[str] = set()
    if book_ids:
        books_dir = BUILD_DIR / "books"
        for bid in dict.fromkeys(book_ids):
            dict_file = books_dir / f"{bid}.dict.json"
            if not dict_file.is_file():
                raise FileNotFoundError(f"未找到教材词典 {dict_file}，请先运行 build")
            bdict = json.loads(dict_file.read_text(encoding="utf-8"))
            wids.update(bdict.keys())
            for e in bdict.values():
                if e.get("src") == "atlas" and e.get("aid"):
                    aids.add(e["aid"])
    else:
        entries = json.loads((OUT / "enriched.json").read_text(encoding="utf-8"))
        wids.update(entries.keys())
        for e in entries.values():
            if e.get("src") == "atlas" and e.get("aid"):
                aids.add(e["aid"])

    wanted_books = set(book_ids) if book_ids else None
    for rule in pronunciation.load_rules().values():
        if rule.action == "atlas_alias" and rule.atlas_aid and rule.word_id in wids:
            if wanted_books is None or rule.book in wanted_books:
                aids.add(rule.atlas_aid)
    return sorted(aids)


def fetch_media(workers=16, book_ids=None):
    aids = _target_atlas_aids(book_ids)
    dest = VENDOR / "word-atlas" / "media"
    jobs = [
        f"{folder}/{aid}.{ext}"
        for aid in aids
        for folder, ext in (("audio/uk", "mp3"), ("audio/us", "mp3"), ("audio/ex", "mp3"))
        if not is_valid_audio(dest / f"{folder}/{aid}.{ext}")
    ]
    session = requests.Session()
    invalid: list[str] = []

    def get(rel):
        resp = session.get(ATLAS_RAW + "public/atlas/" + rel, timeout=60)
        if resp.status_code == 404:
            return False  # 这个词没有这种媒体
        resp.raise_for_status()
        if not is_valid_audio_bytes(resp.content):
            invalid.append(rel)
            return False
        out = dest / rel
        atomic_write(out, resp.content)
        return True

    with cf.ThreadPoolExecutor(workers) as pool:
        got = sum(pool.map(get, jobs))
    scope = f"（教材: {', '.join(book_ids)}）" if book_ids else ""
    extra = f"，丢弃无效音频 {len(invalid)} 个" if invalid else ""
    print(f"vendor: 词光音频 {got} 个文件（{len(aids)} 个词{scope}{extra}）-> {dest}")
    return {"aids": len(aids), "downloaded": got, "invalid": invalid}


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
        fetch_media(book_ids=book_ids)
    if images:
        return illustrations.main(book_ids)

"""Book-specific, original Wordrex artwork. Rendering never reads vendor or forge assets.

One reviewed row is one book, unit, word ID and sense signature. A changed
meaning or a new edition requires an explicit match, never a guess by spelling.
"""

import concurrent.futures as cf
import csv
import hashlib
import io
import json
import os
from functools import lru_cache
from pathlib import Path

import resvg_py
from PIL import Image

from .art import (
    animals,
    campus,
    characters,
    clothes,
    comparisons,
    counting,
    everyday,
    food,
    garden,
    home,
    journeys,
    landscapes,
    making,
    messages,
    names,
    people,
    relations,
    school,
    sports,
    stories,
    study,
    timepieces,
    travel,
    voices,
    wildlife,
)
from . import art_packs
from .art.ink import svg
from .paths import BUILD_DIR, CONFIG, OUT

GROUPS = (
    school,
    animals,
    food,
    people,
    counting,
    timepieces,
    home,
    sports,
    clothes,
    study,
    voices,
    relations,
    travel,
    everyday,
    wildlife,
    landscapes,
    names,
    garden,
    making,
    stories,
    campus,
    messages,
    journeys,
    comparisons,
    characters,
)
PLAN = CONFIG / "illustrations.tsv"
ART_CACHE = OUT / "cache" / "art-webp"
WIDTH = 640
HEIGHT = 400


@lru_cache(maxsize=1)
def artwork() -> dict[str, str]:
    drawings = {}
    for collection in GROUPS:
        scenes = collection.plates()
        overlap = drawings.keys() & scenes.keys()
        if overlap:
            raise ValueError(f"重复的画稿名 {sorted(overlap)}")
        drawings.update(scenes)
    external = art_packs.load_all()
    overlap = drawings.keys() & external.keys()
    if overlap:
        raise ValueError(f"外部画稿与核心画稿重名 {sorted(overlap)}")
    drawings.update(external)
    return drawings


def sense_id(word: dict) -> str:
    """Review a change in spelling, part of speech or definition, not in study state."""
    senses = [(s.get("pos", ""), s.get("zh", "")) for s in word.get("senses", [])]
    key = json.dumps([word.get("hw"), senses], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(key.encode()).hexdigest()[:16]


@lru_cache(maxsize=1)
def plan() -> dict[tuple[str, str, str, str], str]:
    table = {}
    with PLAN.open(encoding="utf-8", newline="") as src:
        for row in csv.DictReader(src, delimiter="\t"):
            key = (row["book"], row["unit"], row["id"], row["sense"])
            scene = row["scene"]
            if key in table or scene not in artwork():
                raise ValueError(f"插图索引重复或画稿不存在 {key} {scene}")
            table[key] = scene
    return table


def scene_for(book: str, unit: str, word: dict) -> str | None:
    scene = plan().get((book, unit, word["id"], sense_id(word)))
    if scene and scene.startswith("name_") == (word.get("kind") == "name"):
        return scene
    return None


def _render_source_webp(scene: str, body: str) -> tuple[str, bytes]:
    """Rasterize one SVG fragment into a deterministic 640x400 lossless WebP, using content-addressed disk cache."""
    source = svg(body, WIDTH)
    prefix = "wr1n-" if scene.startswith("name_") else "wr1-"
    src_hash = hashlib.sha256(f"{WIDTH}x{HEIGHT}\0{prefix}\0{source}".encode("utf-8")).hexdigest()
    cache_file = ART_CACHE / src_hash[:2] / f"{src_hash}.webp"
    if cache_file.is_file():
        data = cache_file.read_bytes()
        if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return prefix + hashlib.sha256(data).hexdigest()[:24], data

    png = resvg_py.svg_to_bytes(svg_string=source, skip_system_fonts=True)
    out = io.BytesIO()
    with Image.open(io.BytesIO(png)) as bitmap:
        if bitmap.size != (WIDTH, HEIGHT):
            raise ValueError(f"错误的插图尺寸 {scene} {bitmap.size}")
        bitmap.save(out, format="WEBP", lossless=True, method=3)
    data = out.getvalue()
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_file.with_name(f".{cache_file.name}.{os.getpid()}.tmp")
        tmp.write_bytes(data)
        tmp.replace(cache_file)
    except OSError:
        pass
    return prefix + hashlib.sha256(data).hexdigest()[:24], data


def _prewarm_worker(item: tuple[str, str]) -> str:
    scene, body = item
    return _render_source_webp(scene, body)[0]


def prewarm(scenes: list[str] | None = None, *, workers: int | None = None) -> int:
    """Parallel pre-warm of deterministic WebP disk cache across CPU cores."""
    drawings = artwork()
    names = list(scenes) if scenes is not None else sorted(drawings)
    missing: list[tuple[str, str]] = []
    for scene in names:
        body = drawings[scene]
        source = svg(body, WIDTH)
        prefix = "wr1n-" if scene.startswith("name_") else "wr1-"
        src_hash = hashlib.sha256(f"{WIDTH}x{HEIGHT}\0{prefix}\0{source}".encode("utf-8")).hexdigest()
        cache_file = ART_CACHE / src_hash[:2] / f"{src_hash}.webp"
        if not cache_file.is_file():
            missing.append((scene, body))
    if not missing:
        return 0
    max_workers = workers or min(8, os.cpu_count() or 4)
    with cf.ProcessPoolExecutor(max_workers=max_workers) as pool:
        for _ in pool.map(_prewarm_worker, missing, chunksize=16):
            pass
    return len(missing)


@lru_cache(maxsize=None)
def render(scene: str) -> tuple[str, bytes]:
    """Rasterize local paths and serialize losslessly. No fonts or external URLs."""
    return _render_source_webp(scene, artwork()[scene])


def illustrate(book: dict, target: Path, *, dry_run=False) -> list[dict]:
    """Attach art only to this occurrence. Never rewrite a word ID, sense, or audio ID."""
    rows = []
    for u, unit in enumerate(book["units"]):
        for i, word in enumerate(unit["words"]):
            word.pop("img", None)  # clear legacy per-occurrence overrides, even in retained books
            word.pop("art", None)
            scene = scene_for(book["id"], unit.get("name", ""), word)
            if scene:
                key, data = render(scene)
                if not dry_run:
                    target.mkdir(parents=True, exist_ok=True)
                    dst = target / f"{key}.webp"
                    if not dst.exists() or dst.read_bytes() != data:
                        dst.write_bytes(data)
                word["art"] = key
            rows.append(
                {
                    "book": book["id"],
                    "unit": unit.get("name", ""),
                    "u": u,
                    "i": i,
                    "id": word["id"],
                    "scene": scene,
                    "art": word.get("art"),
                    "status": "illustrated"
                    if scene
                    else "name"
                    if word.get("kind") == "name"
                    else "unmapped",
                }
            )
    return rows


def main(book_ids=None, *, dry_run=False, build_dir=BUILD_DIR, target=OUT / "original-art"):
    """Export a fresh contact inventory for artists. Publishing renders independently."""
    known = {p.name.removesuffix(".dict.json") for p in (build_dir / "books").glob("*.dict.json")}
    ids = list(dict.fromkeys(book_ids or sorted(known)))
    if not ids or set(ids) - known:
        raise ValueError("请先运行 build 并选择已打包的教材")
    rows = []
    for bid in ids:
        book = json.loads((build_dir / "books" / f"{bid}.json").read_text(encoding="utf-8"))
        report = illustrate(book, target / "art", dry_run=dry_run)
        rows.extend(report)
        print(f"{bid} 配图 {sum(bool(r['art']) for r in report)} / {len(report)}")
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)
        (target / "inventory.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return rows

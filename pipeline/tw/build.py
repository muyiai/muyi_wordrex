"""06 打包：生成小程序加载的数据。

  catalog.json        学段 -> 版本 -> 册 的目录树
  books/<bookId>.json      一册书：单元 -> 词（课本释义、是否要求掌握、是否本系列首次出现）
  books/<bookId>.dict.json 这册书用到的词典词条。小程序学一本书只下这一个文件
  dict/<n>.json            全部词条分块，n = fnv1a(wordId) % chunks（查单个词用；一本书的词散在所有块里，
                           所以学一本书不走这里）
"""
import csv
import hashlib
import json
import math
import shutil
import time
from pathlib import Path

from .enrich import ENRICHED
from .normalize import NORMALIZED_DIR
from .paths import BUILD_DIR, CONFIG, OUT
from .qa import QA_DIR

STAGE_NAMES = {"ps": "小学", "jh": "初中", "sh": "高中"}
CHUNK_SIZE = 200
EXAMPLE_OVERRIDES = CONFIG / "example_overrides.tsv"
EXAMPLE_ACTIONS = {
    "block_all": -1,
    "block_ex0": 0,
    "keep_ex0": 1,
    "block_ex1": 2,
    "keep_ex1": 3,
    "keep_ex0_block_ex1": 4,
    "block_ex0_keep_ex1": 5,
    "keep_all": 6,
}
GRADE_NAMES = {
    1: "一年级", 2: "二年级", 3: "三年级", 4: "四年级", 5: "五年级",
    6: "六年级", 7: "七年级", 8: "八年级", 9: "九年级",
}


def sense_id(word: dict) -> str:
    """与 illustrations.sense_id 完全一致的 16 位词义指纹。"""
    senses = [(s.get("pos", ""), s.get("zh", "")) for s in word.get("senses", [])]
    key = json.dumps([word.get("hw"), senses], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def load_example_overrides(path: Path | None = None) -> dict[tuple[str, str, str, str], int]:
    """读取受控的单元级例句覆写表（按 book/unit/wordId/sense 精确匹配，不含例句原文）。"""
    src = path if path is not None else EXAMPLE_OVERRIDES
    if not src.is_file():
        return {}
    table: dict[tuple[str, str, str, str], int] = {}
    with src.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            book = (row.get("book") or "").strip()
            if not book or book.startswith("#"):
                continue
            unit = (row.get("unit") or "").strip()
            wid = (row.get("wordId") or "").strip()
            sense = (row.get("sense") or "").strip()
            action = (row.get("action") or "").strip()
            if action not in EXAMPLE_ACTIONS:
                raise ValueError(f"无效的例句覆写动作 {action!r}: {book} / {unit} / {wid}")
            key = (book, unit, wid, sense)
            if key in table:
                raise ValueError(f"重复的例句覆写记录: {key}")
            table[key] = EXAMPLE_ACTIONS[action]
    return table


def fnv1a(text):
    """32 位 FNV-1a（UTF-8 字节）。miniprogram/lib/hash.ts 里有同样的实现，两边必须一致。"""
    h = 0x811C9DC5
    for byte in text.encode("utf-8"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def chunk_of(word_id, chunks):
    return fnv1a(word_id) % chunks


def book_word(w, is_new, ex0=None):
    out = {"id": w["id"], "hw": w["hw"], "senses": w["senses"], "req": w["req"]}
    if w["core"]:
        out["core"] = True
    if is_new:
        out["new"] = True
    if w.get("ipa"):
        out["ipa"] = w["ipa"]
    if w["kind"] != "word":
        out["kind"] = w["kind"]
    if ex0 is not None:
        out["ex0"] = ex0
    return out


def build_books(manifest, normalized, example_overrides=None):
    """按系列（学段+版本）、年级册次顺序走一遍，记下每个词在本系列里第一次出现的位置。"""
    overrides = load_example_overrides() if example_overrides is None else example_overrides
    matched_overrides: set[tuple[str, str, str, str]] = set()
    built_book_ids: set[str] = set()
    books, seen = [], {}
    for meta in manifest:
        book = normalized.get(meta["id"])
        if not book:
            continue
        built_book_ids.add(meta["id"])
        series = seen.setdefault((meta["stage"], meta["edition"]), set())
        units = []
        for unit in book["units"]:
            words = []
            for w in unit["words"]:
                key = (meta["id"], unit["name"], w["id"], sense_id(w))
                ex0 = overrides.get(key)
                if ex0 is not None:
                    matched_overrides.add(key)
                words.append(book_word(w, w["id"] not in series, ex0=ex0))
                series.add(w["id"])
            units.append({"name": unit["name"], "words": words})
        books.append({
            "id": meta["id"], "stage": meta["stage"], "edition": meta["edition"],
            "editionName": meta["editionName"], "publisher": meta["publisher"],
            "grade": meta["grade"], "term": meta["term"], "volume": meta["volume"], "units": units,
        })
    unmatched = sorted(k for k in overrides if k[0] in built_book_ids and k not in matched_overrides)
    if unmatched:
        raise ValueError(f"例句覆写表存在未命中词条（共 {len(unmatched)} 处）: {unmatched[:5]}")
    return books


def build_catalog(books, qa, chunks, version):
    stages = {}
    for b in books:
        stage = stages.setdefault(b["stage"], {"code": b["stage"], "name": STAGE_NAMES[b["stage"]], "editions": {}})
        edition = stage["editions"].setdefault(b["edition"], {
            "code": b["edition"], "name": b["editionName"], "publisher": b["publisher"], "books": []})
        words = [w for u in b["units"] for w in u["words"]]
        edition["books"].append({
            "id": b["id"], "title": b["volume"], "grade": b["grade"], "units": len(b["units"]),
            "words": len(words), "req": sum(1 for w in words if w["req"]),
            "qa": qa.get(b["id"], {}).get("pass", False),
        })
    for stage in stages.values():
        stage["editions"] = list(stage["editions"].values())
    return {"version": version, "dictChunks": chunks, "stages": list(stages.values())}


def main():
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    normalized = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in NORMALIZED_DIR.glob("*.json")}
    entries = json.loads(ENRICHED.read_text(encoding="utf-8"))
    qa_file = QA_DIR / "report.json"
    if not qa_file.is_file():
        raise FileNotFoundError(f"缺少 QA 报告 {qa_file}，请先运行 run.py qa（禁止无 QA 报告静默将全册标为 qa=false）")
    qa = {r["id"]: r for r in json.loads(qa_file.read_text(encoding="utf-8"))}

    books = build_books(manifest, normalized)
    missing_qa = sorted({b["id"] for b in books} - set(qa))
    if missing_qa:
        raise ValueError(f"QA 报告缺少以下教材（请先运行全量 qa）: {', '.join(missing_qa[:10])}")
    chunks = max(1, math.ceil(len(entries) / CHUNK_SIZE))
    version = time.strftime("%Y%m%d%H%M")

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    (BUILD_DIR / "books").mkdir(parents=True)
    (BUILD_DIR / "dict").mkdir()

    def write(path, data):
        (BUILD_DIR / path).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    for b in books:
        write(f"books/{b['id']}.json", b)
        ids = {w["id"] for u in b["units"] for w in u["words"]}
        write(f"books/{b['id']}.dict.json", {wid: entries[wid] for wid in sorted(ids) if wid in entries})
    buckets = [{} for _ in range(chunks)]
    for wid, entry in entries.items():
        buckets[chunk_of(wid, chunks)][wid] = entry
    for n, bucket in enumerate(buckets):
        write(f"dict/{n}.json", bucket)
    write("catalog.json", build_catalog(books, qa, chunks, version))

    size = sum(f.stat().st_size for f in BUILD_DIR.rglob("*.json")) / 1e6
    print(f"build: {len(books)} 本书 {len(entries)} 词 {chunks} 块 {size:.1f} MB -> {BUILD_DIR}")

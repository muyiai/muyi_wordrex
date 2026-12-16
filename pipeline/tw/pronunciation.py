"""Pronunciation policy, audited local-preview synthesis, and publish audio verification.

Two physically isolated tiers:
1. Distributable default publish (pipeline/out/publish): ONLY verified pinned Word Atlas
   (CC BY 4.0) finished recordings (plus optional forge audio if present). Never includes
   macOS `say` audio (`wr-local-*`).
2. Personal local-only preview (pipeline/out/local-audio -> pipeline/out/publish-local-preview):
   Opt-in offline macOS `say` supplement (Daniel en_GB / Samantha en_US) for personal local
   use only per macOS Sonoma SLA §2.F. Physically separated from out/publish and blocked from upload.
"""

from __future__ import annotations

import concurrent.futures as cf
import csv
import hashlib
import json
import re
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .audio_files import LOCAL_AUDIO_PREFIX, atomic_write, is_local_only_audio, is_valid_audio, verify_audio_file
from .paths import BUILD_DIR, OUT, PIPELINE

POLICY_TSV = PIPELINE / "config" / "pronunciation.tsv"
LOCAL_AUDIO_DIR = OUT / "local-audio"
LOCAL_PREVIEW_MARKER = "LOCAL_PREVIEW_ONLY.txt"
SAY_VOICES = {"uk": "Daniel", "us": "Samantha"}
SAY_RATE = "155"
SEGMENT_SEP = "||"
PAUSE_MS = 280

_VALID_ACTIONS = {"atlas_alias", "exclude_atlas_word", "local_prompt", "skip_audio"}
_SINGLE_UPPER_RE = re.compile(r"^[A-Z]$")
_LETTER_PROMPTS_UK: dict[str, str] = {
    "A": "ay", "B": "bee", "C": "see", "D": "dee", "E": "ee", "F": "eff", "G": "jee",
    "H": "aitch", "I": "eye", "J": "jay", "K": "kay", "L": "ell", "M": "em", "N": "en",
    "O": "oh", "P": "pea", "Q": "cue", "R": "are", "S": "ess", "T": "tea", "U": "you",
    "V": "vee", "W": "double you", "X": "ex", "Y": "why", "Z": "zed",
}
_LETTER_PROMPTS_US: dict[str, str] = {**_LETTER_PROMPTS_UK, "Z": "zee"}
_ABBR_PROMPTS: dict[str, str] = {
    "OK": "okay",
    "Mr.": "Mister", "Mr": "Mister",
    "Mrs.": "Mrs.", "Mrs": "Mrs.",
    "Ms.": "Mizz", "Ms": "Mizz",
    "Dr.": "Doctor", "Dr": "Doctor",
    "St.": "Street",
    "No.": "number",
    "kg": "K G", "km": "K M", "cm": "C M", "mm": "M M", "ml": "M L",
    "P.E.": "P E", "PE": "P E",
    "TV": "T V", "CD": "C D", "DVD": "D V D", "ID": "I D", "IT": "I T",
    "AI": "A I", "AR": "A R", "VR": "V R", "VIP": "V I P", "DIY": "D I Y",
    "GPS": "G P S", "BBC": "B B C", "CCTV": "C C T V", "NBA": "N.B.A.",
    "CBA": "C.B.A.", "UFO": "U F O", "USA": "U.S.A.", "UK": "U K", "UN": "U N",
    "FIFA": "feefa", "MR": "M R",
    "EU": "E U", "WHO": "W H O", "WTO": "W T O", "PRC": "P R C", "BDS": "B D S",
    "BCE": "B C E", "CE": "C E", "CPR": "C P R", "CV": "C V", "BBQ": "B B Q",
    "PC": "P C", "ATM": "A T M", "GDP": "G D P", "CEO": "C E O", "NGO": "N G O",
    "CN": "C N", "HB": "H B", "AC": "A C", "DJ": "D J", "MC": "M C", "MP3": "M P 3",
    "QR": "Q R", "SMS": "S M S", "USB": "U S B", "GPS": "G P S", "DNA": "D N A",
    "IOC": "I O C", "WTO": "W T O", "WWF": "W W F", "UNICEF": "UNICEF",
    "Apr.": "April", "Aug.": "August", "Dec.": "December", "Feb.": "February",
    "Jan.": "January", "Jun.": "June", "Jul.": "July", "Mar.": "March",
    "Nov.": "November", "Oct.": "October", "Sept.": "September", "Sep.": "September",
    "Mon.": "Monday", "Tue.": "Tuesday", "Tues.": "Tuesday", "Wed.": "Wednesday",
    "Thu.": "Thursday", "Thur.": "Thursday", "Fri.": "Friday", "Sat.": "Saturday", "Sun.": "Sunday",
}
_ELLIPSIS_RE = re.compile(r"(?:\.{2,}|…+|⋯+)")
_SPELLED_ABBR_TOKEN_RE = re.compile(
    r"\b(TV|CD|DVD|ID|PE|AI|AR|VR|MR|VIP|DIY|GPS|BBC|CCTV|NBA|CBA|UFO|USA|UK|UN|EU|PRC|BDS|BCE|CE|CPR|CV|BBQ|DNA|USB|QR|ATM|GDP|CEO|NGO|CN|AC|HB|MP3|OK|FIFA)\b"
)


def auto_say_prompts(hw: str) -> tuple[str, str] | None:
    """将未在 pronunciation.tsv 单独列出的普通词/短语/缩写规范为安全可朗读的英美 say 提示词。"""
    raw = hw.strip()
    if not raw:
        return None
    if _SINGLE_UPPER_RE.match(raw):
        return _LETTER_PROMPTS_UK[raw], _LETTER_PROMPTS_US[raw]
    if raw in _ABBR_PROMPTS:
        spoken = _ABBR_PROMPTS[raw]
        return spoken, spoken

    # 去掉编辑说明如 (= ...)、[+of] -> of、(informal...)
    cleaned = re.sub(r"\s*\(=\s*[^)]*\)", "", raw)
    cleaned = re.sub(r"\s*\(informal[^)]*\)", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\[\+([^\]]+)\]", r"\1", cleaned)
    cleaned = re.sub(r"[\[\]]", "", cleaned)
    cleaned = re.sub(r"\s*=\s*.*$", "", cleaned).strip()
    # 去掉括号壳保留内部可选词：sign up (for sth) -> sign up for sth，dress (sb) up -> dress sb up
    cleaned = cleaned.replace("(", " ").replace(")", " ")
    cleaned = cleaned.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", " ")
    # 展开课本短语占位缩写（含 sb.'s / sb./sth. / sb/sth 及斜杠边界，确保在斜杠拆句前彻底展开）
    cleaned = re.sub(r"\bsb\.?(?:'s|s')(?=\s|$|[?!,;/])", "somebody's", cleaned)
    cleaned = re.sub(r"\bsth\.?(?:'s)(?=\s|$|[?!,;/])", "something's", cleaned)
    cleaned = re.sub(r"\bsb\.?(?=\s|$|[?!,;/])", "somebody", cleaned)
    cleaned = re.sub(r"\bsth\.?(?=\s|$|[?!,;/])", "something", cleaned)
    cleaned = re.sub(r"\bsp\.?(?=\s|$|[?!,;/])", "somewhere", cleaned)
    # 常见称谓与缩写词项
    cleaned = re.sub(r"\bMr\.(?=\s|$)", "Mister", cleaned)
    cleaned = re.sub(r"\bMs\.(?=\s|$)", "Mizz", cleaned)
    cleaned = re.sub(r"\bDr\.(?=\s|$)", "Doctor", cleaned)
    cleaned = re.sub(r"\bP\.E\.(?=\s|$)", "P E", cleaned)
    cleaned = re.sub(r"\bNo\.(?=\s|\d|$)", "number", cleaned)

    def _expand_token(m: re.Match[str]) -> str:
        tok = m.group(1)
        return _ABBR_PROMPTS.get(tok, tok)

    cleaned = _SPELLED_ABBR_TOKEN_RE.sub(_expand_token, cleaned)

    # 按斜杠展开全部并列词形为独立完整短语：
    # 支持 2..N 路备选、斜杠两侧空格（in good / bad shape、scare somebody / something away）、
    # 连字符共用词尾（good/bad-tempered -> good-tempered || bad-tempered）及前后共享短语
    # （by train/bus/ship/bike、have breakfast/lunch/dinner、keep somebody/something away 等）
    if "/" in cleaned:
        norm_slash = re.sub(r"(?<=[A-Za-z0-9'])\s*/\s*(?=[A-Za-z0-9'])", "/", cleaned)
        # 优先匹配带共享前后缀的单项 N 路斜杠组（含 good/bad-tempered）
        m_group = re.search(r"([A-Za-z0-9']+(?:/[A-Za-z0-9']+)+)(-[A-Za-z']+)?", norm_slash)
        if m_group and "/" not in norm_slash[: m_group.start()] and "/" not in norm_slash[m_group.end():]:
            pre = norm_slash[: m_group.start()]
            alts = [a.strip() for a in m_group.group(1).split("/") if a.strip()]
            hyph_suf = m_group.group(2) or ""
            post = norm_slash[m_group.end():]
            parts = [re.sub(r"\s+", " ", f"{pre}{a}{hyph_suf}{post}").strip() for a in alts]
        else:
            parts = [p.strip() for p in norm_slash.split("/") if p.strip()]
    else:
        parts = [cleaned]

    # 再按省略号切分为独立停顿片段（过滤纯标点片段）
    uk_segs: list[str] = []
    us_segs: list[str] = []
    for part in parts:
        # 句末省略号保留问号/感叹号：What about ...? -> What about?
        part = re.sub(r"\s*" + _ELLIPSIS_RE.pattern + r"\s*([?!])$", r"\1", part)
        for seg in _ELLIPSIS_RE.split(part):
            seg = re.sub(r"\s+", " ", seg).strip(" ,;:-_•·")
            if not seg or not re.search(r"[A-Za-z0-9\u00C0-\u024F]", seg):
                continue
            if _SINGLE_UPPER_RE.match(seg):
                uk_segs.append(_LETTER_PROMPTS_UK[seg])
                us_segs.append(_LETTER_PROMPTS_US[seg])
            else:
                # 孤立大写字母（非 I/A 词中）防止 say 念 capital
                uk_seg = re.sub(r"(?<!\S)([B-HJ-Z])(?!\S)", lambda m: _LETTER_PROMPTS_UK[m.group(1)], seg)
                us_seg = re.sub(r"(?<!\S)([B-HJ-Z])(?!\S)", lambda m: _LETTER_PROMPTS_US[m.group(1)], seg)
                uk_segs.append(uk_seg)
                us_segs.append(us_seg)

    if not uk_segs:
        return None
    uk_prompt = SEGMENT_SEP.join(uk_segs)
    us_prompt = SEGMENT_SEP.join(us_segs)
    validate_say_prompt(uk_prompt, context=f"auto:{hw}:uk")
    validate_say_prompt(us_prompt, context=f"auto:{hw}:us")
    return uk_prompt, us_prompt


@dataclass(frozen=True)
class PronunciationRule:
    book: str
    word_id: str
    hw: str
    action: str
    atlas_aid: str = ""
    local_uk_prompt: str = ""
    local_us_prompt: str = ""
    note: str = ""


@lru_cache(maxsize=1)
def load_rules(path: Path = POLICY_TSV) -> dict[tuple[str, str, str], PronunciationRule]:
    """Load explicit pronunciation rules keyed strictly by (book, word_id, hw)."""
    if not path.is_file():
        return {}
    rules: dict[tuple[str, str, str], PronunciationRule] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            action = (row.get("action") or "").strip()
            if action not in _VALID_ACTIONS:
                raise ValueError(f"无效发音规则 action={action!r}: {row}")
            rule = PronunciationRule(
                book=(row.get("book") or "").strip(),
                word_id=(row.get("word_id") or "").strip(),
                hw=(row.get("hw") or "").strip(),
                action=action,
                atlas_aid=(row.get("atlas_aid") or "").strip(),
                local_uk_prompt=(row.get("local_uk_prompt") or "").strip(),
                local_us_prompt=(row.get("local_us_prompt") or "").strip(),
                note=(row.get("note") or "").strip(),
            )
            key = (rule.book, rule.word_id, rule.hw)
            if key in rules:
                raise ValueError(f"pronunciation.tsv 存在重复规则: {key}")
            rules[key] = rule
    return rules


def book_word_hws(book: dict) -> dict[str, list[str]]:
    """Map word_id -> ordered unique headwords appearing in a book."""
    out: dict[str, list[str]] = {}
    for unit in book.get("units", []):
        for w in unit.get("words", []):
            hws = out.setdefault(w["id"], [])
            if w["hw"] not in hws:
                hws.append(w["hw"])
    return out


def rule_for_entry(
    book_id: str,
    word_id: str,
    hws: list[str],
    rules: dict[tuple[str, str, str], PronunciationRule] | None = None,
) -> PronunciationRule | None:
    """Resolve an explicit rule matching exact (book_id, word_id, hw)."""
    table = load_rules() if rules is None else rules
    for hw in hws:
        hit = table.get((book_id, word_id, hw))
        if hit is not None:
            return hit
    return None


def rule_for_unit_word(
    book_id: str,
    unit_name: str,
    word_id: str,
    hw: str,
    rules: dict[tuple[str, str, str], PronunciationRule] | None = None,
) -> PronunciationRule | None:
    """Resolve an explicit unit-scoped rule matching exact (f"{book_id}#{unit_name}", word_id, hw)."""
    table = load_rules() if rules is None else rules
    return table.get((f"{book_id}#{unit_name}", word_id, hw))


def atlas_aliases_for_books(book_ids: list[str] | None = None) -> set[str]:
    """Return verified Word Atlas audio IDs referenced via explicit atlas_alias rules."""
    wanted = set(book_ids) if book_ids else None
    return {
        r.atlas_aid
        for r in load_rules().values()
        if r.action == "atlas_alias" and r.atlas_aid and (wanted is None or r.book.split("#", 1)[0] in wanted)
    }


def validate_say_prompt(prompt: str, *, context: str = "") -> list[str]:
    """Validate and split a local `say` prompt into safe non-empty speech segments."""
    raw = prompt.strip()
    if not raw:
        raise ValueError(f"空的本地朗读提示 ({context})")
    if "/" in raw or "..." in raw or "…" in raw:
        raise ValueError(f"本地朗读提示不得包含未处理斜杠或省略号 ({context}): {raw!r}")
    segments = [seg.strip() for seg in raw.split(SEGMENT_SEP)]
    if not segments or any(not seg for seg in segments):
        raise ValueError(f"本地朗读分段无效 ({context}): {raw!r}")
    for seg in segments:
        if _SINGLE_UPPER_RE.match(seg):
            raise ValueError(
                f"禁止把孤立大写字母直接交给 say（会多读 capital）({context}): {seg!r}"
            )
    return segments


def local_aid_for(word_id: str, uk_prompt: str, us_prompt: str) -> str:
    """Deterministic local-preview audio ID tied to word_id and exact spoken prompts."""
    slug = re.sub(r"[^a-z0-9]+", "-", word_id.lower()).strip("-")[:24] or "item"
    digest = hashlib.sha1(f"{word_id}\0{uk_prompt}\0{us_prompt}".encode("utf-8")).hexdigest()[:10]
    return f"{LOCAL_AUDIO_PREFIX}{slug}-{digest}"


def resolve_local_prompts(
    book_id: str,
    word_id: str,
    entry: dict,
    hws: list[str],
    rules: dict[tuple[str, str, str], PronunciationRule] | None = None,
) -> tuple[str, str] | None:
    """Return (uk_prompt, us_prompt) if this entry needs & is eligible for local-preview TTS, else None."""
    rule = rule_for_entry(book_id, word_id, hws, rules)
    if rule is not None:
        if rule.action == "skip_audio" or rule.action == "atlas_alias":
            return None
        if rule.action == "exclude_atlas_word":
            if rule.local_uk_prompt and rule.local_us_prompt:
                validate_say_prompt(rule.local_uk_prompt, context=f"{book_id}:{word_id}:uk")
                validate_say_prompt(rule.local_us_prompt, context=f"{book_id}:{word_id}:us")
                return rule.local_uk_prompt, rule.local_us_prompt
            return None
        if rule.action == "local_prompt":
            validate_say_prompt(rule.local_uk_prompt, context=f"{book_id}:{word_id}:uk")
            validate_say_prompt(rule.local_us_prompt, context=f"{book_id}:{word_id}:us")
            return rule.local_uk_prompt, rule.local_us_prompt

    # Already covered by verified non-local Word Atlas or forge audio
    orig_bits = entry.get("m") or 0
    orig_aid = entry.get("aid") or ""
    if orig_aid and not is_local_only_audio(orig_aid) and (orig_bits & 2) and (orig_bits & 4):
        return None

    hw = hws[0] if hws else entry.get("w", "")
    if not hw:
        return None
    return auto_say_prompts(hw)


def synthesize_say_mp3(voice: str, prompt: str, dest: Path, *, rate: str = SAY_RATE, pause_ms: int = PAUSE_MS) -> None:
    """Synthesize a single or multi-segment prompt via offline macOS `say` and encode 44.1kHz mono 64k MP3."""
    segments = validate_say_prompt(prompt, context=dest.name)
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        wavs: list[Path] = []
        for idx, seg in enumerate(segments):
            aiff = tdir / f"seg_{idx}.aiff"
            for attempt in range(2):
                try:
                    subprocess.run(
                        ["say", "-r", rate, "-v", voice, "-o", str(aiff), seg],
                        check=True,
                        capture_output=True,
                        text=True,
                        timeout=45,
                    )
                    break
                except subprocess.TimeoutExpired:
                    if attempt == 1:
                        raise
            wav = tdir / f"seg_{idx}.wav"
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(aiff), "-ac", "1", "-ar", "44100", str(wav)],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            )
            wavs.append(wav)

        out_mp3 = tdir / "out.mp3"
        if len(wavs) == 1:
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-v", "error", "-y",
                    "-i", str(wavs[0]), "-ac", "1", "-ar", "44100", "-b:a", "64k", str(out_mp3),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            )
        else:
            pause = tdir / "pause.wav"
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", f"{pause_ms / 1000:.3f}", str(pause),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            )
            inputs: list[str] = []
            parts: list[Path] = []
            for idx, w in enumerate(wavs):
                if idx > 0:
                    parts.append(pause)
                parts.append(w)
            for p in parts:
                inputs += ["-i", str(p)]
            filter_in = "".join(f"[{i}:a]" for i in range(len(parts)))
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-v", "error", "-y",
                    *inputs,
                    "-filter_complex", f"{filter_in}concat=n={len(parts)}:v=0:a=1[a]",
                    "-map", "[a]", "-ac", "1", "-ar", "44100", "-b:a", "64k", str(out_mp3),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            )
        data = out_mp3.read_bytes()
        atomic_write(dest, data)
    if not is_valid_audio(dest):
        dest.unlink(missing_ok=True)
        raise RuntimeError(f"生成的本地音频头校验失败: {dest}")


def plan_local_audio(
    book_ids: list[str] | None = None,
    *,
    build_dir: Path | None = None,
    rules: dict[tuple[str, str, str], PronunciationRule] | None = None,
) -> list[dict]:
    """Determine all local-preview TTS items needed for the selected books."""
    bdir = build_dir or BUILD_DIR
    catalog = json.loads((bdir / "catalog.json").read_text(encoding="utf-8"))
    all_ids = [
        b["id"]
        for s in catalog.get("stages", [])
        for e in s.get("editions", [])
        for b in e.get("books", [])
    ]
    selected = list(dict.fromkeys(book_ids)) if book_ids else all_ids
    unknown = [bid for bid in selected if bid not in all_ids]
    if unknown:
        raise ValueError(f"catalog.json 中不存在以下教材: {', '.join(unknown)}")

    table = load_rules() if rules is None else rules
    seen_aids: dict[str, dict] = {}
    for bid in selected:
        book = json.loads((bdir / "books" / f"{bid}.json").read_text(encoding="utf-8"))
        bdict = json.loads((bdir / "books" / f"{bid}.dict.json").read_text(encoding="utf-8"))
        hws_map = book_word_hws(book)
        for wid, entry in sorted(bdict.items()):
            hws = hws_map.get(wid, [entry.get("w", "")])
            prompts = resolve_local_prompts(bid, wid, entry, hws, table)
            if prompts is None:
                continue
            uk_p, us_p = prompts
            aid = local_aid_for(wid, uk_p, us_p)
            item = seen_aids.setdefault(
                aid,
                {
                    "aid": aid,
                    "word_id": wid,
                    "hw": hws[0],
                    "uk_prompt": uk_p,
                    "us_prompt": us_p,
                    "books": [],
                },
            )
            if bid not in item["books"]:
                item["books"].append(bid)
        # 同步规划同册跨单元异读（book#Unit Name）的单元级本地补读音频
        for unit in book.get("units", []):
            uname = unit.get("name", "")
            for w in unit.get("words", []):
                wid = w["id"]
                urule = rule_for_unit_word(bid, uname, wid, w["hw"], table)
                if urule is None:
                    continue
                if urule.action in ("exclude_atlas_word", "local_prompt") and urule.local_uk_prompt and urule.local_us_prompt:
                    validate_say_prompt(urule.local_uk_prompt, context=f"{bid}#{uname}:{wid}:uk")
                    validate_say_prompt(urule.local_us_prompt, context=f"{bid}#{uname}:{wid}:us")
                    uk_p, us_p = urule.local_uk_prompt, urule.local_us_prompt
                    aid = local_aid_for(wid, uk_p, us_p)
                    item = seen_aids.setdefault(
                        aid,
                        {
                            "aid": aid,
                            "word_id": wid,
                            "hw": w["hw"],
                            "uk_prompt": uk_p,
                            "us_prompt": us_p,
                            "books": [],
                        },
                    )
                    if bid not in item["books"]:
                        item["books"].append(bid)
    return sorted(seen_aids.values(), key=lambda x: (x["word_id"], x["aid"]))


def pronounce_local(
    book_ids: list[str] | None = None,
    *,
    build_dir: Path | None = None,
    local_dir: Path | None = None,
    dry_run: bool = False,
    verify: bool = False,
    workers: int = 6,
) -> list[dict]:
    """Generate offline macOS `say` MP3s strictly inside out/local-audio/ for personal local preview."""
    items = plan_local_audio(book_ids, build_dir=build_dir)
    ldir = local_dir or LOCAL_AUDIO_DIR
    jobs: list[tuple[str, str, str, Path]] = []
    for item in items:
        for accent, key in (("uk", "uk_prompt"), ("us", "us_prompt")):
            dest = ldir / "audio" / accent / f"{item['aid']}.mp3"
            if not is_valid_audio(dest):
                jobs.append((accent, SAY_VOICES[accent], item[key], dest))

    print(
        f"pronounce (local-only preview): {len(items)} 词条，待生成 {len(jobs)} 个 MP3"
        f"（Daniel en_GB / Samantha en_US）-> {ldir}"
    )
    if dry_run:
        return items

    ldir.mkdir(parents=True, exist_ok=True)
    if jobs:
        with cf.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futs = [pool.submit(synthesize_say_mp3, voice, prompt, dest) for _, voice, prompt, dest in jobs]
            for fut in cf.as_completed(futs):
                fut.result()

    if verify:
        bad = []
        for item in items:
            for accent in ("uk", "us"):
                p = ldir / "audio" / accent / f"{item['aid']}.mp3"
                res = verify_audio_file(p)
                if not res["ok"]:
                    bad.append((item["word_id"], accent, res))
        if bad:
            raise RuntimeError(f"本地补读音频校验失败 {len(bad)} 个: {bad[:5]}")

    inventory = {
        "notice": "macOS system voices (Daniel en_GB / Samantha en_US) for personal local preview only; do not redistribute or upload (macOS Sonoma SLA §2.F).",
        "voices": SAY_VOICES,
        "rate": SAY_RATE,
        "items": items,
    }
    (ldir / "inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")
    return items


def validate_distributable_dir(publish_dir: Path) -> list[str]:
    """Strict preflight check for distributable packages (books dicts, global dict chunks incl. m=0, manifest, media, markers)."""
    errors: list[str] = []
    if (publish_dir / LOCAL_PREVIEW_MARKER).exists():
        errors.append(f"可分发目录包含禁止的试用标记 {LOCAL_PREVIEW_MARKER}")

    media_dir = publish_dir / "media"
    for legacy in ("img", "thumb"):
        if (media_dir / legacy).exists():
            errors.append(f"可分发目录存在禁止的旧图片目录: media/{legacy}")

    if (media_dir / "audio").is_dir():
        for mp3 in sorted((media_dir / "audio").rglob("*.mp3")):
            if is_local_only_audio(mp3):
                errors.append(f"可分发目录混入本地补读音频文件: {mp3.relative_to(publish_dir)}")

    manifest_path = publish_dir / "manifest.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            errors.append(f"manifest.json 无法解析: {exc}")
        else:
            for k in manifest:
                if k == LOCAL_PREVIEW_MARKER or is_local_only_audio(k):
                    errors.append(f"manifest.json 包含禁止的个人试用条目: {k}")

    data_dir = publish_dir / "data"
    if data_dir.is_dir():
        dict_files = sorted(
            [*(data_dir / "books").glob("*.dict.json")] if (data_dir / "books").is_dir() else []
        ) + sorted(
            [*(data_dir / "dict").glob("*.json")] if (data_dir / "dict").is_dir() else []
        )
        for doc in dict_files:
            try:
                entries = json.loads(doc.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                errors.append(f"词典文件无法解析 {doc.relative_to(publish_dir)}: {exc}")
                continue
            if not isinstance(entries, dict):
                errors.append(f"词典文件结构无效 {doc.relative_to(publish_dir)}")
                continue
            rel = doc.relative_to(publish_dir)
            for wid, entry in entries.items():
                if not isinstance(entry, dict):
                    continue
                aid = entry.get("aid") or ""
                if is_local_only_audio(aid):
                    errors.append(f"词典 {rel} 条目 {wid} 残留本地补读引用 aid={aid} (m={entry.get('m', 0)})")
                if (entry.get("m") or 0) & 1:
                    errors.append(f"词典 {rel} 条目 {wid} 包含已废弃的图片位 bit 1")
        for bdoc in sorted((data_dir / "books").glob("*.json")) if (data_dir / "books").is_dir() else []:
            if bdoc.name.endswith(".dict.json"):
                continue
            try:
                bdata = json.loads(bdoc.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError, UnicodeDecodeError):
                continue
            for u in bdata.get("units", []):
                for w in u.get("words", []):
                    waid = w.get("aid") or ""
                    if is_local_only_audio(waid):
                        errors.append(f"教材 {bdoc.name} {u.get('name')} {w.get('id')} 残留本地补读引用 aid={waid}")
    return errors


def verify_publish(
    publish_dir: Path,
    book_ids: list[str] | None = None,
    *,
    expect_local_preview: bool = False,
    workers: int = 8,
) -> dict:
    """Verify every published MP3 file (decode + non-silence) and compute real audio coverage."""
    data_dir = publish_dir / "data"
    media_dir = publish_dir / "media"
    catalog = json.loads((data_dir / "catalog.json").read_text(encoding="utf-8"))
    all_ids = [
        b["id"]
        for s in catalog.get("stages", [])
        for e in s.get("editions", [])
        for b in e.get("books", [])
    ]
    selected = list(dict.fromkeys(book_ids)) if book_ids else all_ids

    errors: list[str] = []
    if not expect_local_preview:
        errors.extend(validate_distributable_dir(publish_dir))
    else:
        for legacy in ("img", "thumb"):
            if (media_dir / legacy).exists():
                errors.append(f"发布目录存在禁止的旧图片目录: media/{legacy}")

    mp3_files = sorted((media_dir / "audio").rglob("*.mp3")) if (media_dir / "audio").is_dir() else []
    local_mp3s = [p for p in mp3_files if is_local_only_audio(p)]

    # Decode & silence-verify EVERY MP3 file on disk
    with cf.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        checks = dict(zip(mp3_files, pool.map(verify_audio_file, mp3_files)))
    for p, res in checks.items():
        if not res["ok"]:
            errors.append(f"不可播放/静音音频 {p.relative_to(publish_dir)}: {res}")

    # Audit per-book & overall coverage and bit-to-file integrity
    books_report: dict[str, dict] = {}
    all_unique: dict[str, dict] = {}
    total_occ = 0
    occ_with_uk_us = 0
    occ_atlas = 0
    occ_local = 0

    for bid in selected:
        book = json.loads((data_dir / "books" / f"{bid}.json").read_text(encoding="utf-8"))
        bdict = json.loads((data_dir / "books" / f"{bid}.dict.json").read_text(encoding="utf-8"))
        b_occ = 0
        b_uk_us = 0
        b_atlas = 0
        b_local = 0
        b_missing: list[dict] = []

        for wid, entry in bdict.items():
            bits = entry.get("m") or 0
            aid = entry.get("aid") or ""
            if bits & 1:
                errors.append(f"{bid}:{wid} 包含已废弃的图片位 bit 1")
            if not expect_local_preview and is_local_only_audio(aid):
                errors.append(f"可分发词典 {bid}:{wid} 引用了本地补读 aid={aid}")
            for folder, bit in (("audio/uk", 2), ("audio/us", 4), ("audio/ex", 8)):
                if bits & bit:
                    mp3 = media_dir / folder / f"{aid}.mp3"
                    if not aid or not mp3.is_file():
                        errors.append(f"{bid}:{wid} 声明了 bit {bit} 但缺少文件 {folder}/{aid}.mp3")
                    elif mp3 in checks and not checks[mp3]["ok"]:
                        errors.append(f"{bid}:{wid} 引用损坏音频 {folder}/{aid}.mp3")

        for u in book.get("units", []):
            for w in u.get("words", []):
                b_occ += 1
                total_occ += 1
                wid = w["id"]
                e = bdict[wid]
                if isinstance(w.get("m"), int):
                    bits = w["m"]
                    aid = w.get("aid") or ""
                    if not expect_local_preview and is_local_only_audio(aid):
                        errors.append(f"可分发教材 {bid}:{u['name']}:{wid} 引用了本地补读 aid={aid}")
                    for folder, bit in (("audio/uk", 2), ("audio/us", 4)):
                        if bits & bit:
                            mp3 = media_dir / folder / f"{aid}.mp3"
                            if not aid or not mp3.is_file():
                                errors.append(f"{bid}:{u['name']}:{wid} 声明了单元音频 bit {bit} 但缺少文件 {folder}/{aid}.mp3")
                            elif mp3 in checks and not checks[mp3]["ok"]:
                                errors.append(f"{bid}:{u['name']}:{wid} 引用损坏单元音频 {folder}/{aid}.mp3")
                else:
                    bits = e.get("m") or 0
                    aid = e.get("aid") or ""
                has_word_audio = bool((bits & 2) and (bits & 4))
                source = "none"
                if has_word_audio:
                    b_uk_us += 1
                    occ_with_uk_us += 1
                    if is_local_only_audio(aid):
                        b_local += 1
                        occ_local += 1
                        source = "local_say"
                    else:
                        b_atlas += 1
                        occ_atlas += 1
                        source = "word_atlas"
                else:
                    b_missing.append({"unit": u["name"], "id": wid, "hw": w["hw"], "kind": w.get("kind", "word"), "req": w.get("req", False)})

                prev = all_unique.get(wid)
                if prev is None or (prev["source"] == "none" and source != "none"):
                    all_unique[wid] = {
                        "id": wid,
                        "hw": w["hw"],
                        "kind": w.get("kind", "word"),
                        "req": w.get("req", False),
                        "aid": aid,
                        "m": bits,
                        "source": source,
                    }

        books_report[bid] = {
            "occurrences": b_occ,
            "unique_word_ids": len(bdict),
            "occurrences_with_uk_us": b_uk_us,
            "occurrences_atlas_uk_us": b_atlas,
            "occurrences_local_uk_us": b_local,
            "occurrences_text_fallback": b_occ - b_uk_us,
            "missing_entries": b_missing,
        }

    unique_atlas = sum(1 for v in all_unique.values() if v["source"] == "word_atlas")
    unique_local = sum(1 for v in all_unique.values() if v["source"] == "local_say")
    unique_none = sum(1 for v in all_unique.values() if v["source"] == "none")

    report = {
        "publish_dir": str(publish_dir),
        "mode": "local_preview" if expect_local_preview else "distributable",
        "catalog_version": catalog.get("version"),
        "mp3_total_verified": len(mp3_files),
        "mp3_local_only_count": len(local_mp3s),
        "books": books_report,
        "summary": {
            "occurrences_total": total_occ,
            "occurrences_with_uk_us": occ_with_uk_us,
            "occurrences_atlas_uk_us": occ_atlas,
            "occurrences_local_uk_us": occ_local,
            "occurrences_text_fallback": total_occ - occ_with_uk_us,
            "unique_word_ids_total": len(all_unique),
            "unique_atlas_uk_us": unique_atlas,
            "unique_local_uk_us": unique_local,
            "unique_text_fallback": unique_none,
        },
        "errors": errors,
        "ok": len(errors) == 0,
    }
    return report

"""词光（Word Atlas）插画固定版本、教材词义对齐、按书增量下载与文件校验。

词典文本数据仍沿用 vendor.py 的 ATLAS_COMMIT，避免一次性替换词典导致既有词义、
学习进度或 wordId 漂移；插画单独固定到已核对的上游提交 ATLAS_IMAGE_COMMIT，并按
上游 public/atlas/index.json 的首义（即词光插画所描绘的义项）与教材实际词义核验，
有歧义或跨义项时保守回退为不配图。

官方源：https://github.com/designfuchen/word-atlas
授权：Word Atlas contributors — CC BY 4.0（https://creativecommons.org/licenses/by/4.0/）
"""
import concurrent.futures as cf
import json
import os
import re
import threading
import time
from functools import lru_cache
from pathlib import Path

import requests
import yaml
from PIL import Image, UnidentifiedImageError

from . import dicts
from .enrich import ENRICHED, SPELLING
from .normalize import NAME_RE, NORMALIZED_DIR
from .paths import BUILD_DIR, CONFIG

ATLAS_REPO = "designfuchen/word-atlas"
ATLAS_IMAGE_COMMIT = "7791e1a1d03e1bb314d22c4dc33330f94603c7f9"
ATLAS_IMAGE_RAW = f"https://raw.githubusercontent.com/{ATLAS_REPO}/{ATLAS_IMAGE_COMMIT}/"

ATLAS_VENDOR_DIR = dicts.VENDOR / "word-atlas"
ATLAS_IMAGES_INDEX = ATLAS_VENDOR_DIR / "atlas-images-index.json"
ATLAS_IMAGES_COMMIT_FILE = ATLAS_VENDOR_DIR / "IMAGES_COMMIT"
ATLAS_CONTENT_LICENSE = ATLAS_VENDOR_DIR / "CONTENT_LICENSE.md"
ATLAS_MEDIA_DIR = ATLAS_VENDOR_DIR / "media"
OVERRIDES_CONFIG = CONFIG / "atlas_image_overrides.yaml"

# 确有来源的保守同义/地区拼写/称谓/缩写别名（命中后仍须通过词义对齐核验）
IMAGE_ALIASES = {
    "gas": ("petrol",),
    "mum": ("mother",),
    "mom": ("mother",),
    "dad": ("father",),
    "grandpa": ("grandfather",),
    "grandma": ("grandmother",),
    "mr": ("mister",),
    "math": ("maths",),
    "tv": ("television",),
}

# 常见教材中文释义与词典中文释义的日常同义等价组（均经词光实图核验，避免因措辞差异误伤）
ZH_SYNONYM_GROUPS = (
    frozenset({"胳膊", "手臂"}),
    frozenset({"得到", "获得", "收到"}),
    frozenset({"美妙", "极好", "出色"}),
    frozenset({"没趣", "无聊", "乏味", "令人厌倦"}),
    frozenset({"以后", "之后", "在以后", "在之后"}),
    frozenset({"在一起", "一起", "和在一起", "与一起"}),
    frozenset({"特别喜爱", "最喜欢"}),
    frozenset({"上午", "中午前", "午夜后至中午前"}),
    frozenset({"探险", "探索"}),
    frozenset({"从前", "以前"}),
    frozenset({"迎新", "入学指导", "入职或入学指导"}),
    frozenset({"城镇中心区", "闹市区", "市中心", "在城镇中心区", "在闹市区", "在市中心"}),
    frozenset({"古怪", "奇特", "奇怪"}),
    frozenset({"聊天", "闲谈", "闲聊"}),
    frozenset({"尊敬", "敬重", "尊重"}),
    frozenset({"选择", "选项", "可选方案", "可选择的东西"}),
    frozenset({"不平常", "异常", "不寻常"}),
    frozenset({"场景", "场面", "景象"}),
    frozenset({"不好意思", "感到不好意思", "难为情", "羞愧", "内疚"}),
    frozenset({"惊人", "令人惊叹"}),
    frozenset({"破坏", "毁掉", "摧毁", "毁灭"}),
    frozenset({"专注", "专心", "集中注意力"}),
    frozenset({"百分比", "百分之"}),
    frozenset({"相遇", "意外的相遇", "邂逅", "偶遇", "遇到"}),
    frozenset({"打雷", "雷", "雷声"}),
    frozenset({"下颌", "颌", "颚"}),
    frozenset({"毕业", "毕业生", "大学毕业生"}),
    frozenset({"压力", "心理压力"}),
)

# 单独出现时不足以证明词义一致的中文虚词/高频字
STOP_CHARS = set("的地得着了过在以于和与及或有是不人一之某很把被使向从到为对用做作来去")

POS_ALIAS = {
    "n": "n", "pl": "n",
    "v": "v", "vt": "v", "vi": "v", "aux": "v", "modal": "v",
    "adj": "adj", "a": "adj",
    "adv": "adv", "ad": "adv",
    "prep": "prep",
    "conj": "conj",
    "pron": "pron",
    "num": "num",
    "int": "int", "interj": "int", "excl": "int",
    "art": "det", "det": "det",
    "phr": "phr",
}

# 教材传统词性标注与现代英英词典标注的等价对
COMPAT_POS = {
    ("pron", "det"), ("det", "pron"),
    ("adj", "det"), ("det", "adj"),
    ("adj", "num"), ("num", "adj"),
    ("int", "adv"), ("adv", "int"),
}


@lru_cache(maxsize=4)
def load_overrides(path: Path = OVERRIDES_CONFIG) -> tuple[dict, ...]:
    if not path or not path.is_file():
        return ()
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return tuple(raw.get("overrides") or ())


def is_valid_webp(path: Path) -> bool:
    """校验磁盘上的 WebP 图片为真实有效图片（排除空文件、HTML 错误页、截断文件）。"""
    try:
        if not path.is_file() or path.stat().st_size < 32:
            return False
        with open(path, "rb") as f:
            head = f.read(12)
        if len(head) < 12 or head[:4] != b"RIFF" or head[8:12] != b"WEBP":
            return False
        with Image.open(path) as im:
            if im.format != "WEBP":
                return False
            width, height = im.size
            if width <= 0 or height <= 0:
                return False
            im.verify()
        return True
    except (OSError, UnidentifiedImageError, ValueError):
        return False


def _has_mpeg_frame_sync(buf: bytes, start: int = 0) -> bool:
    """检查字节流在 start 附近是否包含合法 MPEG 音频帧同步头。"""
    limit = min(len(buf) - 3, start + 2048)
    for i in range(max(0, start), max(0, limit)):
        b0, b1, b2 = buf[i], buf[i + 1], buf[i + 2]
        if b0 != 0xFF or (b1 & 0xE0) != 0xE0:
            continue
        version = (b1 >> 3) & 0x03
        layer = (b1 >> 1) & 0x03
        bitrate = (b2 >> 4) & 0x0F
        sample_rate = (b2 >> 2) & 0x03
        if version != 1 and layer != 0 and bitrate not in (0, 15) and sample_rate != 3:
            return True
    return False


def is_valid_audio(path: Path) -> bool:
    """校验 MP3 音频文件具备合法 ID3v2/MPEG 音频帧头（排除空文件、HTML 错误页与伪造文本桩）。"""
    try:
        if not path.is_file():
            return False
        size = path.stat().st_size
        if size < 32:
            return False
        with open(path, "rb") as f:
            head = f.read(4096)
        if head.startswith(b"ID3"):
            if len(head) < 10:
                return False
            ver, rev = head[3], head[4]
            sz_bytes = head[6:10]
            if ver == 0xFF or rev == 0xFF or any(b & 0x80 for b in sz_bytes):
                return False
            tag_size = (sz_bytes[0] << 21) | (sz_bytes[1] << 14) | (sz_bytes[2] << 7) | sz_bytes[3]
            frame_offset = 10 + tag_size
            if size < frame_offset + 4:
                return False
            if frame_offset + 4 <= len(head):
                return _has_mpeg_frame_sync(head, frame_offset)
            with open(path, "rb") as f:
                f.seek(frame_offset)
                return _has_mpeg_frame_sync(f.read(2048), 0)
        return _has_mpeg_frame_sync(head, 0)
    except OSError:
        return False


def _parse_index_file(path: Path) -> dict[str, list] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("words"), list) or not data["words"]:
        return None
    out: dict[str, list] = {}
    for row in data["words"]:
        if not isinstance(row, list) or len(row) < 7 or not isinstance(row[0], str):
            return None
        out[row[0]] = row
    return out


def _commit_marker_valid(index_file: Path, require_marker: bool) -> bool:
    marker = index_file.parent / "IMAGES_COMMIT"
    if not marker.is_file():
        return not require_marker
    try:
        return marker.read_text(encoding="utf-8").strip() == ATLAS_IMAGE_COMMIT
    except OSError:
        return False


def load_image_index(index_path: Path | None = None) -> dict[str, list]:
    """读取固定版本 ATLAS_IMAGE_COMMIT 的词光上游索引；缺失、损坏或版本标记不符时返回空表。"""
    target = index_path if index_path is not None else ATLAS_IMAGES_INDEX
    if not target or not target.is_file():
        return {}
    if not _commit_marker_valid(target, require_marker=True):
        return {}
    parsed = _parse_index_file(target)
    return parsed if parsed is not None else {}


def ensure_image_index(refresh: bool = False, session=None, index_path: Path | None = None) -> dict[str, list]:
    """确保已下载固定版本 ATLAS_IMAGE_COMMIT 的上游索引与内容授权文件，版本不符或损坏时自动重拉。"""
    target = index_path or ATLAS_IMAGES_INDEX
    license_dest = target.parent / "CONTENT_LICENSE.md"
    commit_dest = target.parent / "IMAGES_COMMIT"
    commit_ok = _commit_marker_valid(target, require_marker=True)
    index_valid = target.is_file() and _parse_index_file(target) is not None
    need_index = refresh or not commit_ok or not index_valid
    need_license = refresh or not commit_ok or not license_dest.is_file()
    if need_index or need_license:
        sess = session or requests.Session()
        target.parent.mkdir(parents=True, exist_ok=True)
        if need_index:
            resp = sess.get(ATLAS_IMAGE_RAW + "public/atlas/index.json", timeout=120)
            resp.raise_for_status()
            data = json.loads(resp.content.decode("utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("words"), list) or not data["words"]:
                raise ValueError("上游 atlas index.json 缺少有效的 words 字段")
            _atomic_write(target, resp.content)
            print(f"vendor: atlas-images-index.json ({ATLAS_IMAGE_COMMIT[:9]}, {len(data['words'])} 词)")
        if need_license:
            resp = sess.get(ATLAS_IMAGE_RAW + "CONTENT_LICENSE.md", timeout=60)
            resp.raise_for_status()
            _atomic_write(license_dest, resp.content)
        _atomic_write(commit_dest, (ATLAS_IMAGE_COMMIT + "\n").encode("utf-8"))
    return load_image_index(target)


def _atomic_write(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def _norm_pos(pos: str) -> set[str]:
    out = set()
    for part in re.split(r"[/&,，、\s]+", (pos or "").lower()):
        part = part.strip(".")
        if part in POS_ALIAS:
            out.add(POS_ALIAS[part])
    return out


def _pos_compatible(a: set[str], b: set[str]) -> bool:
    if not a or not b or (a & b):
        return True
    return any((x, y) in COMPAT_POS for x in a for y in b)


def _parse_wa_sense(sense_str: str) -> tuple[set[str], str]:
    m = re.match(r"^([a-z.&/\s]+\.)\s*(.*)$", (sense_str or "").strip())
    if m:
        return _norm_pos(m.group(1)), m.group(2).strip()
    return set(), (sense_str or "").strip()


def _expand_zh_terms(zh: str) -> list[str]:
    """把课本或词典中文释义规范化为可比对的核心义项短语列表。"""
    s = re.sub(r"\d+\s*$", "", (zh or "").strip())
    # 跨行切分残留的半个括号（如 "）找到；发现" 或 "（过去式、过去分词"）
    if "）" in s and "（" not in s:
        s = s.split("）", 1)[1]
    if "（" in s and "）" not in s:
        s = s.split("（", 1)[0]

    def handle_paren(m):
        inner = m.group(1).strip()
        if not inner or inner.startswith(("=", "＝")) or len(inner) >= 3 or any(c in inner for c in "、；;，, "):
            return ""
        return f"<{inner}>"

    s = re.sub(r"[（(]([^）)]*)[）)]", handle_paren, s)
    s = re.sub(r"[…\.]+", "…", s)
    terms = []
    for raw in re.split(r"[；;，,、/。]+", s):
        raw = raw.strip()
        if not raw:
            continue
        if "<" in raw:
            without = re.sub(r"<[^>]*>", "", raw).strip()
            with_inner = raw.replace("<", "").replace(">", "").strip()
            if without:
                terms.append(without)
            if with_inner and with_inner != without:
                terms.append(with_inner)
        else:
            terms.append(raw)
    # 相邻单字并列（如 "包，裹" -> "包裹"）
    for i in range(len(terms) - 1):
        if len(terms[i]) == 1 and len(terms[i + 1]) == 1:
            terms.append(terms[i] + terms[i + 1])
    return list(dict.fromkeys(terms))


def _strip_affix(term: str, pos_set: set[str]) -> str:
    t = term.replace("…", "").strip()
    if len(t) > 2 and t.endswith("运动"):
        t = t[:-2]
    # 代词/限定词不剥"的"（"她的"≠"她"）
    if not (pos_set & {"pron", "det"}) and len(t) > 1 and t.endswith("的"):
        t = t[:-1]
    # 仅副词去"地"，避免把"盆地/场地"等名词误剥成"盆/场"
    if "adv" in pos_set and len(t) > 1 and t.endswith("地"):
        t = t[:-1]
    return t


def _synonym_match(a: str, b: str) -> bool:
    for grp in ZH_SYNONYM_GROUPS:
        if a in grp and b in grp:
            return True
    return False


def _term_sim(a: str, b: str, pos_set: set[str]) -> float:
    if not a or not b:
        return 0.0
    if a == b or a + "运动" == b or b + "运动" == a:
        return 1.0
    sa, sb = _strip_affix(a, pos_set), _strip_affix(b, pos_set)
    if not sa or not sb:
        return 0.0
    if sa == sb:
        return 0.96
    if _synonym_match(sa, sb):
        return 0.96
    shorter, longer = (sa, sb) if len(sa) <= len(sb) else (sb, sa)
    if len(shorter) >= 2 and shorter in longer:
        return 0.85
    if len(shorter) == 1 and shorter not in STOP_CHARS:
        if longer in (shorter + "子", shorter + "儿", shorter + shorter, "小" + shorter, "大" + shorter):
            return 0.80
    if "…" in a or "…" in b:
        ca = [c for c in a if c != "…" and "\u4e00" <= c <= "\u9fff"]
        cb = [c for c in b if c != "…" and "\u4e00" <= c <= "\u9fff"]
        if len(ca) >= 2 and len(cb) >= 2 and ("".join(ca) in "".join(cb) or "".join(cb) in "".join(ca)):
            return 0.85
    ca = {c for c in sa if "\u4e00" <= c <= "\u9fff" and c not in STOP_CHARS}
    cb = {c for c in sb if "\u4e00" <= c <= "\u9fff" and c not in STOP_CHARS}
    shared = ca & cb
    if len(shared) >= 2:
        ratio = len(shared) / min(len(ca), len(cb))
        if ratio >= 0.5:
            return 0.65 + 0.15 * ratio
    return 0.0


def _sense_score(tb_senses: list[dict], wa_pos: set[str], wa_zh: str) -> tuple[float, float, bool]:
    """返回 (带词性权重得分, 纯词义原始得分, 词性是否兼容)。"""
    wa_terms = _expand_zh_terms(wa_zh)
    best = 0.0
    best_raw = 0.0
    pos_ok_best = False
    for s in tb_senses:
        tb_pos = _norm_pos(s.get("pos", ""))
        tb_terms = _expand_zh_terms(s.get("zh", ""))
        pos_union = tb_pos | wa_pos
        p_ok = _pos_compatible(tb_pos, wa_pos)
        p_factor = 1.0 if p_ok else 0.45
        for tt in tb_terms:
            for wt in wa_terms:
                raw = _term_sim(tt, wt, pos_union)
                if raw > best_raw:
                    best_raw = raw
                sim = raw * p_factor
                if sim > best:
                    best = sim
                    pos_ok_best = p_ok
    return best, best_raw, pos_ok_best


def _same_concept_as_primary(p_pos: set[str], p_zh: str, s_pos: set[str], s_zh: str) -> bool:
    """词光次义与首义表达同一核心概念（仅词性转类或精确同义，如 n./v. 伤害、n./adj. 大西洋）时，不视为互斥歧义。"""
    p_terms = _expand_zh_terms(p_zh)
    s_terms = _expand_zh_terms(s_zh)
    pos_union = p_pos | s_pos
    for pt in p_terms:
        for st in s_terms:
            if _term_sim(pt, st, pos_union) >= 0.96:
                return True
    return False


def is_person_name(word: dict) -> bool:
    """人名与姓氏不配普通词插画（如 Green 姓氏、Brown 姓氏、Grace、Bill）。"""
    if word.get("kind") == "name":
        return True
    for s in word.get("senses") or []:
        if NAME_RE.search(s.get("zh", "")):
            return True
    return False


def matches_primary_sense(word: dict, row: list) -> tuple[bool, str]:
    """判断课本词条的当前含义是否与词光插画所绘首义一致；歧义或指向互斥次义时返回 False。"""
    if not (row[6] & 1):
        return False, "no-img-bit"
    if is_person_name(word):
        return False, "name"
    tb_senses = word.get("senses") or []
    tb_terms = [t for s in tb_senses for t in _expand_zh_terms(s.get("zh", ""))]
    p_pos, p_zh = _parse_wa_sense(row[2])
    secs = [_parse_wa_sense(x) for x in (row[7] or "").split("|") if x.strip()]
    if not tb_terms:
        if not secs:
            return True, "empty-tb-single"
        return False, "empty-tb-ambiguous"

    p_score, p_raw, p_pos_ok = _sense_score(tb_senses, p_pos, p_zh)
    competing_sec_score = max(
        (
            _sense_score(tb_senses, sp, sz)[0]
            for sp, sz in secs
            if not _same_concept_as_primary(p_pos, p_zh, sp, sz)
        ),
        default=0.0,
    )
    effective_p = p_score if p_pos_ok else (p_raw if p_raw >= 0.96 else p_score)
    if competing_sec_score > effective_p + 0.05 or (competing_sec_score >= 0.85 and effective_p < 0.85):
        return False, f"secondary-sense({effective_p:.2f}<{competing_sec_score:.2f})"
    if p_score >= 0.65 and p_pos_ok:
        return True, f"primary-match({p_score:.2f})"
    # 词性转类但中文核心义精确一致（如 contact v./n. 联系、sigh n./v. 叹气、Atlantic adj./n. 大西洋、graduate v./n. 毕业）
    if not p_pos_ok and p_raw >= 0.96:
        return True, f"pos-conversion-match({p_raw:.2f})"
    return False, f"primary-mismatch({p_score:.2f},pos={p_pos_ok})"


def _spelling_candidates(hw: str, atlas_index: dict[str, list]) -> list[str]:
    w = hw.lower().strip()
    out = []
    if w in atlas_index:
        out.append(w)
    for a, b in SPELLING:
        if w.endswith(a) and len(w) > len(a) + 2:
            cand = w[: -len(a)] + b
            if cand in atlas_index and cand not in out:
                out.append(cand)
    return out


def _check_overrides(word: dict, book_id: str | None, atlas_index: dict[str, list], overrides: tuple[dict, ...]):
    """检查 atlas_image_overrides.yaml 中按词义/教材生效的少量人工实图核验覆盖。"""
    wid = word.get("id")
    tb_senses = word.get("senses") or []
    full_zh = "；".join((s.get("zh") or "") for s in tb_senses)
    for rule in overrides:
        if rule.get("wordId") != wid:
            continue
        if rule.get("bookId") and rule.get("bookId") != book_id:
            continue
        pattern = rule.get("blockWhenGlossMatches")
        if pattern and re.search(pattern, full_zh):
            return ("block", None, f"override-block({wid})")
        if rule.get("allowWhenTruncatedGloss"):
            # 仅当课本原始释义存在未闭合括号导致清洗后为空时放行（如 find 跨行截断），不放宽其他词条
            cleaned = [t for s in tb_senses for t in _expand_zh_terms(s.get("zh", ""))]
            if not cleaned and any(("（" in (s.get("zh") or "") and "）" not in (s.get("zh") or "")) for s in tb_senses):
                aid = rule.get("aid") or wid
                row = atlas_index.get(aid)
                if row and (row[6] & 1):
                    return ("allow", aid, f"override-truncated({aid})")
    return None


def resolve_word_image(
    word: dict,
    entry: dict | None,
    atlas_index: dict[str, list],
    book_id: str | None = None,
    overrides: tuple[dict, ...] | None = None,
) -> tuple[str | None, str]:
    """为一个具体课本单元词条解析应展示的插画 aid（或 None 表示回退不配图）。"""
    if is_person_name(word):
        return None, "name"

    # 已有本地生成词条（forge）保留原 aid，不干扰既有生成媒体
    if entry and entry.get("src") == "gen":
        if entry.get("aid") and ((entry.get("m") or 0) & 1):
            return entry["aid"], "gen"
        return None, "gen-no-img"

    # 缺少有效固定版本词光索引时，不得未经词义核验直接回退 entry.aid（避免 bear/orange 等错图）
    if not atlas_index:
        return None, "no-index"

    rules = load_overrides() if overrides is None else overrides
    override_hit = _check_overrides(word, book_id, atlas_index, rules)
    if override_hit is not None:
        action, aid, reason = override_hit
        return (aid, reason) if action == "allow" else (None, reason)

    # 1. 先核验词典条目已关联的词光 aid（或拼写变体）
    direct_candidates = []
    if entry and entry.get("aid") and entry["aid"] in atlas_index:
        direct_candidates.append(entry["aid"])
    if word.get("kind") != "phrase":
        for cand in _spelling_candidates(word.get("hw", ""), atlas_index):
            if cand not in direct_candidates:
                direct_candidates.append(cand)

    last_reason = "no-aid"
    for cand in direct_candidates:
        ok, reason = matches_primary_sense(word, atlas_index[cand])
        if ok:
            return cand, reason
        last_reason = reason

    # 2. 保守别名回退（如 gas[汽油]->petrol、mum/mom->mother、dad->father、grandpa/grandma、Mr.->mister、math->maths、TV->television）
    hw_key = re.sub(r"\s+", " ", (word.get("hw") or "").strip()).lower().rstrip(".")
    if word.get("kind") != "phrase" and hw_key in IMAGE_ALIASES:
        tb_terms = [t for s in (word.get("senses") or []) for t in _expand_zh_terms(s.get("zh", ""))]
        for alt in IMAGE_ALIASES[hw_key]:
            row = atlas_index.get(alt)
            if not row or not (row[6] & 1):
                continue
            # 课本释义为空时仅对无直接歧义词条（如 mum、TV）放行别名；有课本释义时必须核验首义一致
            if not tb_terms and not direct_candidates:
                return alt, f"alias-empty-tb({alt})"
            ok, reason = matches_primary_sense(word, row)
            if ok:
                return alt, f"alias({alt}:{reason})"
    return None, last_reason


def plan_book_images(book: dict, book_dict: dict, atlas_index: dict[str, list], overrides=None) -> dict:
    """计算一册书每个单元词条的插画对齐方案与统计口径。"""
    occurrences = []
    matched = 0
    direct = 0
    alias = 0
    blocked = 0
    no_aid = 0
    aids = set()
    book_id = book.get("id")

    for unit in book.get("units", []):
        for word in unit.get("words", []):
            entry = book_dict.get(word["id"])
            aid, reason = resolve_word_image(word, entry, atlas_index, book_id=book_id, overrides=overrides)
            occurrences.append({
                "unit": unit["name"],
                "id": word["id"],
                "hw": word["hw"],
                "aid": aid,
                "reason": reason,
            })
            if aid:
                matched += 1
                aids.add(aid)
                if reason.startswith("alias"):
                    alias += 1
                else:
                    direct += 1
            elif entry and entry.get("aid") and entry["aid"] in atlas_index:
                blocked += 1
            else:
                no_aid += 1

    return {
        "bookId": book_id,
        "totalOccurrences": len(occurrences),
        "uniqueWords": len({o["id"] for o in occurrences}),
        "matchedOccurrences": matched,
        "directMatched": direct,
        "aliasMatched": alias,
        "blockedMismatches": blocked,
        "noAtlasEntry": no_aid,
        "uniqueAids": sorted(aids),
        "occurrences": occurrences,
    }


def _load_books_for_selection(book_ids: list[str] | None, build_dir: Path = BUILD_DIR,
                              normalized_dir: Path = NORMALIZED_DIR, enriched_path: Path = ENRICHED):
    """读取选定教材的 (book, book_dict) 列表，优先用 out/build/，不存在时回退 out/normalized + enriched.json。"""
    books_dir = build_dir / "books"
    if book_ids:
        targets = list(dict.fromkeys(book_ids))
    elif books_dir.is_dir():
        targets = sorted(p.stem for p in books_dir.glob("*.json") if not p.name.endswith(".dict.json"))
    else:
        targets = sorted(p.stem for p in normalized_dir.glob("*.json")) if normalized_dir.is_dir() else []

    if not targets:
        raise FileNotFoundError(f"未找到可处理的教材数据（检查 {books_dir} 或 {normalized_dir}）")

    enriched_cache = None
    loaded = []
    for bid in targets:
        book_file = books_dir / f"{bid}.json"
        dict_file = books_dir / f"{bid}.dict.json"
        if book_file.is_file() and dict_file.is_file():
            book = json.loads(book_file.read_text(encoding="utf-8"))
            bdict = json.loads(dict_file.read_text(encoding="utf-8"))
            loaded.append((book, bdict))
            continue
        norm_file = normalized_dir / f"{bid}.json"
        if norm_file.is_file() and enriched_path.is_file():
            if enriched_cache is None:
                enriched_cache = json.loads(enriched_path.read_text(encoding="utf-8"))
            book = json.loads(norm_file.read_text(encoding="utf-8"))
            ids = {w["id"] for u in book["units"] for w in u["words"]}
            bdict = {wid: enriched_cache[wid] for wid in ids if wid in enriched_cache}
            loaded.append((book, bdict))
            continue
        raise FileNotFoundError(f"找不到教材 {bid} 的打包文件（{book_file}）或标准化产物（{norm_file}）")
    return loaded


def _download_one_webp(url: str, dest: Path, session=None, retries: int = 3) -> tuple[str, str]:
    """下载并校验单个 WebP，原子写入；返回 (status, detail)。"""
    sess = session or requests
    last_err = ""
    for attempt in range(retries):
        tmp = dest.with_name(f".{dest.name}.{os.getpid()}.{attempt}.tmp")
        try:
            resp = sess.get(url, timeout=60)
            if resp.status_code == 404:
                return "missing", "404"
            resp.raise_for_status()
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_bytes(resp.content)
            if not is_valid_webp(tmp):
                tmp.unlink(missing_ok=True)
                last_err = "invalid-webp"
                continue
            os.replace(tmp, dest)
            return "downloaded", ""
        except (requests.RequestException, OSError) as exc:
            last_err = str(exc)
            tmp.unlink(missing_ok=True)
            if attempt + 1 < retries:
                time.sleep(0.5 * (attempt + 1))
    return "failed", last_err


def fetch_images(
    book_ids: list[str] | None = None,
    workers: int = 16,
    refresh: bool = False,
    index_path: Path | None = None,
    dest_dir: Path | None = None,
    build_dir: Path = BUILD_DIR,
    normalized_dir: Path = NORMALIZED_DIR,
    enriched_path: Path = ENRICHED,
    session=None,
) -> dict:
    """按选定教材下载对齐后的词光 WebP 插画（不下载音频），支持断点续传与损坏重下。"""
    atlas_index = ensure_image_index(refresh=refresh, session=session, index_path=index_path)
    loaded = _load_books_for_selection(book_ids, build_dir=build_dir, normalized_dir=normalized_dir,
                                       enriched_path=enriched_path)

    plans = [plan_book_images(book, bdict, atlas_index) for book, bdict in loaded]
    # 只下载在词光上游索引中真实存在且带插画位标记的 aid（排除 gen 的 tw-*）
    needed_aids = sorted({
        aid for p in plans for aid in p["uniqueAids"]
        if aid in atlas_index and (atlas_index[aid][6] & 1)
    })

    img_dir = (dest_dir or ATLAS_MEDIA_DIR) / "img"
    img_dir.mkdir(parents=True, exist_ok=True)

    cached = []
    todo = []
    repaired = []
    for aid in needed_aids:
        target = img_dir / f"{aid}.webp"
        if not refresh and target.exists():
            if is_valid_webp(target):
                cached.append(aid)
                continue
            repaired.append(aid)
        todo.append(aid)

    downloaded = []
    missing = []
    failed = {}

    if todo:
        local = threading.local()

        def get_session():
            if session is not None:
                return session
            if not hasattr(local, "session"):
                local.session = requests.Session()
            return local.session

        def run_one(aid: str):
            url = ATLAS_IMAGE_RAW + f"public/atlas/img/{aid}.webp"
            status, detail = _download_one_webp(url, img_dir / f"{aid}.webp", session=get_session())
            return aid, status, detail

        if session is not None or workers <= 1:
            results = [run_one(aid) for aid in todo]
        else:
            with cf.ThreadPoolExecutor(workers) as pool:
                results = list(pool.map(run_one, todo))

        for aid, status, detail in results:
            if status == "downloaded":
                downloaded.append(aid)
            elif status == "missing":
                missing.append(aid)
            else:
                failed[aid] = detail

    summary = {
        "commit": ATLAS_IMAGE_COMMIT,
        "books": [p["bookId"] for p in plans],
        "plans": plans,
        "requested": len(needed_aids),
        "cached": len(cached),
        "repaired": len(repaired),
        "downloaded": len(downloaded),
        "missing": missing,
        "failed": failed,
        "dest": str(img_dir),
    }
    print(
        f"vendor --images ({ATLAS_IMAGE_COMMIT[:9]}): {len(plans)} 册，"
        f"需 {len(needed_aids)} 张（缓存复用 {len(cached)}、新下 {len(downloaded)}、"
        f"缺图 {len(missing)}、失败 {len(failed)}）-> {img_dir}"
    )
    for p in plans:
        print(
            f"  {p['bookId']}: 词条 {p['totalOccurrences']}，对齐配图 {p['matchedOccurrences']}"
            f"（直连 {p['directMatched']} + 别名 {p['aliasMatched']}），"
            f"语义回退 {p['blockedMismatches']}，无词光词条 {p['noAtlasEntry']}"
        )
    return summary

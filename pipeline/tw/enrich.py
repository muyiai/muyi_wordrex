"""05 补全：给所有书里出现的每个 wordId 生成一条词典词条。

查词顺序：词光直接命中 > ECDICT 直接命中 > 词光（原形）> ECDICT（原形）。
词光提供例句、搭配和录音（CC BY 4.0）；ECDICT（MIT）只补音标和中文释义。
课本自己的释义按书存在 books/<id>.json 里，不进这里——同一个词在不同教材里的释义可以不同。
"""
import json
import re

from . import dicts, forge
from .normalize import NORMALIZED_DIR
from .paths import OUT

ENRICHED = OUT / "enriched.json"

ECDICT_IPA = str.maketrans({"'": "ˈ", ",": "ˌ", "ә": "ə", "є": "ɛ", "ε": "ɛ", ":": "ː", "^": "ɡ", "\xa0": " "})
ECDICT_POS_RE = re.compile(r"^([a-z]+\.(?:\s*&\s*[a-z]+\.)?)\s*(.*)$")
ECDICT_TAGS = ("zk", "gk", "cet4", "cet6", "ky", "toefl", "ielts", "gre")


def ecdict_ipa(phonetic):
    if not phonetic:
        return ""
    s = phonetic.translate(ECDICT_IPA).replace("(?@)", "").strip()
    s = re.sub(r"^\.", "ˌ", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return f"/{s}/" if s else ""


def ecdict_senses(translation, limit=4):
    """ECDICT 的 translation 是多行「n. 午后, 下午」，[网络] 等来源不明的行丢掉。"""
    senses = []
    for line in translation.split("\\n"):
        line = line.strip()
        if not line or line.startswith("["):
            continue
        m = ECDICT_POS_RE.match(line)
        pos, zh = (m.group(1), m.group(2)) if m else ("", line)
        zh = re.sub(r"\s*,\s*", "；", zh).strip()
        if zh:
            senses.append({"pos": pos, "zh": zh})
    return senses[:limit]


def lookup_keys(hw):
    """课本短语的写法词典里查不到，再试几种简化：
    sign up (for sth) -> sign up；ask ... for -> ask sb for / ask for；even if/though -> even if
    """
    forms = [hw]
    base = re.sub(r"\s*\([^)]*\)", "", hw).strip()
    base = re.sub(r"(\w+)/\w+", r"\1", base)
    forms.append(base)
    if "..." in base:
        forms += [base.replace("...", x) for x in ("sth", "sb", "")]
    keys = []
    for f in forms:
        keys += dicts.variants(re.sub(r"\s+", " ", f).strip())
    return list(dict.fromkeys(keys))


def lookup(hw, atlas, ecdict, *, allow_lemma=True):
    """返回 (atlas_entry, ecdict_row, lemma)。lemma 非空表示是按原形查到的。"""
    keys = lookup_keys(hw)
    a = next((atlas[k] for k in keys if k in atlas), None)
    e = next((dicts.pick_case(ecdict[k], hw) for k in keys if k in ecdict), None)
    if a or e:
        return a, e, ""
    if allow_lemma:
        base = next((dicts.lemmas()[k] for k in keys if k in dicts.lemmas()), "")
        if base:
            return atlas.get(base), dicts.pick_case(ecdict[base], base) if base in ecdict else None, base
    return None, None, ""


# 英美拼写：color/colour、center/centre、realize/realise……
SPELLING = [("our", "or"), ("or", "our"), ("ise", "ize"), ("ize", "ise"), ("yse", "yze"), ("yze", "yse"),
            ("tre", "ter"), ("ter", "tre"), ("ence", "ense"), ("ense", "ence"), ("ogue", "og"), ("og", "ogue")]
# ECDICT exchange 里的变化类型：可以直接用原形内容的（过去式、过去分词、第三人称、复数、比较级、最高级）
FORM_TYPES = {"p", "d", "pd", "dp", "3", "s", "s3", "r", "t"}


def atlas_spelling(hw, atlas):
    """英美拼写不同的同一个词，词光内容完全通用。"""
    w = hw.lower()
    for a, b in SPELLING:
        if w.endswith(a) and len(w) > len(a) + 2 and w[: -len(a)] + b in atlas:
            return atlas[w[: -len(a)] + b]
    return None


def atlas_base_form(row, atlas):
    """ECDICT 标明这个词是某个原形的变化形式（exchange 里的 0:原形、1:类型），且原形在词光里时，返回原形。

    -ing 形式常有自己的意思（boxing 拳击、saying 谚语），只有 ECDICT 释义本身就指向原形时才关联。
    """
    fields = dict(f.split(":", 1) for f in (row.get("exchange") or "").split("/") if ":" in f)
    base, kind = fields.get("0", ""), fields.get("1", "")
    if not base or base not in atlas or base == row["word"].lower():
        return None
    if kind in FORM_TYPES or (kind == "i" and base in row["translation"]):
        return base
    return None


# 低年级常见缩写词在 ECDICT 中常返回无关或错序义项（如 what's -> 乌、here's -> 干杯、that's -> 简而言之、she's -> she has）
_CONTRACTION_SENSES = {
    "i'm": [{"pos": "", "zh": "我是（= I am）"}],
    "she's": [{"pos": "", "zh": "她是（= she is）"}],
    "he's": [{"pos": "", "zh": "他是（= he is）"}],
    "it's": [{"pos": "", "zh": "它是（= it is）"}],
    "what's": [{"pos": "", "zh": "什么是（= what is）"}],
    "that's": [{"pos": "", "zh": "那是（= that is）"}],
    "here's": [{"pos": "", "zh": "这是；这儿有（= here is）"}],
    "who's": [{"pos": "", "zh": "谁是（= who is）"}],
    "we're": [{"pos": "", "zh": "我们是（= we are）"}],
    "they're": [{"pos": "", "zh": "他们是（= they are）"}],
    "don't": [{"pos": "", "zh": "不；不要（= do not）"}],
    "isn't": [{"pos": "", "zh": "不是（= is not）"}],
    "can't": [{"pos": "", "zh": "不能（= cannot）"}],
    "we'll": [{"pos": "", "zh": "我们将（= we will）"}],
}

# ECDICT 对常见动词屈折形式仅给形态说明（如 "be的单数第一人称"、"have的第三人称单数现在式"），
# 补足中文主词义同时保留形态说明，供无课本释义的词条兜底展示，不改动原书数据与 sense 指纹
_INFLECTED_SENSES = {
    "am": {"pos": "v.", "zh": "是（be 的第一人称单数现在式）"},
    "is": {"pos": "v.", "zh": "是（be 的第三人称单数现在式）"},
    "are": {"pos": "v.", "zh": "是（be 的复数及第二人称现在式）"},
    "has": {"pos": "v.", "zh": "有（have 的第三人称单数现在式）"},
    "did": {"pos": "v.", "zh": "做，干（do 的过去式）"},
    "does": {"pos": "v.", "zh": "做，干（do 的第三人称单数现在式）"},
}


# 通用词典中带位置指称（如「所列为名词音」「上列为名词音标」「音标按此顺序列出」）的 tip，
# 在教材单列出动词音标或单列一种音标时会与页面上方所列音标直接矛盾；改为客观的词性重音说明。
_TIP_OVERRIDES = {
    "protest": "名词重音在前，读/ˈprəʊtest/；动词重音在后，英音/prəˈtest/，常接against。",
    "transport": "名词重音在前，读/ˈtrænspɔːt/；动词重音在后，读/trænˈspɔːt/。",
    "project": "名词重音在前，动词重音在后。",
}


# 分写短语/动词短语在 dicts.variants() 去空格或换连字符后会误命中 Word Atlas 中的连写/连字符名词或形容词
# （如 hand out -> handout 讲义、work out -> workout、over time -> overtime 加班、make up -> make-up 化妆品等）。
# 精确按 wordId 隔离这 11 个分写短语，不套用错义词光词条（音标/释义/例句/搭配/tip/音频），
# 同时完全保留独立词头 workout / make-up 等及语义一致的 take away / post office / home town 等。
_BLOCK_ATLAS_COMPOUND_WIDS = frozenset({
    "hand_out",
    "lay_out",
    "work_out",
    "over_time",
    "slow_down",
    "make_up",
    "in_store",
    "take_off",
    "check_out",
    "get_together",
    "keep_fit",
})


_PHRASE_FUNC_WORDS = frozenset(
    {"a", "an", "the", "of", "in", "on", "at", "to", "for", "or", "and", "da", "de", "van", "von"}
)


def _is_partial_phrase_ipa(hw, ipa):
    """与前端 isPartialPhraseIpa 保持一致：识别多词短语/专名中仅覆盖单个或部分词的局部音标。"""
    stripped = re.sub(r"\([^)]*\)|（[^）]*）", " ", hw)
    stripped = re.sub(r"\s*=\s*.*$", "", stripped)
    stripped = re.sub(r"\.{2,}|…+", " ", stripped).strip()
    tokens = [t for t in stripped.split() if re.search(r"[A-Za-z]", t)]
    if len(tokens) < 2:
        return False
    trimmed = ipa.strip()
    if not trimmed:
        return False
    content = [t for t in tokens if re.sub(r"[^A-Za-z]", "", t).lower() not in _PHRASE_FUNC_WORDS]
    eff_tokens = content if len(content) >= 2 else tokens
    if "//" in trimmed or re.search(r"/\s+/", trimmed):
        segs = [
            re.sub(r"^/|/$", "", re.split(r"[;,]", s, maxsplit=1)[0]).strip()
            for s in re.split(r"//|/\s+/", trimmed)
        ]
        segs = [s for s in segs if s]
        if len(segs) >= len(eff_tokens):
            return False
        total_content = sum(len(re.sub(r"[^A-Za-z]", "", t)) for t in eff_tokens)
        phonemes = re.sub(r"\(r\)", "", "".join(segs), flags=re.I)
        phonemes = re.sub(r"[/ˈˌː:.'\-\s]", "", phonemes)
        return len(phonemes) < (total_content * 65 + 99) // 100
    primary = re.split(r"[;,]", trimmed, maxsplit=1)[0].strip()
    if not primary:
        return False
    inner = re.sub(r"^/|/$", "", primary).strip()
    if re.search(r"\s", inner):
        return False
    total_letters = sum(len(re.sub(r"[^A-Za-z]", "", t)) for t in eff_tokens)
    max_token_letters = max(len(re.sub(r"[^A-Za-z]", "", t)) for t in eff_tokens)
    phonemes = re.sub(r"\(r\)", "", inner, flags=re.I)
    phonemes = re.sub(r"[ˈˌː:.'-]", "", phonemes)
    if inner.count("ˈ") >= 2 and len(eff_tokens) == 2 and len(phonemes) >= (total_letters * 70 + 99) // 100:
        return False
    if len(phonemes) >= max(max_token_letters + 3, (total_letters * 72 + 99) // 100):
        return False
    return True


def _trailing_ellipsis_ecdict_ipa(hw, ecdict):
    """带尾省略号的短语词头（如 talk to ...、either ... or ...）在 ECDICT 中若先命中无音标的占位词条（talk to sb、either...or...），
    则仅从去省略号的纯空格短语词条（talk to、either or）补回完整短语音标，绝不替换释义/例句/词光条目，也不使用连字符衍生词或局部词音标。"""
    if not re.search(r"\.\.\.\s*$", hw):
        return ""
    base = re.sub(r"\s*\([^)]*\)", "", hw).strip()
    base = re.sub(r"(\w+)/\w+", r"\1", base)
    plain = re.sub(r"\s+", " ", base.replace("...", " ")).strip().lower()
    if not plain or plain not in ecdict:
        return ""
    row = dicts.pick_case(ecdict[plain], hw)
    ipa = ecdict_ipa(row.get("phonetic"))
    if ipa and not _is_partial_phrase_ipa(hw, ipa):
        return ipa
    return ""


def build_entry(wid, occ, atlas, ecdict, forged=None):
    """occ：这个词在各书里的第一次出现（normalize 后的 word），用来取展示词头、课本音标和兜底释义。

    音标优先级：词光（带重音）> 课本 > ECDICT（老式记法，如 /faiv/）。
    人名与独立缩略词（如 it_abbr / us_abbr 及全大写 abbr 同形小写普通词）不套用词光普通词义与例句。
    """
    skip_dict = occ["kind"] == "name" or wid.endswith("_abbr")
    block_atlas = wid in _BLOCK_ATLAS_COMPOUND_WIDS
    if skip_dict:
        a, e, lemma = None, None, ""
    elif block_atlas:
        # 仅在 ECDICT 查真实分写词头，禁用 Word Atlas 连写/连字符错义词条与词形归并
        exact_key = occ["hw"].strip().lower()
        a = None
        e = dicts.pick_case(ecdict[exact_key], occ["hw"]) if exact_key in ecdict else None
        lemma = ""
    else:
        a, e, lemma = lookup(occ["hw"], atlas, ecdict, allow_lemma=(wid != "used"))
    if a and occ["kind"] == "abbr" and occ["hw"].isupper() and a.get("w", "").islower() and "." not in occ["hw"]:
        a = None
    if not a and not block_atlas and occ["kind"] == "word":
        a = atlas_spelling(occ["hw"], atlas)
    base = atlas_base_form(e, atlas) if e and not a and not block_atlas and occ["kind"] == "word" and wid != "used" else None
    entry = {"id": wid, "w": occ["hw"], "kind": occ["kind"]}
    g = (forged or {}).get(wid)
    if g and not a and not base:
        # 词光没有、按词光的做法生成的词条（tw/forge.py）
        entry.update({
            "uk": g.get("uk", ""), "us": g.get("us", ""), "senses": g["senses"], "ex": g["ex"], "col": g.get("col", []),
            "fam": g.get("fam", []), "syn": g.get("syn", []), "ant": g.get("ant", []), "tip": g.get("tip", ""),
            "cefr": g.get("cefr", ""), "topic": g.get("topic", ""), "aid": g["aid"], "m": g["m"], "src": "gen",
        })
    elif base:
        # 变化形式（wore -> wear）：例句、搭配和例句录音用原形的；释义先放这个词形自己的（wear 的过去式）；
        # 音标和发音不能用原形的
        b = atlas[base]
        entry.update({
            "uk": occ.get("ipa") or ecdict_ipa(e["phonetic"]), "senses": ecdict_senses(e["translation"])[:1] + b["senses"],
            "ex": b["ex"], "col": b["col"], "fam": b["fam"], "syn": b["syn"], "ant": b["ant"], "tip": b["tip"],
            "cefr": b["cefr"], "topic": b["topic"], "aid": b["id"], "m": dicts.atlas_media().get(b["id"], 0) & 8,
            "src": "atlas",
        })
        lemma = base
    elif a:
        entry.update({
            "uk": a["uk"], "us": a["us"], "senses": a["senses"], "ex": a["ex"], "col": a["col"],
            "fam": a["fam"], "syn": a["syn"], "ant": a["ant"], "tip": a["tip"], "cefr": a["cefr"],
            "topic": a["topic"], "aid": a["id"], "m": dicts.atlas_media().get(a["id"], 0), "src": "atlas",
        })
    elif e:
        uk_ipa = occ.get("ipa") or ecdict_ipa(e["phonetic"]) or _trailing_ellipsis_ecdict_ipa(occ["hw"], ecdict)
        entry.update({"uk": uk_ipa, "senses": ecdict_senses(e["translation"]),
                      "src": "ecdict"})
        if wid in _CONTRACTION_SENSES:
            entry.update({"senses": _CONTRACTION_SENSES[wid], "src": "textbook"})
        elif occ["senses"] and (
            occ["hw"][:1].isupper()
            or occ["kind"] in ("abbr", "proper", "name")
            or wid in ("mum", "mm", "a")
        ):
            # 大写词、缩写及英式常用词/拟声词/不定冠词（mum -> 菊花、mm -> 毫米、a -> 累加器）在 ECDICT 里常查到无关义项，课本有释义就用课本的
            entry.update({"senses": occ["senses"], "src": "textbook"})
    else:
        entry.update({"senses": occ["senses"], "src": "textbook"})
    if wid == "it_abbr":
        entry["uk"] = "/ˌaɪ ˈtiː/"
        entry["us"] = "/ˌaɪ ˈtiː/"
    elif wid == "us_abbr":
        entry["uk"] = "/ˌjuː ˈes/"
        entry["us"] = "/ˌjuː ˈes/"
    elif not entry.get("uk") and occ.get("ipa"):
        raw_ipa = occ["ipa"].strip()
        # 多词短语/专名若仅注了其中单个词的局部音标（如 come on /kʌm/、River Thames /teɪmz/），不写入全局共享词典 dictUk
        if not _is_partial_phrase_ipa(occ["hw"], raw_ipa):
            entry["uk"] = raw_ipa
    for ipa_key in ("uk", "us"):
        if entry.get(ipa_key) and _is_partial_phrase_ipa(occ["hw"], entry[ipa_key]):
            entry[ipa_key] = ""
    if not entry["senses"]:
        entry["senses"] = occ["senses"]
    if wid in _INFLECTED_SENSES and entry.get("senses"):
        first_zh = (entry["senses"][0].get("zh") or "").strip()
        if any(tok in first_zh.lower() for tok in ("be的", "be 的", "have的", "have 的", "do的", "do 的")):
            entry["senses"] = [_INFLECTED_SENSES[wid], *entry["senses"][1:]]
    if e and e.get("tag"):
        tags = [t for t in e["tag"].split() if t in ECDICT_TAGS]
        if tags:
            entry["tags"] = tags
    if lemma:
        entry["lemma"] = lemma
    if wid in _TIP_OVERRIDES and entry.get("tip"):
        entry["tip"] = _TIP_OVERRIDES[wid]
    return entry


def collect_words():
    """所有书里出现过的 wordId -> 第一次出现时的 normalize 结果。"""
    words = {}
    for f in sorted(NORMALIZED_DIR.glob("*.json")):
        book = json.loads(f.read_text(encoding="utf-8"))
        for unit in book["units"]:
            for w in unit["words"]:
                first = words.setdefault(w["id"], dict(w))
                if "/" in first["hw"] and "/" not in w["hw"]:
                    first["hw"] = w["hw"]  # 公共词典词头优先用非并列形式，避免受书目排序影响
                if not first.get("ipa") and w.get("ipa"):
                    first["ipa"] = w["ipa"]  # 第一次出现没有音标（如短语表、扫描版），用后面书里的
                if not first["senses"] and w["senses"]:
                    first["senses"] = w["senses"]  # 释义同理
    return words


def main():
    words = collect_words()
    atlas = dicts.atlas_entries()
    wanted = {k for w in words.values() for k in lookup_keys(w["hw"])}
    wanted |= {dicts.lemmas()[v] for v in wanted if v in dicts.lemmas()}
    ecdict = dicts.ecdict_rows(wanted)
    forged = forge.load_by_id()
    entries = {wid: build_entry(wid, occ, atlas, ecdict, forged) for wid, occ in words.items()}
    ENRICHED.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    by_src = {}
    for e in entries.values():
        by_src[e["src"]] = by_src.get(e["src"], 0) + 1
    print(f"enrich: {len(entries)} 词 {by_src} -> {ENRICHED}")
    return entries

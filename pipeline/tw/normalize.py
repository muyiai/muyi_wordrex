"""04 清洗：词头修复（连字丢字）、分类（单词/短语/缩写/人名）、生成全局 wordId。"""
import csv
import difflib
import json
import re
from functools import lru_cache

from . import dicts
from .paths import CONFIG, EXTRACT_DIR, OUT

NORMALIZED_DIR = OUT / "normalized"

NAME_RE = re.compile(
    r"[（(](?:男名|女名|姓|人名|名|[^）)]{0,6}(?:男子?名|女子?名|男女名|男[、/]女名|人名|姓氏)|姓[；;、/][^）)]{1,6})[）)]"
)
ABBR_RE = re.compile(r"^([A-Z]{1,5}|([A-Za-z]\.){2,})$")
LETTERS = "abcdefghijklmnopqrstuvwxyz"
# 释义里允许出现的字符：汉字、中日韩标点、全角、拉丁字母和常见符号。字体映射坏掉时会冒出格鲁吉亚文、
# 老挝文、泰卢固文等（沪教：Alex ჱ历克ຯ（ఴ名）），这样的课本释义丢掉，改用词典释义。
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
ZH_OK_RE = re.compile(r"^[\u0020-\u024f\u2000-\u206f\u2190-\u22ff\u2460-\u24ff\u3000-\u303f\u4e00-\u9fff\uff00-\uffef…—·]*$")
ZH_OK_EXT_RE = re.compile(r"^[\u0020-\u024f\u0370-\u03ff\u2000-\u206f\u2190-\u22ff\u2460-\u24ff\u3000-\u303f\u4e00-\u9fff\uff00-\uffef…—·]*$")


def strip_english_definition(zh, smart_paren=True):
    """「英英释义 + 中文」只留中文：w. to fight somebody … 摔跤 -> 摔跤；保留紧邻中文的开括号（食物的）一份与括号内中文形态注（read /riːd/ 的过去式）；也清理多义项中间夹杂的长英文释义。"""
    if smart_paren:
        # 若开头是完整闭合的括号说明：含中文的形态/用法注（如 （read /riːd/ 的过去式） 读）整段保留不截断；
        # 纯英文/音标的形态注（如 (took /tʊk/, taken /ˈteɪkən/)（用机器）测定）则整段剥除，保留后续开括号
        m_lead_paren = re.match(r"^[（(]([^()（）]{1,120})[）)]\s*(.+)$", zh)
        if m_lead_paren:
            inner, rest = m_lead_paren.group(1), m_lead_paren.group(2)
            if CJK_RE.search(inner):
                return zh.strip()
            if CJK_RE.search(rest) and len(re.findall(r"[A-Za-z]+", inner)) >= 2:
                zh = rest.strip()
        m = re.search(r"[（(《]\s*[\u4e00-\u9fff]|[\u4e00-\u9fff]", zh)
    else:
        m = re.search(r"[（(《]?[\u4e00-\u9fff]", zh)
    if m and len(re.findall(r"[A-Za-z]+", zh[: m.start()])) >= 3:
        zh = zh[m.start():].strip()
    # 清理续行里插在两个中文义项之间的长英英释义（如 典型的；有代表性的 (of somebody / something) behaving in the way ... 不出所料的）；
    # 绝不切掉括号内部含中文的语法说明（如 是；存在（am, is, are, was, were等的原形动词形式)）
    zh = re.sub(
        r"(?<=[\u4e00-\u9fff）)])\s*(?:(?:[（(][A-Za-z][^()（）]{1,40}[）)]\s*)?[A-Za-z][A-Za-z0-9'’/,\-.;:() ]{15,})(?=[\u4e00-\u9fff（(])",
        "；",
        zh,
    )
    return zh.strip()


def garbled(senses, allow_ipa=False):
    # 非原三册时，释义括号内引用的合法原形音标（如 （read /riːd/ 的过去式）读）与希腊字母（如 omega 里的 Ω）不判作乱码；
    # 原三册保持旧判定以确保 908 条既有插画释义指纹 100% 不偏移
    if allow_ipa:
        return any(not ZH_OK_EXT_RE.match(re.sub(r"/[^/\u4e00-\u9fff]{1,40}/", "", s["zh"])) for s in senses)
    return any(not ZH_OK_RE.match(s["zh"]) for s in senses)


def split_note(hw):
    """词头里的说明拆出来：hello (hi) -> hello / hi，am (I'm = I am) -> am / I'm = I am，
    I'm = I am -> I'm / = I am，sign up (for sth) -> sign up / for sth。"""
    hw = re.sub(r"\s+", " ", hw).strip().replace("’", "'").replace("‘", "'").replace("‛", "'")
    hw = re.sub(r"(?<=[a-z])'(?=[A-Z])", "' ", hw)  # Teachers'Day -> Teachers' Day
    # 扫描版省略号（brush • teeth / try •on / not..• at all / same .•as ... / half past •.）规范为 ...，不动文字层原有 ……（如 How old ...?……）
    hw = re.sub(r"[\s.]*[•·]*(?:[⋯]+|[•]{2,}|[•]\s*\.|\.\s*[•])[\s•·⋯.]*", " ... ", hw).strip()
    hw = re.sub(r"(?<=[A-Za-z])\s*[•]\s*(?=[A-Za-z])", " ... ", hw)
    hw = re.sub(r"\s*[•·]+$", "", hw).strip()
    hw = re.sub(r"^\.{2,3}\s*", "... ", hw)  # ..o'clock -> ... o'clock
    hw = re.sub(r"\s+\.{2,}\s*(?=[A-Za-z])", " ... ", hw).strip()
    hw = re.sub(r"(?<=[A-Za-z])\.{2,}(?=[A-Za-z])", " ... ", hw)  # put....on -> put ... on
    hw = hw.lstrip("*△▲▫#“•· ").rstrip(",;:“”\"").strip()
    hw = re.sub(r"\s+(?:n|v|vt|vi|w|aux|cux|modal|det|adj|adv|ad|adl|adji|acdj|aabv|prep|pron|conj|num|art|int|interj|abbr)\.(?:\s*&)?$", "", hw)  # well-being n. / ought to aux. / some det. / fast adl. &
    hw = re.sub(r"\s+(?:ad|adji|acdj|aabv|aux)$", "", hw)  # well-rounded ad -> well-rounded
    if re.fullmatch(r"[a-z]{3,}\.", hw) and dicts.known(hw[:-1]):
        hw = hw[:-1]  # theft. -> theft
    if ")" in hw and "(" not in hw:
        hw = hw.replace(")", "").strip()  # burned)：括号的另一半在别处
    hw = re.sub(r"(?<=[A-Za-z]{2})(?:\.{1,3}|⋯+)(?=[A-Za-z]{2})", " ... ", hw)  # compare.with -> compare ... with
    hw = re.sub(r"(?<=[a-z])\s+(?:_\.|[-—])\s*(?=[a-z])", " ... ", hw)  # impose _. on / take - for granted / deprive -of
    # 扫描版短语中间被认成单/双/四点的省略号（brush . teeth / do .homework / get ..in / put....on / drive. away）
    hw = re.sub(
        r"(?<!\bMr)(?<!\bMrs)(?<!\bMs)(?<!\bDr)(?<!\bSt)(?<!\bsb)(?<!\bsth)(?<!\b[A-Z])(?<=[a-z])\s*\.{1,4}\s+(?=[A-Za-z])"
        r"|(?<=[a-z])\s+\.{1,4}\s*(?=[A-Za-z])",
        " ... ",
        hw,
    )
    hw = re.sub(r"\s*⋯+\.?", " ...", hw).strip()  # 统一中线省略号 ⋯ -> ...
    # 单词尾部的点线引导符（shall ⋯⋯、old ⋯⋯、o'clock⋯⋯），单个实词不应带尾省略号
    m_dot = re.fullmatch(r"([A-Za-z][A-Za-z'-]*)\s*\.\.\.", hw)
    if m_dot and m_dot.group(1).lower() not in {"here", "there", "how", "what", "why", "when", "where"}:
        hw = m_dot.group(1)
    m = re.fullmatch(r"([a-z]{3,})(?:[A-Z]|['”\"](?!(?:s|t|re|ve|ll|d|m)\b))\S{3,}", hw)
    if m:
        hw = m.group(1)  # 粘上的音标：undergroundYAndegraund、decade'dekerd
    # 处理形如 (be) born / (at) first hand / (real) estate agent / (not) at all / (all) over again / (build) castles in the air 的括号词头：统一半角括号，不误拆进 note
    m_opt = re.match(r"^[（(](be|at|real|not|all|build|in|on|by|to|for|of|a|the|one's)[）)]\s*(.+)$", hw, re.I)
    if m_opt:
        return f"({m_opt.group(1)}) {m_opt.group(2).strip()}", ""
    if "(" in hw and ")" not in hw:  # 说明折到了下一行：show (、Thanksgiving (Thanksgiving
        hw, rest = hw.split("(", 1)
        return hw.strip(), rest.strip()
    # 剥离词头末尾多个并列说明括注（如 science fiction (informal sci–fi) (abbr. SF)），避免括注被朗读进单词
    m_multi = re.match(r"^(.+?)\s*((?:\((?:informal|abbr\.?|formal|also|esp\.?|US|UK|BrE|AmE|NAmE|=)[^()]*\)\s*){2,})$", hw, re.I)
    if m_multi:
        return m_multi.group(1).strip(), m_multi.group(2).strip()
    # 先拆等号缩写展开（如 hasn't (got) = has not (got) -> hasn't (got) / = has not (got)），仅在括号闭合时切分，绝不切断 photo (= photograph) 或 am (I'm = I am)
    m = re.match(r"^(.+?)\s*(=\s*.+)$", hw)
    if m and m.group(1).count("(") == m.group(1).count(")"):
        return m.group(1).strip(), m.group(2).strip()
    m = re.match(r"^(.+?)\s*\(([^()]*)\)$", hw)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return hw, ""


def clean_hw(hw):
    return split_note(hw)[0]


_LOANWORDS = {
    "pipa", "jiaozi", "tangyuan", "erhu", "zongzi", "baozi", "mantou", "wushu",
    "megadrought", "barreleye", "textspeak",
}


def repair_token(token):
    """连字（ft/fi/Th…）的字形有时没有文字映射，提取出来少一个字母：afer -> after，Tursday -> Thursday。

    词典里查不到时，枚举「任意位置补一个字母」，取最常用的候选；候选必须足够常用（COMMON_RANK），
    免得把课本里的生僻词（人名、音译词）改成别的常用词。改过的词都在 raw 里留底，QA 报告逐条列出。
    """
    if any(ord(c) > 127 for c in token) or token.lower() in _LOANWORDS or "'" in token:
        return token
    # 极生僻词且恰好缺 tt/ff 连字（如人教九全 ArnoPro 缺 tt 连字 coton -> cotton），仅对小写词触发
    if dicts.known(token):
        if token.islower() and dicts.rank(token) > 20000:
            for ch in ("t", "f"):
                for i in range(1, len(token)):
                    if token[i] == ch:
                        cand = token[:i] + ch + token[i:]
                        if dicts.rank(cand) < 5000:
                            return cand
        return token
    if dicts.proper_noun(token):
        return token
    # 先尝试单字母连字漏字补全（atention -> attention、Tursday -> Thursday），再尝试分词，避免 atention 被误拆成 a tent i on
    max_rank = 3000 if token[:1].isupper() else dicts.COMMON_RANK
    best, best_rank = token, max_rank
    for i in range(len(token) + 1):
        for ch in LETTERS:
            candidate = token[:i] + ch + token[i:]
            r = dicts.rank(candidate)
            if r < best_rank:
                best, best_rank = candidate, r
    if best != token:
        return best
    if not token[:1].isupper():
        split = dicts.segment(token)
        if split:
            return split
    return token


def repair(hw):
    if dicts.known(hw):
        return hw
    # 合并 PDF 字距拆分出的单字母碎片单词（如 a tent i on -> attention）
    if " " in hw and re.fullmatch(r"[A-Za-z ]+", hw):
        toks = hw.split()
        if len(toks) >= 3 and sum(1 for t in toks if len(t) == 1) >= 2:
            joined = "".join(toks)
            if dicts.rank(joined.lower()) < 10000:
                return joined.lower()
    return re.sub(r"[A-Za-z'\u00C0-\u024F]+", lambda m: repair_token(m.group()), hw)


_OCR_DIGIT_CONFUSABLES = str.maketrans({"0": "o", "5": "s", "9": "g", "1": "l"})
_REAL_ALNUM_RE = re.compile(r"^(?:\d+(?:st|nd|rd|th|0s|D|G)|[A-Z]\d+|\d+[A-Z])$")
_OCR_TAIL_POS_PAGE_RE = re.compile(
    r"\s+(?:n|v|vt|vi|a|ad|adj|adv|add|prep|pron|iron|conj|con|num|art|int|interj|abbr)\.\s*\d{1,3}\b.*$"
)
_MIXED_BRANDS = {"iPhone", "iPad", "iPod", "eBay", "YouTube", "WeChat", "TikTok", "McDonald", "McDonalds", "PowerPoint"}


def _has_weird_ocr_case(token):
    """检测扫描版随机混入的词中/词尾大写（whO、couSIn、neW、musIC、SeaSon、unCle、banK、toyS）。"""
    if len(token) < 2 or token in _MIXED_BRANDS or token.islower() or token.isupper():
        return False
    if token[0].isupper() and token[1:].islower():
        return False  # 正常首字母大写
    if re.match(r"^(?:Mc|Mac)[A-Z][a-z]+$", token):
        return False
    return True


def repair_ocr_token(token):
    """扫描版 OCR 的错字：TOOK/COW 这类全大写的常用词改小写；随机大小写（whO/couSIn/SeaSon）还原；
    混入混淆数字（E99/FI0or/nCrOS5/t00）或粘连音标（judgeld3nd3）先试还原；
    查不到的词试一次编辑（替换、删除、插入一个字符），取最常用的候选（d0g -> dog、friena -> friend、wnat -> what）。"""
    if any(ord(c) > 127 for c in token):
        return token
    if token.lower() in {"sb", "sth", "oft"}:
        return token
    # 词尾粘上把 / 认成 l 的音标（judgeld3nd3 -> judge）
    m_ipa = re.fullmatch(r"([a-z]{3,})l([a-z0-9]{3,})", token)
    if m_ipa and re.search(r"\d", m_ipa.group(2)) and dicts.known(m_ipa.group(1)):
        return m_ipa.group(1)
    if re.search(r"\d", token) and re.search(r"[A-Za-z]", token):
        if _REAL_ALNUM_RE.match(token):
            return token
        de_digit = token.translate(_OCR_DIGIT_CONFUSABLES)
        if de_digit.isalpha() and dicts.rank(de_digit.lower()) < 5000:
            return de_digit.lower()
        if dicts.known(de_digit.lower()):
            return de_digit.lower()
        token = de_digit
    # I 开头被误识为大写 I 的小写常用词（Iate -> late）、H 误识 fl 连字（Hower -> flower）
    if re.fullmatch(r"I[a-z]{2,}", token) and dicts.rank(token.lower()) > 20000:
        cand_l = "l" + token[1:]
        if dicts.rank(cand_l) < 5000:
            return cand_l
    if re.fullmatch(r"H[a-z]{2,}", token) and dicts.rank(token.lower()) > 20000:
        cand_fl = "fl" + token[1:]
        if dicts.rank(cand_fl) < 5000:
            return cand_fl
    if token == "Isee":
        return "I see"
    if token.isupper() and (len(token) > 2 or token in CAPS_WORDS) and token not in {"II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII"}:
        low = token.lower()
        base_low = dicts.lemmas().get(low, "")
        if min(dicts.rank(low), dicts.rank(base_low) if base_low else dicts.UNRANKED) < 5000:
            return low
    lower = token.lower()
    if _has_weird_ocr_case(token) and dicts.known(lower):
        if token[0].isupper() and dicts.proper_noun(token.capitalize()) and not dicts.known(lower):
            return token.capitalize()
        return lower  # whO -> who, couSIn -> cousin, SeaSon -> season, psyChologist -> psychologist
    if not token[:1].isupper() and not dicts.known(token) and dicts.segment(token):
        return dicts.segment(token)
    base = dicts.lemmas().get(lower)
    own = min(dicts.rank(token), dicts.rank(base)) if base else dicts.rank(token)
    # 屈折形式（are/has/is）或 3 字母及以上真实已知词（wag/jot/oft/gable/fable/tusk/downy/memorisation；排除生僻误识 ana）不得被词频启发式覆盖
    if (dicts.known(token) and ((len(lower) >= 3 and lower != "ana") or own <= 10000 or own >= dicts.UNRANKED)) or dicts.proper_noun(token):
        return token
    # 认得但很生僻的词（ana）也可能是认错的常用词：候选要比它常用 20 倍以上才换
    best, best_rank = token, min(dicts.COMMON_RANK, own // 20) if dicts.known(token) else dicts.COMMON_RANK
    for i in range(len(lower) + 1):
        for ch in LETTERS:
            for cand in (lower[:i] + ch + lower[i + 1:], lower[:i] + ch + lower[i:]):
                r = dicts.rank(cand)
                if r < best_rank:
                    best, best_rank = cand, r
        if i < len(lower):
            cand = lower[:i] + lower[i + 1:]
            r = dicts.rank(cand)
            if r < best_rank:
                best, best_rank = cand, r
    return best


# OCR 里单独成行的词性（含常见 OCR 误识形态如 aabv/acdj/adji），不是词条
# PURE_OCR_POS 绝不可能是真实英文词条；AMBIGUOUS_OCR_POS（art/ad/add/act）仅在无释义或原词带句点/连接符时视为词性残片
PURE_OCR_POS = {
    "n", "v", "vt", "vi", "adj", "adv", "prep", "pron", "conj", "num", "int", "interj", "abbr", "pl",
    "ac", "aux", "vi&a", "vi &a", "aabv", "acdj", "acdji", "adji", "adli", "adi", "act-", "add. &", "act. &",
}
AMBIGUOUS_OCR_POS = {"art", "ad", "add", "act"}
OCR_POS = PURE_OCR_POS | AMBIGUOUS_OCR_POS
# 两个字母的全大写词只改这些常见虚词，其余当缩写（OK、TV、PE）
CAPS_WORDS = {"IS", "IT", "IN", "ON", "AT", "TO", "NO", "MY", "ME", "HE", "WE", "DO", "GO", "SO", "UP", "AM", "AN", "BE",
              "BY", "IF", "OF", "OR"}


def trim_ocr_hw(hw):
    """扫描版常把没认出斜杠的音标、词性+页码或孤立尾数粘在词头后面：beautiful rbju:tel add -> beautiful，
    grandparent n. 27 -> grandparent，firefighter 1,fare fate -> firefighter，which 1 -> which。"""
    hw = _OCR_TAIL_POS_PAGE_RE.sub("", hw).strip()
    # 词尾粘入把 / 认成 1 的音标或孤立数字（firefighter 1,fare fate / electronic 1Jektrontk / which 1 / station 41）
    hw = re.sub(r"\s+1[,\s][A-Za-z0-9,.'ˈ ]{3,}$", "", hw).strip()
    hw = re.sub(r"\s+\d{1,2}$", "", hw).strip()
    tokens = hw.split()
    if len(tokens) < 2 or dicts.known(hw) or " / " in hw:
        return hw
    for n in range(len(tokens) - 1, 0, -1):
        prefix = " ".join(tokens[:n])
        rest = tokens[n:]
        # 仅把词首重音符 'a 或非合法英文缩写的词中重音符（ls'rdgnali / li'valuer / bleu'kent）视作音标，绝不误判所有格/缩写撇号（People's / o'clock）
        def _is_ipa_tok(t):
            if re.search(r"[:；;ˈ/]|(?<![A-Za-z])'[A-Za-z]", t) or (re.search(r"\d", t) and re.search(r"[A-Za-z]", t)):
                return True
            if "'" in t and not dicts.known(t) and not re.search(r"(?:'s|'t|'m|'re|'ve|'ll|'d|o'clock)$", t, re.I):
                return True
            return False
        phonetic = any(_is_ipa_tok(t) for t in rest)
        # 紧跟着一个不认得的小写词（pfulil）；省略号、大写专名（Lake Titicaca）不算
        garbage = re.fullmatch(r"[a-z]{3,}", rest[0]) and not dicts.known(rest[0])
        if dicts.known(prefix) and (phonetic or garbage):
            return prefix
    return hw


def repair_ocr(hw):
    hw = trim_ocr_hw(hw)
    hw = re.sub(r"^90(?=\s+[a-z])", "go", hw)  # 扫描版 90 straight / 90 for a picnic -> go ...
    hw = re.sub(
        r"[A-Za-z0-9\u00C0-\u024F]+",
        lambda m: repair_ocr_token(m.group()) if re.search(r"[A-Za-z\u00C0-\u024F]", m.group()) else m.group(),
        hw,
    )
    # 扫描版占位词 sb / sb's / (sb.) 常被误识为 so / so's / (so.)（catch so's eye / let so down / on behalf of so / call (so.)back）
    hw = re.sub(r"\(so\.\)\s*", "(sb.) ", hw).strip()
    hw = re.sub(r"\bso's\b", "sb's", hw)
    hw = re.sub(r"\b(let|of|make|tell|ask|help|remind|warn|keep|stop|for)\s+so(?=\s+(?:down|up|out|in|off|away)\b|$)", r"\1 sb", hw)
    return hw


def classify(hw, senses):
    zh = " ".join(s["zh"] for s in senses)
    pos = " ".join(s["pos"] for s in senses).strip()
    if NAME_RE.search(zh) and (not pos and hw[:1].isupper()):
        return "name"
    if "abbr" in pos or ABBR_RE.match(hw) or (hw.endswith(".") and " " not in hw):
        return "abbr"  # NBA、p.m.、Ms.
    if re.search(r"[!?…]|\.\.\.", hw) or hw.endswith("."):
        return "phrase"
    tokens = re.sub(r"^the ", "", hw).split()
    if not pos and all(t[:1].isupper() for t in tokens):
        return "proper"  # 没有词性、每个词都大写的专名：Peru、the Andes、Machu Picchu（ID card 不算）
    if " " in hw:
        return "phrase"
    return "word"


# 没有字母序总表的书，按类型判断是否要求掌握
REQUIRED_KINDS = {"word", "phrase"}


def canonical_hw(hw, ocr=False):
    """OCR 并列词形（am/is、have/has）保留完整展示词头，同时沿用首词作为稳定 canonical ID 以兼容既有学习进度。"""
    return hw.split("/", 1)[0].strip() if ocr and "/" in hw else hw


def entry_id(hw, ocr=False):
    """词条原始词头 -> wordId（清洗、修复后），按单元表、总表、QA 都用它，保证两边对得上。"""
    fixed = (repair_ocr if ocr else repair)(clean_hw(hw))
    return make_id(canonical_hw(fixed, ocr))


def make_id(hw):
    """全局 wordId：小写、去掉句末标点、空格换成下划线。不同教材里的同一个词共用一份学习进度。

    How old ...?…… -> how_old，Mr. -> mr，p.m. -> p.m。
    全大写缩略词 IT（信息技术）与 US/U.S.（美国）独立编码为 it_abbr / us_abbr，避免同册与代词 it/us 共享进度和发音。
    """
    stripped = hw.strip()
    if stripped == "IT":
        return "it_abbr"
    if stripped in {"US", "U.S."}:
        return "us_abbr"
    wid = hw.lower().replace("…", "...")
    wid = re.sub(r"[\s!?.]+$", "", wid)
    return re.sub(r"\s+", "_", wid)


OTHERS_UNIT = "其他词汇"


def _inverted_article_id(hw, ocr=False):
    """总表常见倒置冠词（matter, the -> the_matter），用于补全去重。"""
    m = re.fullmatch(r"(.+?),\s*(the|a|an)", clean_hw(hw), re.I)
    if not m:
        return None
    return entry_id(f"{m.group(2)} {m.group(1)}", ocr)


def _ocr_entry_quality(hw, senses):
    """评估 OCR 词条拼写与中文释义的一致度，用于在同页同义重复条目间择优保留。"""
    zh_set = _zh_chars(senses)
    known = known_hw(hw) or _all_tokens_known(hw)
    if not known:
        return 0
    if not zh_set:
        return 1
    # 单字母或全大写非常用串扣分
    if len(hw) == 1:
        return 0
    dict_zh = _ecdict_zh_chars(hw)
    if dict_zh & zh_set:
        return 3
    if " " in hw and any(_ecdict_zh_chars(t) & zh_set for t in re.findall(r"[A-Za-z]+", hw)):
        return 2
    return 1


def _same_ref_same_gloss_idx(entries, ref, senses, cand_hw=""):
    """在单元已有词条中查找同 ref（页码/课次）、中文释义实质重合且拼写非完全无关的 OCR 重复条目下标。"""
    zh_set = _zh_chars(senses)
    if not ref or not zh_set:
        return -1
    a = re.sub(r"[^a-z]", "", clean_hw(cand_hw).lower())
    for i, u_e in enumerate(entries):
        if u_e.get("ref") != ref:
            continue
        u_zh = _zh_chars(u_e.get("senses", []))
        if not u_zh:
            continue
        inter = zh_set & u_zh
        if not inter:
            continue
        if len(inter) >= 2 or len(inter) / min(len(zh_set), len(u_zh)) >= 0.5:
            b = re.sub(r"[^a-z]", "", clean_hw(u_e.get("hw", "")).lower())
            if a and b and difflib.SequenceMatcher(None, a, b).ratio() < 0.25 and len(inter) < 2:
                continue
            return i
    return -1


def fill_from_index(units, index):
    """有的书按单元表只列一部分词（冀教只列四会词），字母序总表才全，而且每个词带课次号。
    按单元表里的词也带课次号时，用它们建「课次 -> 单元」的对应，把总表独有的词补进对应单元。
    没出现在按单元表里的课次号，归到比它小的最近一个课次所在的单元。
    总表里没有课次号的词（冀教的故事词，字体也不一样）放进最后的「其他词汇」，不要求掌握。
    """
    ref_unit = {}
    entries = [(ui, e) for ui, u in enumerate(units) for e in u["entries"]]
    for ui, e in entries:
        if e.get("ref", "").isdigit():
            ref_unit.setdefault(int(e["ref"]), ui)
    if not entries or len(ref_unit) < 3 or sum(1 for _, e in entries if e.get("ref")) < len(entries) / 2:
        return units
    have = {entry_id(e["hw"], e.get("ocr")) for _, e in entries}
    known_refs = sorted(ref_unit)
    units = [{**u, "entries": list(u["entries"])} for u in units]
    others = []
    for e in index:
        eid = entry_id(e["hw"], e.get("ocr"))
        alt = _inverted_article_id(e["hw"], e.get("ocr"))
        if eid in have or (alt and alt in have):
            continue
        if not e.get("ref", "").isdigit():
            others.append({**e, "fromIndex": True, "star": True})
            have.add(eid)
            continue
        ref = int(e["ref"])
        lower = [r for r in known_refs if r <= ref]
        ui = ref_unit[lower[-1] if lower else known_refs[0]]
        if e.get("ocr"):
            dup_i = _same_ref_same_gloss_idx(units[ui]["entries"], e["ref"], e.get("senses", []), e.get("hw", ""))
            if dup_i >= 0:
                u_e = units[ui]["entries"][dup_i]
                u_hw = repair_ocr(clean_hw(u_e["hw"]))
                i_hw = repair_ocr(clean_hw(e["hw"]))
                u_q = _ocr_entry_quality(u_hw, u_e.get("senses", []))
                i_q = _ocr_entry_quality(i_hw, e.get("senses", []))
                # 仅当原条词形无效（u_q <= 1）且总表更优时替换；若单元表已有效（u_q >= 2）而总表仅为 OCR 错字（i_q <= 1，如 beak/quit），跳过重复
                same_exact_zh = _zh_chars(u_e.get("senses", [])) == _zh_chars(e.get("senses", []))
                if u_q >= 2 and (same_exact_zh or i_q <= 1):
                    continue
                if same_exact_zh or u_q == 0:
                    if i_q > u_q:
                        units[ui]["entries"][dup_i] = {**e, "fromIndex": True, "_orig_hw": u_e["hw"]}
                        have.add(eid)
                    continue
                if i_q == 0:
                    continue
        units[ui]["entries"].append({**e, "fromIndex": True})
        have.add(eid)
    if others:
        units.append({"name": OTHERS_UNIT, "entries": others})
    return units


def units_from_index(index):
    """只有字母序总表的书：按每个词的单元号分单元（Unit 1、Unit 2……），没有单元号的放进「其他词汇」。"""
    by_ref = {}
    for e in index:
        ref = e.get("ref", "")
        key = int(ref) if ref.isdigit() else None
        by_ref.setdefault(key, []).append(e)
    units = [{"name": f"Unit {k}", "entries": by_ref[k]} for k in sorted(k for k in by_ref if k is not None)]
    if None in by_ref:
        units.append({"name": OTHERS_UNIT, "entries": [{**e, "star": True} for e in by_ref[None]]})
    return units


def known_hw(hw):
    if dicts.known(hw):
        return True
    parts = hw.split("/")
    return len(parts) > 1 and all(p and dicts.known(p) for p in parts)


def _zh_chars(senses):
    # 去掉常见语法标记（如「（过去式）」），避免不同过去式短语仅因共享「过去式」而被误判为同义
    raw = "".join(s.get("zh", "") for s in senses)
    raw = re.sub(r"[（(](?:过去式|过去分词|复数|单数|现在分词)[）)]", "", raw)
    return set(CJK_RE.findall(raw))


def _ecdict_zh_chars(hw):
    key = hw.lower()
    atlas = dicts.atlas_entries().get(key)
    parts = []
    if atlas:
        parts.extend(s.get("zh", "") for s in atlas.get("senses", []))
    ec = dicts.ecdict_common_zh().get(key)
    if ec:
        parts.append(ec)
    return set(CJK_RE.findall(" ".join(parts)))


def _all_tokens_known(hw):
    toks = re.findall(r"[A-Za-z]+", hw)
    return bool(toks) and all(dicts.known(t) or dicts.proper_noun(t) for t in toks)


_ATLAS_ZH_INDEX = None
OCR_FIXES_TSV = CONFIG / "ocr_fixes.tsv"
OCR_ERRATA_TSV = CONFIG / "ocr_errata.tsv"
IPA_FIXES_TSV = CONFIG / "ipa_fixes.tsv"
_PILOT_BOOKS = {"ps-pep-3a", "jh-pep-7a", "sh-wy-b1"}


@lru_cache(maxsize=None)
def load_ipa_fixes():
    """经原书印刷页逐条核对的 PDF 音标损坏校正表（如外研七下 GWIPA 矢量化/图元化音标），仅修 ipa 字段，不动词头/释义/指纹。"""
    if not IPA_FIXES_TSV.exists():
        return {}
    fixes = {}
    with open(IPA_FIXES_TSV, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            key = ((row.get("book") or "").strip(), (row.get("unit") or "").strip(), (row.get("id") or "").strip())
            ipa = (row.get("ipa") or "").strip()
            if key[0] and key[2] and ipa:
                fixes[key] = ipa
    return fixes


POS_FIXES_TSV = CONFIG / "pos_fixes.tsv"


@lru_cache(maxsize=None)
def load_pos_fixes():
    """经原书扫描页逐条核对的词性与分义校正表（book, unit, wordId, hw, oldSense, pos, zh, refpage）。
    多义以 || 分隔，单义并列词性保留 n. & v.；绝不触碰原三册，也不改学习 ID。"""
    if not POS_FIXES_TSV.exists():
        return {}
    by_key = {}
    with open(POS_FIXES_TSV, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            book = (row.get("book") or "").strip()
            if not book or book.startswith("#") or book in _PILOT_BOOKS:
                continue
            unit = (row.get("unit") or "").strip()
            wid = (row.get("wordId") or "").strip()
            hw = (row.get("hw") or "").strip()
            pos_raw = (row.get("pos") or "").strip()
            zh_raw = (row.get("zh") or "").strip()
            if not (unit and wid and zh_raw):
                continue
            pos_parts = [p.strip() for p in pos_raw.split("||")] if "||" in zh_raw or "||" in pos_raw else [pos_raw]
            zh_parts = [z.strip() for z in zh_raw.split("||")] if "||" in zh_raw else [zh_raw]
            if len(pos_parts) < len(zh_parts):
                pos_parts += [""] * (len(zh_parts) - len(pos_parts))
            senses = [{"pos": p, "zh": z} for p, z in zip(pos_parts, zh_parts) if z]
            if senses:
                by_key[(book, unit, wid, hw.lower())] = senses
    return by_key


def _clean_ipa(book_id, unit_name, wid, raw_ipa):
    fixed = load_ipa_fixes().get((book_id, unit_name, wid))
    if fixed is not None:
        return fixed
    if not raw_ipa:
        return ""
    s = raw_ipa.replace("\xa0", " ").replace("；", "; ").strip()
    # 剥离译林等教材音标尾部残缺变体括注（如 /bɪˈheɪvjə(r)/ (AmE/、/ˈænəlaɪz/ /(AmEanalyze)/、/ˈbækwədz/ (/）
    s = re.sub(r"\s*/?\s*\(\s*(?:AmE|BrE|NAmE)[^)]*\)?\s*/?\s*$", "", s).strip()
    s = re.sub(r"\s*\(\s*/?\s*$", "", s).strip()
    # 规范 NAmE / BrE / also 与后随音标之间的缺失空格，保留全部真实英美变体
    s = re.sub(r"\b(NAmE|BrE|AmE|also)(?=[^\s;),/])", r"\1 ", s)
    s = re.sub(r"\s+;", ";", s)
    s = re.sub(r";(?=\S)", "; ", s)
    s = re.sub(r"/\s+", "/", s)
    s = re.sub(r"\s+/", "/", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    # 过滤完全不含任何音标字母的残片（如 sh-pep-x2 junk food 括注误入的 /(/）
    if not re.search(r"[a-zæɑɒɔəɜɛɪʊʌʃʒθðŋɡ]", s):
        return ""
    if s.startswith("/") and s.count("/") == 1:
        s += "/"
    return s


@lru_cache(maxsize=None)
def load_ocr_errata():
    """经原书印刷页逐条核对的结构勘误表（split_unit / merge_next / move_unit / insert_after），仅处理极少数 OCR 漏行或无标题分节，每行标注页码依据。"""
    if not OCR_ERRATA_TSV.exists():
        return {}
    by_book = {}
    with open(OCR_ERRATA_TSV, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            book = (row.get("book") or "").strip()
            action = (row.get("action") or "").strip()
            if not book or not action:
                continue
            by_book.setdefault(book, []).append({
                "action": action,
                "unit": (row.get("unit") or "").strip(),
                "target": (row.get("target") or "").strip(),
                "hw": (row.get("hw") or "").strip(),
                "pos": (row.get("pos") or "").strip(),
                "zh": (row.get("zh") or "").strip(),
            })
    return by_book


def _apply_structural_errata(book_id, units, index_senses, index_raw_map, unit_starred_ids=frozenset()):
    rules = load_ocr_errata().get(book_id)
    if not rules:
        return units
    units = [{"name": u["name"], "words": list(u["words"])} for u in units]

    def find_unit(name):
        return next((u for u in units if u["name"] == name), None)

    for r in rules:
        act = r["action"]
        if act == "split_unit":
            # 把 unit 内从 target（word id）开始的词条切出为新单元 r["hw"]，紧接原单元之后
            u = find_unit(r["unit"])
            if not u:
                continue
            idx = next((i for i, w in enumerate(u["words"]) if w["id"] == r["target"]), None)
            if idx is not None and not find_unit(r["hw"]):
                moved = u["words"][idx:]
                u["words"] = u["words"][:idx]
                pos = units.index(u) + 1
                units.insert(pos, {"name": r["hw"], "words": moved})
        elif act == "merge_next":
            # 合并 OCR 拆成两行的专名（如 Martin Luther + King -> Martin Luther King）
            u = find_unit(r["unit"])
            if not u:
                continue
            idx = next((i for i, w in enumerate(u["words"]) if w["id"] == r["target"]), None)
            if idx is not None and idx + 1 < len(u["words"]):
                w1, w2 = u["words"][idx], u["words"][idx + 1]
                senses = w1["senses"] or w2["senses"]
                if r["zh"]:
                    senses = [{"pos": r["pos"], "zh": r["zh"]}]
                merged = {
                    **w1,
                    "id": make_id(r["hw"]),
                    "hw": r["hw"],
                    "senses": senses,
                    "kind": classify(r["hw"], senses),
                }
                u["words"][idx : idx + 2] = [merged]
        elif act == "move_unit":
            # 把已在其他词汇/错位位置的词条归位到原书单元（并按 target 锚点排好位置）
            dst = find_unit(r["unit"])
            if dst is None:
                dst = {"name": r["unit"], "words": []}
                # 插在 其他词汇 之前
                others_i = next((i for i, u in enumerate(units) if u["name"] == OTHERS_UNIT), len(units))
                units.insert(others_i, dst)
            wid = make_id(r["hw"])
            found_w = None
            from_others = False
            for u in units:
                for i, w in enumerate(u["words"]):
                    if w["id"] == wid:
                        found_w = u["words"].pop(i)
                        from_others = (u["name"] == OTHERS_UNIT)
                        break
                if found_w:
                    break
            if found_w is None:
                # 若不在现有单元中，优先从同书总表取原释义
                senses = index_senses.get(wid) or ([{"pos": r["pos"], "zh": r["zh"]}] if r["zh"] else [])
                found_w = {
                    "id": wid,
                    "hw": r["hw"],
                    "ipa": "",
                    "senses": senses,
                    "kind": classify(r["hw"], senses),
                    "core": False,
                    "req": wid not in unit_starred_ids and r["unit"] not in {"Places", "Places and Names", "Proper names"},
                }
            else:
                if r["unit"] in {"Places", "Places and Names", "Proper names"}:
                    found_w = {**found_w, "req": False}
                elif from_others and (found_w["kind"] in REQUIRED_KINDS or found_w["hw"] == "I") and wid not in unit_starred_ids:
                    found_w = {**found_w, "req": True}
                if r["zh"] and not any(s.get("zh") for s in found_w["senses"]):
                    found_w = {**found_w, "senses": [{"pos": r["pos"], "zh": r["zh"]}]}
            if r["target"] == "__START__":
                dst["words"].insert(0, found_w)
            elif r["target"]:
                ai = next((i for i, w in enumerate(dst["words"]) if w["id"] == r["target"]), None)
                if ai is not None:
                    dst["words"].insert(ai + 1, found_w)
                else:
                    dst["words"].append(found_w)
            else:
                dst["words"].append(found_w)
        elif act == "insert_after":
            dst = find_unit(r["unit"])
            if not dst:
                continue
            raw_hw = r["hw"]
            explicit_star = raw_hw.startswith("*")
            clean_r_hw = raw_hw.lstrip("*").strip()
            wid = make_id(clean_r_hw)
            if any(w["id"] == wid for w in dst["words"]):
                continue
            senses = ([{"pos": r["pos"], "zh": r["zh"]}] if r["zh"] else []) or index_senses.get(wid, [])
            item = {
                "id": wid,
                "hw": clean_r_hw,
                "ipa": "",
                "senses": senses,
                "kind": classify(clean_r_hw, senses),
                "core": False,
                "req": (not explicit_star) and wid not in unit_starred_ids and r["unit"] not in {"Places", "Places and Names", "Proper names"},
            }
            if r["target"] == "__START__":
                dst["words"].insert(0, item)
            elif r["target"]:
                ai = next((i for i, w in enumerate(dst["words"]) if w["id"] == r["target"]), None)
                if ai is not None:
                    dst["words"].insert(ai + 1, item)
                else:
                    dst["words"].append(item)
            else:
                dst["words"].append(item)
    return [u for u in units if u["words"] or u["name"] != OTHERS_UNIT]


@lru_cache(maxsize=None)
def load_ocr_fixes():
    """经原书印刷页人工肉眼核对的扫描版双表同错限定校正表（按 book + raw_hw + 中文片段精确限定，100% 可追溯与确定）。"""
    if not OCR_FIXES_TSV.exists():
        return {}
    fixes = {}
    with open(OCR_FIXES_TSV, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            book = (row.get("book") or "").strip()
            raw_hw = (row.get("raw_hw") or "").strip()
            fixed_hw = (row.get("fixed_hw") or "").strip()
            if not book or not raw_hw or not fixed_hw:
                continue
            fixes.setdefault((book, raw_hw.lower()), []).append({
                "unit": (row.get("unit") or "").strip(),
                "zh_contains": (row.get("zh_contains") or "").strip(),
                "fixed_hw": fixed_hw,
                "fixed_zh": (row.get("fixed_zh") or "").strip(),
            })
    return fixes


def _apply_ocr_fix(book_id, unit_name, hw, senses):
    rules = load_ocr_fixes().get((book_id, hw.lower()))
    if not rules:
        return hw, senses, False
    zh_all = " ".join(s.get("zh", "") for s in senses)
    for r in rules:
        if r["unit"] and r["unit"].replace(" ", "").lower() != unit_name.replace(" ", "").lower():
            continue
        if r["zh_contains"] and r["zh_contains"] not in zh_all:
            continue
        if r["fixed_zh"]:
            if " || " in r["fixed_zh"] or re.match(r"^(?:n|v|vt|vi|adj|adv|prep|pron|conj|int|interj|num|art|abbr|det)\.\s+", r["fixed_zh"]):
                new_senses = []
                for part in r["fixed_zh"].split(" || "):
                    part = part.strip()
                    m_p = re.match(r"^((?:n|v|vt|vi|adj|adv|prep|pron|conj|int|interj|num|art|abbr|det)\.(?:\s*&\s*(?:n|v|vt|vi|adj|adv|prep|pron|conj|int|interj)\.)?)\s+(.*)$", part)
                    if m_p:
                        new_senses.append({"pos": m_p.group(1), "zh": m_p.group(2).strip()})
                    elif part:
                        new_senses.append({"pos": senses[0]["pos"] if senses else "", "zh": part})
            else:
                pos = senses[0]["pos"] if senses else ""
                new_senses = [{"pos": pos, "zh": r["fixed_zh"]}]
        else:
            new_senses = senses
        return r["fixed_hw"], new_senses, True
    return hw, senses, False


def _atlas_zh_table():
    global _ATLAS_ZH_INDEX
    if _ATLAS_ZH_INDEX is None:
        table = []
        for k in sorted(dicts.atlas_entries()):
            entry = dicts.atlas_entries()[k]
            zh_str = " ".join(s.get("zh", "") for s in entry.get("senses", []))
            zh_set = set(CJK_RE.findall(zh_str))
            if zh_set:
                table.append((k, entry["w"], zh_set, zh_str))
        _ATLAS_ZH_INDEX = table
    return _ATLAS_ZH_INDEX


def _semantic_ocr_repair(fixed, senses):
    """仅对词典完全不认得的 OCR 未知单词（not known_hw），结合教材中文释义在词光核心词库中做确定性核对；
    绝不启发式改写任何合法英文词（避免把 face-to-face / give out / either 等真词修坏）。"""
    if known_hw(fixed) or " " in fixed or "/" in fixed or len(fixed) < 2 or len(fixed) > 16:
        return fixed
    zh_str = "".join(s.get("zh", "") for s in senses)
    zh_set = set(CJK_RE.findall(zh_str))
    if len(zh_set) < 2 or NAME_RE.search(zh_str):
        return fixed
    a = fixed.lower()
    best, best_key = None, (0.0, "")
    for k, w, azh, azh_str in _atlas_zh_table():
        if abs(len(k) - len(a)) > 3:
            continue
        inter = zh_set & azh
        if len(inter) < 2:
            continue
        zh_ratio = len(inter) / min(len(zh_set), len(azh))
        if zh_ratio < 0.65:
            continue
        sim = difflib.SequenceMatcher(None, a, k).ratio()
        exact_phrase = any(seg in azh_str for seg in re.findall(r"[\u4e00-\u9fff]{2,}", zh_str))
        min_sim = 0.33 if (exact_phrase and len(k) <= 4) else 0.55
        if sim < min_sim:
            continue
        score = round(zh_ratio + sim + (0.2 if exact_phrase else 0.0), 6)
        key = (score, w)
        if key > best_key:
            best_key = key
            best = w
    if best and best_key[0] >= 1.22:
        return best
    return fixed


def _align_ocr_with_index(fixed, senses, index_entries, unit_ids, index_ids):
    """扫描版单元词表 OCR 错字与本册字母序总表按中文释义 + 拼写相似度确定性核对。
    绝不覆盖词典释义已与本条中文吻合的真词；仅采纳本册总表中真实存在的词头，原串记入 raw 备查。"""
    wid = make_id(canonical_hw(fixed, True))
    if wid in index_ids or not index_entries:
        return fixed, None
    zh_set = _zh_chars(senses)
    if not zh_set:
        return fixed, None
    if known_hw(fixed):
        own_dict_zh = _ecdict_zh_chars(fixed)
        if own_dict_zh and (own_dict_zh & zh_set):
            return fixed, None
    # 合法多词短语/首字母大写专名（space flight / in one's opinion / in conclusion / Tian'anmen Square / do ... homework / (be) full of）不因总表 OCR 噪声被改坏
    if " " in fixed and (
        _all_tokens_known(fixed)
        or all(t[:1].isupper() or t.lower() in {"of", "the", "and", "in", "on", "to"} for t in fixed.split())
    ):
        tok_zh = set()
        for t in re.findall(r"[A-Za-z]+", fixed):
            if len(t) >= 3:
                tok_zh |= _ecdict_zh_chars(t)
        if (tok_zh & zh_set) or all(t[:1].isupper() or t.lower() in {"of", "the", "and"} for t in fixed.split()):
            # 仅当短语首词不是明显错词（如 side a bike / our right）或总表未提供更匹配短语时才提前保留
            first_tok = re.findall(r"[A-Za-z]+", fixed)[0]
            if len(first_tok) >= 3 and (_ecdict_zh_chars(first_tok) & zh_set or first_tok[0].isupper()):
                return fixed, None
    a = fixed.lower()
    a_nospace = re.sub(r"[^a-z]", "", a)
    best = None
    best_key = (0.0, "")
    for idx_wid, idx_hw, idx_zh, idx_senses in sorted(index_entries, key=lambda item: (item[0], item[1])):
        if not idx_zh or re.match(r"^(?:U\d+|UG)\s+", idx_hw):
            continue
        if len(fixed) >= 5 and idx_hw.lower() in a and len(idx_hw) < len(fixed):
            continue  # 不把更长的合法英文词（triathlete）回退成总表缺前缀的短词（athlete）
        inter = zh_set & idx_zh
        if not inter:
            continue
        zh_ratio = len(inter) / min(len(zh_set), len(idx_zh))
        if (len(inter) < 2 and zh_ratio < 0.8) or (zh_ratio < 0.5 and len(inter) < 2):
            continue
        if not (_all_tokens_known(idx_hw) or known_hw(idx_hw)):
            continue
        b = idx_hw.lower()
        b_nospace = re.sub(r"[^a-z]", "", b)
        sim = max(
            difflib.SequenceMatcher(None, a, b).ratio(),
            difflib.SequenceMatcher(None, a_nospace, b_nospace).ratio(),
        )
        missing_in_units = idx_wid not in unit_ids
        # 若原词已是全部词形合法的短语（如 a lot of / went to school），绝不因总表 OCR 漏冠词/漏词被改短，且要求极高相似度
        if " " in fixed and _all_tokens_known(fixed):
            if b in a or (a.startswith(("a ", "an ", "the ")) and not b.startswith(("a ", "an ", "the "))):
                continue
            min_sim = 0.72
        else:
            min_sim = 0.25 if (missing_in_units and zh_ratio >= 0.75) else 0.48
        if sim < min_sim:
            continue
        dict_bonus = 0.25 if (_ecdict_zh_chars(idx_hw) & zh_set) else 0.0
        miss_bonus = 0.20 if missing_in_units else 0.0
        score = round(zh_ratio + sim + dict_bonus + miss_bonus, 6)
        key = (score, idx_hw)
        if key > best_key:
            best_key = key
            best = (idx_hw, idx_senses)
    if best and best_key[0] >= 1.25:
        return best[0], best[1]
    return fixed, None


def normalize_book(extracted):
    """req：是否要求掌握。书后有字母序总表时以总表为准（总表不收的专名、缩写不要求），否则按 kind 判断。"""
    units, warnings = [], list(extracted.get("warnings", []))
    # 总表里带 △/* 的是不要求掌握的词（专名、超纲词），不算
    index = extracted.get("index", [])
    if not extracted.get("indexOnly") and len(index) < sum(len(u["entries"]) for u in extracted["units"]) * 0.15:
        index = []  # 太短的「总表」不是词汇表（沪教高中书后是 12 个语法术语），不用它判断是否要求掌握
    extracted = {**extracted, "index": index}
    index_ids = {entry_id(e["hw"], e.get("ocr")) for e in index if not e.get("star")}
    for e in index:
        if not e.get("star"):
            alt_id = _inverted_article_id(e["hw"], e.get("ocr"))
            if alt_id:
                index_ids.add(alt_id)
    index_compact_ids = {
        re.sub(r"[^a-z0-9]", "", cand)
        for e in index if not e.get("star")
        for cand in (entry_id(e["hw"], e.get("ocr")), make_id(clean_hw(e["hw"])))
        if len(re.sub(r"[^a-z0-9]", "", cand)) >= 4
    }
    starred_index_ids = {entry_id(e["hw"], e.get("ocr")) for e in index if e.get("star")}
    all_index_ids = {entry_id(e["hw"], e.get("ocr")) for e in index}
    index_senses = {}
    index_align_entries = []
    if extracted.get("ocr"):
        for e in index:
            senses = [{**s, "zh": s["zh"].replace("：", "；")} for s in e["senses"]]
            if not garbled(senses):
                cleaned = [{**s, "zh": strip_english_definition(s["zh"])} for s in senses if CJK_RE.search(s["zh"])]
                idx_hw = repair_ocr(clean_hw(e["hw"]))
                idx_wid = make_id(canonical_hw(idx_hw, True))
                if cleaned:
                    index_senses.setdefault(idx_wid, cleaned)
                    index_align_entries.append((idx_wid, idx_hw, _zh_chars(cleaned), cleaned))
    raw_units = extracted["units"]
    if extracted.get("indexOnly"):
        raw_units = units_from_index(extracted.get("index", []))
    # 先对原单元表应用经原书印刷页逐条核验的限定校正（避免 Tshint 等在 pre_aligned 阶段被误改）
    fixed_raw_units = []
    for u in raw_units:
        entries = []
        for e in u["entries"]:
            hw0, _ = split_note(e["hw"])
            f_hw, f_senses, _ = _apply_ocr_fix(extracted["id"], u["name"], hw0, e.get("senses", []))
            if f_hw == "__DROP__":
                warnings.append(f"{u['name']}: 按纸面核验丢弃 OCR 杂条 {hw0!r}")
                continue
            if f_hw != hw0 or f_senses is not e.get("senses", []):
                e = {**e, "hw": f_hw, "senses": f_senses, "_orig_hw": hw0}
            entries.append(e)
        fixed_raw_units.append({**u, "entries": entries})
    raw_units = fixed_raw_units
    # 先在 fill_from_index 之前记录单元表已有 ID，确保把 beaK/plame 纠回 bear/plane 后不再从总表重复补录
    orig_unit_ids = {entry_id(e["hw"], e.get("ocr")) for u in raw_units for e in u["entries"]}
    if extracted.get("ocr") and index_align_entries and not extracted.get("indexOnly"):
        pre_aligned = []
        for u in raw_units:
            new_entries = []
            for e in u["entries"]:
                if e.get("ocr"):
                    hw0, _ = split_note(e["hw"])
                    fixed0 = repair_ocr(hw0)
                    s0 = [{**s, "zh": strip_english_definition(s["zh"].replace("：", "；"))} for s in e["senses"] if CJK_RE.search(s["zh"])]
                    if s0 and not garbled(s0):
                        ahw, asenses = _align_ocr_with_index(fixed0, s0, index_align_entries, orig_unit_ids, all_index_ids)
                        if ahw != fixed0:
                            e = {**e, "hw": ahw, "_orig_hw": hw0}
                            if asenses and any(re.search(r"\b\d{1,3}\b", s["zh"]) for s in s0):
                                e = {**e, "senses": asenses}
                new_entries.append(e)
            pre_aligned.append({**u, "entries": new_entries})
        raw_units = pre_aligned
    filled_units = fill_from_index(raw_units, extracted.get("index", []))
    raw_unit_ids = {entry_id(e["hw"], e.get("ocr")) for u in filled_units for e in u["entries"]}
    for unit in filled_units:
        seen = set()
        words = []
        for e in unit["entries"]:
            hw, note = split_note(e["hw"])
            fixed = (repair_ocr if e.get("ocr") else repair)(hw)
            if e.get("ocr"):  # OCR 常把释义里的分号认成冒号
                e = {**e, "senses": [{**s, "zh": s["zh"].replace("：", "；")} for s in e["senses"]]}
            if extracted["id"] not in _PILOT_BOOKS:
                # 1) 剥离译林小学等书末词条自带的脚注编号 ( Ⅱ )，防止被 garbled() 整条误判为乱码
                raw_senses = [
                    {**s, "zh": re.sub(r"\s*[（(]\s*[ⅠⅡⅢⅣⅤ]+\s*[）)]\s*$", "", s["zh"]).strip()}
                    for s in e["senses"]
                ]
                # 2) 若原词头以未闭合 ( / （ 结尾（如 much ( / on earth ( / movie theater ( / Paralympic Games ( / science fiction (），
                #    且首条释义先出现闭合 ) / ） 而无前置开括号，则把开括号（以及被误当成 pos 的 abbr.）还给释义开头
                raw_hw_tail = e["hw"].rstrip()
                if raw_hw_tail.endswith(("(", "（")) and raw_senses:
                    z0 = raw_senses[0]["zh"]
                    p0 = raw_senses[0]["pos"].strip()
                    c_pos = min([p for p in (z0.find(")"), z0.find("）")) if p >= 0], default=-1)
                    o_pos = min([p for p in (z0.find("("), z0.find("（")) if p >= 0], default=-1)
                    if c_pos >= 0 and (o_pos < 0 or c_pos < o_pos):
                        open_br = "（" if z0[c_pos] == "）" else "("
                        if p0 in {"abbr.", "abbr", "pl.", "pl"}:
                            raw_senses[0] = {"pos": "", "zh": f"{open_br}{p0} {z0}"}
                        else:
                            raw_senses[0] = {**raw_senses[0], "zh": open_br + z0}
                # 3) 合并被 extract 按 pl./abbr./adj. 拆断的括号复数/缩写说明（如 n. ( + pl. shelves) 架子 -> n. (pl. shelves) 架子，
                #    以及 Aborigine (Aboriginal /.../ + adj. ) -> (Aboriginal /.../ adj.)）
                if len(raw_senses) >= 2:
                    merged_s = []
                    si = 0
                    while si < len(raw_senses):
                        cur = raw_senses[si]
                        if si + 1 < len(raw_senses):
                            nxt = raw_senses[si + 1]
                            cur_z = cur["zh"].strip()
                            nxt_p = nxt["pos"].strip()
                            nxt_z = nxt["zh"].strip()
                            unclosed_open = (cur_z.count("(") + cur_z.count("（")) > (cur_z.count(")") + cur_z.count("）"))
                            if (cur_z.endswith(("(", "（")) or (unclosed_open and nxt_z.startswith((")", "）")))) and nxt_p in {"pl.", "pl", "abbr.", "abbr", "adj.", "n.", "v."}:
                                sep = "" if cur_z.endswith(("(", "（")) else " "
                                comb = f"{cur_z}{sep}{nxt_p} {nxt_z}"
                                comb = comb.replace("(pl .", "(pl.").replace("（pl .", "（pl.")
                                comb = re.sub(r"\s+([)）])", r"\1", comb)
                                merged_s.append({"pos": cur["pos"], "zh": comb})
                                si += 2
                                continue
                        merged_s.append(cur)
                        si += 1
                    raw_senses = merged_s
                e = {**e, "senses": raw_senses}
            bad_zh = garbled(e["senses"], allow_ipa=(extracted["id"] not in _PILOT_BOOKS))  # 先判断乱码，再筛：乱码释义里也没有汉字
            # 课本释义应当有中文；只有英文的是英英释义（沪教高中），丢掉，用词典释义
            smart_p = extracted["id"] not in _PILOT_BOOKS
            senses = [{**s, "zh": strip_english_definition(s["zh"], smart_paren=smart_p)} for s in e["senses"]
                      if CJK_RE.search(s["zh"]) or not s["zh"]]
            if e.get("ocr") and index_align_entries and not bad_zh:
                aligned_hw, aligned_senses = _align_ocr_with_index(fixed, senses, index_align_entries, raw_unit_ids, all_index_ids)
                if aligned_hw != fixed:
                    fixed = aligned_hw
                    # 若原条中文因跨行/水印混入多条（如 arm 手臂 51 腿 头发），用同书总表干净释义替换
                    if aligned_senses and any(re.search(r"\b\d{1,3}\b", s["zh"]) for s in senses):
                        senses = aligned_senses
            # 先应用经原书印刷页逐条肉眼核验的限定校正（按 book + 原值 + 中文片段精确匹配），避免被启发式误改成近形词（如 Tshint->shirt、triathlete->athlete）
            fixed_checked, senses, fix_matched = _apply_ocr_fix(extracted["id"], unit["name"], fixed, senses)
            if fixed_checked == "__DROP__":
                warnings.append(f"{unit['name']}: 按纸面核验丢弃 OCR 杂条 {fixed!r}")
                continue
            zh_explicitly_fixed = False
            if fix_matched:
                if fixed_checked != fixed:
                    # 词头更名后（如 Beatrice lira -> Beatrice Biira、magic -> tragic）允许链式命中同册同单元的中文校正行
                    fixed_checked2, senses2, fix_matched2 = _apply_ocr_fix(extracted["id"], unit["name"], fixed_checked, senses)
                    if fix_matched2 and fixed_checked2 == "__DROP__":
                        warnings.append(f"{unit['name']}: 按纸面核验丢弃 OCR 杂条 {fixed_checked!r}")
                        continue
                    if fix_matched2:
                        fixed_checked, senses = fixed_checked2, senses2
                fixed = fixed_checked
                zh_explicitly_fixed = bool(senses)
                if bad_zh and extracted["id"] not in _PILOT_BOOKS and not garbled(senses, allow_ipa=True):
                    bad_zh = False
            elif e.get("ocr") and not bad_zh and senses:
                cur_wid = make_id(canonical_hw(fixed, True))
                if not all_index_ids or cur_wid not in all_index_ids:
                    sem = _semantic_ocr_repair(fixed, senses)
                    if sem != fixed:
                        fixed = sem
            # 统一清理非原三册词头尾部被中文释义/标点粘连的 …… / … 与释义中残留的出版社页眉/附注/错识词性（绝不触碰原三册既有释义指纹）
            if extracted["id"] not in _PILOT_BOOKS:
                if fixed.endswith(("……", "…")):
                    m_trail_ell = re.match(r"^(.+?)(?:……|…)+$", fixed)
                    if m_trail_ell:
                        cand_hw = m_trail_ell.group(1).strip()
                        if cand_hw.endswith("?") or re.fullmatch(r"[A-Za-z][A-Za-z'-]*", cand_hw) or cand_hw.lower() in {"and so on", "... years old"}:
                            fixed = cand_hw
                            if senses and re.match(r"^(?:的|点钟|岁|以前|之后|呢|怎么样)", senses[0]["zh"]):
                                senses = [{**senses[0], "zh": "……" + senses[0]["zh"]}, *senses[1:]]
                cleaned_senses = []
                for s in senses:
                    p = s["pos"]
                    z = s["zh"]
                    z = re.sub(r"\s*Proper\s+nouns\s*说明[；;：:]?\s*专有名词表包括.*$", "", z, flags=re.I).strip()
                    # 沪教高中等英英释义残余短前缀（taste / finally / something / get thriled / /ipa/ number 1,000,000）与漏开括号
                    if e.get("ocr"):
                        z = re.sub(r"^/[^/\u4e00-\u9fff]{1,24}/\s*(?:number\s+[\d,]+\s*)?(?=[（(《]?[\u4e00-\u9fff])", "", z).strip()
                        z = re.sub(r"^(?:taste|finally|something|get\s+thril+ed)\s+(?=[（(《]?[\u4e00-\u9fff])", "", z, flags=re.I).strip()
                        z = re.sub(r"^[A-Z][a-z]{3,}&(?=[\u4e00-\u9fff])", "《", z).strip()
                        # 扫描版中夹在中文/词性之间的孤立页码与行尾孤立页码（不动“13至19岁”“20世纪”“500米”等正文数字）
                        z = re.sub(
                            r"(?<=[\u4e00-\u9fff；;，,。！!）)])\s*\d{1,3}\s+(?=[\u4e00-\u9fff（(]|(?:n|v|vt|vi|V|Y|adj|adv|adk|aadj|prep|pron|conj|cong|det|num|int|excl)\b)",
                            "",
                            z,
                        )
                        z = re.sub(r"(?<=[\u4e00-\u9fff…）)])[\s~、；;,]+(?:1\s+)?\d{1,3}\s*$", "", z).strip()
                        # 北师高中扫描版词条末尾 （页码） 后常粘入下一漏行词条的残留中文/音标（保留 （页码） 后紧跟合法词性的多义项）
                        if extracted["id"].startswith("sh-bsd-"):
                            z = re.sub(r"\s*[（(]\s*\d{1,3}\s*[）)]\s+(?=(?:n|v|vt|vi|adj|adv|prep|pron|conj)\.)", " ", z)
                            z = re.sub(r"\s*[（(]\s*\d{1,3}\s*[）)]\s*.*$", "", z).strip()
                            z = re.sub(r"\s*[（(]?\s*\d{0,2}[①-⑳](?:\s*[）)]|\s*[（(]\s*\d{1,3})*\s*$", "", z).strip()
                            z = re.sub(r"^（\d{1,3}\s+(?=(?:adj|adv|n|v)\.)", "", z).strip()
                        # 扫描版省略号噪点统一为 ……
                        z = re.sub(r"(?:[•·⋯…]{2,}|[•·]\s*[⋯…]+|[⋯…]+\s*[•·])", "……", z)
                        if "）" in z and "（" not in z and re.match(r"^[\u4e00-\u9fff0-9、，, ]{1,20}）", z):
                            z = "（" + z
                        # 扫描版释义开头错识/未分拆词性（exck./mum./adhv./congj./acbx/ad2/det./pron./Y.,n./v,n./w./7./l n./裸 v/n）
                        m_lead_ocr_pos = re.match(
                            r"^(?:(exck|excl)\.|(mum|num)\.|(adhv|adk|adv)\.|(congj|cong|conj)\.|(det|pron|prep|adj)\.(?:\s*[,，&]\s*(?:det|pron|prep|adj|adv|n|v)\.?)?|(acbx|ad2|ad)(?=\s*[\u4e00-\u9fff（(])|(?:[vVYw]\.?\s*[,，&]\s*n\.?)|(l\s+n\.|7\.|[vwVY]\.|n\.)|([vn])(?=\s*[\u4e00-\u9fff（(]))\s*(.*)$",
                            z,
                        )
                        if m_lead_ocr_pos and CJK_RE.search(m_lead_ocr_pos.group(9)):
                            raw_tok = z[: m_lead_ocr_pos.start(9)].strip().lower()
                            if not p:
                                if raw_tok.startswith(("exck", "excl")):
                                    p = "excl."
                                elif raw_tok.startswith(("mum", "num")):
                                    p = "num."
                                elif raw_tok.startswith(("det", "pron", "prep", "adj")):
                                    p = re.sub(r"\s+", " ", raw_tok.rstrip(",，"))
                                    if not p.endswith("."):
                                        p += "."
                                elif raw_tok.startswith(("adhv", "adk", "adv", "acbx", "ad2", "ad")):
                                    p = "adv."
                                elif raw_tok.startswith(("cong", "conj")):
                                    p = "conj."
                                elif "n" in raw_tok and any(c in raw_tok for c in ("v", "y", "w")):
                                    p = "v. & n."
                                elif raw_tok.startswith(("l n", "n")):
                                    p = "n."
                                elif raw_tok.startswith(("7", "v", "w", "y")):
                                    p = "v."
                            z = m_lead_ocr_pos.group(9).strip()
                    z = re.sub(r"\s*[（(]注：黑体词为义务教育英语课程标准.*$", "", z).strip()
                    z = re.sub(r"\s*说明[：:]\s*本词汇表音标根据《牛津高阶英汉双解词典》.*$", "", z).strip()
                    z = re.sub(r"\s*[;；]?\s*说明[：:]\s*本表收录各单元阅读文章和语篇练习.*$", "", z).strip()
                    z = re.sub(r"\s*[;；]?\s*(?:条在本教[科料])(?:书中首次出现时的页码。带\*号的单词.*)?$", "", z).strip()
                    z = re.sub(r"\s*[;；]?\s*书中首次出现时的页码。带\*号的单词.*$", "", z).strip()
                    z = re.sub(r"\s*(?:\(Project\)|Oxford)(?:为依据.*|/[ɪʊəiu/]+(?:\s*/[ɪʊəiu/]+)*)", "", z).strip()
                    z = re.sub(r"\s*明明omm\s*", " ", z).strip()
                    # 清理译林初中双栏叠加中文里的英美拼写尾巴（< 英>xxx > (32)= < 美>yyy > yyy -> 〈英〉xxx（=〈美〉yyy））与 [ 复］/复］
                    z = re.sub(
                        r"^[<＜〈]\s*([英美])\s*[>＞〉》]\s*(.+?)\s*(?:>\s*)?(?:[（(]\s*\d{1,3}\s*[）)]\s*)?=\s*[<＜〈]\s*([英美])\s*[>＞〉》]\s*([A-Za-z][A-Za-z \-']+?)(?:\s*>\s*\4)?\s*$",
                        r"〈\1〉\2（=〈\3〉\4）",
                        z,
                    )
                    z = re.sub(r"[<＜〈]\s*([英美口])\s*[>＞〉》]\s*", r"〈\1〉", z).strip()
                    z = re.sub(r"\s*[>＞]\s*$", "", z).strip()
                    z = re.sub(r"^(?:\[\s*)?复\s*[］\]]\s*", "[复]", z).strip()
                    z = re.sub(r"\s*\]\s*\d{0,3}\s*$", "", z).strip()
                    z = re.sub(r"^以\.\s*(?=[\u4e00-\u9fff])", "", z).strip()
                    # 译林初中 (well 的最高级）缺左括号时补齐
                    if "）" in z and "（" not in z and re.match(r"^(?:[A-Za-z/]+ ?的(?:比较级|最高级|过去式)|13\s*至)", z):
                        z = "（" + z
                    # 译林初中词性前缀（det. & pron. / linking v. / excl.）抽入 pos 并去掉行内页码 (26)
                    m_yl_pos = re.match(r"^(det\.\s*&\s*pron\.|linking\s+v\.|excl\.)\s*(?:[（(]\s*\d{1,3}\s*[）)]\s*)?(.*)$", z)
                    if m_yl_pos and CJK_RE.search(m_yl_pos.group(2)):
                        if not p:
                            p = re.sub(r"\s+", " ", m_yl_pos.group(1)).strip()
                        z = m_yl_pos.group(2).strip()
                    # 清理句末未闭合页码残片（如 当然；必定地，无疑地（26）
                    z = re.sub(r"\s*[（(]\s*\d{1,3}\s*$", "", z).strip()
                    z = re.sub(r"\s*(?:[（(]\s*\d{1,3}\s*[）)]\s*)?带\*号的词为《普通高中英语课程标准.*$", "", z).strip()
                    z = re.sub(r"\s*(?:北京师范大学出版社|以版社)\s*$", "", z).strip()
                    z = re.sub(r"\s*(?:[（(]\s*\d{1,3}\s*[）)])?\s*(?:V\s*ocabulary|Others)(?:\s+(?:V\s*ocabulary|Others))*\s*$", "", z).strip()
                    z = re.sub(r"\s*\d*\s*说明[：；:]\s*未做标记的词汇.*?(?:只要求认读。|$)", " ", z).strip()
                    z = re.sub(r"(?:\s*Words and expressions in alphabetical order)+", "", z, flags=re.I).strip()
                    z = re.sub(r"\s*[•·]*Words and Expressions in Each (?:Unit|Module)[•·]*", "", z, flags=re.I).strip()
                    z = re.sub(r"(?:\s*[（(]\s*\d{1,3}\s*[）)])*\s*(?:明明omm\s*)?\bWordlist\b", "", z).strip()
                    z = re.sub(r"\s*(?:\d+\s*)?[（(]\s*(?:in alphabetical order|Project)\s*[）)]", "", z, flags=re.I).strip()
                    z = re.sub(r"\b(NAmE|BrE|AmE)([a-z])", r"\1 \2", z)
                    z = re.sub(r"\bBr E([a-z])", r"BrE \1", z)
                    z = re.sub(r"\bof([A-Z][a-z]{3,})", r"of \1", z)
                    z = re.sub(r"\.{6,}", "", z).strip()
                    z = re.sub(r"\s*[（(]\s*[S$]\d{1,2}\s*[）)]?\s*$", "", z).strip()
                    z = re.sub(r"(?:\s*[（(]\s*\d{1,3}\s*[）)])+\s*$", "", z).strip()
                    # 沪教初中动词过去式重复前缀（forgot（过去式forgot）忘记 -> （过去式 forgot）忘记）
                    z = re.sub(r"^[A-Za-z]+\s*（过去式\s*([A-Za-z]+)）", r"（过去式 \1）", z)
                    # 译林初中 n. pl. 词条前的裸复数与页码（wives (8)妻子 / teeth 牙齿 -> n. （pl. wives）妻子）
                    if p == "n. pl.":
                        m_pl = re.match(r"^([A-Za-z]+)(?:\s*[（(]\s*\d{1,3}\s*[）)])?\s*(?=[\u4e00-\u9fff（(])", z)
                        if m_pl:
                            p = "n."
                            z = f"（pl. {m_pl.group(1)}）{z[m_pl.end():].strip()}"
                    # 括号紧跟空格（如 ( 美国) -> （美国））与非扫描版不规则省略号（••/•⋯/⋯•/…⋯/⋯…/⋯⋯…… -> ……，保留人名单个间隔号 •）
                    z = re.sub(r"\(\s+([\u4e00-\u9fff])", r"(\1", z)
                    z = re.sub(r"(?:[•·]{2,}|[•·]\s*[⋯…]+|[⋯…]+\s*[•·]|…+⋯+|⋯+…+)[•·⋯…]*", "……", z)
                    # 清理扫描版释义开头误识词性（acj./adu./adw./adji./acdj./aabv./adj；等）及孤立起首句点
                    m_ocr_pos = re.match(
                        r"^(acdj|acdji|adji|adli|aadj|acdv|aabv|acj|adu|adw|adl|adn|adi|adr|adt|act|ach|acy|ady|aud|acf|adk|acv|adf|anj|acd|adb|ad)\.\s*(?:&\s*(adj|adv|acv|acu|n|v|prep)\.\s*)?(.*)$",
                        z,
                    )
                    if m_ocr_pos and CJK_RE.search(m_ocr_pos.group(3)):
                        tok1 = m_ocr_pos.group(1)
                        tok2 = m_ocr_pos.group(2)
                        if not p:
                            if tok1 == "ad":
                                z_head = re.split(r"\s+(?:n|v|vt|vi|adj|adv|prep|pron|conj)\.", m_ocr_pos.group(3), 1)[0]
                                z_head = re.sub(r"[\s（(【\[]*\d+.*$", "", z_head).strip()
                                p1 = "adj." if (z_head.endswith("的") and not z_head.endswith("地")) else "adv."
                            else:
                                p1 = "adj." if tok1 in {"acj", "acdj", "acdji", "adji", "aadj", "adi", "aud", "acf", "adf", "anj", "acd"} else "adv."
                            p2 = (" & " + ("adv." if tok2 in {"acv", "acu"} else f"{tok2}.")) if tok2 else ""
                            p = p1 + p2
                        z = m_ocr_pos.group(3).strip()
                    elif re.match(r"^adj[；;]\s*", z):
                        if not p:
                            p = "adj."
                        z = re.sub(r"^adj[；;]\s*", "", z).strip()
                    z = re.sub(r"^(?:11\.|\.&1|\.\)|\.\s*(?=[\u4e00-\u9fff（(\[]|X\s*射线))", "", z).strip()
                    if re.match(r"^\.\s*(?:-oes|geniuses|mosquitoes)", z):
                        z = "(pl" + z
                    z = re.sub(r"^(?:[;；,，]\s*)", "", z).strip()
                    z = re.sub(r"\s+", " ", z).strip()
                    # 通用提取粘在中文开头的真词性（必须在清理前导 ，/； 后执行，含无句点 adv/adj、number、第二词性合并 n. & v.、复数 n. (pl.)）
                    m_lead_pos = re.match(
                        r"^(pl\.|det\.|excl\.|prep\.|conj\.|pron\.|vt\.|vi\.|adj\.?|adv\.?|n\.|v\.|number)\s*(?=[（(《]?[\u4e00-\u9fff])(.*)$",
                        z,
                    )
                    if m_lead_pos and CJK_RE.search(m_lead_pos.group(2)):
                        tok_p = m_lead_pos.group(1)
                        if tok_p in {"adv", "adj"}:
                            tok_p += "."
                        if tok_p == "pl.":
                            p = f"{p} (pl.)" if p and "pl" not in p else (p or "n. (pl.)")
                        elif not p:
                            p = tok_p
                        elif tok_p not in re.split(r"\s*&\s*", p):
                            p = f"{p} & {tok_p}"
                        z = m_lead_pos.group(2).strip()
                    # 等号别名/展开与紧随中文之间补空格（= compact disc光盘 -> = compact disc 光盘，已有空格时不重复补）
                    z = re.sub(r"^(= [A-Za-z](?:[A-Za-z0-9 '’\-]*[A-Za-z0-9])?)(?=[\u4e00-\u9fff（(])", r"\1 ", z)
                    if e.get("ocr") and z:
                        # 将扫描版合在一行的多词性义项拆回独立 {pos, zh}，保留合法词性且不丢第二义
                        # 例：英语，英文 adj.英格兰的 -> [{pos:p, zh:'英语，英文'}, {pos:'adj.', zh:'英格兰的'}]
                        parts_pos = re.split(
                            r"(?<=[\u4e00-\u9fff）)])\s*(?:/[^/\u4e00-\u9fff]{1,24}/\s*)?(aadj\.|adji\.|acj\.|adj\.|adv\.?|adk\.|prep\.|pron\.|conj\.|cong\.|det\.|num\.|vt\.|vi\.|n\.|v\.|[VY]\.|(?<=\s)[vn](?=\s*[\u4e00-\u9fff（(])|[vn](?=[\u4e00-\u9fff（(]))\s*",
                            z,
                        )
                        if len(parts_pos) >= 3 and all(CJK_RE.search(parts_pos[k]) for k in range(0, len(parts_pos), 2)):
                            first_z = parts_pos[0].strip(" ;；")
                            if first_z or p:
                                cleaned_senses.append({**s, "pos": p, "zh": first_z})
                            for k in range(1, len(parts_pos) - 1, 2):
                                raw_p = parts_pos[k].strip().lower()
                                if raw_p in {"aadj.", "adji.", "acj."}:
                                    norm_p = "adj."
                                elif raw_p in {"adk.", "adv"}:
                                    norm_p = "adv."
                                elif raw_p == "cong.":
                                    norm_p = "conj."
                                elif raw_p in {"v.", "v", "y."}:
                                    norm_p = "v."
                                elif raw_p in {"n.", "n"}:
                                    norm_p = "n."
                                else:
                                    norm_p = raw_p
                                sub_z = parts_pos[k + 1].strip(" ;；")
                                if sub_z:
                                    cleaned_senses.append({"pos": norm_p, "zh": sub_z})
                            continue
                    if z or p:
                        cleaned_senses.append({**s, "pos": p, "zh": z})
                senses = cleaned_senses
                # 保留译林小学等无中文的缩略式课本展开（如 she's = she is -> 她是（= she is）），避免回退词典时误取 she has
                if not any(s["zh"] for s in senses) and note.startswith("="):
                    _EXP_ZH = {
                        "= i am": "我是", "= she is": "她是", "= he is": "他是", "= it is": "它是",
                        "= what is": "什么是", "= do not": "不；不要", "= is not": "不是", "= that is": "那是",
                        "= where is": "在哪里", "= here is": "这是；这儿有", "= they are": "他们是",
                        "= who is": "谁是", "= we are": "我们是", "= can not": "不能", "= cannot": "不能",
                        "= you are": "你是；你们是", "= let us": "让我们", "= does not": "不",
                        "= are not": "不是", "= have not": "没有", "= has not": "没有",
                    }
                    exp_key = re.sub(r"\s+", " ", note.strip().lower())
                    if exp_key in _EXP_ZH:
                        senses = [{"pos": "", "zh": f"{_EXP_ZH[exp_key]}（{note.strip()}）"}]
            if word_id_pre := make_id(canonical_hw(fixed, bool(e.get("ocr")))):
                pass
            wid = make_id(canonical_hw(fixed, bool(e.get("ocr"))))
            if e.get("ocr") and not bad_zh and not any(s["zh"] for s in senses) and wid in index_senses:
                senses = []
                for idx_s in index_senses[wid]:
                    ip, iz = idx_s["pos"], idx_s["zh"].strip()
                    m_lp = re.match(
                        r"^(pl\.|det\.|excl\.|prep\.|conj\.|pron\.|vt\.|vi\.|adj\.?|adv\.?|n\.|v\.|number)\s*(?=[（(《]?[\u4e00-\u9fff])(.*)$",
                        iz,
                    )
                    if m_lp and CJK_RE.search(m_lp.group(2)):
                        tp = m_lp.group(1) + ("." if m_lp.group(1) in {"adv", "adj"} else "")
                        if tp == "pl.":
                            ip = f"{ip} (pl.)" if ip and "pl" not in ip else (ip or "n. (pl.)")
                        elif not ip:
                            ip = tp
                        elif tp not in re.split(r"\s*&\s*", ip):
                            ip = f"{ip} & {tp}"
                        iz = m_lp.group(2).strip()
                    senses.append({"pos": ip, "zh": iz})
            # 扫描版孤立单字母噪声（如页码 p、误拆 T/F/Y/w/z，或释义完全不是「一个」的孤立 a）
            if e.get("ocr") and re.fullmatch(r"[A-Za-z]", fixed) and (wid not in all_index_ids or not any(s["zh"] for s in senses)):
                zh_all = "".join(s["zh"] for s in senses)
                if fixed.lower() not in {"a", "i"} or (fixed.lower() == "a" and not re.search(r"[一个]", zh_all)):
                    warnings.append(f"{unit['name']}: OCR 孤立单字母杂条，丢弃 {fixed!r}")
                    continue
            is_jh_wy = extracted["id"].startswith("jh-wy-")
            is_bsd_star = extracted["id"].startswith(("ps-bsd-", "jh-bsd-", "sh-bsd-"))
            # 外研初中七上 p122 为扫描页无字体信息，经目视原页核定 Starter Module 3/4 共 45 条中仅 table tennis 为白体，其余 44 条全为黑体
            if extracted["id"] == "jh-wy-7a" and e.get("ocr") and unit["name"] in {"Starter Module 3", "Starter Module 4"}:
                core_flag = wid != "table_tennis"
            else:
                core_flag = e["core"]
            raw_ipa_for_clean = "" if e.get("ocr") else e["ipa"]
            # 核原书印刷页后精确还原的词头拼写与标点（保持既有学习 ID、req、词义与插图场景不变，绝不触碰原三册）：
            # - sh-pep-b3 p114: Soyuz /sɔːˈjʊz/ 11 “联盟11号”，保留 soyuz
            # - paper-phrases26 (11 处): jh-pep-8b p127 in one's opinion（保留 in_ones_opinion）、
            #   jh-pep-7b p138 bring good luck to ... 及 9 处扫描双点还原三点省略号
            _PRINTED_HW_OVERRIDES = {
                ("sh-pep-b3", "Unit 4", "soyuz"): "Soyuz 11",
                ("jh-pep-7b", "Unit 1", "talk_to"): "talk to ...",
                ("jh-pep-7b", "Unit 1", "be_good_with"): "be good with ...",
                ("jh-pep-7b", "Unit 2", "either_..._or"): "either ... or ...",
                ("jh-pep-7b", "Unit 4", "listen_to"): "listen to ...",
                ("jh-pep-7b", "Unit 10", "bring_good_luck_to"): "bring good luck to ...",
                ("jh-pep-7b", "Unit 12", "shout_at"): "shout at ...",
                ("jh-pep-7b", "Unit 12", "shout_to"): "shout to ...",
                ("jh-pep-8b", "Unit 4", "in_ones_opinion"): "in one's opinion",
                ("jh-pep-8b", "Unit 9", "on_the_one_hand_..._on_the_other_hand"): "on the one hand ... on the other hand ...",
                ("sh-bsd-b3", "Unit 9", "at_the_heart_of"): "at the heart of ...",
                ("sh-bsd-b3", "Unit 9", "be_based_on"): "be based on ...",
            }
            if (extracted["id"], unit["name"], wid) in _PRINTED_HW_OVERRIDES:
                fixed = _PRINTED_HW_OVERRIDES[(extracted["id"], unit["name"], wid)]
            pos_override = load_pos_fixes().get((extracted["id"], unit["name"], wid, fixed.lower()))
            final_senses = pos_override if pos_override is not None else ([] if bad_zh else senses)
            word = {
                "id": wid,
                "hw": fixed,
                "ipa": _clean_ipa(extracted["id"], unit["name"], wid, raw_ipa_for_clean),  # OCR 原始音标不可靠丢弃，但保留经原页核准的 ipa_fixes.tsv
                "senses": final_senses,
                "kind": classify(fixed, final_senses),
                "core": core_flag,
            }
            if is_jh_wy:
                # 外研初中 6 册印刷脚注明确：黑体要求掌握（含加 * 复习强化词），白体只要求理解，Proper names 附表不要求掌握
                word["req"] = bool(core_flag) and unit["name"] != "Proper names"
            elif is_bsd_star:
                # 北师大版小初高 20 册印刷单元词表页首/脚注均明注：未做标记词汇要求掌握，加 * 号为拓展/二级表外词；Places / Places and Names 专名附表不要求掌握
                word["req"] = (not bool(e.get("star"))) and unit["name"] not in {"Places", "Places and Names", "Proper names"}
            else:
                word["req"] = word["id"] in index_ids if index_ids else word["kind"] in REQUIRED_KINDS
                if e.get("star") or e.get("properSection"):
                    word["req"] = False  # * 标的是选学词，Proper nouns 独立专名附表不要求掌握
                elif (
                    not word["req"]
                    and extracted["id"] not in _PILOT_BOOKS
                    and index_ids
                    and wid not in starred_index_ids
                    and unit["name"] not in {"Proper names", "Places", "Places and Names"}
                    and not unit["name"].startswith("Get Ready")
                ):
                    orig_hw = e.get("_orig_hw") or hw
                    orig_in_index = bool(orig_hw) and entry_id(orig_hw, e.get("ocr")) in index_ids
                    compact_wid = re.sub(r"[^a-z0-9]", "", wid)
                    compact_in_index = len(compact_wid) >= 4 and compact_wid in index_compact_ids
                    # 直接证据恢复假阴性：1) 原词形（含连字缺字/OCR 更名前）或去空格/连字符紧凑形（Tshirt/Children'sDay）在无星号总表中；
                    # 2) 无星号选学体系的扫描册（OCR 总表错字导致漏配）及原书总表漏印的 ps-pep-5b（go for a walk / shop），限普通词/短语
                    if compact_in_index or (
                        word["kind"] in REQUIRED_KINDS
                        and (orig_in_index or (not starred_index_ids and (extracted.get("ocr") or extracted["id"] == "ps-pep-5b")))
                    ):
                        word["req"] = True
            if e.get("_orig_hw"):
                word["raw"] = e["_orig_hw"]
            elif fixed != hw:
                word["raw"] = hw
            if e.get("variant"):
                word["variant"] = e["variant"]
            if note:
                word["note"] = note
            if e.get("ref"):
                word["ref"] = e["ref"]
            if e.get("fromIndex"):
                word["fromIndex"] = True
            if bad_zh:
                word["zhBad"] = True
            if e.get("elective"):
                word["elective"] = True  # 外研高中 ▫：选择性必修词
            if e.get("page"):
                word["page"] = e["page"]
            raw_pos_key = fixed.lower().rstrip(".& ")
            is_pure_pos = raw_pos_key in PURE_OCR_POS or fixed.lower().strip() in PURE_OCR_POS
            is_ambig_pos = raw_pos_key in AMBIGUOUS_OCR_POS and (
                not any(s["zh"] for s in word["senses"])
                or bool(re.search(r"[.&-]$", hw.strip()))
                or (raw_pos_key in {"ad", "add", "act"} and not (_ecdict_zh_chars(raw_pos_key) & _zh_chars(word["senses"])))
            )
            if e.get("ocr") and (is_pure_pos or is_ambig_pos or (word["kind"] == "word" and not word["senses"] and not known_hw(fixed))):
                if (is_pure_pos or is_ambig_pos) and word["senses"] and words and not words[-1].get("_zh_fixed"):
                    existing_pairs = {(s["pos"], s["zh"]) for s in words[-1]["senses"]}
                    existing_zhs = {s["zh"] for s in words[-1]["senses"]}
                    for s in word["senses"]:
                        if s["zh"] and (s["pos"], s["zh"]) not in existing_pairs and s["zh"] not in existing_zhs:
                            words[-1]["senses"].append(s)
                            existing_pairs.add((s["pos"], s["zh"]))
                            existing_zhs.add(s["zh"])
                warnings.append(f"{unit['name']}: OCR 杂条，丢弃 {fixed!r}")  # 单独一行的词性 ad/vi、认不出的音标（不误删有释义的 art 美术）
                continue
            if e.get("ocr") and not word["senses"] and word["kind"] == "phrase":
                warnings.append(f"{unit['name']}: OCR 无释义的词组，丢弃 {fixed!r}")  # 多半是认错的标题（Wora List）
                continue
            if word["kind"] == "phrase" and len(fixed.split()) >= 3 and not word["ipa"] and not bad_zh \
                    and not any(s["zh"] for s in word["senses"]) and not dicts.known(fixed):
                warnings.append(f"{unit['name']}: 没有释义的长词组，像是英文释义的折行，丢弃 {fixed!r}")
                continue
            if word["id"] in seen:
                # 同一单元内同词不同义项（如译林八下 Unit 5 litter：n. 垃圾 + vi.&vt. 乱丢杂物），合并义项而非丢弃后者（原三册保持原样）
                if extracted["id"] not in _PILOT_BOOKS and word["senses"]:
                    prev_w = next((w for w in words if w["id"] == word["id"]), None)
                    if prev_w is not None:
                        existing_zhs = {s["zh"] for s in prev_w["senses"]}
                        for s in word["senses"]:
                            if s["zh"] and s["zh"] not in existing_zhs:
                                prev_w["senses"].append(s)
                                existing_zhs.add(s["zh"])
                warnings.append(f"{unit['name']}: 单元内重复 {word['id']}")
                continue
            if zh_explicitly_fixed:
                word["_zh_fixed"] = True
            seen.add(word["id"])
            if word["kind"] == "word" and not known_hw(fixed) and not dicts.proper_noun(fixed):
                warnings.append(f"{unit['name']}: 词典未收录 {fixed!r}")
            words.append(word)
        for w in words:
            w.pop("_zh_fixed", None)
        if unit["name"] == OTHERS_UNIT and not words:
            continue
        units.append({"name": unit["name"], "words": words})
    unit_starred_ids = {
        entry_id(e["hw"], e.get("ocr"))
        for u in extracted.get("units", [])
        for e in u.get("entries", [])
        if e.get("star")
    } | starred_index_ids
    units = _apply_structural_errata(extracted["id"], units, index_senses, index_ids, unit_starred_ids)
    return {"id": extracted["id"], "units": units, "warnings": warnings}


def main(ids=None):
    files = sorted(EXTRACT_DIR.glob("*.json"))
    if ids:
        files = [f for f in files if f.stem in ids]
    NORMALIZED_DIR.mkdir(parents=True, exist_ok=True)
    for f in files:
        result = normalize_book(json.loads(f.read_text(encoding="utf-8")))
        (NORMALIZED_DIR / f.name).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        repaired = sum(1 for u in result["units"] for w in u["words"] if "raw" in w)
        n = sum(len(u["words"]) for u in result["units"])
        print(f"normalize: {result['id']} {n} 词 修复 {repaired} 警告 {len(result['warnings'])}")

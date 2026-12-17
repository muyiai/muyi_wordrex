"""03 提取：从 PDF 书后的「按单元单词表」解析出词条。

按 span（字体/字号/斜体）而不是纯文本解析，因为几个关键信号只在字体里：
  - 音标用专门的音标字体，字符是 ASCII+0xF000 的私用区编码，可解码回 IPA
  - 词性是斜体
  - 黑体词头 = 要求掌握的词（core），白体 = 只要求听说/认读
一行以「非斜体、非音标字体的拉丁字母」开头就是新词条，否则是上一条的续行。
"""
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import fitz

from . import dicts, ocr
from .paths import EXTRACT_DIR, OUT, PDF_DIR

IPA_FONT_RE = re.compile(r"ipa|phon|kingsoft|ksphon", re.I)
BOLD_FONT_RE = re.compile(r"bold|bd\b|smbd|semibold|medium|black|heavy|-bla", re.I)
ITALIC_FONT_RE = re.compile(r"italic|-it\b|oblique", re.I)

UNIT_RE = re.compile(
    r"^(Starter Unit \d+|Welcome Unit|Unit[ .]?\d+|Unit (One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten)"
    r"|Module[ .]?\d+|Revision module [A-Z]|Starter|Lesson[ .]?\d+|Project ?\d+|Recycle ?\d+)$",
    re.I,  # 外研高中是 UNIT 1；外研七上下含 Revision module A/B；扫描版偶见 Unit.2
)
# 北师大高中通栏大单元标题（UNIT 1 LIFE CHOICES、UNIT 7ART 等），需在双栏排布时横向切分上下段并作为顶层 Unit
UNIT_BANNER_RE = re.compile(r"^UNIT\s*(\d{1,2})\s*[A-Z]{2,}(?:\s+[A-Z&,\-]{2,})*$")
# 按单元表之后的段落（字母序总表、人名表、不规则动词表）
WORDLIST_TITLE_RE = re.compile(
    r"^(Word ?list|W ?ords and expressions( in each (unit|module))?|Vocabulary( in Each Unit)?|Words in each (unit|module)"
    r"|Words and phrases by unit|(?:附录[一二三]\s*)?(?:单\s*词\s*表|词\s*汇\s*表|单\s*元\s*词\s*汇\s*表))\b", re.I)
UNIT_WORDLIST_TITLE_RE = re.compile(
    r"^(?:(?:附录[一二三]\s*)?单\s*元\s*词\s*汇\s*表|Vocabulary in Each Unit"
    r"|W ?ords and expressions in each (?:unit|module)|Words in each (?:unit|module)|Words and phrases by unit)\b",
    re.I,
)
NON_WORDLIST_TITLE_RE = re.compile(
    r"^(?:附录[一二三四]\s*(?:歌谣|歌曲|自我评价表|常用语表)|自我评价表|Notes to the Texts|Tapescripts|Picture Dictionary|Reading for Pleasure)\b",
    re.I,
)
# 外研版等词表每页重复的独立标题/页眉页脚（如 "Words and expressions"、"W ords and expressions in each module"）
WORDLIST_HEADING_RE = re.compile(
    r"^W ?ords and expressions(?: in each (?:unit|module))?$",
    re.I,
)
# 字母序总表的字母标题：A 或 Aa
LETTER_HEADING = "|".join(f"{c}{c.lower()}?" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
STOP_RE = re.compile(
    rf"^(Vocabulary( Index)?|WORD LIST|Word List|Appendix [2-9]|(?:附录[一二三四]\s*)?总\s*词\s*汇\s*表|词\s*汇\s*表|Name List|Irregular Verbs|Grammar reference|Glossary|Map \d+.*"
    rf"|{LETTER_HEADING})$"
)
# 字母序总表之后的段落（人教五六年级 Appendix 3 即为字母序总表 Vocabulary，Appendix 4 才是 Useful expressions；外研小学歌谣词表 in Songs... 为独立附表）
INDEX_END_RE = re.compile(
    r"^(Name List|Names( and places)?|Places|Irregular Verbs|Appendix [4-9]|Useful expressions|常用表达法"
    r"|Words and Expressions in Songs.*|in Songs(?:,|\s+and).*|Proper Nouns|Glossary|Consonants.*|Vowels.*"
    r"|Junior high school language knowledge overview|Daily expressions|专有名词|附录[三四五]\s*常用语表|后\s*记|本册教科书.*)$", re.I
)
# 编者名单：Judy West( 英) Diana Pye( 英)——除了 英/美 没有别的汉字（区别于「华盛顿（美国首都）」这类释义）
CREDITS_RE = re.compile(r"[（(]\s*[英美]\s*[)）]")


def is_credits(text):
    return bool(CREDITS_RE.search(text)) and not re.search(r"[一-鿿]", re.sub(r"[英美]", "", text))
SKIP_RE = re.compile(
    r"^(\d+|Appendix \d+|Appendices|Words and Expressions in Each (Unit|Module)|Words in Each (Unit|Module)|Wordlist"
    r"|单\s*元\s*词\s*汇\s*表|（注：.*）|注：.*|Phrases|Names of (?:people|places)"
    r"|Get(ting)? ready( [A-Z])?|Topic Talk|Writing Workshop|Viewing Workshop|Communication Workshop|Picture dictionary|Reading Club \d*|上海教育出版社)$",  # 北师大/外研/译林栏目标题与沪教页眉水印
    re.I,
)
NOTE_START_RE = re.compile(r"^[（(]?注：")
PAGE_REF_RE = re.compile(
    r"[pP][.:-]{1,2}\s?S?(?:\d+|[\dOIlS$？?]{1,3}\b)|(?<![A-Za-z0-9])P\d{1,3}\b"
    r"|(?<![A-Za-z])[pP]\.(?:g|gl|la|so|s)(?=\s|$)",  # 扫描版页码误识：p.9->p.g/P.G、p.14->p.la、p.61->p.gl/P.Gl、p.50->p.so、p.5->p.s
    re.I,
)
POS_RE = re.compile(
    r"^(n|v|vt|vi|adj|adv|pron|prep|conj|interj|art|num|abbr|aux|modal|pl|link)\b", re.I
)
# 音标中间夹着的非音标字体字符：斜杠、逗号、英美音标记，以及外研初中用日文字体排的长音符 ː
POS_LEAD_RE = re.compile(
    r"^((?:n|v|vt|vi|adj|adv|pron|prep|conj|interj|int|art|num|abbr|modal v|aux v)\.(?:\s*&\s*[a-z]+\.)*)\s*(.+)$")
IPA_GLUE_RE = re.compile(r"[\s/,;ːˈˌ]*((NAmE|BrE|AmE)[\s/,;ːˈˌ]*)?")
VARIANT_MARK_RE = re.compile(r"^(NAmE|BrE|AmE)\b")
VARIANT_RE = re.compile(r"\s*\(\s*((NAmE|BrE|AmE)[^)]*)\)\s*")
LIGATURE_RE = re.compile(r"([ﬀ-ﬆ])(?: (?=[a-z]))?")  # "ﬁ ve"：连字后的空格是字宽造成的，一并去掉
# 全角字母、数字和 ＝．＇－ 转半角；全角括号、分号等中文标点保留
FULLWIDTH = {c: c - 0xFEE0 for c in [*range(0xFF10, 0xFF1A), *range(0xFF21, 0xFF3B), *range(0xFF41, 0xFF5B),
                                      0xFF1D, 0xFF0E, 0xFF07, 0xFF0D]}
# 词条末尾的课次/单元号：（１）、(7)
# 词条末尾的课次/单元/页码号：（１）、(7)、扫描版的「什么 2」、沪教小学的「苹果 U3」
REF_TAIL_RE = re.compile(
    r"\s*(?:[（(]\s*(\d+|w)\s*[）)]|(?<=[\u4e00-\u9fff）)])\s+[Uu]?(\d{1,3}))\s*$")
OCR_REF_TAIL_RE = re.compile(
    r"\s*(?:[（(]\s*(\d+|w)\s*[）)]|(?<=[\u4e00-\u9fff）)⋯…])\s*[Uu]?(\d{1,3}))\s*$")
STAR_MARKS = "*△▲▫#“"  # 词头前的标记：*△▲#“（扫描版常把星号认成 # 或 “）选学/不要求，▫ 外研高中的选择性必修词
CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\xad\u200b\ue000-\uf8ff]")
# 词头到哪里为止：第一个不是拉丁字母（Latin-1）、引号、破折号、省略号的字符。不能只看汉字：沪教的中文字体
# 映射坏了，释义变成阿拉伯文、泰文、č 之类，只看汉字会把它们当成词头的一部分；全角空格 \u3000 也视为词头结束
HW_END_RE = re.compile(r"[^ \t\r\n\u00a0\u2002\u2003\u2009\u0000-\u00ff\u2010-\u201f\u2022\u2026\u22ef\u25ab\u25b2\u25b3]")  # △▲ 是选学标记；• 为扫描版省略号；\u3000 视为词头结束
CJK_PREFIX_RE = re.compile(r"^(?:(.+?)\s+([A-Z]{1,2})|(.+?[a-z])([A-Z]))$")
CJK_LATIN_HEAD_RE = re.compile(r"^[恤光射超盘卡]")
CJK_RE = re.compile(r"[　-〿一-鿿＀-￯]")
HAN_RE = re.compile(r"[\u4e00-\u9fff]")
OVERLAY_CJK_START_RE = re.compile(r"[（(](?=[\u4e00-\u9fff])|[\u4e00-\u9fff]")
OVERLAY_TAIL_REF_RE = re.compile(r"\s*(?:[pP][.:-]\s*\d{1,3}|[（(]\s*\d{1,3}\s*[）)])\s*$")

# 各家音标字体的编码。SIL 的 Ipa-samdUclphon（人教）是 SAMPA 记法；CBIPA（外研初中）的表是拿词光的
# IPA 逐字对齐统计出来的；IPAPANNEW 等直接是 Unicode IPA，不转换。
SAMPA_TO_IPA = {
    "@": "ə", "{": "æ", "A": "ɑ", "Q": "ɒ", "O": "ɔ", "U": "ʊ", "I": "ɪ", "V": "ʌ",
    "3": "ɜ", "S": "ʃ", "Z": "ʒ", "T": "θ", "D": "ð", "N": "ŋ", '"': "ˈ", "%": "ˌ", ":": "ː",
}
CBIPA_TO_IPA = {
    "!": "ɪ", "'": "ˈ", "2": "ə", "%": "ʊ", "=": "ɒ", "0": "ɔ", "1": "ʃ", "3": "ʒ", "7": "ʌ",
    "9": "ŋ", "8": "θ", ";": "ˌ", "4": "ɑ", "^": "ɜ", "*": "æ", "6": "ð", ":": "ː",
}
# TimesKKPhoneticNewRoman（沪教、译林）：同样是对齐统计出来的；T/J 是 tʃ/dʒ（chair /TeR(r)/、age /eIJ/）
KK_TO_IPA = {
    "I": "ɪ", "3": "ˈ", "9": "ˈ", "4": "ˌ", "0": "ˌ", "R": "ə", "W": "ʊ", "C": "æ", "B": "ɒ", "V": "ʌ",
    "G": "ɡ", "O": "ɔ", "N": "ŋ", "A": "ɑ", "S": "ʃ", "F": "ɜ", "P": "θ", "Q": "ð", "Z": "ʒ", "T": "tʃ",
    "J": "dʒ", ":": "ː",
}
IPA_TABLES = [
    (re.compile(r"samd|sil", re.I), SAMPA_TO_IPA),
    (re.compile(r"^CBIPA$"), CBIPA_TO_IPA),
    (re.compile(r"KKPhonetic"), KK_TO_IPA),
    (re.compile(r"Times-PhoneticIPA"), {":": "ː"}),  # 只排长音符，其余字符映射已损坏
]


def decode_ipa(text, font="Ipa-samdUclphon1SILDoulos"):
    """音标字体文本 -> IPA。私用区字符先减 0xF000 还原成 ASCII，再按该字体的编码表映射。"""
    table = next((t for r, t in IPA_TABLES if r.search(font.split("+")[-1])), {})
    out = []
    for ch in text:
        code = ord(ch)
        if 0xF000 <= code <= 0xF0FF:
            ch = chr(code - 0xF000)
        out.append(table.get(ch, ch))
    return "".join(CONTROL_RE.sub("", c) for c in out)


def is_bold(span):
    return bool(span["flags"] & 16) or bool(BOLD_FONT_RE.search(span["font"]))


def is_italic(span):
    return bool(span["flags"] & 2) or bool(ITALIC_FONT_RE.search(span["font"]))


def is_ipa(span):
    return bool(IPA_FONT_RE.search(span["font"]))


def _merge_same_row_lines(lines, page_width):
    """把同一视觉行上因字距/连字（f+irst、off+ice）或表格分列（book | 书，书本）被 PyMuPDF 拆开的行合回一行。
    绝不合并双栏的左栏与右栏（右栏总以英文词头或单元标题开头且间距大于紧邻阈值）。"""
    if len(lines) < 2:
        return lines
    bands = []
    for l in sorted(lines, key=line_center):
        if bands and bands[-1][0][0]["bbox"][1] <= line_center(l) <= bands[-1][0][0]["bbox"][3]:
            bands[-1].append(l)
        else:
            bands.append([l])
    merged = []
    for band in bands:
        band.sort(key=lambda l: l[0]["bbox"][0])
        cur = list(band[0])
        for nxt in band[1:]:
            gap = nxt[0]["bbox"][0] - cur[-1]["bbox"][2]
            cur_text = line_text(cur)
            nxt_text = line_text(nxt)
            # 1) 紧邻连字/字距断行：f + irst、f + loor、teachers‛ off + ice（允许同族字体或紧邻音标）
            tight = (
                -2.0 <= gap < 3.5
                and (
                    font_family(cur[-1]["font"]) == font_family(nxt[0]["font"])
                    or is_ipa(cur[-1])
                    or is_ipa(nxt[0])
                )
            )
            # 2) 表格型左英右中（人教一年级起点）：左侧纯英文词条行 + 右侧中文/括号释义，不跨页面双栏中线（看 cur[0] 避免行尾页码 (8) 贴近中线误合并右栏）
            crosses_mid = (
                (cur[0]["bbox"][0] < page_width * 0.45 and nxt[0]["bbox"][0] > page_width * 0.48)
                or (cur[-1]["bbox"][2] < page_width * 0.48 and nxt[0]["bbox"][0] > page_width * 0.48)
            )
            cur_has_cjk = any(CJK_RE.search(s["text"]) for s in cur)
            nxt_is_gloss = bool(re.match(r"[\u4e00-\u9fff（(]|[A-Z]{1,2}[恤光射超盘卡]", nxt_text))
            tab_gloss = (
                not crosses_mid
                and not cur_has_cjk
                and nxt_is_gloss
                and starts_entry(cur)
                and not UNIT_RE.match(cur_text)
                and 0 <= gap <= page_width * 0.35
            )
            # 3) 同栏行尾页码 p.5（如人教小学四下）或课次括号 (21) / ( 1 )（如冀教五上 Vocabulary）
            tail_page = (
                not crosses_mid
                and (bool(PAGE_REF_RE.fullmatch(nxt_text)) or bool(re.fullmatch(r"[（(]\s*\d{1,3}\s*[）)]", nxt_text)))
                and not UNIT_RE.match(cur_text)
                and 0 <= gap <= page_width * 0.32
            )
            # 4) 叠加的 OCR 中文释义（字体 CMap 损坏或图片中文页）：并入同行同栏的英文词条行（绝不跨栏或接在行尾页码 (8) 之后）
            overlay_cjk = (
                not crosses_mid
                and not (cur_has_cjk and gap > 40.0)
                and not re.fullmatch(r"[（(]\d{1,3}[）)]", cur[-1]["text"].strip())
                and nxt[0].get("font") == "OCR-CJK"
                and not UNIT_RE.match(cur_text)
                and -12.0 <= gap <= page_width * 0.25
            )
            if tight or tab_gloss or tail_page or overlay_cjk:
                if (tab_gloss or tail_page or overlay_cjk or gap >= 2.0) and not cur[-1]["text"].endswith(" ") and not nxt[0]["text"].startswith(" "):
                    cur[-1] = {**cur[-1], "text": cur[-1]["text"] + " "}
                cur.extend(nxt)
            else:
                merged.append(cur)
                cur = list(nxt)
        merged.append(cur)
    return merged


def _inject_cjk_overlay(raw_lines, cjk_observations, page_width):
    """文字层存在 CMap 乱码或内嵌图片中文时，剔除乱码字体 span，并按原坐标注入 Vision OCR 识别的真实印刷中文释义。"""
    bad_fonts = set()
    for line_spans in raw_lines:
        for s in line_spans:
            if ocr.GARBLED_CMAP_RE.search(s["text"]):
                bad_fonts.add(s.get("font", ""))
    cleaned = []
    for line_spans in raw_lines:
        kept = [
            s for s in line_spans
            if s.get("font", "") not in bad_fonts and not ocr.GARBLED_CMAP_RE.search(s["text"])
        ]
        if kept:
            cleaned.append(kept)
    for o in cjk_observations:
        raw_text = o.get("text", "").strip()
        if not HAN_RE.search(raw_text):
            continue
        if SKIP_RE.match(raw_text) or NOTE_START_RE.match(raw_text) or raw_text.startswith(("词汇等级", "1.", "2.")):
            continue
        m = OVERLAY_CJK_START_RE.search(raw_text)
        if not m:
            continue
        cjk_text = OVERLAY_TAIL_REF_RE.sub("", raw_text[m.start():]).strip()
        if not cjk_text or not HAN_RE.search(cjk_text):
            continue
        x0, y0, x1, y1 = o["bbox"]
        if m.start() > 0:
            weights = [_char_weight(c) for c in raw_text]
            total_w = sum(weights) or 1.0
            prefix_w = sum(weights[: m.start()])
            cjk_x0 = x0 + (x1 - x0) * (prefix_w / total_w)
        else:
            cjk_x0 = x0
        cleaned.append([{
            "text": cjk_text + " ",
            "font": "OCR-CJK",
            "flags": 0,
            "size": max(6.0, y1 - y0),
            "color": 0x231F20,
            "bbox": (cjk_x0, y0, x1, y1),
        }])
    return cleaned


def page_lines(page, ocr_observations=None, cjk_observations=None):
    """页面上的非空行，每行是去掉空白 span 后的 span 列表。
    页面没有文字层、但有 OCR 结果时用 OCR 的行（见 ocr.py）；文字层中文缺字/乱码且有 CJK 叠加缓存时补入中文。"""
    used_ocr = ocr_observations is not None and not page.get_text().strip()
    if used_ocr:
        raw = ocr.page_lines(ocr_observations, page.rect.width)
    else:
        raw = [line["spans"] for block in page.get_text("dict")["blocks"] for line in block.get("lines", [])]
        if cjk_observations:
            raw = _inject_cjk_overlay(raw, cjk_observations, page.rect.width)
    lines = []
    for line_spans in raw:
        spans = []
        for s in line_spans:
            if not s["text"].strip():
                continue
            # 过滤双栏中间的竖向点线分隔符（如译林小学 ps-yl-3a..6b 高达 600pt 的点线，避免 by_rows 把整栏压成同行）
            if (s["bbox"][3] - s["bbox"][1]) > 80.0 and re.fullmatch(r"[.\u2026·•|│─—_\s]+", s["text"]):
                continue
            if not is_ipa(s):  # 只拆连字 ﬁ/ﬂ、全角字母转半角；NFKC 会把全角标点也改掉，所以不能整段规范化
                text = LIGATURE_RE.sub(lambda m: unicodedata.normalize("NFKC", m.group(1)), s["text"])
                # 扫描版英文短语中全角括号（one's）/（with sb.）/（take a break）等转半角，跳过过去式标注（was/were/had/...ed）
                if s.get("font") == "OCR":
                    def _norm_ocr_paren(m):
                        inner = m.group(1).strip()
                        if re.fullmatch(r"(?:was|were|had|did|ate|went|ran|took|won|saw|came|made|said|gave|got|put|cut|hit|hurt|let|set|sat|met|left|felt|kept|slept|swept|found|bound|ground|brought|bought|thought|taught|caught|fought|sought|paid|laid|sold|told|held|heard|read|led|fed|bled|bred|fled|sped|built|sent|spent|lent|bent|meant|dealt|dreamt|learnt|burnt|smelt|spelt|spilt|spoilt|became|began|drank|rang|sang|sank|swam|blew|drew|flew|grew|knew|threw|broke|chose|drove|froze|rode|rose|spoke|stole|woke|wrote|bore|swore|tore|wore|fell|forgave|forgot|got|hid|lit|shook|shot|shut|slid|stood|understood|wove|[a-z]+ed)", inner, re.I):
                            return m.group(0)
                        return f"({m.group(1)})"
                    text = re.sub(r"（([A-Za-z.' …⋯•\-]{1,24})）", _norm_ocr_paren, text)
                else:
                    text = re.sub(r"^（(be)）", r"(\1)", text, flags=re.I)
                    text = re.sub(r"（((?:NAmE|BrE|AmE)[^）]{0,20})）", r"(\1)", text)
                if "-PK" in s.get("font", ""):
                    # 方正 PK 字体私用区：\ue010 为句点（Mrs.），\ue011 为连字符（X-ray / bye-bye），\ue10b 为撇号（let's）
                    text = text.replace("\ue010", ".").replace("\ue011", "-").replace("\ue10b", "'")
                s = {**s, "text": CONTROL_RE.sub("", text.translate(FULLWIDTH))}  # 清理其余私用区与控制符
            spans.append(s)
        if spans:
            # 修正人教八上 p.59 等把句点误排进 IPA 字体（\uf02e）的页码行，防止 p 被误拆为词条
            if (
                len(spans) == 3
                and spans[0]["text"].strip().lower() == "p"
                and spans[1]["text"].strip() == "\uf02e"
                and is_ipa(spans[1])
                and re.fullmatch(r"\d{1,3}", spans[2]["text"].strip())
            ):
                continue
            lines.append(spans)
    if not used_ocr and hasattr(page, "rect"):
        lines = _merge_same_row_lines(lines, page.rect.width)
    return order_columns(lines)


def order_columns(lines):
    """双栏页按「先左栏、再右栏，栏内从上到下」重排。PDF 内容流的顺序有时是乱的（外研初中）。

    栏界不取页面中线，而是看词条起始 x 坐标聚成的两团：右团最左边再往左一点。
    人教小学左栏的页码引用（x≈216）就靠右，按中线切会被分到右栏。只有一团时保持原顺序。
    """
    # 只看自带释义/音标/页码的词条行；无音标无页码的双栏册（如译林小学 ps-yl-3a..6b）回退用 entry_like(l) 定位左右栏
    starts = sorted(head_span(l)["bbox"][0] for l in lines if index_like(l))
    if len(starts) < 6:
        starts = sorted(head_span(l)["bbox"][0] for l in lines if entry_like(l))
    if len(starts) < 6:
        return lines
    gap, right = max((b - a, b) for a, b in zip(starts, starts[1:]))
    left_n = sum(1 for x in starts if x < right)
    boundary = right - 15  # 右栏的单元标题比词条略靠左（外研初中：269 对 277）
    if gap < 100:
        return lines
    if min(left_n, len(starts) - left_n) < 3:
        # 末页右栏仅有 1~2 条词条时，确认左栏词条不越过栏界且左右栏同行并排，避免误切单栏页
        left_lines = [l for l in lines if l[0]["bbox"][0] < boundary]
        right_lines = [l for l in lines if l[0]["bbox"][0] >= boundary]
        left_entries = [l for l in left_lines if index_like(l)]
        gutter_clear = bool(left_entries) and all(max(s["bbox"][2] for s in l) < boundary for l in left_entries)
        paired = sum(1 for r in right_lines if any(same_row(l, r) for l in left_lines))
        if not (gutter_clear and paired >= 2):
            return lines

    def spanning(l):
        """总表之后的段落标题（Proper nouns、Glossary……）以及北师大高中通栏大单元标题（UNIT 2 SPORTS AND FITNESS）
        把页面切成上下几段，每段内再分栏，防止下段 Topic Talk 混进上段 Unit。仅对左起/居中的通栏标题生效，避免右栏内 Places 误切左栏。"""
        t = line_text(l)
        return l[0]["bbox"][0] < boundary and bool(INDEX_END_RE.match(t) or UNIT_BANNER_RE.match(t))

    cuts = sorted(line_center(l) for l in lines if spanning(l))
    ordered = []
    for band in range(len(cuts) + 1):
        top = cuts[band - 1] if band else float("-inf")
        bottom = cuts[band] if band < len(cuts) else float("inf")
        band_lines = [l for l in lines if top <= line_center(l) < bottom]
        heads = sorted((l for l in band_lines if spanning(l)), key=line_center)
        rest = [l for l in band_lines if not spanning(l)]
        ordered += heads
        for col in (False, True):
            ordered += by_rows([l for l in rest if (l[0]["bbox"][0] >= boundary) == col])
    return ordered


def by_rows(lines):
    """栏内从上到下。同一视觉行的几段（词条和行尾的课次号「（2）」）上沿可能差一两个点，按行分组后再从左到右。"""
    rows = []
    for l in sorted(lines, key=line_center):
        if rows and rows[-1][0][0]["bbox"][1] <= line_center(l) <= rows[-1][0][0]["bbox"][3]:
            rows[-1].append(l)
        else:
            rows.append([l])
    return [l for row in rows for l in sorted(row, key=lambda l: l[0]["bbox"][0])]


def same_row(a, b):
    return a[0]["bbox"][1] <= line_center(b) <= a[0]["bbox"][3]


def line_center(spans):
    return (spans[0]["bbox"][1] + spans[0]["bbox"][3]) / 2


def line_text(spans):
    """行文字。叠了几层的标题（冀教 "Vocabulary Vocabulary"、沪教三层）合成一份，免得认不出标题。"""
    text = re.sub(r"\s+", " ", "".join(s["text"] for s in spans)).strip()
    m = re.fullmatch(r"(.+?)(?: \1)+", text)
    return m.group(1) if m and len(m.group(1)) > 2 else text


def font_family(font):
    """去掉子集前缀和字重，粗细体算同一族：ABCDEF+ArnoPro-Smbd -> ArnoPro，Arial-BoldMT / ArialMT -> Arial，
    GCFrutigerRoman / GCFrutigerBold -> GCFrutiger。"""
    name = font.split("+")[-1].split("-")[0]
    name = re.sub(r"(PS)?(MT)?$", "", name) or name
    return re.sub(r"(Roman|Bold|Light|Medium|Regular|Italic|Semibold|Black|Book|Heavy)+$", "", name) or name


def ocr_pos(text):
    """扫描版里认错的词性：Qd. 有自主权的、act. & （在）今晚、v.&n.、vi&a、acdj/adji/aabv、w. to/if。Mr. 先生 这类真缩写除外。"""
    if re.match(r"^(?:v\.?\s*&\s*n\.?|vi\.?\s*&\s*(?:vt\.?|a)|prep[.,]\s*con|w\.\s*(?:to|if)\b|act-|(?:acdj|acdji|adji|adli|adi|aabv|adv|adj)\b)", text, re.I):
        return True
    m = re.match(r"([A-Za-z]{1,3})[.,，]\s*(?:&\s*)?([\u4e00-\u9fff（(]|$)", text)
    return bool(m) and m.group(1).lower() not in {"mr", "mrs", "ms", "dr", "st", "no", "jr", "sr", "vs"}


def head_span(spans):
    """行首第一个有内容的 span；选学标记 * 有时单独一个 span（外研初中 "* " + "hello"）。"""
    return next((s for s in spans if s["text"].strip().strip(STAR_MARKS).strip()), spans[0])


def is_colored(color):
    """非黑白灰的彩色文字（如沪教高中蓝字词头 0x0083ca）。"""
    if not isinstance(color, int):
        return False
    r, g, b = (color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF
    return max(r, g, b) - min(r, g, b) >= 40


def headword_colors(lines):
    """若本册带音标（或带 / 音标形态的 OCR）词条行 >=75% 共用非黑色词头颜色（如沪教高中 0x83ca），返回该颜色集合。"""
    ipa_lines = [
        l for l in lines
        if starts_entry(l)
        and (any(is_ipa(s) for s in l) or (l[0]["font"] == "OCR" and any("/" in s["text"] for s in l)))
    ]
    if len(ipa_lines) < 5:
        return None
    counts = Counter(head_span(l).get("color") for l in ipa_lines if is_colored(head_span(l).get("color")))
    colored_total = sum(counts.values())
    if colored_total < len(ipa_lines) * 0.75:
        return None
    return {c for c, n in counts.items() if n >= colored_total * 0.15}


def starts_entry(spans, families=None, colors=None, indent_limit=None, allow_italic_titles=False):
    """families 是本书词头的字体族；colors（如有）是彩色词头颜色；indent_limit 排除单栏折行缩进续行。"""
    first = head_span(spans)
    text = first["text"].lstrip().lstrip(STAR_MARKS).lstrip()
    italic_title = (
        is_italic(first)
        and first.get("font") != "OCR"
        and re.match(r"^[A-Z]", text) is not None
        and not POS_RE.match(text)
        and not VARIANT_MARK_RE.match(text)
        and (
            allow_italic_titles
            or (colors is not None and first.get("color") in colors)
            or (
                families is not None
                and font_family(first["font"]) in families
                and len(text.strip()) >= 4
                and not text.strip().endswith(".")
                and any(is_ipa(s) or HAN_RE.search(s["text"]) for s in spans)
                and not re.match(r"^(?:Unit|Module|Lesson|Starter|Page|Part|Note|Tips?)\b", text)
            )
        )
    )
    italic_loanword = (
        is_italic(first)
        and first.get("font") != "OCR"
        and re.fullmatch(r"[a-z]{3,16}", text.strip()) is not None
        and not POS_RE.match(text)
        and bool(HAN_RE.search(line_text(spans)))
    )
    # 括号可选前缀词条（如 (be) born、(at) first hand、（real）estate agent、(all) over again、(build) castles in the air）：若首 span 为全角括号，改用后续首个拉丁词 span 校验字体族
    full_text = line_text(spans).lstrip().lstrip(STAR_MARKS).lstrip()
    opt_prefix_head = bool(re.match(r"^[（(](?:be|at|real|not|all|build|in|on|by|to|for|of|a|the|one's)[）)]\s*[A-Za-z]", full_text, re.I))
    latin_span = next((s for s in spans if re.search(r"[A-Za-z]", s["text"])), first) if opt_prefix_head else first
    return (
        not is_ipa(first)
        and (not is_italic(latin_span) or italic_title or italic_loanword)
        and (
            re.match(r"[A-Za-z]", text) is not None
            or re.match(r"^[’'][a-z]{1,2}\s+[a-z]", text) is not None  # ’d like to 等缩写开头短语
            or opt_prefix_head
            or re.match(r"^(?:[2345]-?[DG])\b", text) is not None  # 2D / 3D / 3-D / 4G / 5G
            or re.match(r"^(?:\.{2,3}|…+)\s*[A-Za-z]", text) is not None  # ... o'clock / … years old
            or (first["font"] == "OCR" and re.match(r"90\s+[a-z]", text) is not None)
        )
        and not re.match(r"^[A-Z]{1,2}[恤光射超盘卡]", text)  # T恤衫、X光 是中文释义续行，不是单字母词头
        and not PAGE_REF_RE.match(text)
        and not POS_LEAD_RE.match(text)  # n. 名词…… 是上一条的义项（扫描版没有斜体可以区分）
        and not re.fullmatch(r"[A-Za-z]{1,4}[.,，]\s*", line_text(spans))  # 单独一行的词性：ad. 被认成 Qd.
        and not (first["font"] == "OCR" and ocr_pos(text))
        and (families is None or italic_title or font_family(latin_span["font"]) in families)
        and (colors is None or latin_span.get("color") in colors)
        and (indent_limit is None or first["bbox"][0] <= indent_limit)
    )


def is_wordlist_heading(spans, text, families=None, page_height=None):
    """独立成行的词表页眉/页脚或标题：需有非正文词头字体（或 OCR 页眉/页脚位置）依据，不误伤正文词头与斜体续文。"""
    if not WORDLIST_HEADING_RE.match(text) or any(is_italic(s) for s in spans):
        return False
    first = head_span(spans)
    if first["font"] == "OCR":
        return page_height is not None and (
            first["bbox"][3] <= page_height * 0.09 or first["bbox"][1] >= page_height * 0.91
        )
    return bool(families) and font_family(first["font"]) not in families


def headword_families(lines, like=None):
    """词头字体族：占词条行 20% 以上的都算。一本书的词头可能混用两个字体族（外研初中 Times / TimesNewRoman）。"""
    like = like or (lambda l: starts_entry(l) and not UNIT_RE.match(line_text(l)))
    counts = Counter(font_family(head_span(l)["font"]) for l in lines if like(l))
    total = sum(counts.values())
    return {f for f, n in counts.items() if n >= total * 0.2}


def strong_marker(span):
    return is_ipa(span) or PAGE_REF_RE.fullmatch(span["text"].strip())


def entry_like(spans):
    """像词条的行：英文开头，同一行里还有中文释义。"""
    return starts_entry(spans) and any(CJK_RE.search(s["text"]) for s in spans)


def find_start_page(doc, lines_of=None):
    """单词表起始页：书的后半部分里，第一张有单元标题、且像单词表的页面。

    优先匹配带明确「单元词汇表 / Vocabulary in Each Unit / Words in Each Unit」标题且非歌谣/自评/课文注释的页；
    其次要求至少 5 处音标或页码引用，并且至少 5 行「英文 + 中文」的词条行；都找不到时依次放宽。
    """
    lines_of = lines_of or (lambda i: page_lines(doc[i]))
    all_back = [(i, lines_of(i)) for i in range(len(doc) // 2, len(doc))]

    def strong(lines):
        return sum(1 for l in lines for s in l if strong_marker(s)) >= 5

    def entries(lines):
        return sum(1 for l in lines if entry_like(l)) >= 5

    def is_non_wordlist(lines):
        return any(NON_WORDLIST_TITLE_RE.match(line_text(l)) for l in lines[:8])

    # 0) 明确标有「单元词汇表 / Vocabulary in Each Unit」且确有词条/音标的页（避开课文注释、歌谣与自我评价表）
    for i, lines in all_back:
        if is_non_wordlist(lines):
            continue
        if any(UNIT_WORDLIST_TITLE_RE.match(line_text(l)) for l in lines) and (strong(lines) or entries(lines)):
            return i

    pages = [
        (i, lines)
        for i, lines in all_back
        if not is_non_wordlist(lines) and any(UNIT_RE.match(line_text(l)) or UNIT_BANNER_RE.match(line_text(l)) for l in lines)
    ]

    def titled(lines):  # 页上有单词表的标题（译林初中七上的 Wordlist 只有词性、页码，没有中文）
        return any(WORDLIST_TITLE_RE.match(line_text(l)) for l in lines) and (strong(lines) or entries(lines))

    for test in (titled, lambda l: strong(l) and entries(l), entries, strong):
        for i, lines in pages:
            if test(lines):
                return i
    return None


def parse_entry(lines, hw_colors=None, allow_italic_titles=False):
    """把一个词条的若干行 span 解析成 {hw, ipa, senses, page, core}。"""
    spans = [s for l in lines for s in l]
    hw_parts, ipa_parts, senses, pages = [], [], [], []
    head = head_span(spans)
    core = is_bold(head)
    head_style = (font_family(head["font"]), is_bold(head), head.get("color"))
    phase = "hw"
    in_variant_paren = False
    prev_hw_span = None
    saw_hw_space = False

    def append_hw(piece, span_obj):
        nonlocal prev_hw_span, saw_hw_space
        if hw_parts and piece:
            if (
                saw_hw_space
                and not hw_parts[-1][-1:].isspace()
                and not hw_parts[-1].endswith(("(", "（", "-", "—"))
                and not piece[:1].isspace()
                and piece[:1] not in ".,;:!?)]）’'"
            ):
                hw_parts.append(" ")
            elif (
                hw_parts[-1][-1:].isalnum()
                and piece[:1].isalnum()
                and prev_hw_span is not None
            ):
                same_line = abs(span_obj["bbox"][1] - prev_hw_span["bbox"][1]) <= 4.0
                if not same_line or (span_obj["bbox"][0] - prev_hw_span["bbox"][2] >= 1.8):
                    hw_parts.append(" ")
        saw_hw_space = False
        hw_parts.append(piece)
        prev_hw_span = span_obj

    for idx, s in enumerate(spans):
        text = s["text"]
        if not is_ipa(s):
            for ref in PAGE_REF_RE.findall(text):
                pages.append(ref.replace(" ", ""))
            text = PAGE_REF_RE.sub("", text)
        if not text.strip():
            if phase == "hw" and hw_parts and any(ch in text for ch in (" ", "\t", "\u00a0", "\u2002", "\u2003")):
                saw_hw_space = True
            continue
        # 跨 span 的全角变体/可选词括号：fertiliser （ NAmE -izer ） /.../ n. 肥料；（ real ） estate agent
        if phase == "hw" and text.strip() == "（" and idx + 1 < len(spans) and (
            VARIANT_MARK_RE.match(spans[idx + 1]["text"].strip())
            or (idx + 2 < len(spans) and spans[idx + 2]["text"].strip() == "）" and re.fullmatch(r"[A-Za-z']{1,12}", spans[idx + 1]["text"].strip()))
        ):
            in_variant_paren = True
            append_hw("(" if not hw_parts else " (", s)
            continue
        if phase == "hw" and in_variant_paren and text.strip() == "）":
            in_variant_paren = False
            hw_parts.append(")")
            prev_hw_span = s
            continue
        if is_ipa(s) and phase == "body" and senses:
            senses[-1]["zh"] += decode_ipa(text, s["font"])  # 释义里引的别的词的音标：（= television /ˈtelɪvɪʒn/）
            continue
        if is_ipa(s):
            decoded = decode_ipa(text, s["font"])
            if not decoded.strip():
                continue  # 空白音标字体 span（如 ps-pep-4b 的 \uf020 空格）不能触发新开音标斜杠
            if ipa_parts and "".join(ipa_parts).count("/") % 2 == 0 and not decoded.lstrip().startswith("/"):
                ipa_parts.append(" /")  # 多段音标（Neil /niːl/ Armstrong /ˈɑːmstrɒŋ/）开启第二段音标
            phase = "ipa"
            ipa_parts.append(decoded)
            continue
        # 彩色词头册（如沪教高中蓝字词头 + 黑字英英释义）：遇到非词头颜色立即切入释义阶段，不把英英释义当词头或音标
        if hw_colors is not None and phase == "hw" and s.get("color") not in hw_colors:
            phase = "body"
        if phase == "hw" and is_italic(s) and text.strip() == "/":
            phase = "ipa"
            ipa_parts.append("/")  # 外研初中专名表偶见斜体排版的音标左斜杠（Zamenhof /.../）
            continue
        if phase == "hw" and is_italic(s) and (allow_italic_titles or is_italic(head) or (hw_colors is not None and s.get("color") in hw_colors)) and not POS_RE.match(text.strip()):
            append_hw(text, s)  # 专名表/斜体作品名（Journey to the West / Hamlet / Harry Potter / Steamboat Willie / I Ching）
            continue
        if phase == "hw" and is_italic(s) and not hw_parts and re.fullmatch(r"[a-z]{3,16}", text.strip()) and not POS_RE.match(text.strip()):
            append_hw(text, s)  # 斜体独立汉语借词（如译林小学 jiaozi / tangyuan）
            continue
        if phase == "hw" and is_italic(s) and hw_parts and re.fullmatch(r"[A-Za-z][A-Za-z'-]{1,18}", text.strip()) and not POS_RE.match(text.strip()):
            append_hw(text, s)  # 短语内斜体外来/音译词（如 play the pipa）
            continue
        if phase == "hw" and is_italic(s) and VARIANT_MARK_RE.match(text.strip()):
            append_hw(text, s)  # organise (NAmE -ize)：拼写变体标记，拆进 variant
            continue
        if phase == "ipa" and is_italic(s) and IPA_GLUE_RE.fullmatch(text):
            ipa_parts.append(text)  # /ˈætɪtjuːd; NAmE ˈætɪtuːd/
            continue
        if phase == "hw" and not is_italic(s):
            # 扫描版多段专名行（Aron /ˈærən/ Ralston /ˈrɔːlstən/、Oliver /.../，/.../ Twist、Hansel /.../ and Gretel /.../）：
            # 仅在闭合音标后紧跟大写专名续段（或 and + 大写专名）时剥离中间音标，绝不误吞 -tion 音标拆段（/ˌkɒntrɪˈbjuː/ʃən/ -> an）
            if s.get("font") == "OCR" and text.count("/") >= 2:
                text = re.sub(
                    r"\s*/[^/\u4e00-\u9fff]{1,24}/(?:[，,]\s*/[^/\u4e00-\u9fff]{1,24}/)?(?=\s*(?:and\s+)?[A-Z][a-z]{2,}\b(?![.&]))",
                    " ",
                    text,
                )
            # 正文字体里的「空格/右括号 + 斜杠」开始音标（如 fertiliser (NAmE-izer)/.../；斜杠后紧跟空格是并列短语 in good / bad shape，不是音标）
            # 扫描版无空格贴连 (r)/ 音标（如 summer/sAma(r)/n.夏天；夏季）回溯到前方的开斜杠，避免把 (r)/ 当成音标起点并吞掉中文释义
            slash = re.search(r"(?:^|[\s)])/(?!\s)", text)
            if s.get("font") == "OCR" and slash and text[slash.start()] == ")":
                m_ocr_ipa = re.search(r"(?<=[A-Za-z'’])/[^/\u4e00-\u9fff]{1,35}/", text[: slash.end()])
                if m_ocr_ipa:
                    slash = m_ocr_ipa
            cjk = HW_END_RE.search(text)
            if slash and (not cjk or slash.start() < cjk.start()):
                cut = slash.start() + (1 if text[slash.start()] == ")" else 0)
                append_hw(text[:cut], s)
                text = text[cut:].lstrip()
                phase = "ipa"
        if phase == "ipa" and not is_italic(s):
            joined = "".join(ipa_parts)
            opening = not joined and text.startswith("/")
            if opening or joined.count("/") % 2 == 1:  # 音标的斜杠还没闭合：到下一个斜杠为止都是音标
                if s.get("font") == "OCR":
                    # 扫描版音标内偶见 ʃ 被误识为 /（expectation /，ekspek"tei/an/），取汉字/词性前的最后一个闭合 /（用 HAN_RE 避开音标里的全角逗号，）
                    han_m = HAN_RE.search(text)
                    pos_m = re.search(r"\s+(?:n|v|vt|vi|adj|adv|prep|pron|conj|num|art|int|abbr)\.", text)
                    limit = min(han_m.start() if han_m else len(text), pos_m.start() if pos_m else len(text))
                    close = text.rfind("/", 1 if opening else 0, limit)
                else:
                    close = text.find("/", 1 if opening else 0)
                if close == -1:
                    ipa_parts.append(text)
                    continue
                ipa_parts.append(text[: close + 1])
                text = text[close + 1:]
                if not text.strip():
                    continue
        # 词组中插音标（人教四下：first /fɜːst/ floor、外研八下：Neil /niːl/ Armstrong /ˈɑːmstrɒŋ/、斜体作品名 Romeo /.../ and Juliet）：
        # 尚无任何释义/词性且后续同词头样式的非中文短英文 span 仍属词头本身
        if (
            phase == "ipa"
            and not senses
            and "".join(ipa_parts).count("(") == "".join(ipa_parts).count(")")
            and (not is_italic(s) or allow_italic_titles)
            and not CJK_RE.search(text)
            and not IPA_GLUE_RE.fullmatch(text)
            and not POS_LEAD_RE.match(text.strip())
            and (font_family(s["font"]), is_bold(s), s.get("color")) == head_style
            and re.match(r"^(?:[A-Za-z]|[1-9]\b)", text.strip())
            and len(text.split()) <= 4
            and (hw_colors is None or s.get("color") in hw_colors)
        ):
            m_trail_ipa = re.search(r"(?:^|\s)/([^\s/]*)$", text.rstrip())
            if m_trail_ipa:
                word_part = text.rstrip()[: m_trail_ipa.start()].rstrip()
                if word_part:
                    append_hw(" " + word_part, s)
                ipa_parts.append(" " + m_trail_ipa.group(0).lstrip())
                phase = "ipa"
            else:
                append_hw(" " + text, s)
                phase = "hw"
            continue
        if phase == "hw" and not is_italic(s):
            if not hw_parts:
                text = text.lstrip("\u3000\u2002\u2003\u2009\u00a0")
            cjk = HW_END_RE.search(text)
            if cjk:
                append_hw(text[: cjk.start()], s)
                text = text[cjk.start():]
                phase = "body"
            else:
                append_hw(text, s)
                continue
        if phase == "ipa" and not is_italic(s) and not CJK_RE.search(text) and IPA_GLUE_RE.fullmatch(text):
            ipa_parts.append(text)  # 音标两侧的斜杠/逗号、英美音标记 NAmE 有时用正文字体
            continue
        phase = "body"
        word = text.strip()
        open_pos = senses and senses[-1]["pos"] and not senses[-1]["zh"]
        if open_pos and (is_italic(s) or word == "&"):
            senses[-1]["pos"] += " " + word  # "adj." "&" "n." 分在几个 span 里
        elif is_italic(s) and POS_RE.match(word):
            senses.append({"pos": word, "zh": ""})
        else:
            if not senses:
                senses.append({"pos": "", "zh": ""})
            senses[-1]["zh"] += text

    hw = re.sub(r"\s+", " ", "".join(hw_parts)).strip()
    # 修复中英分界被吞进词头的大写前缀（T-shirt T / T-shirtT + 恤衫 -> T-shirt + T恤衫；X-ray X + 光照片 -> X-ray + X光照片）
    if senses:
        first_zh = senses[0]["zh"].lstrip()
        # 扫描版「一千」的「一」常被认成连字符粘在词头末尾（thousand - + 千 -> thousand + 一千）
        if hw.endswith(" -") and first_zh.startswith(("千", "百", "万")):
            hw = hw[:-2].rstrip()
            senses[0]["zh"] = "一" + first_zh
            first_zh = senses[0]["zh"]
        # 词头尾部的左方括号（hang on [ + 口] 稍等 -> hang on + [口] 稍等）与英文左括号接中文括号（(be) full of ( + 有)大量的 -> (be) full of + (有)大量的）
        if hw.endswith("[") and re.match(r"^(?:口|美|英|非正式|正式)\]", first_zh):
            hw = hw[:-1].rstrip()
            senses[0]["zh"] = "[" + first_zh
            first_zh = senses[0]["zh"]
        if hw.endswith(" (") and re.match(r"^[\u4e00-\u9fff]+[）)]", first_zh):
            hw = hw[:-2].rstrip()
            senses[0]["zh"] = "(" + first_zh
            first_zh = senses[0]["zh"]
        # 词头尾部重复了人名缩写/大写前缀（J. K. Rowling J. K. + 罗琳 / AC Milan AC + 米兰队）
        m_init = re.match(r"^((?:[A-Z]\.\s*){1,3})([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+((?:[A-Z]\.\s*){1,3})$", hw)
        if m_init and m_init.group(1).strip() == m_init.group(3).strip() and HAN_RE.match(first_zh):
            hw = f"{m_init.group(1)}{m_init.group(2)}".strip()
            senses[0]["zh"] = m_init.group(3).strip() + " " + first_zh
            first_zh = senses[0]["zh"]
        m_caps = re.match(r"^([A-Z]{2,3})\s+(.+?)\s+\1$", hw)
        if m_caps and HAN_RE.match(first_zh):
            hw = f"{m_caps.group(1)} {m_caps.group(2)}".strip()
            senses[0]["zh"] = m_caps.group(1) + " " + first_zh
            first_zh = senses[0]["zh"]
        from_ocr = bool(spans) and spans[0]["font"] == "OCR"
        # 扫描版左书名号《常被误识为 &（Frankenstein& 弗兰肯斯坦》 -> Frankenstein 《弗兰肯斯坦》）
        if from_ocr and hw.endswith("&") and ("》" in first_zh or "】" in first_zh) and "《" not in first_zh:
            hw = hw[:-1].rstrip()
            senses[0]["zh"] = "《" + first_zh.replace("】", "》")
            first_zh = senses[0]["zh"]
        if from_ocr and first_zh.startswith("&") and "》" in first_zh:
            senses[0]["zh"] = "《" + first_zh[1:]
            first_zh = senses[0]["zh"]
        m_pre = CJK_PREFIX_RE.match(hw)
        if m_pre and CJK_LATIN_HEAD_RE.match(first_zh):
            hw = (m_pre.group(1) or m_pre.group(3)).strip()
            senses[0]["zh"] = (m_pre.group(2) or m_pre.group(4)) + first_zh
            first_zh = senses[0]["zh"]
        # 词头与「某词的第三人称单数/过去式」中文语法说明之间无括号（外研三下 does    do + 的第三人称单数形式）
        m_gram = re.match(r"^([A-Za-z]+)\s+([A-Za-z]+)$", hw)
        if m_gram and re.match(r"^的(?:第三人称单数|过去式|复数|现在分词|比较级|最高级)", first_zh):
            hw = m_gram.group(1)
            senses[0]["zh"] = f"{m_gram.group(2)}{first_zh}"
            first_zh = senses[0]["zh"]
        # 中文释义开头的 …… 被误并入词头末尾（如冀教五上 of …… + 的、一年级起点一下 old …… + 岁的 / o'clock …… + 点钟；不动 How old ...?……）
        if hw.endswith(" ……") and HAN_RE.match(first_zh):
            hw = hw[:-3].rstrip()
            senses[0]["zh"] = "……" + first_zh
    from_ocr = bool(spans) and spans[0]["font"] == "OCR"
    if from_ocr and "/" in hw:
        # 在去掉末尾斜杠前区分闭合音标/误识音标（potential/ps、candidate/or、scent/sent、perhaps/pa）与真实并列词形（am/is、have/has）
        parts = hw.split("/")
        KNOWN_SLASH_PAIRS = {
            "am/is", "have/has", "a/an", "and/or", "good/well", "color/colour", "he/she", "him/her", "his/her",
            "at/on", "in/on", "to/with", "of/from", "of/about", "on/upon", "this/that", "is/are",
        }
        parallel = (
            hw.lower() in KNOWN_SLASH_PAIRS
            or (len(parts) == 2 and " " in hw and bool(re.fullmatch(r"[A-Za-z.']+(?:(?:\s*/\s*|\s+)[A-Za-z.']+)+", hw))
                and all(
                    bool(p.strip())
                    and all(
                        len(t) >= 2
                        and not re.fullmatch(r"(?:n|v|w|u|t|a|vt|vi|adj|adv|ad|adu|adi|prep|pron|conj|num|art|int|abbr)\.", t, re.I)
                        and (dicts.known(t) or t.lower() in {"is", "has", "an", "sb", "sth"})
                        for t in p.strip().split()
                    )
                    for p in parts
                ))
        )
        if not parallel:
            # 先剥离夹在多词专名中间的闭合扫描音标（仅紧跟大写专名续段，避免吞掉词性或 -tion 音标后缀）
            hw = re.sub(
                r"\s*/[^/\u4e00-\u9fff]{1,24}/(?:[，,]\s*/[^/\u4e00-\u9fff]{1,24}/)?(?=\s*(?:and\s+)?[A-Z][a-z]{2,}\b(?![.&]))",
                " ",
                hw,
            )
            hw = re.sub(r"\s+", " ", hw).strip()
            if "/" in hw:
                # 仅有一个闭合 / 且其后为空或词性（opening / 被 OCR 漏认，如 your lp:/ det.、young finn/ adj.、shake jerk/ v.、the United States Jjunartd 'sterts/）
                if hw.count("/") == 1:
                    before_s, after_s = hw.split("/", 1)
                    if not after_s.strip() or re.match(r"^(?:det|pron|n|v|vt|vi|adj|adv|prep|conj|num|art|int|abbr)\.", after_s.strip(), re.I):
                        btoks = before_s.strip().split()
                        if len(btoks) >= 2 and not dicts.known(before_s.strip()):
                            # 从右剥离未闭合音标段（带 :/' 或非词典词，或紧跟词性前的 1-2 个小写音标错词）
                            while len(btoks) > 1 and (
                                re.search(r"[:'ˈ]", btoks[-1])
                                or not dicts.known(btoks[-1])
                                or (bool(after_s.strip()) and btoks[-1].islower() and len(btoks) <= 3)
                            ):
                                btoks.pop()
                            hw = " ".join(btoks)
                if "/" in hw:
                    hw = hw.split("/", 1)[0].strip()  # 扫描版的音标认不准，常跟词头粘在一起：advocate/"aedvakert、pen/pen/
            # 音标中含全角符号（（r）、：）时后半段会落到 senses[0]["zh"] 开头，连同闭合 / 一起剥离
            if senses and "/" in senses[0]["zh"]:
                m_tail = re.match(r"^[^一-鿿]{1,24}/\s*(.*)$", senses[0]["zh"].lstrip())
                if m_tail:
                    senses[0]["zh"] = m_tail.group(1)
    hw = re.sub(r"\s*/\s*$", "", hw)  # 去掉连在词头字体里的音标左斜杠
    if from_ocr:
        hw = re.sub(r"\s+(?:Unit|Module|Lesson)[ .]?\d+\s*$", "", hw, flags=re.I).strip()  # 词尾误粘单元号（make a model plane Unit 5）
        hw = re.sub(r"(?:^|\s+)Word\s*List\s*$", "", hw, flags=re.I).strip()  # 词尾或独立页眉 Word List
    ref = ""
    # 无中文释义的短语末尾带页码括号（如译林初中 as good as (9)）：抽出到 ref，不留在词头里
    m_hw_ref = re.search(r"\s*[（(](\d{1,3})[）)]\s*$", hw)
    if m_hw_ref and not senses:
        ref = m_hw_ref.group(1)
        hw = hw[: m_hw_ref.start()].strip()
    variant = ""
    m = VARIANT_RE.search(hw)
    if m:
        variant = re.sub(r"\s+", " ", m.group(1)).strip()
        hw = (hw[: m.start()] + " " + hw[m.end():]).strip()
    ipa = re.sub(r"\s+", " ", "".join(ipa_parts)).strip()
    if ipa and not ipa.startswith("/"):
        ipa = "/" + ipa
    if ipa and not ipa.endswith("/"):
        ipa += "/"
    ipa = re.sub(r"/\s*,\s*/", "/, /", ipa)
    for sense in senses:
        sense["zh"] = re.sub(r"\s+", " ", sense["zh"]).strip()
        # 清除各出版社混入释义的页脚说明、页眉标题、引导点线与末尾页码标记（保留正文数字与 ……的/……点钟）
        sense["zh"] = re.sub(r"\s*[注社][：；:]\s*粗体词要求.*$", "", sense["zh"]).strip()
        sense["zh"] = re.sub(r"\s*[（(]注：黑体词为义务教育英语课程标准.*$", "", sense["zh"]).strip()
        sense["zh"] = re.sub(r"\s*\d*\s*说明[：；:]\s*未做标记的词汇.*?(?:只要求认读。|$)", " ", sense["zh"]).strip()
        sense["zh"] = re.sub(r"(?:\s*Words and expressions in alphabetical order)+", "", sense["zh"], flags=re.I).strip()
        sense["zh"] = re.sub(r"\s*[•·]*Words and Expressions in Each (?:Unit|Module)[•·]*", "", sense["zh"], flags=re.I).strip()
        sense["zh"] = re.sub(r"(?:\s*[（(]\s*\d{1,3}\s*[）)])*\s*(?:明明omm\s*)?\bWordlist\b", "", sense["zh"]).strip()
        sense["zh"] = re.sub(r"\.{6,}", "", sense["zh"]).strip()
        sense["zh"] = re.sub(r"\s*[（(]\s*S\d{1,2}\s*[）)]\s*$", "", sense["zh"]).strip()
        sense["zh"] = re.sub(r"^(?:[;；,，]\s*|\.\s+(?=[\u4e00-\u9fff]))", "", sense["zh"]).strip()
        sense["zh"] = re.sub(r"\s+", " ", sense["zh"]).strip()
        # 译林初中叠加中文后页码括号 (6) 可能排在中文前面，抽到 ref
        m_lead_ref = re.match(r"^[（(](\d{1,3})[）)]\s*(.+)$", sense["zh"])
        if m_lead_ref:
            if not ref:
                ref = m_lead_ref.group(1)
            sense["zh"] = m_lead_ref.group(2).strip()
        m = POS_LEAD_RE.match(sense["zh"])
        if m and not sense["pos"]:  # 词性没用斜体排时混在释义开头：n. 比萨饼、int.你好
            sense["pos"], sense["zh"] = m.group(1), m.group(2)
    if senses:
        tail_re = OCR_REF_TAIL_RE if from_ocr else REF_TAIL_RE
        m = tail_re.search(senses[-1]["zh"])
        if m:
            ref = m.group(1) or m.group(2)
            senses[-1]["zh"] = senses[-1]["zh"][: m.start()].rstrip()
        # 提取主课次/页码 ref 之后，再清除残余的重复括号页码（如冀教五上 ( 7 )( 4 )( 4 )）
        senses[-1]["zh"] = re.sub(r"(?:\s*[（(]\s*\d{1,3}\s*[）)])+\s*$", "", senses[-1]["zh"]).strip()
    senses = [s for s in senses if s["pos"] or s["zh"]]
    marks = hw[: len(hw) - len(hw.lstrip(STAR_MARKS + " "))]
    star = any(m in marks for m in "*△▲")
    hw = hw.lstrip(STAR_MARKS + " ").strip()
    entry = {"hw": hw, "ipa": ipa, "senses": senses, "page": pages[0] if pages else "", "core": core}
    if star:
        entry["star"] = True
    if "▫" in marks:
        entry["elective"] = True
    if from_ocr:
        entry["ocr"] = True
    if variant:
        entry["variant"] = variant
    if ref:
        entry["ref"] = ref
    return entry


def open_paren(entry_lines):
    """词头的英文括号没闭合（如 (NAmE ... / (also ...），下一行就是续行；
    若同行中文释义里已闭合括号（on earth (放在疑问词之后表示强调)），则不算未闭合。"""
    if len(entry_lines) != 1:
        return False
    full = line_text(entry_lines[0])
    head = HW_END_RE.split(full, 1)[0]
    if head.count("(") <= head.count(")"):
        return False
    return (full.count("(") + full.count("（")) > (full.count(")") + full.count("）"))


def _is_closed_paren_cont(entry_lines, spans):
    """前一条目存在未闭合括号（如 metre 米（美式英语： / child 孩子（复数形式为 / smell （smelt, smelled, / forecast (also / USA (= United States of），
    而当前行无音标、无独立页码且闭合该括号（如 meter）、children）、smelled）发出……、forecasted, forecasted)、well的比较级形式）、America）），应归为前条续行而非新词。
    仅用于文字层 PDF；扫描 OCR 行常见未闭合页码圆圈（⑥ 或误识 》，绝不能跨条吞并下一独立词条（如 grow/flower/well-rounded）。"""
    if not entry_lines:
        return False
    if any(s.get("font") == "OCR" for s in spans) or any(s.get("font") == "OCR" for s in entry_lines[-1]):
        return False
    prev_full = " ".join(line_text(l) for l in entry_lines)
    unclosed_cjk = prev_full.count("（") > prev_full.count("）")
    unclosed_asc = prev_full.count("(") > prev_full.count(")")
    if not (unclosed_cjk or unclosed_asc):
        return False
    txt = line_text(spans).strip()
    # 纯美式/变体拼写加音标闭合行（如 ps-pep-6b 的 metre 米（美式英语： + meter /.../）p.4），全行无汉字，绝不误并 jh-pep-7a found ）找到
    if unclosed_cjk and "）" in txt and not HAN_RE.search(txt):
        return True
    if any(is_ipa(s) for s in spans):
        return False
    if unclosed_cjk and "）" in txt and re.match(r"^[A-Za-z][A-Za-z0-9'’ ,.\-/]{0,30}(?:的[^）]{1,12})?[）)]", txt):
        return True
    if unclosed_asc and ")" in txt and not HAN_RE.search(txt.split(")", 1)[0]):
        before = txt.split(")", 1)[0].strip()
        if re.fullmatch(r"[A-Za-z0-9'’ ,.\-/]{1,35}", before):
            return True
    return False


def _char_weight(ch):
    if "\u4e00" <= ch <= "\u9fff" or "\u3000" <= ch <= "\u303f" or "\uff00" <= ch <= "\uffef":
        return 2.0
    if ch in "ilIjtfr.,;:'|/!()[] ":
        return 0.52
    if ch in "mwMW@":
        return 1.45
    return 1.0


def _split_ocr_by_blue_ink(page, lines):
    """扫描版彩色词表（如沪教高中选择性必修，蓝字词头 + 黑字英英释义/中文）：
    按 RGB 像素检测每行蓝墨水结束位置，把蓝字词头与黑字释义拆成带 color 的两个 span，复用彩色词头主流程。"""
    pix = page.get_pixmap(dpi=96)
    if pix.n < 3:
        return lines
    sx = pix.width / page.rect.width
    sy = pix.height / page.rect.height
    buf = pix.samples
    stride = pix.stride
    bpp = pix.n
    out = []
    for spans in lines:
        new_spans = []
        for s in spans:
            x0, y0, x1, y1 = s["bbox"]
            px0, px1 = max(0, int(x0 * sx)), min(pix.width, int(x1 * sx))
            py0, py1 = max(0, int(y0 * sy)), min(pix.height, int(y1 * sy))
            if px1 <= px0 or py1 <= py0:
                new_spans.append({**s, "color": 0x231F20})
                continue
            first_blue = -1
            last_blue = -1
            blue_cols = 0
            first_black_after = -1
            ys = range(py0, py1, 2) if py1 - py0 > 6 else range(py0, py1)
            for px in range(px0, px1):
                has_blue = False
                has_black = False
                off_x = px * bpp
                for py in ys:
                    idx = py * stride + off_x
                    r, g, b = buf[idx], buf[idx + 1], buf[idx + 2]
                    if b > r + 35 and b > 100:
                        has_blue = True
                        break
                    if r < 110 and g < 110 and b < 110 and -25 < (b - r) < 25:
                        has_black = True
                if has_blue:
                    if first_blue < 0:
                        first_blue = px
                    last_blue = px
                    blue_cols += 1
                elif has_black and last_blue >= 0 and first_black_after < 0:
                    first_black_after = px
                    break
            # 行首非蓝字（如缩进续行、纯黑英英释义、Phrases 标题）或仅有极细扫描噪点，标黑色
            if first_blue < 0 or blue_cols < 3 or (last_blue - first_blue) < 3 or (first_blue - px0) / sx > 8.0:
                new_spans.append({**s, "color": 0x231F20})
                continue
            # 整段均为蓝字（如独立词头或 Unit 标题）标蓝色
            if first_black_after < 0:
                new_spans.append({**s, "color": 0x0083CA})
                continue
            # 蓝转黑混合行：按字符相对宽度定位最接近蓝字右边界的空白或斜杠/括号边界
            txt = s["text"]
            target_frac = ((last_blue + 1) - px0) / max(1.0, (px1 - px0))
            weights = [_char_weight(c) for c in txt]
            total_w = sum(weights) or 1.0
            cum = 0.0
            cands = []
            for idx, (ch, w) in enumerate(zip(txt, weights)):
                frac = cum / total_w
                if idx > 0 and ch in " /（([":
                    cands.append((abs(frac - target_frac), idx, frac))
                cum += w
            if not cands:
                new_spans.append({**s, "color": 0x0083CA})
                continue
            cands.sort(key=lambda x: x[0])
            best_dist, best_idx, best_frac = cands[0]
            # 若最接近切点落在紧随其后的英英释义开头虚词（a/an/the/to/as）之后，优先退回紧邻的前一空格
            head_probe = txt[:best_idx].rstrip()
            if re.search(r" (?:a|an|the|to|as)$", head_probe):
                prev_space = head_probe.rfind(" ")
                if prev_space > 0:
                    prev_dist = next((d for d, i, _ in cands if i == prev_space), 999.0)
                    if prev_dist <= best_dist + 0.06:
                        best_idx = prev_space
            head_txt = txt[:best_idx].rstrip()
            rest_txt = txt[best_idx:].lstrip()
            if not head_txt or not rest_txt:
                new_spans.append({**s, "color": 0x0083CA if head_txt else 0x231F20})
                continue
            split_x = (last_blue + 1) / sx
            new_spans.append({**s, "text": head_txt + " ", "color": 0x0083CA, "bbox": (x0, y0, split_x, y1)})
            new_spans.append({**s, "text": rest_txt + " ", "color": 0x231F20, "bbox": (split_x, y0, x1, y1)})
        out.append(new_spans)
    # 单栏彩色词表页（如沪教选择性必修奇偶页分别在 x≈56 与 x≈67 起行，英英释义续行缩进约 +12pt）：
    # 逐页计算蓝字左边界，将单栏缩进的误判蓝字续行改回黑色，防止把 more/something/fear 等英文释义拆成假词头
    blue_xs = sorted(
        l[0]["bbox"][0] for l in out
        if l and l[0].get("color") == 0x0083CA and not UNIT_RE.match(line_text(l))
    )
    if len(blue_xs) >= 6:
        margin = blue_xs[len(blue_xs) // 10]
        has_right_col = sum(1 for x in blue_xs if x - margin > 120) >= 4
        if not has_right_col:
            for l in out:
                if l and l[0].get("color") == 0x0083CA and not UNIT_RE.match(line_text(l)):
                    if l[0]["bbox"][0] - margin > 8.5:
                        for s in l:
                            s["color"] = 0x231F20
    return out


def _has_blue_ocr_wordlist(doc, ocr_pages):
    """快速判断扫描版词表是否采用蓝字词头（如沪教高中选择性必修 Words and phrases by unit），返回起始页号或 None。"""
    for pno in sorted(ocr_pages):
        obs = ocr_pages[pno]
        if any("Words and phrases by unit" in o.get("text", "") for o in obs):
            pix = doc[pno].get_pixmap(dpi=72)
            if pix.n >= 3:
                return pno
    return None


def extract_book(pdf_path):
    doc = fitz.open(pdf_path)
    book_id = Path(pdf_path).stem
    ocr_pages = ocr.load(book_id)
    cjk_pages = ocr.load_cjk_overlay(book_id)
    blue_start = _has_blue_ocr_wordlist(doc, ocr_pages) if ocr_pages else None

    def lines_of(i):
        lines = page_lines(doc[i], ocr_pages.get(i), cjk_pages.get(i))
        if blue_start is not None and i >= blue_start and i in ocr_pages and not doc[i].get_text().strip():
            lines = _split_ocr_by_blue_ink(doc[i], lines)
        return lines

    result = extract_lines(doc, lines_of)
    entries = [e for u in result["units"] for e in u["entries"]] or result.get("index", [])
    if entries and sum(1 for e in entries if e.get("ocr")) > len(entries) / 2:
        result["ocr"] = True  # 大部分词条来自 OCR 才算扫描版；有文字层的书里偶尔一页图片不算
    return result


def find_index_page(doc, lines_of):
    """没有按单元表时找字母序总表：后半本里第一张有字母标题（A / Aa）、且至少 15 行英文+中文词条的页。"""
    for i in range(len(doc) // 2, len(doc)):
        lines = lines_of(i)
        letters = sum(1 for l in lines if re.fullmatch(LETTER_HEADING, line_text(l)))
        if letters and sum(1 for l in lines if index_like(l)) >= 15:
            return i
    return None


def is_note_continuation(page_idx, spans, text, note_bottom, families):
    """紧跟在已跳过「注：…」下方的折行注脚续行（如「汇。后面的数字表示…」），避免拼进上一词条。"""
    if note_bottom is None or page_idx != note_bottom[0]:
        return False
    if starts_entry(spans, families) or UNIT_RE.match(text) or STOP_RE.match(text) or INDEX_END_RE.match(text):
        return False
    return -10 <= spans[0]["bbox"][1] - note_bottom[1] <= 20


def extract_lines(doc, lines_of):
    start = find_start_page(doc, lines_of)
    if start is None:
        # 只有字母序总表的书（沪教小学三年级）：单元靠总表里每个词的单元号（U3）在 normalize 里重建
        index_start = find_index_page(doc, lines_of)
        if index_start is None:
            return {"units": [], "warnings": ["未找到按单元单词表"]}
        families = headword_families(lines_of(index_start), index_like)
        lines = ((i, spans) for i in range(index_start, len(doc)) for spans in lines_of(i))
        return {"pages": [index_start, index_start], "units": [], "index": extract_index(lines, families),
                "indexOnly": True, "warnings": ["没有按单元表，按总表的单元号分单元"]}
    units, warnings = [], []
    current = None
    entry_lines = []
    # 词头字体族与彩色词头逐页统计、取前 8 页的并集：外研初中七上的预备篇和正文用的是两种 Times
    sample_pages = [lines_of(i) for i in range(start, min(start + 8, len(doc)))]
    families = set().union(*(headword_families(pl) for pl in sample_pages))
    hw_colors = headword_colors([l for pl in sample_pages for l in pl])
    # 北师大初高中顶层为 Unit / UNIT N TITLE，下属 Lesson 1..3 为课次子标题；以顶层 Unit 归单元，避免跨 Unit 同名 Lesson 错合并
    has_top_units = any(
        UNIT_BANNER_RE.match(line_text(l)) or re.fullmatch(r"Unit[ .]?\d+", line_text(l), re.I)
        for pl in sample_pages for l in pl
    )
    # 单栏扫描词表（如沪教高中选择性必修）：识别词头左边界，过滤缩进折行的英英释义续行
    indent_limit = None
    if hw_colors is None:
        sample_starts = sorted(
            head_span(l)["bbox"][0]
            for pl in sample_pages
            for l in pl
            if starts_entry(l, families) and not UNIT_RE.match(line_text(l))
        )
        if len(sample_starts) >= 20:
            margin = sample_starts[len(sample_starts) // 10]
            # 确认是单栏（不存在大跨度右栏簇）且存在显著缩进续行簇
            has_right_col = sum(1 for x in sample_starts if x - margin > 120) >= 5
            at_margin = sum(1 for x in sample_starts if abs(x - margin) <= 5)
            indented = sum(1 for x in sample_starts if 9 <= x - margin <= 35)
            if not has_right_col and at_margin >= len(sample_starts) * 0.55 and indented >= 4:
                indent_limit = margin + 8
    section = 0
    in_proper_nouns = False

    def flush():
        if entry_lines and current is not None:
            entry = parse_entry(entry_lines, hw_colors=hw_colors, allow_italic_titles=(current["name"] == "Proper names"))
            if not entry["hw"]:
                warnings.append(f"{current['name']}: 空词头 {line_text(entry_lines[0])!r}")
            else:
                if in_proper_nouns:
                    entry["properSection"] = True
                current["entries"].append(entry)
        entry_lines.clear()

    lines = ((i, spans) for i in range(start, len(doc)) for spans in lines_of(i))
    prev = None
    note_bottom = None
    for i, spans in lines:
        text = line_text(spans)
        last, prev = prev, spans
        # 北师大七上 Vocabulary in Each Unit 的预备单元 Get Ready A..E（无 Unit 标题时作为单元保留）
        m_gr = re.fullmatch(r"Get\s*Ready\s*([A-E])", text, re.I)
        if m_gr and (current is None or current["name"].startswith("Get Ready")):
            flush()
            uname = f"Get Ready {m_gr.group(1).upper()}"
            key = (section, uname.replace(" ", "").lower())
            current = next((u for u in units if u["key"] == key), None)
            if current is None:
                current = {"name": uname, "key": key, "entries": []}
                units.append(current)
            continue
        # 北师大初中（Places / Places and Names）与外研初中（Proper names）末尾独立专名附表，保留为独立板块而非混入末单元
        m_pl = re.fullmatch(r"Places(?:\s+and\s+Names)?|P?\s*roper\s+names", text, re.I)
        if m_pl and units:
            flush()
            low = text.lower()
            if "roper" in low:
                uname = "Proper names"
            elif "and" in low:
                uname = "Places and Names"
            else:
                uname = "Places"
            key = (section, uname.replace(" ", "").lower())
            current = next((u for u in units if u["key"] == key), None)
            if current is None:
                current = {"name": uname, "key": key, "entries": []}
                units.append(current)
            continue
        if current and current["name"] == "Proper names" and text == "Others":
            continue  # 外研初中九下 Proper names 内的「Others」小类标题，非词条
        if units and re.fullmatch(r"Proper\s+nouns?", text, re.I):
            flush()
            in_proper_nouns = True
            continue
        if SKIP_RE.match(text):
            if NOTE_START_RE.match(text) and not text.endswith(("。", "）", ")")):
                note_bottom = (i, spans[0]["bbox"][3])
            continue
        if is_note_continuation(i, spans, text, note_bottom, families):
            note_bottom = None if text.endswith(("。", "）", ")")) else (i, spans[0]["bbox"][3])
            continue
        note_bottom = None
        # 字母标题自成一行；和上一行在同一视觉行上的单个字母是释义的一部分（X-ray … n. X光 的「X」）
        letter_in_row = len(text) <= 2 and last is not None and same_row(last, spans)
        if STOP_RE.match(text) and units and not letter_in_row:  # 第一个单元之前的 Vocabulary 是词表自己的标题
            flush()
            index = extract_index(lines, families)
            return {"pages": [start, i], "units": finish_units(units), "index": index, "warnings": warnings}
        if units and WORDLIST_TITLE_RE.match(text) and current and current["entries"] and not index_like(spans) and not CJK_RE.search(text):
            section += 1  # 又一张词表开始了（外研初中七上：预备篇 Module 1–4 之后是正文 Module 1–10）；排除以 vocabulary 开头的普通词条行
        page_h = doc[i].rect.height if hasattr(doc[i], "rect") else None
        if is_wordlist_heading(spans, text, families, page_h):
            continue
        m_banner = UNIT_BANNER_RE.match(text)
        if m_banner:
            flush()
            norm_unit = f"Unit {m_banner.group(1)}"
            key = (section, norm_unit.replace(" ", "").lower())
            current = next((u for u in units if u["key"] == key), None)
            if current is None:
                current = {"name": norm_unit, "key": key, "entries": []}
                units.append(current)
            continue
        if UNIT_RE.match(text) and spans[0]["bbox"][3] < 35:
            continue  # 页眉里的 Starter / Unit 3 不是单元标题
        if UNIT_RE.match(text):
            if has_top_units and re.fullmatch(r"Lesson[ .]?\d+", text, re.I):
                continue  # 顶层已按 Unit 归单元时，下属 Lesson 1/2/3 作为栏内子标题跳过，不跨 Unit 错合
            flush()
            norm_unit = re.sub(
                r"^(Unit|Module|Lesson)[ .]+(\d+)$",
                lambda m: f"{m.group(1).capitalize() if m.group(1)[0].islower() else m.group(1)} {m.group(2)}",
                text,
                flags=re.I,
            )
            # 扫描版 Unit 3 常被误识为 UnitS（ocr.py 默认 S->5）：若紧接在 Unit 2 之后且尚未出现 Unit 3，按顺序还原为 Unit 3
            raw_h = head_span(spans).get("raw_heading", "")
            if raw_h and re.search(r"[sS]$", raw_h) and norm_unit == "Unit 5" and current and current["name"] == "Unit 2":
                if not any(u["name"] == "Unit 3" for u in units):
                    norm_unit = "Unit 3"
            # 同一个单元标题可能画了两遍（全角 Ｕｎｉｔ１ 上再叠一层 Unit 1），而且叠加层排在整页内容之后：
            # 同一张词表里重复的标题切回已有单元，不新开空单元
            key = (section, norm_unit.replace(" ", "").lower())
            current = next((u for u in units if u["key"] == key), None)
            if current is None:
                current = {"name": norm_unit, "key": key, "entries": []}
                units.append(current)
            continue
        if current is None:
            continue
        # 折行缩进词头续写（如人教高中 Inner Mongolia Autonomous / Region、Jean Anthelme / \u2003 Brillat-Savarin、
        # Tadpoles Searching for / Mama、外研初中 Ministry of Environmental / Protection、沪教高中 Outstanding Contributor... / Protection）：
        # 前行尚无中文释义、本行位于同栏且明显右缩进（或以全角/em 空格缩进开头）时并入当前词条，不误开新条
        first_s = head_span(spans)
        prev_x = head_span(entry_lines[0])["bbox"][0] if entry_lines else 0.0
        nxt_x = first_s["bbox"][0]
        em_indented = bool(spans) and spans[0]["text"].startswith(("   ", "\u2003", "\u3000"))
        wrapped_hw = (
            bool(entry_lines)
            and first_s.get("font") != "OCR"
            and not any(CJK_RE.search(s["text"]) for l in entry_lines for s in l)
            and not any(is_italic(s) and POS_RE.match(s["text"].strip()) for l in entry_lines for s in l)
            and ((5.0 < nxt_x - prev_x < 40.0) or (em_indented and abs(nxt_x - prev_x) < 15.0))
            and (hw_colors is None or (all(s.get("color") in hw_colors for l in entry_lines for s in l if s["text"].strip()) and first_s.get("color") in hw_colors))
        )
        same_row_note = (
            bool(entry_lines)
            and first_s.get("font") != "OCR"
            and same_row(entry_lines[-1], spans)
            and nxt_x > prev_x + 30.0
        )
        if (
            starts_entry(spans, families, hw_colors, indent_limit, allow_italic_titles=(current["name"] == "Proper names"))
            and not open_paren(entry_lines)
            and not _is_closed_paren_cont(entry_lines, spans)
            and not same_row_note
            and not wrapped_hw
        ):
            flush()
            entry_lines.append(spans)
        elif entry_lines:
            entry_lines.append(spans)
        else:
            warnings.append(f"{current['name']}: 孤立续行 {text!r}")
    flush()
    warnings.append("没遇到结束标记，单词表可能延伸到书末")
    return {"pages": [start, len(doc) - 1], "units": finish_units(units), "index": [], "warnings": warnings}


def finish_units(units):
    """去掉内部用的 key；前一张词表里和后面重名的单元加上 Starter 前缀（外研初中七上的预备篇）。"""
    later = {}
    for u in units:
        later.setdefault(u["key"][1], []).append(u["key"][0])
    out = []
    for u in units:
        name = u["name"]
        if u["key"][0] < max(later[u["key"][1]]):
            name = f"Starter {name}"
        out.append({"name": name, "entries": u["entries"]})
    return out


def index_like(spans):
    """总表词条的开头行：英文开头，这一行自带汉字释义、音标或页码（排除居中的词表标题如 Word List））。"""
    return (
        starts_entry(spans)
        and not WORDLIST_TITLE_RE.match(line_text(spans))
        and any(strong_marker(s) or HAN_RE.search(s["text"]) for s in spans)
    )


def extract_index(lines, families):
    """按单元表之后的字母序总表，供 QA 核对；带课次/单元号的总表还用来补全按单元表（见 normalize）。

    总表后面常接着练习页、课堂用语、编者名单，这些行没有中文释义/音标/页码，不算词条；
    再遇到单元标题说明进了另一个按单元的附录（如 Useful expressions），总表到此为止。

    字母序「从头开始」时（见 restarted）先挂起、不收词，直到首字母回到挂起前的位置再继续：
    冀教左栏 W 部之后插了一张人名地名表（Benny、Mary……），W 部剩下的词在右栏。
    只在挂起的那一页内恢复，翻页还没恢复就结束：外研小学总表后的第二张词表、沪教初中总表后的
    初中词汇总表都是从 a 重新排起。
    """
    words, entry_lines = [], []
    lines = list(lines)
    # 总表的黑体词头可能和按单元表不是一个字体族（冀教）：再加上总表开头一段的词头字体族。
    # 总表后面的不规则动词表等用的是别的字体，不会混进来。
    families = families | headword_families([l for _, l in lines[:80]], index_like)

    # 记录字母序主条目的首字母，避免子词组（如 boat 下的 dragon boat）把游标从 b 错推到 d 导致后一条 bread 误触发 restarted
    last_main_alpha = ""

    def flush():
        nonlocal last_main_alpha
        spans = [s for l in entry_lines for s in l]
        if spans and any(strong_marker(s) or CJK_RE.search(s["text"]) for s in spans):
            entry = parse_entry(entry_lines)
            if entry["hw"]:
                words.append(entry)
                toks = [t.lower() for t in re.findall(r"[A-Za-z]+", entry["hw"])]
                if toks:
                    ch = toks[0][0]
                    is_sub_phrase = bool(last_main_alpha) and len(toks) >= 2 and any(t[0] == last_main_alpha for t in toks[1:])
                    # 只接受正常字母序推进（前进 0..3 个字母），且首词误识（如 QCrOSS from）不能把游标直接拉到 q
                    if not last_main_alpha:
                        if ch <= "c":
                            last_main_alpha = ch
                    elif not is_sub_phrase and ord(last_main_alpha) <= ord(ch) <= ord(last_main_alpha) + 3:
                        last_main_alpha = ch
        entry_lines.clear()

    def head_tokens(spans):
        head = CJK_RE.split(line_text(spans).lstrip(STAR_MARKS), 1)[0]
        return [t.lower() for t in re.findall(r"[A-Za-z]+", head)]

    def restarted(spans):
        """字母序往回跳：总表结束了，或者中间插了别的表。"""
        if len(words) < 5 or not last_main_alpha or not starts_entry(spans, families):
            return False
        prev = last_main_alpha
        tokens = head_tokens(spans)
        # 词组子条目不算：responsibility 下面的 be responsible for 含有首字母相同的词
        # 往回跳了两个字母以上（z 之后的 Goldilocks 故事页、W 部中间插的人名表）
        return bool(tokens) and ord(tokens[0][0]) <= ord(prev) - 2 and not any(t[0] == prev for t in tokens)

    suspended = None  # 挂起时所在的页
    note_bottom = None

    for page, spans in lines:
        text = line_text(spans)
        if INDEX_END_RE.match(text) or UNIT_RE.match(text) or is_credits(text):
            break
        if SKIP_RE.match(text) or STOP_RE.match(text):  # 要在 restarted 之前：页眉 Appendices 也是词头字体
            if NOTE_START_RE.match(text) and not text.endswith(("。", "）", ")")):
                note_bottom = (page, spans[0]["bbox"][3])
            continue
        if is_note_continuation(page, spans, text, note_bottom, families):
            note_bottom = None if text.endswith(("。", "）", ")")) else (page, spans[0]["bbox"][3])
            continue
        note_bottom = None
        if suspended is not None:
            if page != suspended:
                break
            tokens = head_tokens(spans) if index_like(spans) else []
            if not tokens or tokens[0][0] < words[-1]["hw"][:1].lower():
                continue
            suspended = None
        if restarted(spans):
            flush()
            if restarted(spans):
                suspended = page
                continue
        if starts_entry(spans, families) and not _is_closed_paren_cont(entry_lines, spans):
            flush()
            entry_lines.append(spans)
        elif entry_lines:
            entry_lines.append(spans)
    flush()
    return words


def main(ids=None):
    books = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    if ids:
        books = [b for b in books if b["id"] in ids]
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    missing = [b["id"] for b in books if not (PDF_DIR / f"{b['id']}.pdf").exists()]
    if missing:
        print(f"extract: 跳过 {len(missing)} 本未下载的书")
    for b in books:
        pdf = PDF_DIR / f"{b['id']}.pdf"
        if not pdf.exists():
            continue
        result = {"id": b["id"], **extract_book(pdf)}
        (EXTRACT_DIR / f"{b['id']}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        n = sum(len(u["entries"]) for u in result["units"])
        print(f"extract: {b['id']} {len(result['units'])} 单元 {n} 词条 {len(result['warnings'])} 警告")

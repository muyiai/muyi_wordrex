"""三种版式各一个样例，span 照真实 PDF 里取到的字体和文字构造。"""
import pytest

from tw import ocr
from tw.extract import decode_ipa, extract_lines, order_columns, parse_entry, starts_entry

IPA = "Ipa-samdUclphon1SILDoulos"


def span(text, font, flags=0, bbox=(62.0, 100.0, 200.0, 112.0)):
    return {"text": text, "font": font, "flags": flags, "size": 12, "bbox": bbox}


def pua(ascii_text):
    return "".join(chr(0xF000 + ord(c)) for c in ascii_text)


def test_decode_ipa():
    assert decode_ipa(pua('/"rU:l@(r)/')) == "/ˈrʊːlə(r)/"
    assert decode_ipa("kVl@(r)") == "kʌlə(r)"
    assert decode_ipa(pua('/%redZI"streISn/')) == "/ˌredʒɪˈstreɪʃn/"
    assert decode_ipa("'be!s;b0ː", "CBIPA") == "ˈbeɪsˌbɔː"  # 外研初中
    assert decode_ipa("/pəˈtenʃl/", "IPAPANNEW") == "/pəˈtenʃl/"  # 已经是 Unicode，不转换
    assert decode_ipa("/3dZFmRn/", "TimesKKPhoneticNewRoman") == "/ˈdʒɜmən/"  # 沪教：German
    assert decode_ipa("TeR(r)", "TimesKKPhoneticNewRoman") == "tʃeə(r)"  # 译林：chair


def test_primary_layout():
    # 小学 PEP：粗体词头 + 私用区音标 + 中文和页码在同一个 span
    line = [span("pencil box", "ComicSansMS-Bold"), span(pua('/"pensl "bQks/ '), IPA), span("铅笔盒 p.8", "FZKTJW--GB1-0")]
    e = parse_entry([line])
    assert e == {"hw": "pencil box", "ipa": "/ˈpensl ˈbɒks/", "senses": [{"pos": "", "zh": "铅笔盒"}],
                 "page": "p.8", "core": True}


def test_junior_layout_wrapped_with_page_ref_line():
    # 初中人教：斜杠在词头字体里，释义折行，页码单独一行；白体词头 = 非核心词
    lines = [
        [span("telephone /", "ArnoPro-Regular"), span("telIf@Un", IPA), span("/ ", "ArnoPro-Smbd")],
        [span("n.", "ArnoPro-Italic"), span("电话；电话机", "FZSSJW--GB1-0")],
        [span("p.4", "ArnoPro-Regular")],
    ]
    e = parse_entry(lines)
    assert e["hw"] == "telephone"
    assert e["ipa"] == "/telɪfəʊn/"
    assert e["senses"] == [{"pos": "n.", "zh": "电话；电话机"}]
    assert e["page"] == "p.4"
    assert e["core"] is False


def test_senior_layout_multi_sense_and_variant():
    # 高中人教：多义项分行，词性用 "&" 连接，NAmE 拼写变体
    lines = [
        [span("organise ", "DIN-Medium"), span("(", "DIN-Medium"), span("NAmE", "Times-Italic"),
         span(" -ize)", "DIN-Medium"), span(pua('/"O:g@naIz/'), IPA)],
        [span("vt. ", "Times-Italic"), span("&", "Times-Roman"), span(" vi.", "Times-Italic"), span("组织", "FZZDXJW")],
        [span("n. ", "Times-Italic"), span("组织者", "FZZDXJW")],
    ]
    e = parse_entry(lines)
    assert e["hw"] == "organise"
    assert e["variant"] == "NAmE -ize"
    assert e["ipa"] == "/ˈɔːgənaɪz/"
    assert e["senses"] == [{"pos": "vt. & vi.", "zh": "组织"}, {"pos": "n.", "zh": "组织者"}]


def test_ipa_with_american_variant():
    line = [span("attitude", "DIN-Medium"), span(pua('/"{tItju:d; '), IPA), span("NAmE", "Times-Italic"),
            span(pua(' "{tItu:d/'), IPA), span("n.", "Times-Italic"), span("态度", "FZZDXJW")]
    e = parse_entry([line])
    assert e["ipa"] == "/ˈætɪtjuːd; NAmE ˈætɪtuːd/"
    assert e["senses"] == [{"pos": "n.", "zh": "态度"}]


def test_starts_entry():
    assert starts_entry([span("ruler", "ComicSansMS-Bold")])
    assert not starts_entry([span("n.", "Times-Italic")])
    assert not starts_entry([span("p.S9", "ArnoPro-Regular")])
    assert not starts_entry([span("（美国）全国篮球协会", "FZSSJW")])
    # 标题字体画的装饰字母不是词条
    assert not starts_entry([span("pp", "Geometric706BT-BlackA")], families={"ComicSansMS"})
    assert starts_entry([span("plate", "ComicSansMS")], families={"ComicSansMS"})
    # 选学标记 * 单独一个 span
    assert starts_entry([span("* ", "Symbol"), span("hello", "Times-Bold")], families={"Times"})


def _wy_entry(hw, pos, zh, y):
    spans = [span(hw + " ", "SabonLTStd-Roman", bbox=(62.0, y, 160.0, y + 12))]
    if pos:
        spans.append(span(pos, "SabonLTStd-Italic", flags=2, bbox=(160.0, y, 180.0, y + 12)))
    if zh:
        spans.append(span(zh, "FZSSK--GBK1-0", bbox=(182.0, y, 300.0, y + 12)))
    return spans


def test_extract_lines_skips_wordlist_headers_and_footers_preserving_wraps_and_english():
    # 模拟外研高中双页结构：奇数页底页脚 + 页码，偶数页顶页眉；含跨页续行、合法英文释义、真实 vocabulary 词条
    page0 = []
    page1 = [
        [span("Words and expressions", "CenturyGothic-Bold", flags=16, bbox=(64.0, 32.0, 272.0, 58.0))],
        [span("UNIT 5", "CenturyGothic-Bold", flags=16, bbox=(67.0, 92.0, 108.0, 112.0))],
        _wy_entry("color", "n.", "（= colour）颜色", 120.0),
        _wy_entry("TV", "n.", "（= television）电视", 144.0),
        _wy_entry("vocabulary", "n.", "词汇", 168.0),
        [span("vocabulary", "SabonLTStd-Roman", bbox=(62.0, 192.0, 120.0, 204.0))],
        [span("n.", "SabonLTStd-Italic", flags=2, bbox=(62.0, 216.0, 80.0, 228.0)),
         span("词汇量", "FZSSK--GBK1-0", bbox=(82.0, 216.0, 140.0, 228.0))],
        _wy_entry("system", "n.", "系统", 240.0),
        _wy_entry("apple", "n.", "苹果", 264.0),
        _wy_entry("book", "n.", "书", 288.0),
        _wy_entry("chair", "n.", "椅子", 312.0),
        _wy_entry("desk", "n.", "书桌", 336.0),
        _wy_entry("kill two birds with one stone", "", "一举两得， ", 699.0),
        [span("Words and expressions", "CenturyGothic-Bold", flags=16, bbox=(389.0, 784.0, 500.0, 799.0))],
        [span("111", "CenturyGothic-Bold", flags=16, bbox=(521.0, 784.0, 540.0, 799.0))],
    ]
    page2 = [
        [span("Words and expressions", "CenturyGothic-Bold", flags=16, bbox=(59.0, 32.0, 267.0, 58.0))],
        # 跨页续行：紧接在页眉之后，仍应拼回上一词条
        [span("一箭双雕", "FZSSK--GBK1-0", bbox=(71.0, 95.0, 120.0, 107.0))],
        _wy_entry("alpha", "n.", "阿尔法", 120.0),
        _wy_entry("beta", "n.", "贝塔", 144.0),
        _wy_entry("gamma", "n.", "伽马", 168.0),
        _wy_entry("delta", "n.", "德尔塔", 192.0),
        _wy_entry("epsilon", "n.", "艾普西隆", 216.0),
        _wy_entry("zeta", "n.", "泽塔", 240.0),
        _wy_entry("eta", "n.", "埃塔", 264.0),
        _wy_entry("theta", "n.", "西塔", 288.0),
        _wy_entry("last", "adj.", "最后的", 312.0),
        [span("Words and expressions", "CenturyGothic-Bold", flags=16, bbox=(389.0, 784.0, 500.0, 799.0))],
        [span("113", "CenturyGothic-Bold", flags=16, bbox=(521.0, 784.0, 540.0, 799.0))],
    ]
    page3 = [
        [span("Vocabulary", "CenturyGothic-Bold", flags=16, bbox=(59.0, 32.0, 166.0, 58.0))],
        [span("A", "CenturyGothic-Bold", flags=16, bbox=(62.0, 92.0, 73.0, 112.0))],
        _wy_entry("apple", "n.", "苹果", 120.0),
        _wy_entry("apricot", "n.", "杏子", 144.0),
        _wy_entry("arm", "n.", "手臂", 168.0),
        _wy_entry("art", "n.", "艺术", 192.0),
        _wy_entry("ask", "v.", "问", 216.0),
        _wy_entry("aunt", "n.", "阿姨", 240.0),
        _wy_entry("autumn", "n.", "秋天", 264.0),
        _wy_entry("awake", "adj.", "醒着的", 288.0),
        _wy_entry("award", "n.", "奖品", 312.0),
        _wy_entry("aware", "adj.", "意识到的", 336.0),
        _wy_entry("awful", "adj.", "糟糕的", 360.0),
        _wy_entry("awkward", "adj.", "尴尬的", 384.0),
        _wy_entry("away", "adv.", "离开", 408.0),
        [span("Vocabulary", "CenturyGothic-Bold", flags=16, bbox=(443.0, 784.0, 500.0, 799.0))],
    ]
    pages = [page0, page0, page0, page1, page2, page3]
    res = extract_lines(pages, lambda i: pages[i])

    assert len(res["units"]) == 1
    entries = {e["hw"]: e for e in res["units"][0]["entries"]}
    assert entries["color"]["senses"] == [{"pos": "n.", "zh": "（= colour）颜色"}]
    assert entries["TV"]["senses"] == [{"pos": "n.", "zh": "（= television）电视"}]
    # 两次出现的 vocabulary 词条都完整保留，不因标题正则被误跳过
    vocab_entries = [e for e in res["units"][0]["entries"] if e["hw"] == "vocabulary"]
    assert [e["senses"] for e in vocab_entries] == [
        [{"pos": "n.", "zh": "词汇"}],
        [{"pos": "n.", "zh": "词汇量"}],
    ]
    # 跨页续行保留，且不混入页脚/页眉的 Words and expressions
    assert entries["kill two birds with one stone"]["senses"] == [{"pos": "", "zh": "一举两得， 一箭双雕"}]
    assert entries["last"]["senses"] == [{"pos": "adj.", "zh": "最后的"}]
    # 总表保持原有行为：Vocabulary 页脚不污染上一条
    assert res["index"][-1]["hw"] == "away"
    assert res["index"][-1]["senses"] == [{"pos": "adv.", "zh": "离开"}]


def test_extract_lines_second_wordlist_increments_section_without_polluting_gloss():
    # 外研初中七上模式：预备篇 Module 1 之后出现第二张词表标题，再进入正文 Module 1
    page0 = []
    page1 = [
        [span("Words and expressions", "CenturyGothic-Bold", flags=16, bbox=(64.0, 32.0, 272.0, 58.0))],
        [span("Module 1", "CenturyGothic-Bold", flags=16, bbox=(67.0, 92.0, 140.0, 112.0))],
        _wy_entry("hello", "int.", "你好", 120.0),
        _wy_entry("class", "n.", "班级", 144.0),
        _wy_entry("student", "n.", "学生", 168.0),
        _wy_entry("teacher", "n.", "老师", 192.0),
        _wy_entry("school", "n.", "学校", 204.0),
        _wy_entry("book", "n.", "书", 210.0),
        _wy_entry("pen", "n.", "钢笔", 213.0),
        _wy_entry("friend", "n.", "朋友", 216.0),
        [span("W ords and expressions in each module", "CenturyGothic-Bold", flags=16, bbox=(64.0, 260.0, 320.0, 280.0))],
        [span("Module 1", "CenturyGothic-Bold", flags=16, bbox=(67.0, 300.0, 140.0, 320.0))],
        _wy_entry("Chinese", "n.", "汉语", 330.0),
        _wy_entry("English", "n.", "英语", 354.0),
    ]
    pages = [page0, page1]
    res = extract_lines(pages, lambda i: pages[i])

    assert [u["name"] for u in res["units"]] == ["Starter Module 1", "Module 1"]
    assert res["units"][0]["entries"][-1]["hw"] == "friend"
    assert res["units"][0]["entries"][-1]["senses"] == [{"pos": "n.", "zh": "朋友"}]
    assert res["units"][1]["entries"][0]["hw"] == "Chinese"


def _wy_base_page(tail):
    page = [
        [span("Words and expressions", "CenturyGothic-Bold", flags=16, bbox=(64.0, 32.0, 272.0, 58.0))],
        [span("Unit 1", "CenturyGothic-Bold", flags=16, bbox=(67.0, 90.0, 110.0, 110.0))],
    ]
    base_words = ["alpha", "beta", "gamma", "delta", "epsilon", "eta", "theta", "iota", "kappa", "lambda", "mu", "zeta"]
    page += [_wy_entry(w, "n.", "释义", 120.0 + i * 24.0) for i, w in enumerate(base_words)]
    page += tail
    pages = [[], page]
    return extract_lines(pages, lambda i: pages[i])["units"][0]["entries"]


def test_extract_lines_preserves_italic_english_gloss_continuation():
    # 正文斜体续文包含 word list 或 Words and expressions 时不能被误删
    entries = _wy_base_page([
        _wy_entry("glossary", "n.", "词汇表（参见 ", 420.0),
        [span("word list", "SabonLTStd-Italic", flags=2, bbox=(62.0, 444.0, 140.0, 456.0))],
        [span("）", "FZSSK--GBK1-0", bbox=(62.0, 468.0, 80.0, 480.0))],
        _wy_entry("phrasebook", "n.", "短语手册（含 ", 492.0),
        [span("Words and expressions", "CenturyGothic-Italic", flags=2, bbox=(62.0, 516.0, 200.0, 528.0))],
        [span("）", "FZSSK--GBK1-0", bbox=(62.0, 540.0, 80.0, 552.0))],
        _wy_entry("omega", "n.", "结尾", 564.0),
    ])
    by_hw = {e["hw"]: e for e in entries}
    assert by_hw["glossary"]["senses"] == [{"pos": "n.", "zh": "词汇表（参见 word list）"}]
    assert by_hw["phrasebook"]["senses"] == [{"pos": "n.", "zh": "短语手册（含 Words and expressions）"}]


def test_extract_lines_preserves_titlecase_and_lowercase_body_headwords():
    # 正文字体族中的首字母大写/小写多行词头和同行词条不能被当作页眉页脚删掉
    entries = _wy_base_page([
        [span("Words and expressions", "SabonLTStd-Roman", bbox=(62.0, 420.0, 220.0, 432.0))],
        [span("词语和表达", "FZSSK--GBK1-0", bbox=(62.0, 444.0, 160.0, 456.0))],
        [span("word list", "SabonLTStd-Roman", bbox=(62.0, 468.0, 140.0, 480.0))],
        [span("n.", "SabonLTStd-Italic", flags=2, bbox=(62.0, 492.0, 80.0, 504.0)),
         span("词表", "FZSSK--GBK1-0", bbox=(82.0, 492.0, 140.0, 504.0))],
        _wy_entry("Words and expressions", "n.", "同行词语和表达", 516.0),
        _wy_entry("omega", "n.", "结尾", 540.0),
    ])
    assert entries[-4]["hw"] == "Words and expressions"
    assert entries[-4]["senses"] == [{"pos": "", "zh": "词语和表达"}]
    assert entries[-3]["hw"] == "word list"
    assert entries[-3]["senses"] == [{"pos": "n.", "zh": "词表"}]
    assert entries[-2]["hw"] == "Words and expressions"
    assert entries[-2]["senses"] == [{"pos": "n.", "zh": "同行词语和表达"}]
    assert entries[-5]["hw"] == "zeta"
    assert entries[-5]["senses"] == [{"pos": "n.", "zh": "释义"}]


def test_extract_lines_ocr_uses_page_margin_to_distinguish_heading_from_body():
    class _FakePage:
        class rect:
            height = 800.0

    def ocr_line(text, y):
        return [span(text, "OCR", bbox=(62.0, y, 260.0, y + 14.0))]

    page1 = [
        ocr_line("Words and expressions", 24.0),  # 顶部页眉区（<= 9%）
        ocr_line("Unit 1", 90.0),
        ocr_line("apple 苹果", 120.0),
        ocr_line("banana 香蕉", 144.0),
        ocr_line("cat 猫", 168.0),
        ocr_line("dog 狗", 192.0),
        ocr_line("egg 鸡蛋", 216.0),
        ocr_line("Words and expressions", 300.0),  # 正文区词头，不应跳过
        ocr_line("词语和表达", 324.0),
        ocr_line("fox 狐狸，", 650.0),
        ocr_line("Words and expressions", 740.0),  # 底部页脚区（>= 91%）
        ocr_line("105", 760.0),
    ]
    page2 = [
        ocr_line("Words and expressions", 24.0),  # 下一页顶部页眉区
        ocr_line("狡猾的人", 100.0),  # 跨页续行
        ocr_line("goat 山羊", 124.0),
    ]
    pages = [_FakePage(), _FakePage(), _FakePage(), _FakePage()]
    data = [[], [], page1, page2]
    res = extract_lines(pages, lambda i: data[i])
    entries = res["units"][0]["entries"]
    by_hw = {e["hw"]: e for e in entries}
    assert by_hw["Words and expressions"]["senses"] == [{"pos": "", "zh": "词语和表达"}]
    assert by_hw["fox"]["senses"] == [{"pos": "", "zh": "狐狸，狡猾的人"}]
    assert by_hw["goat"]["senses"] == [{"pos": "", "zh": "山羊"}]


def test_ocr_page_lines_ignores_tall_noise_and_splits_after_trailing_page_number():
    # 模拟扫描版双栏页：高噪声竖条（跨多行）与低置信度斜向水印、以及左栏页码后紧邻右栏中文续行
    def obs(text, x1, y1, x2, y2, conf=0.9):
        return {"text": text, "conf": conf, "bbox": [x1, y1, x2, y2]}

    page_w = 522.0
    observations = [
        obs("happy", 85.0, 302.0, 119.0, 313.0),
        obs("高兴的", 149.0, 300.0, 187.0, 315.0),
        obs("33", 231.0, 302.0, 247.0, 315.0),
        # 右栏缩进中文续行：距左栏页码 46pt（< 12% 页宽），不应粘到左栏 happy
        obs("（用于否定）都不，也不46", 293.0, 300.0, 450.0, 318.0),
        obs("sixth", 84.0, 322.0, 112.0, 335.0),
        obs("第六", 149.0, 321.0, 176.0, 335.0),
        obs("34", 231.0, 322.0, 247.0, 335.0),
        obs("birthday", 84.0, 469.0, 130.0, 483.0),
        obs("生日", 149.0, 469.0, 174.0, 483.0),
        obs("45", 231.0, 467.0, 249.0, 483.0),
        # 纵跨多行的竖向误识别噪声（高 92pt）与低置信度斜向水印（高 82pt，同实书 p.92）
        obs("竖向噪声", 436.0, 449.0, 448.0, 541.0),
        obs("大水印字", 247.0, 302.0, 414.0, 384.0, conf=0.3),
        obs("June", 86.0, 491.0, 113.0, 501.0),
        obs("六月", 149.0, 490.0, 174.0, 504.0),
        obs("45", 231.0, 490.0, 247.0, 504.0),
        obs("August", 285.0, 491.0, 328.0, 506.0),
        obs("May", 84.0, 512.0, 109.0, 526.0),
        obs("五月", 149.0, 510.0, 174.0, 524.0),
        obs("45", 231.0, 512.0, 247.0, 524.0),
        obs("winter", 285.0, 512.0, 322.0, 524.0),
        obs("season", 285.0, 534.0, 328.0, 545.0),
        obs("季节", 352.0, 531.0, 382.0, 545.0),
    ]
    lines = ocr.page_lines(observations, page_w)
    texts = ["".join(s["text"] for s in l).strip() for l in lines]
    assert "happy 高兴的 33" in texts
    assert "（用于否定）都不，也不46" in texts
    assert "June 六月 45" in texts
    assert "May 五月 45" in texts
    assert "August" in texts
    assert "winter" in texts
    assert "season 季节" in texts
    assert not any("竖向噪声" in t or "大水印字" in t for t in texts)


def test_order_columns_splits_sparse_two_column_page_without_affecting_single_column():
    # 末页左栏多条、右栏仅 2 条（含跨行中文），仍应按左栏→右栏排序
    def line(text, x1, y, x2):
        return [span(text, "OCR", bbox=(x1, y, x2, y + 14.0))]

    two_col = [
        line("Y", 350.0, 171.0, 363.0),
        line("tall （taller/tallest）", 70.0, 171.0, 160.0),
        line("yesterday 昨天 8", 270.0, 192.0, 428.0),
        line("有……高；高的 60", 112.0, 192.0, 234.0),
        line("tenth 第十 34", 71.0, 214.0, 233.0),
        line("young （younger/youngest）", 271.0, 214.0, 412.0),
        line("*than （用于比较）比 60", 65.0, 235.0, 234.0),
        line("年轻的；年幼的 62", 298.0, 234.0, 434.0),
        line("thin 瘦的 62", 70.0, 256.0, 233.0),
        line("third 第三 31", 70.0, 278.0, 233.0),
        line("want 要 18", 70.0, 300.0, 233.0),
        line("wrong 错误的 61", 71.0, 322.0, 233.0),
    ]
    ordered = order_columns(two_col)
    texts = [l[0]["text"] for l in ordered]
    assert texts.index("tall （taller/tallest）") < texts.index("有……高；高的 60") < texts.index("wrong 错误的 61")
    assert texts.index("wrong 错误的 61") < texts.index("yesterday 昨天 8") < texts.index("young （younger/youngest）")
    assert texts.index("young （younger/youngest）") < texts.index("年轻的；年幼的 62")

    # 单栏页：左起条目横跨至 x=400，即使偶尔有一条缩进靠右也不应被错切双栏
    single_col = [
        line("alpha 阿尔法 1", 60.0, 100.0, 400.0),
        line("beta 贝塔 2", 60.0, 124.0, 400.0),
        line("gamma 伽马 3", 60.0, 148.0, 400.0),
        line("delta 德尔塔 4", 60.0, 172.0, 400.0),
        line("epsilon 艾普西隆 5", 60.0, 196.0, 400.0),
        line("zeta 泽塔 6", 270.0, 220.0, 420.0),
    ]
    assert [l[0]["text"] for l in order_columns(single_col)] == [l[0]["text"] for l in single_col]


def test_extract_skips_wrapped_footnote_and_preserves_ocr_parallel_forms():
    def line(text, x1, y, x2):
        return [span(text, "OCR", bbox=(x1, y, x2, y + 14.0))]

    page1 = [
        line("Vocabulary", 171.0, 41.0, 344.0),
        line("Unit 1", 142.0, 132.0, 184.0),
        line("am/is （was） 3", 85.0, 154.0, 241.0),
        line("have/has （had） 3", 85.0, 176.0, 241.0),
        line("moon 月亮 3", 85.0, 198.0, 241.0),
        line("dream 梦 3", 85.0, 220.0, 241.0),
        line("want 要，想要 18", 85.0, 574.0, 247.0),
        line("注：带“*”号的为二级词汇表未收录的词", 70.0, 644.0, 445.0),
        line("汇。后面的数字表示单词在教材中出现的页码。", 70.0, 658.0, 278.0),
        line("86", 25.0, 695.0, 46.0),
    ]
    page2 = [
        line("Word List", 195.0, 55.0, 346.0),
        line("A", 154.0, 141.0, 170.0),
        line("am/is （was） 3", 82.0, 184.0, 241.0),
        line("*centimeter 厘米 59", 78.0, 561.0, 246.0),
        line("注：带“*”号的为二级词汇表未收录的词", 75.0, 647.0, 450.0),
        line("汇。后面的数字表示单词在教材中出现的页码。", 75.0, 661.0, 282.0),
        line("89", 474.0, 695.0, 493.0),
    ]
    pages = [[], [], page1, page2]
    res = extract_lines(pages, lambda i: pages[i])
    unit_entries = {e["hw"]: e for e in res["units"][0]["entries"]}
    assert "am/is" in unit_entries
    assert "have/has" in unit_entries
    assert unit_entries["want"]["senses"] == [{"pos": "", "zh": "要，想要"}]
    idx_entries = {e["hw"]: e for e in res["index"]}
    assert "am/is" in idx_entries
    assert idx_entries["centimeter"]["senses"] == [{"pos": "", "zh": "厘米"}]

    # OCR 粘连音标仍应截断
    phonetic = parse_entry([[span('advocate/"aedvakert 提倡', "OCR")]])
    assert phonetic["hw"] == "advocate"
    spaced = parse_entry([[span("she /j:/ 她", "OCR")]])
    assert spaced["hw"] == "she"


def test_ocr_closed_ascii_phonetics_vs_parallel_forms():
    from tw.build import book_word
    from tw.normalize import normalize_book

    # 闭合纯字母音标（pen/pen/、bed/bed/、ten/ten/ 等）必须截断为真实词头，不能进入下游书词 JSON
    for raw, expected in [
        ("pen/pen/ 钢笔", "pen"),
        ("bed/bed/ 床", "bed"),
        ("ten/ten/ 十", "ten"),
        ("bus/bas/ 公共汽车", "bus"),
        ("desk/desk/ n. 书桌", "desk"),
        ("map/mæp/ 地图", "map"),
    ]:
        e = parse_entry([[span(raw, "OCR")]])
        assert e["hw"] == expected
        norm = normalize_book({"id": "demo", "ocr": True, "units": [{"name": "Unit 1", "entries": [e]}], "index": [], "warnings": []})
        w = book_word(norm["units"][0]["words"][0], True)
        assert w["id"] == expected and w["hw"] == expected

    # 真正的并列词形与合法短语应保留展示词头
    for raw, expected in [
        ("am/is （was） 3", "am/is"),
        ("have/has （had） 3", "have/has"),
        ("color/colour 颜色", "color/colour"),
        ("and/or 和或", "and/or"),
        ("big dog 大狗", "big dog"),
        ("in the morning 在早晨", "in the morning"),
        ("World War 2 第二次世界大战", "World War 2"),
    ]:
        assert parse_entry([[span(raw, "OCR")]])["hw"] == expected


def test_ocr_page_lines_keeps_large_legitimate_headings_and_drops_noise():
    def obs(text, x, y, w=150, h=12, conf=0.99):
        return {"text": text, "conf": conf, "bbox": [x, y, x + w, y + h]}

    # 高置信度大字号横向单元标题（220x48）与独立大字号横向词条行不能因高度超 3.5x 被误删
    observations = [
        obs("Vocabulary", 60, 20, 200, 20, conf=0.99),
        obs("Unit 1", 60, 50, 220, 48, conf=0.99),
        obs("bigword 大号词条", 60, 108, 220, 46, conf=0.95),
        # 真实低置信度斜向大水印（与正文行重叠）与竖向长条噪声应被过滤
        obs("大水印干扰", 247, 175, 166, 82, conf=0.30),
        obs("竖向条", 436, 175, 12, 92, conf=0.30),
    ]
    observations += [
        obs(f"{w} 中文释义", 60, 170 + i * 22)
        for i, w in enumerate(["apple", "book", "chair", "desk", "egg", "fish", "goat", "hat", "ice", "jacket"])
    ]
    lines = order_columns(ocr.page_lines(observations, 522.0))
    pages = [[], lines]
    result = extract_lines(pages, lambda i: pages[i])
    assert len(result["units"]) == 1
    hws = [e["hw"] for e in result["units"][0]["entries"]]
    assert len(hws) == 11
    assert hws[0] == "bigword"
    assert not any("大水印干扰" in str(e) or "竖向条" in str(e) for e in result["units"][0]["entries"])


@pytest.mark.parametrize("offset", [0, 60])
def test_ocr_large_body_survives_nonoverlapping_neighbor_column_and_edge_cases(offset):
    from tw.normalize import normalize_book

    def obs(text, x, y, w=150, h=12, conf=0.99):
        return {"text": text, "conf": conf, "bbox": [x, y, x + w, y + h]}

    base_words = [
        obs(f"{w} 中文释义", 50, 180 + i * 22)
        for i, w in enumerate(["apple", "book", "chair", "desk", "egg", "fish", "goat", "hat", "ice", "jacket"])
    ]

    # 1) 左大字 + 右两行（offset=0 同高不相交，offset=60 下移对照）
    observations = [
        obs("Vocabulary", 50, 20, 220, 20),
        obs("Unit 1", 50, 60),
        obs("elephant 大象", 50, 100, 220, 48),
        *base_words,
        obs("orange 橙子", 330, 110 + offset, 170),
        obs("pear 梨", 330, 132 + offset, 170),
    ]
    lines = order_columns(ocr.page_lines(observations, 600.0))
    pages = [[], lines]
    result = extract_lines(pages, lambda i: pages[i])
    entries = result["units"][0]["entries"]
    assert len(entries) == 13
    assert next(e for e in entries if e["hw"] == "elephant")["senses"] == [{"pos": "", "zh": "大象"}]
    norm = normalize_book({"id": "demo", "ocr": True, **result})
    assert any(w["id"] == "elephant" for u in norm["units"] for w in u["words"])


def test_ocr_tall_filter_handles_mirrored_same_row_near_edge_and_real_overlap_noise():
    def obs(text, x, y, w=150, h=12, conf=0.99):
        return {"text": text, "conf": conf, "bbox": [x, y, x + w, y + h]}

    base_words = [
        obs(f"{w} 中文释义", 50, 180 + i * 22)
        for i, w in enumerate(["apple", "book", "chair", "desk", "egg", "fish", "goat", "hat", "ice", "jacket"])
    ]

    # 2) 镜像：右大字 + 左两行
    mirrored = [
        obs("Vocabulary", 50, 20, 220, 20),
        obs("Unit 1", 50, 60),
        obs("orange 橙子", 50, 110, 170),
        obs("pear 梨", 50, 132, 170),
        obs("elephant 大象", 280, 100, 220, 48),
        *base_words,
    ]
    m_lines = order_columns(ocr.page_lines(mirrored, 600.0))
    m_res = extract_lines([[], m_lines], lambda i: [[], m_lines][i])
    assert any(e["hw"] == "elephant" and e["senses"] == [{"pos": "", "zh": "大象"}] for e in m_res["units"][0]["entries"])

    # 3) 同一视觉行多框（大词头 + 中文 + 页码）与相邻栏并排，仍保留完整词条
    same_row_multi = [
        obs("Vocabulary", 50, 20, 220, 20),
        obs("Unit 1", 50, 60),
        obs("elephant", 50, 100, 130, 48),
        obs("大象", 188, 118, 45, 12),
        obs("12", 240, 118, 20, 12),
        obs("orange 橙子", 330, 110, 170),
        obs("pear 梨", 330, 132, 170),
        *base_words,
    ]
    sr_lines = order_columns(ocr.page_lines(same_row_multi, 600.0))
    sr_res = extract_lines([[], sr_lines], lambda i: [[], sr_lines][i])
    assert any(e["hw"] == "elephant" and e["senses"] == [{"pos": "", "zh": "大象"}] for e in sr_res["units"][0]["entries"])

    # 4) 近边缘轻擦（3pt < 实质重叠门槛）不误判为跨行覆盖
    near_edge = [
        obs("Vocabulary", 50, 20, 220, 20),
        obs("Unit 1", 50, 60),
        obs("elephant 大象", 50, 100, 220, 48),
        obs("orange 橙子", 267, 110, 170),
        obs("pear 梨", 267, 132, 170),
        *base_words,
    ]
    ne_lines = order_columns(ocr.page_lines(near_edge, 600.0))
    ne_res = extract_lines([[], ne_lines], lambda i: [[], ne_lines][i])
    assert any(e["hw"] == "elephant" and e["senses"] == [{"pos": "", "zh": "大象"}] for e in ne_res["units"][0]["entries"])

    # 5) 真实高置信度跨两行实质横向重叠水印 & 高置信度竖向长条噪声仍被过滤
    with_noise = [
        obs("Vocabulary", 50, 20, 220, 20),
        obs("Unit 1", 50, 60),
        obs("横跨水印", 60, 180, 140, 60, conf=0.95),  # 与 apple/book/chair 三行在 X 方向实质重叠 140pt
        obs("竖向条纹", 560, 180, 12, 92, conf=0.95),  # 页边竖向长条
        *base_words,
    ]
    n_lines = ocr.page_lines(with_noise, 600.0)
    texts = ["".join(s["text"] for s in l) for l in n_lines]
    assert not any("横跨水印" in t or "竖向条纹" in t for t in texts)
    assert sum("中文释义" in t for t in texts) == 10

"""三种版式各一个样例，span 照真实 PDF 里取到的字体和文字构造。"""
from tw.extract import decode_ipa, extract_lines, parse_entry, starts_entry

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

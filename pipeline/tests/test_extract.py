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
        [span("Words and expressions", "CenturyGothic-Bold", flags=16, bbox=(389.0, 784.0, 500.0, 799.0))],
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
    # 总表里的独立词表标题同样不污染上一条
    assert res["index"][0]["senses"] == [{"pos": "n.", "zh": "苹果"}]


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

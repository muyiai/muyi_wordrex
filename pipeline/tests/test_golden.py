"""真实 PDF 回归：每个版式一本书，数字都和书后字母序总表人工核对过。PDF 没下载时跳过。"""
import pytest

from tw.extract import extract_book
from tw.normalize import entry_id, normalize_book
from tw.paths import PDF_DIR
from tw.qa import check_book

GOLDEN = {
    # book: (单元数, 词条数, 总表词数, 抽查词条)
    "ps-pep-3a": (6, 64, 64, ("Unit 4", "panda", "/ˈpændə/", "大熊猫")),
    "jh-pep-7a": (12, 433, 388, ("Unit 9", "Thursday", "/θɜː(r)zdeɪ/", "星期四")),
    "sh-pep-b1": (6, 364, 364, ("Welcome Unit", "exchange", "/ɪksˈtʃeɪndʒ/", "交换；交流")),
    # 外研高中：UNIT 大写、▫/* 标记、IPAPANNEW 音标
    "sh-wy-b1": (6, 411, 411, ("UNIT 1", "curious", "/ˈkjʊəriəs/", "好奇的")),
    # 冀教小学：全角字母、叠层标题、按课次号用总表补全
    "ps-jj-3a": (4, 164, 164, ("Unit 2", "window", "", "窗户")),
    # 北师大小学：扫描版 OCR；原书印刷页 86-88 分单元 13/17/21/22/19/5=97 条，印刷页 89-92 总表 30/26/27/14=97 条
    "ps-bsd-6a": (6, 97, 97, ("Unit 2", "film", "", "电影")),
    # 沪教初中：中文字体映射损坏（释义丢弃，zh=None）、KK 音标、通栏标题切分双栏
    "jh-hj-7b": (8, 215, 215, ("Unit 2", "flag", "/flæɡ/", None)),
}


@pytest.mark.parametrize("book_id", GOLDEN)
def test_golden(book_id):
    pdf = PDF_DIR / f"{book_id}.pdf"
    if not pdf.exists():
        pytest.skip(f"{book_id} 未下载")
    units, entries, index, (unit, hw, ipa, zh) = GOLDEN[book_id]
    extracted = {"id": book_id, **extract_book(pdf)}
    normalized = normalize_book(extracted)
    assert len(normalized["units"]) == units
    assert sum(len(u["words"]) for u in normalized["units"]) == entries

    report = check_book(extracted, normalized)
    assert report["index"] == index
    assert report["missing"] == []

    [u] = [u for u in normalized["units"] if u["name"] == unit]
    [w] = [w for w in u["words"] if w["hw"] == hw]
    assert w["ipa"] == ipa
    if zh is None:
        assert w.get("zhBad") and not w["senses"]
    else:
        assert w["senses"][0]["zh"] == zh


def test_sh_wy_b1_no_wordlist_header_footer_in_gloss():
    pdf = PDF_DIR / "sh-wy-b1.pdf"
    if not pdf.exists():
        pytest.skip("sh-wy-b1 未下载")
    extracted = {"id": "sh-wy-b1", **extract_book(pdf)}
    normalized = normalize_book(extracted)
    by_hw = {(u["name"], w["hw"]): w["senses"] for u in normalized["units"] for w in u["words"]}
    assert by_hw[("UNIT 1", "investigate")] == [{"pos": "v.", "zh": "查明，调查"}]
    assert by_hw[("UNIT 2", "wicked")] == [{"pos": "adj.", "zh": "缺德的，邪恶的；很棒的， 极好的"}]
    assert by_hw[("UNIT 4", "thanks to")] == [{"pos": "", "zh": "归功于……，多亏……"}]
    assert by_hw[("UNIT 5", "kill two birds with one stone")] == [{"pos": "", "zh": "一举两得， 一箭双雕"}]
    assert by_hw[("UNIT 6", "system")] == [{"pos": "n.", "zh": "系统"}]
    for u in normalized["units"]:
        for w in u["words"]:
            for s in w["senses"]:
                assert "words and expressions" not in s["zh"].lower()


def test_ps_bsd_6a_ground_truth():
    """原书（北师大六上）印刷页 86-88 按单元表与 89-92 总表人工核验真值（两表均 97 条）。"""
    pdf = PDF_DIR / "ps-bsd-6a.pdf"
    if not pdf.exists():
        pytest.skip("ps-bsd-6a 未下载")
    extracted = {"id": "ps-bsd-6a", **extract_book(pdf)}
    normalized = normalize_book(extracted)
    report = check_book(extracted, normalized)

    assert [(u["name"], len(u["words"]), u["words"][0]["id"], u["words"][-1]["id"]) for u in normalized["units"]] == [
        ("Unit 1", 13, "spaceship", "swimming_pool"),
        ("Unit 2", 17, "clean", "careful"),
        ("Unit 3", 21, "first", "tenth"),
        ("Unit 4", 22, "birthday", "season"),
        ("Unit 5", 19, "height", "thin"),
        ("Unit 6", 5, "date", "american"),
    ]
    assert report["words"] == 97
    assert report["index"] == 97
    assert report["filled"] == 0
    assert report["missing"] == []
    assert report["extra"] == []

    unit_ids = [w["id"] for u in normalized["units"] for w in u["words"]]
    index_ids = [entry_id(e["hw"], True) for e in extracted["index"]]
    assert len(unit_ids) == len(set(unit_ids)) == 97
    assert set(unit_ids) == set(index_ids)
    assert "may_june" not in unit_ids and "august_season_winter" not in unit_ids

    # 总表 4 页（30/26/27/14）各栏起止边界，校验完整字母序与末页双栏不串行
    for pos, wid in [
        (0, "air"), (15, "centimeter"), (16, "check"), (29, "february"),
        (30, "fifth"), (43, "july"), (44, "june"), (55, "november"),
        (56, "october"), (66, "second"), (67, "september"), (82, "talk"),
        (83, "tall"), (94, "wrong"), (95, "yesterday"), (96, "young"),
    ]:
        assert index_ids[pos] == wid

    by_unit = {u["name"]: {w["id"]: w for w in u["words"]} for u in normalized["units"]}
    # Unit 1 与总表保留并列展示词头（have/has、am/is），同时沿用原稳定词 ID（have、am）以兼容旧进度
    assert by_unit["Unit 1"]["have"]["hw"] == "have/has"
    assert by_unit["Unit 1"]["am"]["hw"] == "am/is"
    assert extracted["index"][1]["hw"] == "am/is"
    assert extracted["index"][37]["hw"] == "have/has"
    # Unit 2/总表无注脚串入
    assert "汇。" not in by_unit["Unit 2"]["want"]["senses"][0]["zh"]
    assert extracted["index"][15]["senses"] == [{"pos": "", "zh": "厘米"}]
    # Unit 3/4/5 左栏页码后不再吞右栏中文续行
    assert by_unit["Unit 3"]["happy"]["senses"] == [{"pos": "", "zh": "高兴的"}]
    assert by_unit["Unit 4"]["either"]["senses"][0]["zh"].startswith("（用于否定）都不，也不")
    assert by_unit["Unit 5"]["weight"]["senses"] == [{"pos": "", "zh": "体重；重量"}]
    assert "年老的" not in by_unit["Unit 5"]["weigh"]["senses"][0]["zh"]
    assert "年轻的；年幼的" in by_unit["Unit 5"]["young"]["senses"][0]["zh"]
    assert "年老的；年长的；旧的" in by_unit["Unit 5"]["old"]["senses"][0]["zh"]
    # Unit 4 独立词条与原书顺序及释义（June→May，August→winter→season）
    u4_ids = [w["id"] for w in normalized["units"][3]["words"]]
    assert u4_ids[:5] == ["birthday", "june", "may", "september", "november"]
    assert u4_ids[-3:] == ["august", "winter", "season"]
    assert by_unit["Unit 4"]["june"]["senses"] == [{"pos": "", "zh": "六月"}]
    assert by_unit["Unit 4"]["may"]["senses"] == [{"pos": "", "zh": "五月"}]
    assert by_unit["Unit 4"]["august"]["senses"] == [{"pos": "", "zh": "八月"}]
    assert by_unit["Unit 4"]["winter"]["senses"] == [{"pos": "", "zh": "冬季"}]
    assert by_unit["Unit 4"]["season"]["senses"] == [{"pos": "", "zh": "季节"}]
    # 印刷页 92 末页双栏中文归属正确且无水印碎片
    assert "高" in extracted["index"][83]["senses"][0]["zh"]
    assert extracted["index"][85]["senses"] == [{"pos": "", "zh": "（用于比较）比"}]
    assert "六学出版不" not in extracted["index"][88]["senses"][0]["zh"]
    assert extracted["index"][95]["senses"] == [{"pos": "", "zh": "昨天"}]
    assert "年轻的；年幼的" in extracted["index"][96]["senses"][0]["zh"]

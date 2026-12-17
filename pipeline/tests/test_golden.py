"""真实 PDF 回归：每个版式一本书，数字都和书后字母序总表人工核对过。PDF 没下载时跳过。"""
import pytest

from tw.extract import extract_book
from tw.normalize import entry_id, normalize_book
from tw.ocr import cjk_cache_path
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
    # 沪教初中：中文字体映射损坏（叠加 OCR 中文释义后补齐）、KK 音标、通栏标题切分双栏，含 7 条全角（be）短语及 p.131 (not) at all 还原（单元 223、总表 221）
    "jh-hj-7b": (8, 223, 221, ("Unit 2", "flag", "/flæɡ/", None)),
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
        if cjk_cache_path(book_id).exists():
            assert w["senses"] and w["senses"][0]["zh"]
        else:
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


def test_pilot_908_illustration_fingerprints_intact():
    """原三册（ps-pep-3a / jh-pep-7a / sh-wy-b1）908 条插画释义指纹必须 100% 与 config/illustrations.tsv 精确对齐，杜绝任何隐性漂移。"""
    import csv
    from tw.build import book_word
    from tw.illustrations import sense_id
    from tw.paths import CONFIG

    pilots = ("ps-pep-3a", "jh-pep-7a", "sh-wy-b1")
    for bid in pilots:
        if not (PDF_DIR / f"{bid}.pdf").exists():
            pytest.skip(f"{bid} 未下载")

    expected = {}
    with open(CONFIG / "illustrations.tsv", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["book"] in pilots:
                expected[(row["book"], row["unit"], row["id"])] = row["sense"]
    assert len(expected) == 908

    mismatches = []
    matched = 0
    for bid in pilots:
        extracted = {"id": bid, **extract_book(PDF_DIR / f"{bid}.pdf")}
        normalized = normalize_book(extracted)
        for u in normalized["units"]:
            for w in u["words"]:
                key = (bid, u["name"], w["id"])
                if key in expected:
                    bw = book_word(w, False)
                    actual_sense = sense_id(bw)
                    if actual_sense == expected[key]:
                        matched += 1
                    else:
                        mismatches.append((key, expected[key], actual_sense, bw["hw"], bw["senses"]))
    assert not mismatches, f"原三册插画指纹偏移 {len(mismatches)} 处: {mismatches[:5]}"
    assert matched == 908


def test_non_pilot_gloss_hygiene_and_tags():
    """回归：已构建的 143 册非原三册不得残留裸尖括号 < / >、未闭合括号、pl. 覆盖正词性，且保留 〈英〉/〈美〉/〈口〉标签与 LCD/译林末词原义。"""
    import json
    from tw.normalize import NORMALIZED_DIR

    files = sorted(NORMALIZED_DIR.glob("*.json"))
    if len(files) < 146:
        pytest.skip("尚未全量 normalize 146 册")

    pilots = {"ps-pep-3a", "jh-pep-7a", "sh-wy-b1"}
    stray_angles = []
    bad_parens_or_pl = []
    stray_index_headers = []
    lcd_zh = None
    yl_tags = {}
    ps_yl_tails = {}

    for p in files:
        bid = p.stem
        if bid in pilots:
            continue
        book = json.loads(p.read_text(encoding="utf-8"))
        for u in book["units"]:
            for w in u["words"]:
                pos_list = [s.get("pos", "").strip() for s in w["senses"]]
                zh_all = "；".join(s.get("zh", "") for s in w["senses"])
                if "<" in zh_all or ">" in zh_all:
                    stray_angles.append((bid, u["name"], w["hw"], zh_all))
                if any(pp in {"pl.", "pl"} for pp in pos_list):
                    bad_parens_or_pl.append((bid, u["name"], w["hw"], pos_list, zh_all))
                if (zh_all.count("(") + zh_all.count("（")) != (zh_all.count(")") + zh_all.count("）")):
                    bad_parens_or_pl.append((bid, u["name"], w["hw"], pos_list, zh_all))
                if "in alphabetical order" in zh_all.lower() or "(Project)" in zh_all or "NAmEgas" in zh_all or "BrEunderground" in zh_all or "ofObstetrics" in zh_all:
                    stray_index_headers.append((bid, u["name"], w["hw"], zh_all))
                if bid == "jh-bsd-8b" and u["name"] == "Unit 1" and w["id"] == "lcd":
                    lcd_zh = zh_all
                if bid == "ps-pep-3b" and u["name"] == "Unit 3" and w["id"] == "short":
                    yl_tags["ps-pep-3b:short"] = zh_all
                if bid == "jh-bsd-7a" and u["name"] == "Unit 1" and w["hw"] == "same ... as ...":
                    yl_tags["jh-bsd-7a:same"] = zh_all
                if bid == "jh-bsd-7a" and u["name"] == "Unit 2" and w["hw"] == "Excuse me.":
                    yl_tags["jh-bsd-7a:excuse_me"] = zh_all
                if bid == "sh-pep-b1" and w["id"] in {"petrol", "subway"}:
                    yl_tags[f"sh-pep-b1:{w['id']}"] = zh_all
                if bid == "sh-pep-b3" and w["hw"] == "the OB-GYN department":
                    yl_tags["sh-pep-b3:obgyn"] = zh_all
                if bid == "jh-yl-8a" and w["id"] in {"biscuit", "eraser", "yummy"}:
                    yl_tags[w["id"]] = zh_all
                if bid == "jh-yl-9a" and w["id"] in {"junior_high", "junior_college"}:
                    yl_tags[w["id"]] = zh_all
        if bid.startswith("ps-yl-"):
            last_w = book["units"][-1]["words"][-1]
            ps_yl_tails[bid] = (last_w["hw"], "；".join(s.get("zh", "") for s in last_w["senses"]))

    assert not stray_angles, f"残留尖括号: {stray_angles[:10]}"
    assert not bad_parens_or_pl, f"残留未闭合括号或 pl. 词性: {bad_parens_or_pl[:10]}"
    assert not stray_index_headers, f"残留索引标题或粘连英文标签: {stray_index_headers[:10]}"
    assert lcd_zh == "液晶显示器", f"jh-bsd-8b LCD 异常: {lcd_zh!r}"
    assert yl_tags["sh-pep-b1:petrol"] == "（NAmE gas）汽油"
    assert yl_tags["sh-pep-b1:subway"] == "（BrE underground）地铁"
    assert "of Obstetrics" in yl_tags["sh-pep-b3:obgyn"]

    # 验证 poslead26 词性粘连清理与等号别名分隔
    def get_senses(bid, unit_name, hw):
        bk = json.loads((NORMALIZED_DIR / f"{bid}.json").read_text(encoding="utf-8"))
        for u in bk["units"]:
            if u["name"] == unit_name:
                for w in u["words"]:
                    if w["hw"] == hw:
                        return w["senses"]
        raise AssertionError(f"missing {bid} {unit_name} {hw}")

    assert get_senses("jh-bsd-7a", "Get Ready A", "my")[0] == {"pos": "det.", "zh": "我的"}
    assert get_senses("jh-bsd-7a", "Get Ready C", "really")[0] == {"pos": "adv.", "zh": "确实，的确"}
    assert get_senses("jh-bsd-7a", "Get Ready B", "thanks")[0] == {"pos": "excl. & n.", "zh": "谢谢，感谢"}
    assert get_senses("jh-bsd-8a", "Unit 1", "kick")[0] == {"pos": "n. & v.", "zh": "踢"}
    assert get_senses("jh-hj-8b", "Unit 1", "spirits")[0] == {"pos": "n. (pl.)", "zh": "情绪； 心境"} or get_senses("jh-hj-8b", "Unit 1", "spirits")[0] == {"pos": "n. (pl.)", "zh": "情绪；心境"}
    assert get_senses("sh-wy-x3", "UNIT 6", "dozen")[0] == {"pos": "number", "zh": "一打；许多"}
    assert get_senses("jh-yl-7a", "Unit 7", "CD")[0] == {"pos": "abbr.", "zh": "= compact disc 光盘，激光唱片"}
    assert get_senses("sh-hj-b3", "Unit 1", "soccer")[0] == {"pos": "n.", "zh": "（= football）足球运动"}
    assert yl_tags["ps-pep-3b:short"] == "矮的；短的"
    assert yl_tags["jh-bsd-7a:same"] == "跟……同样……"
    assert yl_tags["jh-bsd-7a:excuse_me"] == "请原谅。/对不起。"
    assert yl_tags["biscuit"] == "〈英〉饼干"
    assert yl_tags["eraser"] == "〈美〉橡皮"
    assert yl_tags["yummy"] == "〈口〉美味的，可口的"
    assert yl_tags["junior_high"] == "〈美〉初级中学"
    assert yl_tags["junior_college"] == "〈美〉两年制专科学校"
    assert len(ps_yl_tails) == 8 and all(zh for _, zh in ps_yl_tails.values()), f"译林小学末词丢义: {ps_yl_tails}"


def test_req_and_core_semantics_across_series():
    """回归：保留 core（黑体四会）与 req（要求掌握）独立语义；核验外研初中脚注、人教五六年级/九全与扫描册假阴性修复。"""
    import json
    from tw.normalize import NORMALIZED_DIR

    if len(list(NORMALIZED_DIR.glob("*.json"))) < 146:
        pytest.skip("尚未全量 normalize 146 册")

    def load(bid):
        return json.loads((NORMALIZED_DIR / f"{bid}.json").read_text(encoding="utf-8"))

    def find(book, unit_name, hw):
        for u in book["units"]:
            if u["name"] == unit_name:
                for w in u["words"]:
                    if w["hw"] == hw:
                        return w
        raise AssertionError(f"not found: {book['id']} {unit_name} {hw}")

    # 1) 人教小学五六年级：core 区分黑体/白体（含同词跨单元），req 恢复 ps-pep-5b 总表漏印的 go for a walk / shop
    b5a, b5b, b6a, b6b = load("ps-pep-5a"), load("ps-pep-5b"), load("ps-pep-6a"), load("ps-pep-6b")
    assert find(b5a, "Unit 5", "house")["core"] is False and find(b5a, "Unit 6", "house")["core"] is True
    assert find(b5a, "Unit 5", "above")["core"] is True and find(b5a, "Unit 4", "any")["core"] is False
    assert find(b5b, "Unit 1", "go for a walk")["core"] is True and find(b5b, "Unit 1", "go for a walk")["req"] is True
    assert find(b5b, "Unit 1", "shop")["core"] is False and find(b5b, "Unit 1", "shop")["req"] is True
    assert find(b5b, "Unit 1", "go swimming")["core"] is False and find(b5b, "Unit 2", "go swimming")["core"] is True
    assert find(b6a, "Unit 5", "coach")["core"] is True and find(b6a, "Unit 2", "Alaska")["core"] is False
    assert find(b6b, "Unit 1", "younger")["core"] is True and find(b6b, "Unit 1", "dinosaur")["core"] is False

    # 2) 人教九全连字缺字恢复：cotton / lift / litter
    b9 = load("jh-pep-9")
    for unit_name, hw in (("Unit 5", "cotton"), ("Unit 7", "lift"), ("Unit 13", "litter")):
        assert find(b9, unit_name, hw)["req"] is True

    # 3) 外研初中 6 册按印刷脚注「黑体要求掌握（含 * 复习强化）、白体只要求理解、Proper names 不要求」
    wy7a = load("jh-wy-7a")
    assert find(wy7a, "Starter Module 1", "good morning")["req"] is True
    assert find(wy7a, "Starter Module 1", "good afternoon")["req"] is True
    for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"):
        w = find(wy7a, "Starter Module 4", day)
        assert w["core"] is True and w["req"] is True
    tt = find(wy7a, "Starter Module 4", "table tennis")
    assert tt["core"] is False and tt["req"] is False
    for u in wy7a["units"]:
        if u["name"] == "Proper names":
            assert all(not w["req"] for w in u["words"])
    wy9b = load("jh-wy-9b")
    assert find(wy9b, "Module 6", "cheeseburger")["core"] is False
    assert find(wy9b, "Module 6", "cheeseburger")["req"] is False

    # 4) 扫描册假阴性恢复：ps-hj-3a thank/mouth、ps-pep1-1b on/plane/car/bear/rice/egg
    hj3a = load("ps-hj-3a")
    assert find(hj3a, "Unit 2", "thank")["req"] is True and find(hj3a, "Unit 6", "mouth")["req"] is True
    pep1_1b = load("ps-pep1-1b")
    for unit_name, hw in (("Unit 1", "on"), ("Unit 3", "plane"), ("Unit 3", "car"), ("Unit 3", "bear"), ("Unit 4", "rice"), ("Unit 4", "egg"), ("Unit 6", "T-shirt")):
        assert find(pep1_1b, unit_name, hw)["req"] is True
    assert find(load("ps-pep1-3a"), "Unit 2", "the matter")["req"] is True
    assert find(load("ps-pep1-5b"), "Unit 2", "Children's Day")["req"] is True

    # 5) 原三册基线 req 口径保持不变
    assert sum(1 for u in load("ps-pep-3a")["units"] for w in u["words"] if w["req"]) == 64
    assert sum(1 for u in load("jh-pep-7a")["units"] for w in u["words"] if w["req"]) == 396
    assert sum(1 for u in load("sh-wy-b1")["units"] for w in u["words"] if w["req"]) == 357

    # 6) 误作专名/词性错识的 27 处普通词恢复小写、正确词性、kind=word 与应有 req（含 *flutter 保持 req=False）
    for bid, uname, hw, pos, expected_kind, expected_req in (
        ("jh-bsd-7a", "Get Ready A", "what", "pron.", "word", True),
        ("jh-bsd-7a", "Get Ready A", "goodbye", "excl.", "word", True),
        ("jh-bsd-8a", "Unit 2", "paper", "n.", "word", True),
        ("jh-bsd-8a", "Unit 5", "put up", "", "phrase", True),
        ("jh-pep-7b", "Unit 6", "pool", "n.", "word", True),
        ("jh-pep-8b", "Unit 1", "passenger", "n.", "word", True),
        ("jh-pep-8b", "Unit 7", "protect", "v.", "word", True),
        ("jh-pep-8b", "Unit 8", "pop", "n.", "word", True),
        ("jh-pep-8b", "Unit 10", "part", "v.", "word", True),
        ("sh-bsd-b1", "Unit 1", "volunteer", "vi. & vt.", "word", True),
        ("sh-bsd-b2", "Unit 5", "breathe", "vi. & vt.", "word", True),
        ("sh-bsd-x1", "Unit 1", "chase", "vi. & vt.", "word", True),
        ("sh-bsd-x2", "Unit 4", "whisper", "vi. & vt.", "word", True),
        ("sh-bsd-x3", "Unit 8", "league", "n.", "word", True),
        ("sh-bsd-x3", "Unit 8", "flutter", "vi. & vt.", "word", False),
        ("sh-hj-x2", "Unit 1", "impress", "v.", "word", True),
        ("sh-hj-x3", "Unit 2", "joint", "adj.", "word", True),
    ):
        w = find(load(bid), uname, hw)
        assert w["kind"] == expected_kind, f"{bid} {uname} {hw} kind={w['kind']}"
        assert w["req"] is expected_req, f"{bid} {uname} {hw} req={w['req']}"
        assert w["senses"][0]["pos"] == pos, f"{bid} {uname} {hw} senses={w['senses']}"
    assert len(find(load("sh-bsd-b1"), "Unit 1", "volunteer")["senses"]) == 2

    # 7) 北师小初高 20 册按印刷单元词表星号与独立专名附表判定 req（不受扫描总表截断/漏行影响）
    bsd_expected_req = {
        "ps-bsd-3a": 62,
        "ps-bsd-3b": 60,
        "ps-bsd-4a": 80,
        "ps-bsd-4b": 81,
        "ps-bsd-5a": 64,
        "ps-bsd-5b": 54,
        "ps-bsd-6a": 62,
        "ps-bsd-6b": 12,
        "jh-bsd-7a": 527,
        "jh-bsd-7b": 439,
        "jh-bsd-8a": 302,
        "jh-bsd-8b": 292,
        "jh-bsd-9": 253,
        "sh-bsd-b1": 346,
        "sh-bsd-b2": 286,
        "sh-bsd-b3": 251,
        "sh-bsd-x1": 268,
        "sh-bsd-x2": 309,
        "sh-bsd-x3": 239,
        "sh-bsd-x4": 197,
    }
    for bid, exp_req in bsd_expected_req.items():
        bk = load(bid)
        got = sum(1 for u in bk["units"] for w in u["words"] if w["req"])
        assert got == exp_req, f"{bid} req={got} != {exp_req}"
    assert find(load("jh-bsd-8a"), "Unit 4", "stair")["req"] is False
    assert find(load("jh-bsd-8a"), "Unit 4", "ping-pong")["req"] is False
    assert find(load("jh-bsd-9"), "Unit 6", "Inc.")["req"] is False
    assert all(not w["req"] for u in load("jh-bsd-9")["units"] if u["name"] == "Places and Names" for w in u["words"])
    assert find(load("sh-bsd-x3"), "Unit 7", "bachelor's degree")["req"] is False


def test_ipa_integrity_all_146_books():
    """回归：外研七下 432 项真值音标、p+元音防页码误删、异读与缩写音标对齐，以及全 146 册零乱码。"""
    import json
    import re
    from pathlib import Path
    norm_dir = Path(__file__).resolve().parent.parent / "out" / "normalized"
    enriched_path = Path(__file__).resolve().parent.parent / "out" / "enriched.json"
    if not (norm_dir / "jh-wy-7b.json").is_file() or not enriched_path.is_file():
        pytest.skip("requires normalized and enriched outputs")

    def find(bid, uname, wid):
        bk = json.loads((norm_dir / f"{bid}.json").read_text(encoding="utf-8"))
        for u in bk["units"]:
            if u["name"] == uname:
                for w in u["words"]:
                    if w["id"] == wid:
                        return w
        raise AssertionError(f"missing {bid} {uname} {wid}")

    # 1) p + 元音音标修复（防止 PAGE_REF_RE 误删 pə/pɑ/pɔ/pɜ）
    assert find("jh-wy-7a", "Module 2", "police")["ipa"] == "/pəˈliːs/"
    assert find("jh-wy-7a", "Module 4", "potato")["ipa"] == "/pəˈteɪtəʊ/"
    assert find("jh-wy-7a", "Module 4", "important")["ipa"] == "/ɪmˈpɔːtnt/"
    assert find("jh-pep-9", "Unit 8", "purpose")["ipa"] == "/pɜː(r)pəs/"
    assert find("jh-wy-8a", "Proper names", "parkville")["ipa"] == "/ˈpɑːkvɪl/"
    assert find("jh-wy-8b", "Proper names", "nepal")["ipa"] == "/nəˈpɔːl/"
    assert find("jh-wy-9b", "Proper names", "singapore")["ipa"] == "/ˌsɪŋəˈpɔː/"
    assert find("jh-wy-9a", "Proper names", "poland")["ipa"] == "/ˈpəʊlənd/"

    # 2) 外研七下 432 项印刷音标 + 杂音标定点恢复
    assert find("jh-wy-7b", "Module 1", "crayon")["ipa"] == "/ˈkreɪɒn/"
    assert find("jh-wy-7b", "Module 1", "eraser")["ipa"] == "/ɪˈreɪzə/"
    assert find("jh-wy-7b", "Module 1", "whose")["ipa"] == "/huːz/"
    assert find("jh-wy-7b", "Module 6", "metre")["ipa"] == "/ˈmiːtə/"
    assert find("jh-wy-7b", "Module 12", "centre")["ipa"] == "/ˈsentə/"
    assert find("jh-hj-7b", "Unit 3", "mean")["ipa"] == "/miːn/"
    assert find("jh-hj-7b", "Unit 7", "group")["ipa"] == "/ɡruːp/"
    assert find("sh-pep-b3", "Unit 3", "tai_chi")["ipa"] == "/ˌtaɪ ˈtʃiː/"
    assert find("sh-pep-x2", "Unit 3", "junk_food").get("ipa", "") == ""
    assert find("jh-yl-7b", "Unit 7", "could")["ipa"] == "/kəd; kʊd/"
    assert find("sh-yl-b2", "Unit 2", "backwards")["ipa"] == "/ˈbækwədz/"
    assert find("sh-yl-b1", "Unit 3", "behaviour")["ipa"] == "/bɪˈheɪvjə(r)/"
    assert find("sh-yl-b2", "Unit 3", "honour")["ipa"] == "/ˈɒnə(r)/"
    assert find("sh-yl-x2", "Unit 4", "analyse")["ipa"] == "/ˈænəlaɪz/"

    # 3) 异读、缩写、斜杠并列音标对齐
    assert find("jh-wy-7a", "Module 5", "it_abbr")["ipa"] == "/ˌaɪ ˈtiː/"
    assert find("sh-bsd-b2", "Unit 4", "mr")["ipa"] == "/ˌem ˈɑː(r)/"
    assert find("jh-bsd-8b", "Unit 1", "id")["ipa"] == "/ˌaɪ ˈdiː/"
    assert find("ps-wy-4a", "Module 1", "no")["ipa"] == "/ˈnʌmbə(r)/"
    assert find("ps-wy1-4b", "Module 7", "am")["ipa"] == "/ˌeɪ ˈem/"
    assert find("ps-bsd-6a", "Unit 1", "am")["ipa"] == "/æm; ɪz/"
    assert find("ps-wy-5b", "Module 9", "read")["ipa"] == "/red/"
    assert find("jh-bsd-7b", "Unit 2", "excuse")["ipa"] == "/ɪkˈskjuːz/"
    assert find("sh-bsd-b1", "Unit 1", "graduate")["ipa"] == "/ˈɡrædʒueɪt/"
    # contrast 六册正反例：sh-hj-b2 / sh-yl-x3 为动词 /kənˈtrɑːst/，其余四册名词为 /ˈkɒntrɑːst/
    assert find("sh-hj-b2", "Unit 3", "contrast")["ipa"] == "/kənˈtrɑːst/"
    assert find("sh-yl-x3", "Unit 1", "contrast")["ipa"] == "/kənˈtrɑːst/"
    assert find("sh-bsd-x1", "Unit 1", "contrast")["ipa"] == "/ˈkɒntrɑːst/"
    assert find("sh-hj-x1", "Unit 1", "contrast")["ipa"] == "/ˈkɒntrɑːst/"
    assert find("sh-pep-b2", "Unit 1", "contrast")["ipa"] == "/ˈkɒntrɑːst/"
    assert find("sh-wy-x1", "UNIT 4", "contrast")["ipa"] == "/ˈkɒntrɑːst/"

    # 4) 全 146 册与 enriched.json 零控制符、零 GWIPA 乱码、零西里尔 є、零残缺 /( /
    bad_re = re.compile(r"[\x00-\x1f\x7f-\x9f\u0454\u03b5«Ã#]|/\(/")
    for p in sorted(norm_dir.glob("*.json")):
        bk = json.loads(p.read_text(encoding="utf-8"))
        for u in bk["units"]:
            for w in u["words"]:
                ipa = w.get("ipa") or ""
                assert not bad_re.search(ipa), f"bad book ipa in {bk['id']} {u['name']} {w['id']}: {ipa!r}"
                assert not re.search(r"[\u4e00-\u9fff]", ipa), f"cjk in ipa {bk['id']} {w['id']}: {ipa!r}"

    enriched = json.loads(enriched_path.read_text(encoding="utf-8"))
    for wid, ent in enriched.items():
        for k in ("uk", "us"):
            ipa = ent.get(k) or ""
            assert not bad_re.search(ipa), f"bad dict {k} ipa for {wid}: {ipa!r}"
            assert not re.search(r"[\u4e00-\u9fff]", ipa), f"cjk in dict {k} ipa for {wid}: {ipa!r}"

    # 5) build/catalog.json 必须与全量 146 册 QA 报告同步（138 通过 + 8 项已核实教材例外）
    cat_path = Path(__file__).resolve().parent.parent / "out" / "build" / "catalog.json"
    if cat_path.is_file():
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
        books = [b for s in cat["stages"] for e in s["editions"] for b in e["books"]]
        assert len(books) == 146
        assert sum(1 for b in books if b.get("qa")) == 138


def test_clean_rebuild_pos_order_and_lexical_isolation():
    """回归：干净空目录全量重建保持 31,851 位置、17 处确认 adj.、单元顺序、protest/decrease/per 音标及 IT/used 语义隔离。"""
    import json
    from pathlib import Path
    from tw.build import book_word
    from tw.illustrations import scene_for

    norm_dir = Path(__file__).resolve().parent.parent / "out" / "normalized"
    enriched_path = Path(__file__).resolve().parent.parent / "out" / "enriched.json"
    if len(list(norm_dir.glob("*.json"))) < 146 or not enriched_path.is_file():
        pytest.skip("requires full normalized and enriched outputs")

    books = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(norm_dir.glob("*.json"))}
    total_occ = sum(len(u["words"]) for bk in books.values() for u in bk["units"])
    assert total_occ == 31851

    def find(bid, uname, wid):
        for u in books[bid]["units"]:
            if u["name"] == uname:
                for w in u["words"]:
                    if w["id"] == wid:
                        return w
        raise AssertionError(f"missing {bid} {uname} {wid}")

    # 1) 干净重建缺词/串行/大写恢复
    assert sum(len(u["words"]) for u in books["jh-pep-7b"]["units"]) == 521
    assert find("jh-pep-7b", "Unit 11", "grow")["hw"] == "grow"
    assert find("jh-pep-7b", "Unit 11", "flower")["senses"][0]["zh"] == "花"
    assert find("jh-pep-7b", "Unit 11", "worry")["senses"][0]["zh"] == "担心；担忧"
    assert find("jh-pep-7b", "Unit 11", "quite")["senses"] == [{"pos": "adv.", "zh": "相当；完全"}]
    assert find("jh-pep-7b", "Unit 7", "summer")["senses"][0]["zh"] == "夏天；夏季"
    assert find("jh-pep-7b", "Unit 7", "winter")["senses"][0]["zh"] == "冬天；冬季"
    assert find("sh-bsd-x2", "Unit 5", "well-rounded")["hw"] == "well-rounded"
    tgd = find("sh-hj-b3", "Unit 4", "the_great_depression")
    assert tgd["hw"] == "the Great Depression" and tgd["kind"] == "proper" and tgd["req"] is False
    assert "发 生" not in tgd["senses"][0]["zh"]
    assert find("jh-bsd-9", "Unit 8", "dna")["hw"] == "DNA"
    assert find("sh-bsd-x4", "Unit 12", "phd")["hw"] == "PhD"
    assert find("sh-pep-b3", "Unit 2", "per")["ipa"] == "/pə(r); pɜː(r)/"

    # 2) 17 处纸面核实 adj. 词性修正（含 standard 保留第二义 n.）
    adj_17 = [
        ("sh-bsd-b1", "Unit 1", "challenging"),
        ("sh-bsd-b1", "Unit 1", "attractive"),
        ("sh-bsd-b2", "Unit 4", "fancy"),
        ("sh-bsd-b2", "Unit 4", "latest"),
        ("sh-bsd-b2", "Unit 5", "volcanic"),
        ("sh-bsd-b2", "Unit 5", "crowded"),
        ("sh-bsd-b2", "Unit 6", "generous"),
        ("sh-bsd-x2", "Unit 4", "embarrassed"),
        ("sh-bsd-x2", "Unit 5", "beneficial"),
        ("sh-bsd-x2", "Unit 6", "definite"),
        ("sh-bsd-x3", "Unit 8", "continuous"),
        ("sh-bsd-x3", "Unit 8", "polished"),
        ("sh-bsd-x4", "Unit 11", "temporary"),
        ("sh-bsd-x4", "Unit 12", "electric"),
        ("jh-bsd-9", "Unit 1", "confused"),
        ("jh-bsd-9", "Unit 1", "standard"),
        ("jh-pep-8b", "Unit 3", "fair"),
    ]
    for bid, uname, wid in adj_17:
        w = find(bid, uname, wid)
        assert any("adj." in s["pos"] for s in w["senses"]), f"{bid} {uname} {wid} senses={w['senses']}"
    std_senses = find("jh-bsd-9", "Unit 1", "standard")["senses"]
    assert any("adj." in s["pos"] for s in std_senses) and any("n." in s["pos"] for s in std_senses)

    # 3) 两处纸面词条次序校正
    x1_u2 = [w["id"] for u in books["sh-bsd-x1"]["units"] if u["name"] == "Unit 2" for w in u["words"]]
    idx_f = x1_u2.index("fashion")
    assert x1_u2[idx_f : idx_f + 5] == ["fashion", "designer", "bitterly", "promotion", "bridal"]
    x4_u12 = [w["id"] for u in books["sh-bsd-x4"]["units"] if u["name"] == "Unit 12" for w in u["words"]]
    idx_s = x4_u12.index("specifically")
    assert x4_u12[idx_s : idx_s + 3] == ["specifically", "accurate", "electric"]

    # 4) 实听动名词对照音标及 10 处题面/OCR 缺字校正
    assert find("sh-yl-b3", "Unit 1", "protest")["ipa"] == "/prəˈtest/"
    assert find("sh-bsd-x1", "Unit 3", "decrease")["ipa"] == "/ˈdiːkriːs/"
    assert find("sh-hj-x3", "Unit 3", "decrease")["ipa"] == "/dɪˈkriːs/"
    assert find("jh-yl-9b", "Unit 1", "chopsticks")["senses"] == [{"pos": "n.", "zh": "[复]筷子"}]
    assert find("jh-yl-9b", "Unit 2", "aircraft")["senses"] == [{"pos": "n.", "zh": "[单复同]飞机，航空器"}]
    assert find("jh-yl-9b", "Unit 2", "spacecraft")["senses"] == [{"pos": "n.", "zh": "[单复同]宇宙飞船，航天器"}]
    assert find("sh-pep-b2", "Unit 2", "yangtze_river_dolphin")["senses"] == [{"pos": "", "zh": "白暨豚"}]
    yo = find("ps-yl-5a", "Unit 6", "..._years_old")
    assert yo["hw"] == "… years old" and yo["senses"] == [{"pos": "", "zh": "……岁"}]
    assert find("jh-yl-8b", "Unit 4", "on_time")["senses"] == [{"pos": "", "zh": "准时"}]
    assert find("jh-yl-8b", "Unit 4", "hand")["senses"] == [{"pos": "vt.", "zh": "交，递，给"}]
    assert find("jh-yl-9a", "Unit 7", "mistake")["senses"] == [{"pos": "vt.", "zh": "误以为"}]
    assert find("jh-yl-9a", "Unit 7", "mistake_..._for")["senses"] == [{"pos": "", "zh": "把…误认为…"}]
    assert find("jh-yl-9b", "Unit 4", "agreement")["senses"] == [{"pos": "n.", "zh": "一致，同意"}]
    # 沪教高中 5 处专名大小写与 Proper nouns 附表整组 req=False（不误伤正文 Confucianism 边界）
    assert find("sh-hj-x2", "Unit 1", "daily_territorial_enterprise")["hw"] == "Daily Territorial Enterprise"
    assert find("sh-hj-x2", "Unit 1", "virginia")["hw"] == "Virginia"
    assert find("sh-hj-x2", "Unit 1", "walworth_high_school")["hw"] == "Walworth High School"
    assert find("sh-hj-x3", "Unit 1", "hawaii")["hw"] == "Hawaii"
    assert find("sh-hj-x3", "Unit 4", "twelfth_night")["hw"] == "Twelfth Night"
    for bid, uname, wid in (
        ("sh-hj-b1", "Unit 1", "people's_republic_of_china"),
        ("sh-hj-b1", "Unit 2", "romeo_and_juliet"),
        ("sh-hj-b3", "Unit 1", "a_bite_of_china"),
        ("sh-hj-b3", "Unit 3", "tibetan_costume"),
        ("sh-hj-b3", "Unit 4", "route_66"),
        ("sh-hj-x2", "Unit 3", "a_dream_of_red_mansions"),
        ("sh-hj-x3", "Unit 4", "the_simpsons"),
        ("sh-hj-x3", "Unit 4", "twelfth_night"),
    ):
        assert find(bid, uname, wid)["req"] is False, f"{bid} {uname} {wid} should be req=False"

    # 5) IT 与 used 共享词典语义隔离，A.M./P.M. 保留词光 a-m/p-m 双音
    enriched = json.loads(enriched_path.read_text(encoding="utf-8"))
    assert enriched["it_abbr"]["src"] == "textbook"
    assert enriched["it_abbr"].get("ex") is None and enriched["it_abbr"].get("col") is None
    assert enriched["it_abbr"].get("uk") == "/ˌaɪ ˈtiː/" and enriched["it_abbr"].get("us") == "/ˌaɪ ˈtiː/"
    assert enriched["a.m"]["src"] == "atlas" and enriched["a.m"]["aid"] == "a-m"
    assert enriched["p.m"]["src"] == "atlas" and enriched["p.m"]["aid"] == "p-m"
    assert enriched["used"].get("lemma") != "use"
    assert enriched["used"].get("aid") != "use"

    # 6) 31,851/31,851 全量插画绑定零缺失
    missing_art = []
    for bid, bk in books.items():
        for u in bk["units"]:
            for w in u["words"]:
                if scene_for(bid, u["name"], book_word(w, False)) is None:
                    missing_art.append((bid, u["name"], w["id"]))
    assert not missing_art, f"缺插画绑定 {len(missing_art)} 处，首 5 处: {missing_art[:5]}"

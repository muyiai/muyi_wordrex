import pytest

from tw.normalize import classify, entry_id, make_id, normalize_book, repair, repair_ocr, split_note


@pytest.mark.parametrize("raw, fixed", [
    ("afernoon", "afternoon"),  # ft 连字丢字
    ("afer", "after"),  # ECDICT 里有无词频的杂条 afer，不能算认识
    ("twelfh", "twelfth"),
    ("Tursday", "Thursday"),  # Th 连字
    ("are", "are"),  # 屈折形式在 ECDICT 里没有词频，不能被「修」成 area
    ("based", "based"),
    ("sign up (for sth)", "sign up (for sth)"),  # 占位词 sth
    ("the Andes", "the Andes"),  # 专名
    ("schoolbag", "schoolbag"),  # 词典没收的真词：找不到够常用的候选就不动
])
def test_repair(raw, fixed):
    assert repair(raw) == fixed


@pytest.mark.parametrize("hw, senses, kind", [
    ("Gina", [{"pos": "", "zh": "吉娜（女名）"}], "name"),
    ("CCTV", [{"pos": "", "zh": "中国中央电视台"}], "abbr"),
    ("Ms.", [{"pos": "", "zh": "女士"}], "abbr"),
    ("p.m.", [{"pos": "abbr.", "zh": "下午"}], "abbr"),
    ("Machu Picchu", [{"pos": "", "zh": "马丘比丘"}], "proper"),
    ("the Andes", [{"pos": "", "zh": "安第斯山脉"}], "proper"),
    ("ID card", [{"pos": "", "zh": "身份证"}], "phrase"),
    ("How old ...?", [{"pos": "", "zh": "多大年纪？"}], "phrase"),
    ("Chinese", [{"pos": "n.", "zh": "汉语"}], "word"),
    ("pencil box", [{"pos": "", "zh": "铅笔盒"}], "phrase"),
])
def test_classify(hw, senses, kind):
    assert classify(hw, senses) == kind


@pytest.mark.parametrize("hw, wid", [
    ("Good morning!", "good_morning"),
    ("How old ...?……", "how_old"),
    ("Mr.", "mr"),
    ("pencil box", "pencil_box"),
    ("telephone/phone number", "telephone/phone_number"),
])
def test_make_id(hw, wid):
    assert make_id(hw) == wid


@pytest.mark.parametrize("raw, fixed", [
    ("nextto", "next to"),  # 空格丢了的短语
    ("boildownto", "boil down to"),
    ("putsthinplace", "put sth in place"),  # 占位词优先
    ("threestrikesandyouareout", "three strikes and you are out"),  # 屈折形式按原形算词频
    ("pencilbox", "pencil box"),
    ("cannot", "cannot"),  # ECDICT 收了的真词不拆
    ("triathlete", "triathlete"),  # 不拆成 tri athlete
])
def test_repair_segments_merged_phrases(raw, fixed):
    assert repair(raw) == fixed


@pytest.mark.parametrize("raw, hw", [
    ("burned)", "burned"),
    ("well-being n.", "well-being"),  # 粘上的词性
    ("well-rounded ad.", "well-rounded"),
    ("compare.with", "compare ... with"),
    ("try⋯on", "try ... on"),
    ("undergroundYAndegraund", "underground"),  # 粘上的 OCR 音标
    ("decade'dekerd", "decade"),
    ("one's", "one's"),
    ("o'clock", "o'clock"),
    ("p.m.", "p.m."),
])
def test_split_note_cleanup(raw, hw):
    assert split_note(raw)[0] == hw


def test_repair_ocr_preserves_common_inflected_parallel_forms():
    assert repair_ocr("am/is") == "am/is"
    assert repair_ocr("have/has") == "have/has"
    assert repair_ocr("sedson") == "season"


def test_normalize_ocr_backfills_empty_unit_senses_from_index():
    extracted = {
        "id": "demo-ocr",
        "ocr": True,
        "units": [{"name": "Unit 4", "entries": [
            {"hw": "am/is", "ipa": "", "senses": [{"pos": "", "zh": "（was）"}], "page": "", "core": False, "ocr": True},
            {"hw": "have/has", "ipa": "", "senses": [{"pos": "", "zh": "（had）"}], "page": "", "core": False, "ocr": True},
            {"hw": "August", "ipa": "", "senses": [], "page": "", "core": False, "ocr": True},
            {"hw": "June", "ipa": "", "senses": [{"pos": "", "zh": "六月"}], "page": "", "core": False, "ocr": True, "ref": "45"},
        ]}],
        "index": [
            {"hw": "am/is", "ipa": "", "senses": [{"pos": "", "zh": "（was）"}], "page": "", "core": False, "ocr": True},
            {"hw": "have/has", "ipa": "", "senses": [{"pos": "", "zh": "（had）"}], "page": "", "core": False, "ocr": True},
            {"hw": "August", "ipa": "", "senses": [{"pos": "", "zh": "八月"}], "page": "", "core": False, "ocr": True, "ref": "48"},
            {"hw": "June", "ipa": "", "senses": [{"pos": "", "zh": "六月（总表）"}], "page": "", "core": False, "ocr": True, "ref": "45"},
        ],
        "warnings": [],
    }
    norm = normalize_book(extracted)
    by_id = {w["id"]: w for w in norm["units"][0]["words"]}
    # OCR 并列词形保持稳定 canonical ID（am / have），同时保留完整展示词头（am/is / have/has）
    assert "am" in by_id and by_id["am"]["hw"] == "am/is"
    assert "have" in by_id and by_id["have"]["hw"] == "have/has"
    assert entry_id("am/is", ocr=True) == "am"
    assert entry_id("have/has", ocr=True) == "have"
    # 非 OCR 既有斜线词 ID 语义不变
    assert entry_id("telephone/phone number", ocr=False) == "telephone/phone_number"
    assert entry_id("even if/though", ocr=False) == "even_if/though"
    assert by_id["august"]["senses"] == [{"pos": "", "zh": "八月"}]
    # 单元表已有释义的不被总表覆盖
    assert by_id["june"]["senses"] == [{"pos": "", "zh": "六月"}]


def test_paper_phrases26_preserves_word_ids_and_printed_punctuation():
    """回归：paper-phrases26 11 处标点与撇号还原均保留原 wordId（含 in_ones_opinion），不影响其他册。"""
    extracted_8b = {
        "id": "jh-pep-8b",
        "ocr": True,
        "units": [
            {
                "name": "Unit 4",
                "entries": [
                    {"hw": "in ones opinion", "ipa": "", "senses": [{"pos": "", "zh": "依……看"}], "page": "", "core": True, "ocr": True},
                ],
            },
            {
                "name": "Unit 9",
                "entries": [
                    {
                        "hw": "on the one hand ... on the other hand..",
                        "ipa": "",
                        "senses": [{"pos": "", "zh": "一方面……另一方面……"}],
                        "page": "",
                        "core": True,
                        "ocr": True,
                    }
                ],
            },
        ],
        "index": [],
        "warnings": [],
    }
    norm_8b = normalize_book(extracted_8b)
    w_op = norm_8b["units"][0]["words"][0]
    w_hand = norm_8b["units"][1]["words"][0]
    assert w_op["id"] == "in_ones_opinion"
    assert w_op["hw"] == "in one's opinion"
    assert w_hand["id"] == "on_the_one_hand_..._on_the_other_hand"
    assert w_hand["hw"] == "on the one hand ... on the other hand ..."

    extracted_7b = {
        "id": "jh-pep-7b",
        "ocr": True,
        "units": [
            {
                "name": "Unit 10",
                "entries": [
                    {"hw": "bring good luck to.", "ipa": "", "senses": [{"pos": "", "zh": "给……带来好运"}], "page": "", "core": True, "ocr": True},
                ],
            }
        ],
        "index": [],
        "warnings": [],
    }
    norm_7b = normalize_book(extracted_7b)
    w_luck = norm_7b["units"][0]["words"][0]
    assert w_luck["id"] == "bring_good_luck_to"
    assert w_luck["hw"] == "bring good luck to ..."

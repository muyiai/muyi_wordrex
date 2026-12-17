from tw.build import fnv1a
from tw.enrich import ecdict_ipa, ecdict_senses, lookup_keys


def test_fnv1a_reference_vectors():
    # 标准 FNV-1a 32 位测试向量；miniprogram/lib/hash.ts 用同样的向量测
    assert fnv1a("") == 0x811C9DC5
    assert fnv1a("a") == 0xE40C292C
    assert fnv1a("foobar") == 0xBF9CF968


def test_ecdict_ipa():
    assert ecdict_ipa("'ɑ:ftә'nu:n") == "/ˈɑːftəˈnuːn/"
    assert ecdict_ipa("'sku:lbæ^") == "/ˈskuːlbæɡ/"
    assert ecdict_ipa("") == ""


def test_ecdict_senses_drops_web_lines():
    assert ecdict_senses("n. 午后, 下午\\n[网络] 下午好") == [{"pos": "n.", "zh": "午后；下午"}]
    assert ecdict_senses("vt. & vi. 登记") == [{"pos": "vt. & vi.", "zh": "登记"}]


def test_lookup_keys_simplifies_textbook_phrases():
    assert "sign up" in lookup_keys("sign up (for sth)")
    assert "ask sb for" in lookup_keys("ask ... for")
    assert "even if" in lookup_keys("even if/though")


def test_build_entry_strips_deictic_pronunciation_tips():
    from tw.enrich import build_entry

    atlas = {
        "protest": {
            "id": "protest", "w": "protest", "uk": "/ˈprəʊtest/", "us": "/ˈproʊtest/",
            "senses": [{"pos": "n.", "zh": "抗议"}], "ex": [], "col": [], "fam": [], "syn": [], "ant": [],
            "tip": "所列为名词音；动词英音/prəˈtest/，常接against。", "cefr": "B2", "topic": "society",
        },
        "transport": {
            "id": "transport", "w": "transport", "uk": "/ˈtrænspɔːt/", "us": "/ˈtrænspɔːrt/",
            "senses": [{"pos": "n.", "zh": "运输"}], "ex": [], "col": [], "fam": [], "syn": [], "ant": [],
            "tip": "上列为名词音标；动词重音后移，英/t/前为/n/。", "cefr": "B1", "topic": "travel",
        },
        "project": {
            "id": "project", "w": "project", "uk": "/ˈprɒdʒekt/; /prəˈdʒekt/", "us": "/ˈprɑːdʒekt/; /prəˈdʒekt/",
            "senses": [{"pos": "n.", "zh": "项目"}], "ex": [], "col": [], "fam": [], "syn": [], "ant": [],
            "tip": "名词重音在前，动词重音在后；音标按此顺序列出。", "cefr": "A2", "topic": "work",
        },
    }
    for wid in ("protest", "transport", "project"):
        occ = {"id": wid, "hw": wid, "kind": "word", "ipa": "", "senses": [{"pos": "v.", "zh": "test"}]}
        entry = build_entry(wid, occ, atlas, {})
        for forbidden in ("所列", "上列", "按此顺序列出"):
            assert forbidden not in entry["tip"], f"{wid} tip still deictic: {entry['tip']}"
        assert "名词" in entry["tip"] and "动词" in entry["tip"]


def test_build_entry_isolates_11_spaced_phrases_without_affecting_solid_nouns_or_valid_matches():
    from tw.enrich import build_entry

    atlas = {
        "handout": {"id": "handout", "w": "handout", "uk": "/ˈhændaʊt/", "us": "/ˈhændaʊt/", "senses": [{"pos": "n.", "zh": "讲义"}], "ex": [{"en": "a handout", "zh": "讲义"}], "col": [], "fam": [], "syn": [], "ant": [], "tip": "handout是名词", "cefr": "B1", "topic": "education"},
        "workout": {"id": "workout", "w": "workout", "uk": "/ˈwɜːkaʊt/", "us": "/ˈwɝːkaʊt/", "senses": [{"pos": "n.", "zh": "锻炼"}], "ex": [{"en": "a workout", "zh": "锻炼"}], "col": [], "fam": [], "syn": [], "ant": [], "tip": "workout是名词", "cefr": "B1", "topic": "sport"},
        "make-up": {"id": "make-up", "w": "make-up", "uk": "/ˈmeɪk ʌp/", "us": "/ˈmeɪk ʌp/", "senses": [{"pos": "n.", "zh": "化妆品"}], "ex": [{"en": "wear make-up", "zh": "化妆"}], "col": [], "fam": [], "syn": [], "ant": [], "tip": "", "cefr": "B1", "topic": "daily"},
        "take-away": {"id": "take-away", "w": "take-away", "uk": "/teɪk əˈweɪ/", "us": "/teɪk əˈweɪ/", "senses": [{"pos": "phr.", "zh": "外带"}], "ex": [], "col": [], "fam": [], "syn": [], "ant": [], "tip": "", "cefr": "A2", "topic": "daily"},
        "post-office": {"id": "post-office", "w": "post-office", "uk": "/ˈpəʊst ˌɒfɪs/", "us": "/ˈpoʊst ˌɔːfɪs/", "senses": [{"pos": "n.", "zh": "邮局"}], "ex": [], "col": [], "fam": [], "syn": [], "ant": [], "tip": "", "cefr": "A2", "topic": "daily"},
    }
    ecdict = {
        "hand out": [{"word": "hand out", "phonetic": "", "translation": "分发", "tag": "", "exchange": ""}],
        "work out": [{"word": "work out", "phonetic": "", "translation": "计算出", "tag": "", "exchange": ""}],
        "make up": [{"word": "make up", "phonetic": "", "translation": "编造；组成", "tag": "", "exchange": ""}],
    }
    # 11 分写短语不命中 Atlas 错义连写/连字符词条
    e_hand = build_entry("hand_out", {"id": "hand_out", "hw": "hand out", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "分发"}]}, atlas, ecdict)
    assert e_hand["src"] != "atlas" and "aid" not in e_hand and e_hand.get("ex") is None and e_hand.get("tip") is None
    e_work = build_entry("work_out", {"id": "work_out", "hw": "work out", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "解决"}]}, atlas, ecdict)
    assert e_work["src"] != "atlas" and "aid" not in e_work
    e_make = build_entry("make_up", {"id": "make_up", "hw": "make up", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "编造"}]}, atlas, ecdict)
    assert e_make["src"] != "atlas" and "aid" not in e_make

    # 独立名词 workout、make-up 与语义一致的 take away / post office 保持正常命中 Atlas
    e_workout = build_entry("workout", {"id": "workout", "hw": "workout", "kind": "word", "ipa": "", "senses": [{"pos": "n.", "zh": "锻炼"}]}, atlas, ecdict)
    assert e_workout["src"] == "atlas" and e_workout["aid"] == "workout"
    e_takeaway = build_entry("take_away", {"id": "take_away", "hw": "take away", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "外带"}]}, atlas, ecdict)
    assert e_takeaway["src"] == "atlas" and e_takeaway["aid"] == "take-away"
    e_po = build_entry("post_office", {"id": "post_office", "hw": "post office", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "邮局"}]}, atlas, ecdict)
    assert e_po["src"] == "atlas" and e_po["aid"] == "post-office"


def test_build_entry_recovers_trailing_ellipsis_ecdict_phrase_ipa_without_side_effects():
    from tw.enrich import build_entry

    ecdict = {
        "talk to sb": [{"word": "talk to sb", "phonetic": "", "translation": "和某人谈话", "tag": "", "exchange": ""}],
        "talk to": [{"word": "talk to", "phonetic": "tɔ:k tu:", "translation": "与...谈话", "tag": "", "exchange": ""}],
        "either...or...": [{"word": "either...or...", "phonetic": "", "translation": "或者...或者...", "tag": "", "exchange": ""}],
        "either or": [{"word": "either or", "phonetic": "'aiðə ɔ:", "translation": "或者...或者...", "tag": "", "exchange": ""}],
        "compare...to": [{"word": "compare...to", "phonetic": "", "translation": "把...比作", "tag": "", "exchange": ""}],
        "compare to": [{"word": "compare to", "phonetic": "kəm'pɛə tu:", "translation": "把...比作", "tag": "", "exchange": ""}],
        "cut in": [{"word": "cut in", "phonetic": "", "translation": "插嘴", "tag": "", "exchange": ""}],
        "cutin": [{"word": "cutin", "phonetic": "'kju:tin", "translation": "n. 角质", "tag": "", "exchange": ""}],
        "come on ...": [{"word": "come on ...", "phonetic": "", "translation": "快点", "tag": "", "exchange": ""}],
        "come on": [{"word": "come on", "phonetic": "kʌm", "translation": "快点", "tag": "", "exchange": ""}],
    }
    # 尾省略号短语 talk to ... 与 either ... or ... 补回完整短语音标，且不改动释义/src
    e_talk = build_entry("talk_to", {"id": "talk_to", "hw": "talk to ...", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "跟……说"}]}, {}, ecdict)
    assert e_talk["uk"] == "/tɔːk tuː/"
    assert e_talk["src"] == "ecdict"
    assert e_talk["senses"] == [{"pos": "", "zh": "和某人谈话"}]

    e_either = build_entry("either_..._or", {"id": "either_..._or", "hw": "either ... or ...", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "要么……要么……"}]}, {}, ecdict)
    assert e_either["uk"] == "/ˈaiðə ɔː/"
    assert e_either["src"] == "ecdict"

    # 负例：无尾省略号短语（compare ... to、cut in）绝不回退，局部单词音标（come on /kʌm/）绝不补入
    e_cmp = build_entry("compare_..._to", {"id": "compare_..._to", "hw": "compare ... to", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "把……比作"}]}, {}, ecdict)
    assert e_cmp["uk"] == ""
    e_cut = build_entry("cut_in", {"id": "cut_in", "hw": "cut in", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "插嘴"}]}, {}, ecdict)
    assert e_cut["uk"] == ""
    e_come = build_entry("come_on", {"id": "come_on", "hw": "come on ...", "kind": "phrase", "ipa": "", "senses": [{"pos": "", "zh": "快点"}]}, {}, ecdict)
    assert e_come["uk"] == ""


def test_example_overrides_supports_all_eight_exact_actions(tmp_path):
    import pytest
    from tw.build import EXAMPLE_ACTIONS, build_books, load_example_overrides, sense_id

    assert EXAMPLE_ACTIONS == {
        "block_all": -1,
        "block_ex0": 0,
        "keep_ex0": 1,
        "block_ex1": 2,
        "keep_ex1": 3,
        "keep_ex0_block_ex1": 4,
        "block_ex0_keep_ex1": 5,
        "keep_all": 6,
    }
    words = [
        {"id": f"w{i}", "hw": f"w{i}", "senses": [{"pos": "n.", "zh": f"义{i}"}], "kind": "word", "core": True, "req": True}
        for i in range(len(EXAMPLE_ACTIONS))
    ]
    tsv = tmp_path / "ov.tsv"
    rows = ["book\tunit\twordId\tsense\taction\treason"]
    for w, act in zip(words, EXAMPLE_ACTIONS):
        rows.append(f"sh-test-b1\tUnit 1\t{w['id']}\t{sense_id(w)}\t{act}\ttest")
    tsv.write_text("\n".join(rows) + "\n", encoding="utf-8")

    overrides = load_example_overrides(tsv)
    manifest = [{"id": "sh-test-b1", "stage": "sh", "edition": "test", "editionName": "测试", "publisher": "", "grade": 10, "term": "a", "volume": "必修一"}]
    normalized = {"sh-test-b1": {"id": "sh-test-b1", "units": [{"name": "Unit 1", "words": words}]}}
    books = build_books(manifest, normalized, example_overrides=overrides)
    got = [w["ex0"] for w in books[0]["units"][0]["words"]]
    assert got == list(EXAMPLE_ACTIONS.values())

    bad_tsv = tmp_path / "bad.tsv"
    bad_tsv.write_text(f"book\tunit\twordId\tsense\taction\treason\nsh-test-b1\tUnit 1\tw0\t{sense_id(words[0])}\tinvalid_act\tx\n", encoding="utf-8")
    with pytest.raises(ValueError, match="无效的例句覆写动作"):
        load_example_overrides(bad_tsv)

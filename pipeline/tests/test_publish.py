import json
import subprocess

from tw import pronunciation, publish


def _make_mp3(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-v", "error", "-y",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=0.35",
            "-ac", "1", "-ar", "44100", "-b:a", "64k", str(path),
        ],
        check=True,
    )


def test_changed_lists_new_and_modified_files(tmp_path):
    old = tmp_path / "old.json"
    new = tmp_path / "new.json"
    old.write_text(json.dumps({"a": {"sha1": "1", "size": 1}, "b": {"sha1": "2", "size": 1}}))
    new.write_text(json.dumps({"a": {"sha1": "1", "size": 1}, "b": {"sha1": "3", "size": 1}, "c": {"sha1": "4", "size": 1}}))
    assert publish.changed(old, new) == ["b", "c"]
    assert publish.changed(tmp_path / "missing.json", new) == ["a", "b", "c"]  # 第一次上传：全部


def test_subset_republish_matches_full_publish_byte_for_byte(tmp_path):
    """回归：相同输入全量发布后再仅重发单册（无外部 local-audio 缓存），常规/本机双模式目录、全局分块、异读与 hi/goodbye 字节 0 差异。"""
    bdir = tmp_path / "build"
    (bdir / "books").mkdir(parents=True)
    (bdir / "dict").mkdir(parents=True)
    amedia = tmp_path / "atlas"
    laudio = tmp_path / "local"
    absent = tmp_path / "absent"

    # 3 册：ps-pep-3a（重发目标）、jh-yl-9a（含同册异读 record + 词光 close + 小写 hi）、jh-bsd-7a（含 exclude_atlas_word close + 大写 Hi!）
    books = {
        "ps-pep-3a": {
            "id": "ps-pep-3a", "stage": "ps", "edition": "pep", "editionName": "人教版", "publisher": "人教",
            "grade": 3, "term": "a", "volume": "三年级上册",
            "units": [{"name": "Unit 1", "words": [
                {"id": "ruler", "hw": "ruler", "senses": [{"pos": "n.", "zh": "尺子"}], "req": True},
            ]}],
        },
        "jh-yl-9a": {
            "id": "jh-yl-9a", "stage": "jh", "edition": "yl", "editionName": "译林版", "publisher": "译林",
            "grade": 9, "term": "a", "volume": "九年级上册",
            "units": [
                {"name": "Unit 4", "words": [
                    {"id": "record", "hw": "record", "senses": [{"pos": "n.", "zh": "记录"}], "req": True},
                    {"id": "close", "hw": "close", "senses": [{"pos": "adj.", "zh": "近的"}], "req": True},
                    {"id": "hi", "hw": "hi", "senses": [{"pos": "int.", "zh": "嗨"}], "req": True},
                ]},
                {"name": "Unit 6", "words": [
                    {"id": "record", "hw": "record", "senses": [{"pos": "vt.", "zh": "录音"}], "req": True},
                ]},
            ],
        },
        "jh-bsd-7a": {
            "id": "jh-bsd-7a", "stage": "jh", "edition": "bsd", "editionName": "北师大版", "publisher": "北师大",
            "grade": 7, "term": "b", "volume": "七年级下册",
            "units": [{"name": "Unit 1", "words": [
                {"id": "close", "hw": "close", "senses": [{"pos": "v.", "zh": "关闭"}], "req": True},
                {"id": "hi", "hw": "Hi!", "senses": [{"pos": "int.", "zh": "嗨"}], "req": True},
            ]}],
        },
    }
    base_entries = {
        "ruler": {"id": "ruler", "w": "ruler", "kind": "word", "senses": [{"pos": "n.", "zh": "尺子"}], "aid": "ruler", "m": 14, "src": "atlas"},
        "record": {"id": "record", "w": "record", "kind": "word", "senses": [{"pos": "n.", "zh": "记录"}], "aid": "record", "m": 14, "src": "atlas"},
        "close": {"id": "close", "w": "close", "kind": "word", "senses": [{"pos": "adj.", "zh": "近的"}], "aid": "close", "m": 14, "src": "atlas"},
        "hi": {"id": "hi", "w": "hi", "kind": "word", "senses": [{"pos": "int.", "zh": "嗨"}], "m": 0, "src": "textbook"},
    }

    catalog = {
        "version": "202612170500",
        "dictChunks": 1,
        "stages": [
            {"code": "ps", "name": "小学", "editions": [{"code": "pep", "name": "人教版", "publisher": "人教", "books": [
                {"id": "ps-pep-3a", "title": "三年级上册", "grade": 3, "units": 1, "words": 1, "req": 1, "qa": True},
            ]}]},
            {"code": "jh", "name": "初中", "editions": [
                {"code": "yl", "name": "译林版", "publisher": "译林", "books": [
                    {"id": "jh-yl-9a", "title": "九年级上册", "grade": 9, "units": 2, "words": 4, "req": 4, "qa": True},
                ]},
                {"code": "bsd", "name": "北师大版", "publisher": "北师大", "books": [
                    {"id": "jh-bsd-7a", "title": "七年级下册", "grade": 7, "units": 1, "words": 2, "req": 2, "qa": True},
                ]},
            ]},
        ],
    }
    (bdir / "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
    for bid, bk in books.items():
        (bdir / "books" / f"{bid}.json").write_text(json.dumps(bk), encoding="utf-8")
        ids = sorted({w["id"] for u in bk["units"] for w in u["words"]})
        (bdir / "books" / f"{bid}.dict.json").write_text(json.dumps({i: base_entries[i] for i in ids}), encoding="utf-8")
    (bdir / "dict" / "0.json").write_text(json.dumps(base_entries), encoding="utf-8")

    # 生成真实可解码 MP3：词光 ruler/record/close，以及本机 record 动词、close 动词、hi 两个大小写变体
    for aid in ("ruler", "record", "close"):
        for folder in ("audio/uk", "audio/us", "audio/ex"):
            _make_mp3(amedia / folder / f"{aid}.mp3")
    rules = pronunciation.load_rules()
    for wid, p_uk, p_us in (
        ("record", "record", "record"),
        ("close", "cloze", "cloze"),
        ("hi", "hi", "hi"),
        ("hi", "Hi", "Hi"),
    ):
        laid = pronunciation.local_aid_for(wid, p_uk, p_us)
        _make_mp3(laudio / "audio" / "uk" / f"{laid}.mp3")
        _make_mp3(laudio / "audio" / "us" / f"{laid}.mp3")
    # Also ensure actual resolved prompt for jh-bsd-7a close & hi exist
    for bid in ("jh-yl-9a", "jh-bsd-7a"):
        hws = pronunciation.book_word_hws(books[bid])
        for wid, ws in hws.items():
            pr = pronunciation.resolve_local_prompts(bid, wid, base_entries[wid], ws, rules)
            if pr:
                laid = pronunciation.local_aid_for(wid, pr[0], pr[1])
                _make_mp3(laudio / "audio" / "uk" / f"{laid}.mp3")
                _make_mp3(laudio / "audio" / "us" / f"{laid}.mp3")

    for local in (False, True):
        pdir = tmp_path / ("pub-local" if local else "pub-dist")
        m_full = publish.main(
            build_dir=bdir, publish_dir=pdir, atlas_media=amedia, forge_media=absent,
            local_preview=local, local_audio=laudio,
        )
        m_sub = publish.main(
            book_ids=["ps-pep-3a"], build_dir=bdir, publish_dir=pdir, atlas_media=amedia, forge_media=absent,
            local_preview=local, local_audio=absent,
        )
        assert m_sub == m_full, f"local={local} subset republish differed: {set(m_sub) ^ set(m_full)}"
        gdict = json.loads((pdir / "data" / "dict" / "0.json").read_text(encoding="utf-8"))
        # close 在 jh-bsd-7a 为 exclude_atlas_word，常规/本机全局分块均不得错误恢复词光动词/形容词混音
        assert gdict["close"]["m"] == 8
        if local:
            # hi 跨册仅大小写/标点差异（非异读），本机全局分块保持有双音（m=6），不静默丢音
            assert gdict["hi"]["m"] == 6 and gdict["hi"]["aid"].startswith("wr-local-hi-")
        else:
            assert gdict["hi"]["m"] == 0

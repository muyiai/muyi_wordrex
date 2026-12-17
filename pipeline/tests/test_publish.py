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
            local_preview=local, local_audio=laudio, controlled_plan={},
        )
        m_sub = publish.main(
            book_ids=["ps-pep-3a"], build_dir=bdir, publish_dir=pdir, atlas_media=amedia, forge_media=absent,
            local_preview=local, local_audio=absent, controlled_plan={},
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


def test_publish_rejects_broken_catalog_counts_and_missing_dict_preserving_existing_dir(tmp_path):
    """回归（neg.py）：缺失 dict 条目、缺失词条、缺失单元在发布前强拦截，且不破坏既有健康发布目录。"""
    import pytest

    bdir = tmp_path / "build"
    (bdir / "books").mkdir(parents=True)
    (bdir / "dict").mkdir(parents=True)
    amedia = tmp_path / "atlas"
    absent = tmp_path / "absent"
    for folder in ("audio/uk", "audio/us", "audio/ex"):
        _make_mp3(amedia / folder / "apple.mp3")

    book_good = {
        "id": "ps-synth-1a", "stage": "ps", "edition": "synth", "editionName": "测试版", "publisher": "测试",
        "grade": 1, "term": "a", "volume": "一年级上册",
        "units": [
            {"name": "Unit 1", "words": [
                {"id": "apple", "hw": "apple", "senses": [{"pos": "n.", "zh": "苹果"}], "req": True},
            ]},
            {"name": "Unit 2", "words": [
                {"id": "book", "hw": "book", "senses": [{"pos": "n.", "zh": "书"}], "req": True},
            ]},
        ],
    }
    dict_good = {
        "apple": {"id": "apple", "w": "apple", "kind": "word", "senses": [{"pos": "n.", "zh": "苹果"}], "aid": "apple", "m": 14, "src": "atlas"},
        "book": {"id": "book", "w": "book", "kind": "word", "senses": [{"pos": "n.", "zh": "书"}], "m": 0, "src": "textbook"},
    }
    cat_good = {
        "version": "202612170600", "dictChunks": 1,
        "stages": [{"code": "ps", "name": "小学", "editions": [{"code": "synth", "name": "测试版", "publisher": "测试", "books": [
            {"id": "ps-synth-1a", "title": "一年级上册", "grade": 1, "units": 2, "words": 2, "req": 2, "qa": True},
        ]}]}],
    }
    (bdir / "catalog.json").write_text(json.dumps(cat_good), encoding="utf-8")
    (bdir / "books" / "ps-synth-1a.json").write_text(json.dumps(book_good), encoding="utf-8")
    (bdir / "books" / "ps-synth-1a.dict.json").write_text(json.dumps(dict_good), encoding="utf-8")
    (bdir / "dict" / "0.json").write_text(json.dumps(dict_good), encoding="utf-8")

    pdir = tmp_path / "pub"
    m_good = publish.main(build_dir=bdir, publish_dir=pdir, atlas_media=amedia, forge_media=absent, controlled_plan={})
    before_manifest = (pdir / "manifest.json").read_text(encoding="utf-8")
    assert m_good

    # 1) 缺词典条目
    bad_dict = {k: v for k, v in dict_good.items() if k != "apple"}
    (bdir / "books" / "ps-synth-1a.dict.json").write_text(json.dumps(bad_dict), encoding="utf-8")
    with pytest.raises(ValueError, match="缺少词典条目"):
        publish.main(build_dir=bdir, publish_dir=pdir, atlas_media=amedia, forge_media=absent, controlled_plan={})
    assert (pdir / "manifest.json").read_text(encoding="utf-8") == before_manifest

    # 2) 缺词条（catalog 仍记 2 词）
    (bdir / "books" / "ps-synth-1a.dict.json").write_text(json.dumps(dict_good), encoding="utf-8")
    bad_book_word = json.loads(json.dumps(book_good))
    del bad_book_word["units"][0]["words"][0]
    (bdir / "books" / "ps-synth-1a.json").write_text(json.dumps(bad_book_word), encoding="utf-8")
    with pytest.raises(ValueError, match="目录词条数"):
        publish.main(build_dir=bdir, publish_dir=pdir, atlas_media=amedia, forge_media=absent, controlled_plan={})
    assert (pdir / "manifest.json").read_text(encoding="utf-8") == before_manifest

    # 3) 缺单元（catalog 仍记 2 单元）
    bad_book_unit = json.loads(json.dumps(book_good))
    del bad_book_unit["units"][0]
    (bdir / "books" / "ps-synth-1a.json").write_text(json.dumps(bad_book_unit), encoding="utf-8")
    with pytest.raises(ValueError, match="目录单元数"):
        publish.main(build_dir=bdir, publish_dir=pdir, atlas_media=amedia, forge_media=absent, controlled_plan={})
    assert (pdir / "manifest.json").read_text(encoding="utf-8") == before_manifest


def test_build_rejects_absent_qa_report(tmp_path, monkeypatch):
    """回归（qa-absent.py）：完全缺少 qa/report.json 时 build 必须报错拦截，禁止静默全册写 qa=false。"""
    import pytest
    from tw import build

    out_dir = tmp_path / "out"
    (out_dir / "normalized").mkdir(parents=True)
    (out_dir / "manifest.json").write_text("[]", encoding="utf-8")
    (out_dir / "enriched.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(build, "OUT", out_dir)
    monkeypatch.setattr(build, "NORMALIZED_DIR", out_dir / "normalized")
    monkeypatch.setattr(build, "ENRICHED", out_dir / "enriched.json")
    monkeypatch.setattr(build, "QA_DIR", out_dir / "qa")
    monkeypatch.setattr(build, "BUILD_DIR", out_dir / "build")

    with pytest.raises(FileNotFoundError, match="缺少 QA 报告"):
        build.main()


def test_build_example_overrides_validation_and_sense_id_parity(tmp_path):
    """回归：build.sense_id 与 illustrations.sense_id 一致；例句覆写表按 book/unit/wordId/sense 精确写入 ex0 并 fail-closed 拦截无效/重复/未命中项。"""
    import pytest
    from tw import build, illustrations

    sample_word = {"id": "content", "hw": "content", "senses": [{"pos": "n.", "zh": "满意，满足"}], "req": True, "core": False, "kind": "word"}
    sid = build.sense_id(sample_word)
    assert sid == illustrations.sense_id(sample_word)

    tsv = tmp_path / "example_overrides.tsv"
    tsv.write_text(
        "book\tunit\twordId\thw\tsense\taction\treason\n"
        f"sh-wy-b2\tUNIT 3\tcontent\tcontent\t{sid}\tblock_all\t同词性异义\n",
        encoding="utf-8",
    )
    overrides = build.load_example_overrides(tsv)
    assert overrides[("sh-wy-b2", "UNIT 3", "content", sid)] == -1

    manifest = [{
        "id": "sh-wy-b2", "stage": "sh", "edition": "wy", "editionName": "外研版",
        "publisher": "外研社", "grade": 10, "term": "b2", "volume": "必修 第二册",
    }]
    normalized = {"sh-wy-b2": {"units": [{"name": "UNIT 3", "words": [sample_word]}]}}
    books = build.build_books(manifest, normalized, example_overrides=overrides)
    assert books[0]["units"][0]["words"][0]["ex0"] == -1

    # 未命中任何词条时报错（防止配置陈旧漂移）
    stale = {("sh-wy-b2", "UNIT 3", "content", "0000000000000000"): 0}
    with pytest.raises(ValueError, match="未命中"):
        build.build_books(manifest, normalized, example_overrides=stale)

    # 非法动作报错
    bad_action = tmp_path / "bad.tsv"
    bad_action.write_text(
        "book\tunit\twordId\thw\tsense\taction\treason\n"
        f"sh-wy-b2\tUNIT 3\tcontent\tcontent\t{sid}\tunknown_act\tbad\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="无效的例句覆写动作"):
        build.load_example_overrides(bad_action)


def test_validate_publish_dir_checks_order_art_global_dict_qa_and_explicit_full_vs_subset(tmp_path, monkeypatch):
    """回归：三审 protected3 / qa-subset3 / subset3 / gate3 全项覆盖（无任意册数阈值，顺序以 normalized 为准）。"""
    import pytest
    from tw import paths

    if not (paths.BUILD_DIR / "catalog.json").is_file() or not (paths.OUT / "qa" / "report.json").is_file():
        pytest.skip("需要本地真实 build 与 qa 产物")

    # 1) 合法 QA 例外册（ps-pep1-1b）单独发布到空目录必须通过，保留 qa=False
    exc_dir = tmp_path / "exc-only"
    publish.main(book_ids=["ps-pep1-1b"], publish_dir=exc_dir, local_preview=False)
    assert publish.validate_publish_dir(exc_dir, local_preview=False) == []
    exc_cat = json.loads((exc_dir / "data" / "catalog.json").read_text(encoding="utf-8"))
    exc_meta = exc_cat["stages"][0]["editions"][0]["books"][0]
    assert exc_meta["id"] == "ps-pep1-1b" and exc_meta["qa"] is False

    # 2) 9 册与 10 册正常子集均通过子集预检，无 9/10 任意阈值跳变；显式 require_full_catalog=True 对两者均一致拦截
    all_cat = json.loads((paths.BUILD_DIR / "catalog.json").read_text(encoding="utf-8"))
    all_ids = sorted(
        b["id"]
        for st in all_cat["stages"]
        for ed in st["editions"]
        for b in ed["books"]
    )
    for qty in (9, 10):
        sub_dir = tmp_path / f"sub-{qty}"
        publish.main(book_ids=all_ids[:qty], publish_dir=sub_dir, local_preview=False)
        assert publish.validate_publish_dir(sub_dir, local_preview=False) == []
        full_errs = publish.validate_publish_dir(sub_dir, local_preview=False, require_full_catalog=True)
        assert full_errs and any("全量发布/上传校验失败" in e for e in full_errs)
        monkeypatch.setattr(publish, "PUBLISH", sub_dir)
        monkeypatch.setattr(publish, "UPLOADED", tmp_path / f"uploaded-{qty}.json")
        # 模拟预检 dry_run=True 默认允许合法子集；显式 allow_subset=False 或正式上传则一致拦截
        publish.upload("sim-only", dry_run=True)
        with pytest.raises(RuntimeError, match="禁止上传"):
            publish.upload("sim-only", dry_run=True, allow_subset=False)
        with pytest.raises(RuntimeError, match="禁止上传"):
            publish.upload("sim-only", dry_run=False)

    # 3) 错绑已有合法图、对调词序（即使重算 manifest）、全空全局词典分块，均必须被拦截
    tamper_dir = tmp_path / "tamper"
    publish.main(book_ids=["ps-pep-3a"], publish_dir=tamper_dir, local_preview=False)
    bf = tamper_dir / "data" / "books" / "ps-pep-3a.json"
    orig_bytes = bf.read_bytes()
    orig_manifest = (tamper_dir / "manifest.json").read_bytes()

    def _rehash_manifest(root: Path):
        files = sorted(p for p in root.rglob("*") if p.is_file() and p.name != "manifest.json")
        mf = {str(p.relative_to(root)): {"size": p.stat().st_size, "sha1": publish.sha1(p)} for p in files}
        (root / "manifest.json").write_text(json.dumps(mf, indent=0), encoding="utf-8")

    # 3a) 对调 ruler 与 pencil 顺序（即便更新 manifest）
    book_obj = json.loads(orig_bytes)
    book_obj["units"][0]["words"][:2] = [book_obj["units"][0]["words"][1], book_obj["units"][0]["words"][0]]
    bf.write_text(json.dumps(book_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    _rehash_manifest(tamper_dir)
    order_errs = publish.validate_publish_dir(tamper_dir, local_preview=False)
    assert any("normalized" in e for e in order_errs), order_errs

    # 3b) 把 ruler 的 art 替换成 pencil 的真实有效图（即便更新 manifest）
    book_obj = json.loads(orig_bytes)
    book_obj["units"][0]["words"][0]["art"] = book_obj["units"][0]["words"][1]["art"]
    bf.write_text(json.dumps(book_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    _rehash_manifest(tamper_dir)
    art_errs = publish.validate_publish_dir(tamper_dir, local_preview=False)
    assert any("插图映射" in e for e in art_errs), art_errs

    # 还原书籍与 manifest
    bf.write_bytes(orig_bytes)
    (tamper_dir / "manifest.json").write_bytes(orig_manifest)
    assert publish.validate_publish_dir(tamper_dir, local_preview=False) == []

    # 3c) 所有全局词典分块改为空对象 {}
    for cf in (tamper_dir / "data" / "dict").glob("*.json"):
        cf.write_text("{}", encoding="utf-8")
    _rehash_manifest(tamper_dir)
    empty_dict_errs = publish.validate_publish_dir(tamper_dir, local_preview=False)
    assert any("合计为空" in e for e in empty_dict_errs), empty_dict_errs

    # 4) 北师两册（sh-bsd-x1 / sh-bsd-x4）存在 6 处相对 illustrations.tsv 行序的纸面校序，以 normalized 为准必须正常通过
    bsd_dir = tmp_path / "bsd-order"
    publish.main(book_ids=["sh-bsd-x1", "sh-bsd-x4"], publish_dir=bsd_dir, local_preview=False)
    assert publish.validate_publish_dir(bsd_dir, local_preview=False) == []


def test_gate4_and_small4_controlled_book_publish_integrity(tmp_path, monkeypatch):
    """回归（四审 gate4.py / small4.py）：单册受控教材无任何自动豁免；逐位置 req/core/词序、缺 normalized、骨架 QA、伪造无索引例外与 2 词截断均在双模式与 dry-run 强拦截且保留原好包。"""
    import shutil
    import pytest
    from pathlib import Path
    from tw import paths

    if not (paths.BUILD_DIR / "catalog.json").is_file() or not (paths.OUT / "qa" / "report.json").is_file():
        pytest.skip("需要本地真实 build / normalized / extract / qa 产物")

    bid = "jh-bsd-7a"
    bdir = tmp_path / "build"
    (bdir / "books").mkdir(parents=True)
    cat0 = json.loads((paths.BUILD_DIR / "catalog.json").read_text(encoding="utf-8"))
    book0 = json.loads((paths.BUILD_DIR / "books" / f"{bid}.json").read_text(encoding="utf-8"))
    dict0 = json.loads((paths.BUILD_DIR / "books" / f"{bid}.dict.json").read_text(encoding="utf-8"))
    qa0 = json.loads((paths.OUT / "qa" / "report.json").read_text(encoding="utf-8"))

    def _cat_meta(c):
        return next(b for s in c["stages"] for e in s["editions"] for b in e["books"] if b["id"] == bid)

    def _write_build(c, bk, dc):
        (bdir / "catalog.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
        (bdir / "books" / f"{bid}.json").write_text(json.dumps(bk, ensure_ascii=False), encoding="utf-8")
        (bdir / "books" / f"{bid}.dict.json").write_text(json.dumps(dc, ensure_ascii=False), encoding="utf-8")

    def _snap(root: Path):
        return {str(p.relative_to(root)): publish.sha1(p) for p in root.rglob("*") if p.is_file()}

    qa_dir = tmp_path / "qa"
    qa_dir.mkdir()
    qf = qa_dir / "report.json"
    monkeypatch.setattr(publish.qa_mod, "QA_DIR", qa_dir)

    for loc in (False, True):
        pdir = tmp_path / f"pub-{loc}"
        _write_build(cat0, book0, dict0)
        qf.write_text(json.dumps(qa0, ensure_ascii=False), encoding="utf-8")
        publish.main(book_ids=[bid], build_dir=bdir, publish_dir=pdir, local_preview=loc)
        before = _snap(pdir)

        # 1) 互换 you / bat 的 req（总 req 计数不变，但逐位置必学词错位）-> 拦截且原包不动
        bk_req = json.loads(json.dumps(book0))
        all_w = [w for u in bk_req["units"] for w in u["words"]]
        w_true = next(w for w in all_w if w["req"])
        w_false = next(w for w in all_w if not w["req"])
        w_true["req"], w_false["req"] = False, True
        _write_build(cat0, bk_req, dict0)
        with pytest.raises(ValueError, match="必学标记 req"):
            publish.main(book_ids=[bid], build_dir=bdir, publish_dir=pdir, local_preview=loc)
        assert _snap(pdir) == before

        # 2) 缺 normalized 且调换词序 -> 禁止静默跳过，拦截且原包不动
        bk_ord = json.loads(json.dumps(book0))
        bk_ord["units"][0]["words"][:2] = [bk_ord["units"][0]["words"][1], bk_ord["units"][0]["words"][0]]
        _write_build(cat0, bk_ord, dict0)
        with pytest.raises(ValueError, match="缺少已核实原书源文件"):
            publish.main(
                book_ids=[bid], build_dir=bdir, publish_dir=pdir, local_preview=loc,
                normalized_dir=tmp_path / "missing-norm",
            )
        assert _snap(pdir) == before

        # 3) 骨架 QA（仅保留 id/units/words/pass）-> 拦截且原包不动
        _write_build(cat0, book0, dict0)
        skel = [{"id": r["id"], "units": r["units"], "words": r["words"], "pass": True} for r in qa0]
        qf.write_text(json.dumps(skel, ensure_ascii=False), encoding="utf-8")
        with pytest.raises(ValueError, match="缺少合法整数指标"):
            publish.main(book_ids=[bid], build_dir=bdir, publish_dir=pdir, local_preview=loc)
        assert _snap(pdir) == before

        # 4) 把真实有总表的 jh-bsd-7a 同步篡改 QA 与 catalog 为无总表例外（pass=False, index=0, coverage=None）-> 独立复算拦截
        cat_fake = json.loads(json.dumps(cat0))
        _cat_meta(cat_fake)["qa"] = False
        qa_fake = json.loads(json.dumps(qa0))
        e_fake = next(r for r in qa_fake if r["id"] == bid)
        e_fake.update(pass_=False)
        e_fake["pass"] = False
        e_fake["index"] = 0
        e_fake["coverage"] = None
        _write_build(cat_fake, book0, dict0)
        qf.write_text(json.dumps(qa_fake, ensure_ascii=False), encoding="utf-8")
        with pytest.raises(ValueError, match="独立复算真值不一致"):
            publish.main(book_ids=[bid], build_dir=bdir, publish_dir=pdir, local_preview=loc)
        assert _snap(pdir) == before

        # 5) small4：仅含单册的 build 目录把 jh-bsd-7a 截断成 2 词并同步改 dict 与 catalog 计数 -> 覆盖好包与新建空目录均强拦截
        qf.write_text(json.dumps(qa0, ensure_ascii=False), encoding="utf-8")
        cat_cut = {
            "version": cat0["version"], "dictChunks": 1,
            "stages": [{"code": "jh", "name": "初中", "editions": [{"code": "bsd", "name": "北师大版", "publisher": "北师大", "books": [
                {**_cat_meta(cat0), "units": 1, "words": 2, "req": 2},
            ]}]}],
        }
        bk_cut = json.loads(json.dumps(book0))
        bk_cut["units"] = bk_cut["units"][:1]
        bk_cut["units"][0]["words"] = bk_cut["units"][0]["words"][:2]
        keep_ids = {w["id"] for w in bk_cut["units"][0]["words"]}
        dc_cut = {k: dict0[k] for k in keep_ids}
        _write_build(cat_cut, bk_cut, dc_cut)
        with pytest.raises(ValueError, match="受控插图绑定不一致"):
            publish.main(book_ids=[bid], build_dir=bdir, publish_dir=pdir, local_preview=loc)
        assert _snap(pdir) == before
        fresh_dir = tmp_path / f"fresh-cut-{loc}"
        with pytest.raises(ValueError, match="受控插图绑定不一致"):
            publish.main(book_ids=[bid], build_dir=bdir, publish_dir=fresh_dir, local_preview=loc)
        assert not fresh_dir.exists()

        # 6) 合法单册 QA 子集（good-subsetQA）必须正常通过
        _write_build(cat0, book0, dict0)
        e_good = next(r for r in qa0 if r["id"] == bid)
        qf.write_text(json.dumps([e_good], ensure_ascii=False), encoding="utf-8")
        publish.main(book_ids=[bid], build_dir=bdir, publish_dir=pdir, local_preview=loc)
        assert _snap(pdir) == before

        # 7) 常规模式 dry-run 同样拦截重算 manifest 后的 switchReq 与 2 词截断
        if not loc:
            qf.write_text(json.dumps(qa0, ensure_ascii=False), encoding="utf-8")
            tamper = tmp_path / "tamper-rehash"
            shutil.copytree(pdir, tamper)
            monkeypatch.setattr(publish, "PUBLISH", tamper)
            monkeypatch.setattr(publish, "UPLOADED", tmp_path / "uploaded-gate4.json")

            def _rehash(root: Path):
                files = sorted(p for p in root.rglob("*") if p.is_file() and p.name != "manifest.json")
                mf = {str(p.relative_to(root)): {"size": p.stat().st_size, "sha1": publish.sha1(p)} for p in files}
                (root / "manifest.json").write_text(json.dumps(mf, indent=0), encoding="utf-8")

            # 7a) rehash switchReq
            rf = tamper / "data" / "books" / f"{bid}.json"
            f_obj = json.loads(rf.read_text(encoding="utf-8"))
            ww = [w for u in f_obj["units"] for w in u["words"]]
            a_w = next(w for w in ww if w["req"])
            b_w = next(w for w in ww if not w["req"])
            a_w["req"], b_w["req"] = False, True
            rf.write_text(json.dumps(f_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            _rehash(tamper)
            with pytest.raises(RuntimeError, match="必学标记 req"):
                publish.upload("sim-only", dry_run=True)

            # 7b) rehash short（2 词截断）
            f_obj["units"] = f_obj["units"][:1]
            f_obj["units"][0]["words"] = f_obj["units"][0]["words"][:2]
            rf.write_text(json.dumps(f_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            cf = tamper / "data" / "catalog.json"
            c_obj = json.loads(cf.read_text(encoding="utf-8"))
            _cat_meta(c_obj).update(units=1, words=2, req=1)
            cf.write_text(json.dumps(c_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            _rehash(tamper)
            with pytest.raises(RuntimeError, match="受控插图绑定不一致"):
                publish.upload("sim-only", dry_run=True)

    # 8) 三类实际核准的 8 册原书结构例外（sh-hj-b1 无总表、ps-jj-4b 回填、ps-pep1-1b OCR）单独合法发布通过并保留 qa=False
    qf.write_text(json.dumps(qa0, ensure_ascii=False), encoding="utf-8")
    for exc_bid in ("sh-hj-b1", "ps-jj-4b", "ps-pep1-1b"):
        ed = tmp_path / f"exc-{exc_bid}"
        publish.main(book_ids=[exc_bid], publish_dir=ed, local_preview=False)
        assert publish.validate_publish_dir(ed, local_preview=False) == []
        ecat = json.loads((ed / "data" / "catalog.json").read_text(encoding="utf-8"))
        emeta = next(b for s in ecat["stages"] for e in s["editions"] for b in e["books"] if b["id"] == exc_bid)
        assert emeta["qa"] is False

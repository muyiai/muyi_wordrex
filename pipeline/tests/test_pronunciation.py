"""Pronunciation policy, audio verification, and distributable/local-preview isolation tests."""

import base64
import json
import subprocess
from pathlib import Path

import pytest
from tw import pronunciation, publish, vendor
from tw.audio_files import LOCAL_AUDIO_PREFIX, is_local_only_audio, is_valid_audio_bytes, verify_audio_file

# 50ms 440Hz decodable non-silent MP3 (test fixture only)
_DECODABLE_MP3 = base64.b64decode(
    "SUQzBAAAAAAAIlRTU0UAAAAOAAADTGF2ZjYyLjMuMTAwAAAAAAAAAAAAAAD/84TAAAAAAAAAAAAASW5mbwAAAA8AAAAFAAACoABtbW1tbW1tbW1tbW1tbW1tbW1tkpKSkpKSkpKSkpKSkpKSkpKSkpK2tra2tra2tra2tra2tra2tra2ttvb29vb29vb29vb29vb29vb29vb//////////////////////////8AAAAATGF2YzYyLjExAAAAAAAAAAAAAAAAJARQAAAAAAAAAqDT7PnDAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/80TEABJQbngfWBgAVkluAXeu9YdU6Y6g7T26FsDW02tNaTOUBHQBrrd+NxiWSiMSykpLGAPg+D4P1Ag7Ln+CDpzp85y/nOnlwQdKAMP5MEOX93+GOlUwCFDC4eqxzUH/80TECRRJMmwBnIAAZjtrHsj8DEGfLGBhVAHwkCZxIBhsKJY0abM4FkoNtQsJ/FJCUhCxAf8ZkZUmiLEC/8xJ0ipkXi9/+Yl0upA038qEgaEoS/4NKgEAJKAwIBAIBAH/80TEChUpen5Zm2gA/MfNqYmFh5hh+fyzGMnR9kWYodn30xMOQORC8CGwExi4n+JSBMxO/8ATxjCUDs/8TA8HMKyX//L5LuS5gaf/5cNJoZpm//SkMBhFFZNySACCrVb/80TECBR4bqBfzxgDvcMRzGkQYW0I6EhENJaodWfPXtdYhPo1uBQV4MN6CiugorgSbkFHZBR2IMdiCuigpsIJNhBT4QU+KDfFBfiivyO+Ed8I7//8f/RMQU1FMy4xMDD/80TECQAAA0gAAAAAqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqo="
)


def _make_mini_build(tmp_path: Path) -> Path:
    bdir = tmp_path / "build"
    (bdir / "books").mkdir(parents=True)
    (bdir / "dict").mkdir(parents=True)

    jh_book = {
        "id": "jh-pep-7a",
        "stage": "jh",
        "edition": "pep",
        "editionName": "人教版",
        "publisher": "",
        "grade": 7,
        "term": "a",
        "volume": "七年级上册",
        "units": [
            {
                "name": "Unit 3",
                "words": [
                    {"id": "excuse", "hw": "excuse", "senses": [{"pos": "v.", "zh": "原谅；宽恕"}], "req": True, "ipa": "/ɪkskjuːz/"},
                    {"id": "am", "hw": "am", "senses": [{"pos": "v.", "zh": "是"}], "req": True, "ipa": "/æm/"},
                    {"id": "i", "hw": "I", "kind": "abbr", "senses": [{"pos": "pron.", "zh": "我"}], "req": True, "ipa": "/aɪ/"},
                    {"id": "telephone/phone_number", "hw": "telephone/phone number", "kind": "phrase", "senses": [{"pos": "", "zh": "电话号码"}], "req": True},
                    {"id": "ruler", "hw": "ruler", "senses": [{"pos": "n.", "zh": "尺子"}], "req": True},
                ],
            }
        ],
    }
    jh_dict = {
        "excuse": {"id": "excuse", "w": "excuse", "kind": "word", "senses": [{"pos": "n.", "zh": "借口"}], "src": "atlas", "aid": "excuse", "m": 14},
        "am": {"id": "am", "w": "am", "kind": "word", "senses": [{"pos": "v.", "zh": "是"}], "src": "ecdict"},
        "i": {"id": "i", "w": "I", "kind": "abbr", "senses": [{"pos": "pron.", "zh": "我"}], "src": "textbook"},
        "telephone/phone_number": {"id": "telephone/phone_number", "w": "telephone/phone number", "kind": "phrase", "senses": [{"pos": "", "zh": "电话号码"}], "src": "ecdict"},
        "ruler": {"id": "ruler", "w": "ruler", "kind": "word", "senses": [{"pos": "n.", "zh": "尺子"}], "src": "atlas", "aid": "ruler", "m": 14},
    }
    sh_book = {
        "id": "sh-wy-b1",
        "stage": "sh",
        "edition": "wy",
        "editionName": "外研版",
        "publisher": "",
        "grade": 10,
        "term": "b1",
        "volume": "必修 第一册",
        "units": [
            {
                "name": "UNIT 1",
                "words": [
                    {"id": "pm", "hw": "pm", "senses": [{"pos": "", "zh": "下午"}], "req": True, "ipa": "/ˌpiːˈem/"},
                    {"id": "graduate", "hw": "graduate", "senses": [{"pos": "v.", "zh": "毕业"}], "req": True, "ipa": "/ˈɡrædʒueɪt/"},
                    {"id": "million", "hw": "million", "senses": [{"pos": "num.", "zh": "许多，无数"}], "req": True, "ipa": "/ˈmɪljən/"},
                    {"id": "wind_up", "hw": "wind up", "kind": "phrase", "senses": [{"pos": "", "zh": "上发条；结束"}], "req": True},
                ],
            }
        ],
    }
    sh_dict = {
        "pm": {"id": "pm", "w": "pm", "kind": "word", "senses": [{"pos": "", "zh": "下午"}], "src": "ecdict"},
        "graduate": {"id": "graduate", "w": "graduate", "kind": "word", "senses": [{"pos": "n.", "zh": "毕业生"}], "src": "atlas", "aid": "graduate", "m": 14},
        "million": {"id": "million", "w": "million", "kind": "word", "senses": [{"pos": "num.", "zh": "一百万"}], "src": "atlas", "aid": "million", "m": 14},
        "wind_up": {"id": "wind_up", "w": "wind up", "kind": "phrase", "senses": [{"pos": "", "zh": "上发条"}], "src": "ecdict"},
    }
    catalog = {
        "version": "202612152200",
        "dictChunks": 1,
        "stages": [
            {"code": "jh", "name": "初中", "editions": [{"code": "pep", "name": "人教版", "publisher": "", "books": [
                {"id": "jh-pep-7a", "title": "七上", "grade": 7, "units": 1, "words": 5, "req": 5, "qa": True}
            ]}]},
            {"code": "sh", "name": "高中", "editions": [{"code": "wy", "name": "外研版", "publisher": "", "books": [
                {"id": "sh-wy-b1", "title": "必修一", "grade": 10, "units": 1, "words": 4, "req": 4, "qa": True}
            ]}]},
        ],
    }
    (bdir / "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
    (bdir / "books" / "jh-pep-7a.json").write_text(json.dumps(jh_book), encoding="utf-8")
    (bdir / "books" / "jh-pep-7a.dict.json").write_text(json.dumps(jh_dict), encoding="utf-8")
    (bdir / "books" / "sh-wy-b1.json").write_text(json.dumps(sh_book), encoding="utf-8")
    (bdir / "books" / "sh-wy-b1.dict.json").write_text(json.dumps(sh_dict), encoding="utf-8")
    (bdir / "dict" / "0.json").write_text(json.dumps({**jh_dict, **sh_dict}), encoding="utf-8")
    return bdir


def test_pronunciation_tsv_validates_all_prompts_and_special_cases():
    rules = pronunciation.load_rules()
    # Every curated local prompt must pass safety validation (no isolated uppercase letters, slashes, or ellipses)
    for key, rule in rules.items():
        if rule.local_uk_prompt:
            assert pronunciation.validate_say_prompt(rule.local_uk_prompt, context=str(key))
        if rule.local_us_prompt:
            assert pronunciation.validate_say_prompt(rule.local_us_prompt, context=str(key))

    # Key audited rules must be present
    assert rules[("jh-pep-7a", "i", "I")].local_uk_prompt == "eye"
    assert rules[("jh-pep-7a", "p", "P")].local_uk_prompt == "pea"
    assert rules[("jh-pep-7a", "s", "S")].local_uk_prompt == "ess"
    assert rules[("jh-pep-7a", "m", "M")].local_uk_prompt == "em"
    assert rules[("jh-pep-7a", "l", "L")].local_uk_prompt == "ell"
    assert rules[("jh-pep-7a", "am", "am")].action == "local_prompt"
    assert rules[("jh-pep-7a", "us", "us")].action == "local_prompt"
    assert rules[("jh-pep-7a", "kg", "kg")].local_uk_prompt == "K G"
    assert rules[("jh-pep-7a", "id_card", "ID card")].local_uk_prompt == "I D card"
    assert rules[("sh-wy-b1", "wind_up", "wind up")].local_uk_prompt == "wined up"
    assert rules[("sh-wy-b1", "pm", "pm")].action == "atlas_alias"
    assert rules[("sh-wy-b1", "pm", "pm")].atlas_aid == "p-m"
    assert rules[("jh-pep-7a", "excuse", "excuse")].action == "exclude_atlas_word"
    assert rules[("sh-wy-b1", "graduate", "graduate")].action == "exclude_atlas_word"
    assert rules[("sh-wy-b1", "update", "update")].action == "exclude_atlas_word"
    assert rules[("sh-wy-b1", "million", "million")].action == "exclude_atlas_word"
    assert rules[("sh-wy-b1", "million", "million")].local_uk_prompt == "million"
    assert rules[("sh-wy-b1", "million", "million")].local_us_prompt == "million"
    assert rules[("jh-pep-7a", "telephone/phone_number", "telephone/phone number")].local_uk_prompt == "telephone number||phone number"
    assert rules[("jh-pep-7a", "ask_..._for", "ask ... for ...")].local_uk_prompt == "ask||for"
    assert rules[("jh-pep-7a", "from_..._to", "from ... to ...")].local_uk_prompt == "from||to"


def test_validate_say_prompt_rejects_unsafe_inputs():
    for bad in ("", "I", "P", "S", "M", "L", "telephone/phone number", "What about ...?", "How old ...?……", "ask||"):
        with pytest.raises(ValueError):
            pronunciation.validate_say_prompt(bad)
    assert pronunciation.validate_say_prompt("telephone number||phone number") == ["telephone number", "phone number"]


def test_vendor_fetch_media_scoped_by_books_rejects_corrupt_and_never_fetches_images(tmp_path, monkeypatch):
    bdir = _make_mini_build(tmp_path)
    calls = []

    class FakeSession:
        def get(self, url, **kw):
            calls.append(url)
            if url.endswith("p-m.mp3"):
                return type("Ok", (), {"status_code": 200, "content": _DECODABLE_MP3, "raise_for_status": lambda self: None})()
            if url.endswith("graduate.mp3"):
                # Corrupt HTML response must be rejected, never written
                return type("Bad", (), {"status_code": 200, "content": b"<html>502</html>", "raise_for_status": lambda self: None})()
            return type("Miss", (), {"status_code": 404})()

    monkeypatch.setattr(vendor, "BUILD_DIR", bdir)
    monkeypatch.setattr(vendor, "VENDOR", tmp_path / "vendor")
    monkeypatch.setattr(vendor.requests, "Session", FakeSession)

    res = vendor.fetch_media(workers=1, book_ids=["sh-wy-b1"])
    rels = sorted(u.split("public/atlas/")[1] for u in calls)
    assert all(r.startswith("audio/") for r in rels)
    # Only sh-wy-b1 aids (graduate + verified alias p-m), NOT jh-pep-7a's ruler/excuse
    assert "audio/uk/p-m.mp3" in rels
    assert "audio/uk/graduate.mp3" in rels
    assert all("ruler" not in r for r in rels)
    assert len(res["invalid"]) == 3  # corrupt graduate uk/us/ex rejected
    assert (tmp_path / "vendor/word-atlas/media/audio/uk/p-m.mp3").is_file()
    assert not (tmp_path / "vendor/word-atlas/media/audio/uk/graduate.mp3").exists()


def test_distributable_and_local_preview_are_physically_isolated_and_upload_guarded(tmp_path, monkeypatch):
    bdir = _make_mini_build(tmp_path)
    amedia = tmp_path / "atlas_media"
    laudio = tmp_path / "local_audio"
    dist_dir = tmp_path / "out" / "publish"
    prev_dir = tmp_path / "out" / "publish-local-preview"

    # Seed verified Word Atlas MP3s for ruler, excuse, graduate, million, p-m, and a-m (am must NEVER steal a-m!)
    for folder in ("audio/uk", "audio/us", "audio/ex"):
        (amedia / folder).mkdir(parents=True, exist_ok=True)
        for aid in ("ruler", "excuse", "graduate", "million", "p-m", "a-m"):
            (amedia / folder / f"{aid}.mp3").write_bytes(_DECODABLE_MP3)

    # Seed local-only MP3s for planned local preview items
    planned = pronunciation.plan_local_audio(["jh-pep-7a", "sh-wy-b1"], build_dir=bdir)
    assert any(it["word_id"] == "excuse" and it["uk_prompt"] == "excuze" for it in planned)
    assert any(it["word_id"] == "graduate" and it["uk_prompt"] == "gradjooate" for it in planned)
    assert any(it["word_id"] == "wind_up" and it["uk_prompt"] == "wined up" for it in planned)
    assert all(it["word_id"] != "pm" for it in planned)  # pm uses Word Atlas p-m alias
    for it in planned:
        for acc in ("uk", "us"):
            p = laudio / "audio" / acc / f"{it['aid']}.mp3"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(_DECODABLE_MP3)

    # Also plant a rogue wr-local-*.mp3 inside atlas_media to prove distributable mode ignores it
    (amedia / "audio/uk" / f"{LOCAL_AUDIO_PREFIX}rogue.mp3").write_bytes(_DECODABLE_MP3)

    # 1) Default distributable publish (synthetic mini fixture injects controlled_plan={})
    dist_manifest = publish.main(
        ["jh-pep-7a", "sh-wy-b1"],
        build_dir=bdir,
        publish_dir=dist_dir,
        atlas_media=amedia,
        forge_media=tmp_path / "no-forge",
        local_preview=False,
        local_audio=laudio,
        controlled_plan={},
    )
    assert not (dist_dir / pronunciation.LOCAL_PREVIEW_MARKER).exists()
    assert not any(is_local_only_audio(k) for k in dist_manifest)

    jh_dist = json.loads((dist_dir / "data/books/jh-pep-7a.dict.json").read_text(encoding="utf-8"))
    sh_dist = json.loads((dist_dir / "data/books/sh-wy-b1.dict.json").read_text(encoding="utf-8"))
    # ruler has full Word Atlas uk+us+ex (14)
    assert jh_dist["ruler"]["m"] == 14
    # excuse (v.) excludes Word Atlas noun uk+us, keeps ex (8) only
    assert jh_dist["excuse"]["m"] == 8
    # am ("是") MUST stay 0, NEVER mapped to a-m
    assert jh_dist["am"].get("m", 0) == 0
    assert "aid" not in jh_dist["am"]
    # sh-wy-b1 pm ("下午") uses verified Word Atlas alias p-m (uk+us = 6, no ex)
    assert sh_dist["pm"]["aid"] == "p-m"
    assert sh_dist["pm"]["m"] == 6
    # graduate (v.) & million (误读复数) exclude Word Atlas uk+us, keep ex (8)
    assert sh_dist["graduate"]["m"] == 8
    assert sh_dist["million"]["m"] == 8
    # wind_up has no distributable audio -> 0
    assert sh_dist["wind_up"].get("m", 0) == 0

    # 2) Opt-in local preview publish -> physically separate directory
    prev_manifest = publish.main(
        ["jh-pep-7a", "sh-wy-b1"],
        build_dir=bdir,
        publish_dir=prev_dir,
        atlas_media=amedia,
        forge_media=tmp_path / "no-forge",
        local_preview=True,
        local_audio=laudio,
        controlled_plan={},
    )
    assert (prev_dir / pronunciation.LOCAL_PREVIEW_MARKER).is_file()
    assert any(is_local_only_audio(k) for k in prev_manifest)

    jh_prev = json.loads((prev_dir / "data/books/jh-pep-7a.dict.json").read_text(encoding="utf-8"))
    sh_prev = json.loads((prev_dir / "data/books/sh-wy-b1.dict.json").read_text(encoding="utf-8"))
    # Local preview covers all entries including excuse (keeps Atlas ex -> 14), am, I, telephone/phone number, graduate (14), wind_up (6)
    assert jh_prev["excuse"]["m"] == 14 and is_local_only_audio(jh_prev["excuse"]["aid"])
    assert jh_prev["am"]["m"] == 6 and is_local_only_audio(jh_prev["am"]["aid"])
    assert jh_prev["i"]["m"] == 6 and is_local_only_audio(jh_prev["i"]["aid"])
    assert jh_prev["telephone/phone_number"]["m"] == 6
    assert sh_prev["pm"]["aid"] == "p-m" and sh_prev["pm"]["m"] == 6  # keeps CC BY 4.0 Atlas alias
    assert sh_prev["graduate"]["m"] == 14 and is_local_only_audio(sh_prev["graduate"]["aid"])
    assert sh_prev["million"]["m"] == 14 and is_local_only_audio(sh_prev["million"]["aid"])
    assert sh_prev["wind_up"]["m"] == 6 and is_local_only_audio(sh_prev["wind_up"]["aid"])
    # Headwords and IDs are NEVER altered
    jh_prev_book = json.loads((prev_dir / "data/books/jh-pep-7a.json").read_text(encoding="utf-8"))
    assert [w["hw"] for w in jh_prev_book["units"][0]["words"]] == [
        "excuse", "am", "I", "telephone/phone number", "ruler"
    ]

    # 3) Running normal publish again MUST NEVER inherit any local preview audio
    dist_manifest_2 = publish.main(
        ["jh-pep-7a", "sh-wy-b1"],
        build_dir=bdir,
        publish_dir=dist_dir,
        atlas_media=amedia,
        forge_media=tmp_path / "no-forge",
        local_preview=False,
        local_audio=laudio,
        controlled_plan={},
    )
    assert dist_manifest_2 == dist_manifest

    # 4) Refuses writing --local-preview into default publish.PUBLISH
    monkeypatch.setattr(publish, "PUBLISH", dist_dir)
    with pytest.raises(ValueError, match="物理隔离"):
        publish.main(
            ["jh-pep-7a"],
            build_dir=bdir,
            publish_dir=dist_dir,
            atlas_media=amedia,
            forge_media=tmp_path / "no-forge",
            local_preview=True,
            local_audio=laudio,
        )

    # 5) upload() refuses any directory containing local preview marker or wr-local-* files
    monkeypatch.setattr(publish, "PUBLISH", prev_dir)
    with pytest.raises(RuntimeError, match="禁止上传"):
        publish.upload("env-test", dry_run=True)


def test_verify_audio_file_rejects_silent_and_corrupt_mp3(tmp_path):
    assert is_valid_audio_bytes(_DECODABLE_MP3) is True
    assert is_valid_audio_bytes(b"<html>404</html>") is False

    # Generate a 0.3s pure silence MP3 and verify verify_audio_file rejects it as silent
    silent = tmp_path / "silent.mp3"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
         "-t", "0.3", "-b:a", "64k", str(silent)],
        check=True,
    )
    res_silent = verify_audio_file(silent)
    assert res_silent["ok"] is False and "silent" in res_silent["reason"]

    # Generate a 0.4s audible tone MP3 and verify verify_audio_file passes it
    tone = tmp_path / "tone.mp3"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=0.4",
         "-ac", "1", "-ar", "44100", "-b:a", "64k", str(tone)],
        check=True,
    )
    res_tone = verify_audio_file(tone)
    assert res_tone["ok"] is True and res_tone["duration"] >= 0.35


def test_mixed_full_default_publish_strips_global_dict_local_refs_and_upload_rejects_stale_refs(tmp_path, monkeypatch):
    """回归：混用 build（书词典与全局分块均含 wr-local-*）做全量默认发布时，必须清除所有书词典与全局分块的个人 aid（含 m=0），且上传预检必须拒绝残留引用。"""
    bdir = _make_mini_build(tmp_path)
    amedia = tmp_path / "atlas_media"
    dist_dir = tmp_path / "out" / "publish"
    # 生成 0.3s 可听 MP3 供真实 ffmpeg verify_publish 校验
    tone = tmp_path / "tone_fixture.mp3"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=0.3",
         "-ac", "1", "-ar", "44100", "-b:a", "64k", str(tone)],
        check=True,
    )
    tone_bytes = tone.read_bytes()
    for folder in ("audio/uk", "audio/us", "audio/ex"):
        (amedia / folder).mkdir(parents=True, exist_ok=True)
        for aid in ("ruler", "p-m"):
            (amedia / folder / f"{aid}.mp3").write_bytes(tone_bytes)

    # 污染 build：给 jh-pep-7a.dict.json 与 dict/0.json 注入 wr-local-*（含仅出现在全局分块的孤立词条）
    jh_dict = json.loads((bdir / "books/jh-pep-7a.dict.json").read_text(encoding="utf-8"))
    jh_dict["am"]["aid"] = f"{LOCAL_AUDIO_PREFIX}am-deadbeef"
    jh_dict["am"]["m"] = 6
    (bdir / "books/jh-pep-7a.dict.json").write_text(json.dumps(jh_dict), encoding="utf-8")

    global_chunk = json.loads((bdir / "dict/0.json").read_text(encoding="utf-8"))
    global_chunk["am"]["aid"] = f"{LOCAL_AUDIO_PREFIX}am-deadbeef"
    global_chunk["am"]["m"] = 6
    global_chunk["orphan_local"] = {
        "id": "orphan_local", "w": "orphan", "kind": "word", "senses": [], "src": "ecdict",
        "aid": f"{LOCAL_AUDIO_PREFIX}orphan-123456", "m": 0,
    }
    (bdir / "dict/0.json").write_text(json.dumps(global_chunk), encoding="utf-8")

    # 1) 全量默认发布（book_ids=None）
    publish.main(
        book_ids=None,
        build_dir=bdir,
        publish_dir=dist_dir,
        atlas_media=amedia,
        forge_media=tmp_path / "no-forge",
        local_preview=False,
        controlled_plan={},
    )

    # 书词典与全局分块均不得残留任何 wr-local-* aid（包括 m=0）
    for doc in sorted((dist_dir / "data").rglob("*.json")):
        if doc.name.endswith(".dict.json") or doc.parent.name == "dict":
            data = json.loads(doc.read_text(encoding="utf-8"))
            for wid, entry in data.items():
                assert not is_local_only_audio(entry.get("aid") or ""), f"{doc.name}:{wid} 残留个人 aid={entry.get('aid')}"

    # verify_publish 默认通过
    rep = pronunciation.verify_publish(dist_dir, expect_local_preview=False)
    assert rep["ok"] is True

    # 2) 人为往全局分块塞入一个 m=0 的 wr-local-* 引用（无 marker、无 MP3 文件），verify_publish 与 upload 均必须拦截
    bad_chunk_path = dist_dir / "data/dict/0.json"
    bad_chunk = json.loads(bad_chunk_path.read_text(encoding="utf-8"))
    bad_chunk["am"]["aid"] = f"{LOCAL_AUDIO_PREFIX}stale-ref"
    bad_chunk["am"]["m"] = 0
    bad_chunk_path.write_text(json.dumps(bad_chunk), encoding="utf-8")

    rep_bad = pronunciation.verify_publish(dist_dir, expect_local_preview=False)
    assert rep_bad["ok"] is False
    assert any("wr-local-" in err or "dict/0.json" in err for err in rep_bad["errors"])

    monkeypatch.setattr(publish, "PUBLISH", dist_dir)
    monkeypatch.setattr(publish, "UPLOADED", tmp_path / "uploaded.json")
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: pytest.fail("不应执行真实上传"))
    with pytest.raises(RuntimeError, match="禁止上传"):
        publish.upload("env-test", dry_run=True)


def test_subset_republish_from_legacy_release_applies_heteronym_exclusions_to_preserved_books(tmp_path):
    """回归：旧版发布目录含 excuse/graduate m=14，仅子集重发小学时，保留的初高中教材也必须剥离错词性词音并保全正文、插图、目录和合法例句音。"""
    bdir = _make_mini_build(tmp_path)
    # 补充小学册 ps-pep-3a 到 mini build
    ps_book = {
        "id": "ps-pep-3a", "stage": "ps", "edition": "pep", "editionName": "人教版", "publisher": "",
        "grade": 3, "term": "a", "volume": "三年级上册",
        "units": [{"name": "Unit 1", "words": [{"id": "ruler", "hw": "ruler", "senses": [{"pos": "", "zh": "尺子"}], "req": True}]}],
    }
    ps_dict = {
        "ruler": {"id": "ruler", "w": "ruler", "kind": "word", "senses": [{"pos": "n.", "zh": "尺子"}], "src": "atlas", "aid": "ruler", "m": 14},
    }
    cat = json.loads((bdir / "catalog.json").read_text(encoding="utf-8"))
    cat["stages"].insert(0, {
        "code": "ps", "name": "小学", "editions": [{"code": "pep", "name": "人教版", "publisher": "", "books": [
            {"id": "ps-pep-3a", "title": "三上", "grade": 3, "units": 1, "words": 1, "req": 1, "qa": True}
        ]}]
    })
    (bdir / "catalog.json").write_text(json.dumps(cat), encoding="utf-8")
    (bdir / "books/ps-pep-3a.json").write_text(json.dumps(ps_book), encoding="utf-8")
    (bdir / "books/ps-pep-3a.dict.json").write_text(json.dumps(ps_dict), encoding="utf-8")

    amedia = tmp_path / "atlas_media"
    pub_dir = tmp_path / "out" / "publish"
    for folder in ("audio/uk", "audio/us", "audio/ex"):
        (amedia / folder).mkdir(parents=True, exist_ok=True)
        for aid in ("ruler", "excuse", "graduate", "million", "p-m"):
            (amedia / folder / f"{aid}.mp3").write_bytes(_DECODABLE_MP3)

    # 先发全量，再模拟旧版发布产物（excuse / graduate / million 仍带旧的 m=14 与对应 uk/us mp3）
    publish.main(build_dir=bdir, publish_dir=pub_dir, atlas_media=amedia, forge_media=tmp_path / "no-forge", controlled_plan={})
    orig_jh_book = (pub_dir / "data/books/jh-pep-7a.json").read_text(encoding="utf-8")
    orig_sh_book = (pub_dir / "data/books/sh-wy-b1.json").read_text(encoding="utf-8")

    for bid, wid in (("jh-pep-7a", "excuse"), ("sh-wy-b1", "graduate"), ("sh-wy-b1", "million")):
        p = pub_dir / f"data/books/{bid}.dict.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d[wid]["m"] = 14
        p.write_text(json.dumps(d), encoding="utf-8")
        for acc in ("uk", "us"):
            dst = pub_dir / f"media/audio/{acc}/{wid}.mp3"
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(_DECODABLE_MP3)

    # 仅重发小学 ps-pep-3a
    publish.main(
        book_ids=["ps-pep-3a"],
        build_dir=bdir,
        publish_dir=pub_dir,
        atlas_media=amedia,
        forge_media=tmp_path / "no-forge",
        controlled_plan={},
    )

    # 保留册正文、ID、插图完全不变；错词性/复数错音 word bits (2|4) 已清除，仅保留合法例句音 (m=8)
    assert (pub_dir / "data/books/jh-pep-7a.json").read_text(encoding="utf-8") == orig_jh_book
    assert (pub_dir / "data/books/sh-wy-b1.json").read_text(encoding="utf-8") == orig_sh_book
    jh_after = json.loads((pub_dir / "data/books/jh-pep-7a.dict.json").read_text(encoding="utf-8"))
    sh_after = json.loads((pub_dir / "data/books/sh-wy-b1.dict.json").read_text(encoding="utf-8"))
    assert jh_after["excuse"]["m"] == 8
    assert sh_after["graduate"]["m"] == 8
    assert sh_after["million"]["m"] == 8
    assert not (pub_dir / "media/audio/uk/excuse.mp3").exists()
    assert not (pub_dir / "media/audio/uk/graduate.mp3").exists()
    assert not (pub_dir / "media/audio/uk/million.mp3").exists()
    assert (pub_dir / "media/audio/ex/excuse.mp3").is_file()
    assert (pub_dir / "media/audio/ex/graduate.mp3").is_file()
    assert (pub_dir / "media/audio/ex/million.mp3").is_file()


def test_verified_seven_local_prompt_corrections_and_cache_version_bump():
    """回归：实听核验的 7 条本机补读提示词准确无误，且提示词变更会生成新 aid 以触发版本缓存刷新。"""
    rules = pronunciation.load_rules()
    assert rules[("jh-pep-7a", "nba", "NBA")].local_uk_prompt == "N.B.A."
    assert rules[("jh-pep-7a", "nba", "NBA")].local_us_prompt == "N.B.A."
    assert rules[("jh-pep-7a", "mrs", "Mrs.")].local_uk_prompt == "Mrs."
    assert rules[("jh-pep-7a", "mrs", "Mrs.")].local_us_prompt == "Mrs."
    assert rules[("sh-wy-b1", "memorise", "memorise")].local_uk_prompt == "memorise"
    assert rules[("sh-wy-b1", "memorise", "memorise")].local_us_prompt == "memorize"
    assert rules[("jh-pep-7a", "gina", "Gina")].local_uk_prompt == "Gina"
    assert rules[("jh-pep-7a", "gina", "Gina")].local_us_prompt == "Geena"
    assert rules[("sh-wy-b1", "dynasty", "dynasty")].local_uk_prompt == "dinnasty"
    assert rules[("sh-wy-b1", "dynasty", "dynasty")].local_us_prompt == "dynasty"
    assert rules[("jh-pep-7a", "mom", "mom")].local_uk_prompt == "momm"
    assert rules[("jh-pep-7a", "mom", "mom")].local_us_prompt == "mom"
    assert rules[("sh-wy-b1", "excerpt", "excerpt")].local_uk_prompt == "eksurpt"
    assert rules[("sh-wy-b1", "excerpt", "excerpt")].local_us_prompt == "excerpt"

    # 提示词变更必然产出不同的 deterministic aid，驱动 catalog.version 指纹变化
    assert pronunciation.local_aid_for("nba", "N B A", "N B A") != pronunciation.local_aid_for("nba", "N.B.A.", "N.B.A.")
    assert pronunciation.local_aid_for("memorise", "memorise", "memorise") != pronunciation.local_aid_for("memorise", "memorise", "memorize")


def _make_three_book_subset_build(tmp_path: Path) -> Path:
    """构造含三册（ps-pep-3a / jh-pep-7a / sh-wy-b1）及全部 11 个重点词（3 异读 + million + 7 纠音）的 build 夹具。"""
    bdir = tmp_path / "build3"
    (bdir / "books").mkdir(parents=True)
    (bdir / "dict").mkdir(parents=True)

    ps_book = {
        "id": "ps-pep-3a", "stage": "ps", "edition": "pep", "editionName": "人教版", "publisher": "",
        "grade": 3, "term": "a", "volume": "三年级上册",
        "units": [{"name": "Unit 1", "words": [
            {"id": "ruler", "hw": "ruler", "senses": [{"pos": "", "zh": "尺子"}], "req": True},
            {"id": "crayon", "hw": "crayon", "senses": [{"pos": "", "zh": "蜡笔"}], "req": True},
        ]}],
    }
    ps_dict = {
        "ruler": {"id": "ruler", "w": "ruler", "kind": "word", "senses": [{"pos": "n.", "zh": "尺子"}], "src": "atlas", "aid": "ruler", "m": 14},
        "crayon": {"id": "crayon", "w": "crayon", "kind": "word", "senses": [{"pos": "n.", "zh": "蜡笔"}], "src": "ecdict"},
    }
    jh_book = {
        "id": "jh-pep-7a", "stage": "jh", "edition": "pep", "editionName": "人教版", "publisher": "",
        "grade": 7, "term": "a", "volume": "七年级上册",
        "units": [{"name": "Unit 3", "words": [
            {"id": "excuse", "hw": "excuse", "senses": [{"pos": "v.", "zh": "原谅；宽恕"}], "req": True, "ipa": "/ɪkskjuːz/"},
            {"id": "nba", "hw": "NBA", "kind": "abbr", "senses": [{"pos": "", "zh": "美职篮"}], "req": False, "ipa": "/enbiːeɪ/"},
            {"id": "mrs", "hw": "Mrs.", "kind": "abbr", "senses": [{"pos": "", "zh": "太太"}], "req": True, "ipa": "/mɪsɪz/"},
            {"id": "gina", "hw": "Gina", "kind": "name", "senses": [{"pos": "", "zh": "吉娜（女名）"}], "req": False, "ipa": "/dʒiːnə/"},
            {"id": "mom", "hw": "mom", "senses": [{"pos": "n.", "zh": "妈妈"}], "req": True, "ipa": "/mɒm/"},
            {"id": "am", "hw": "am", "senses": [{"pos": "v.", "zh": "是"}], "req": True, "ipa": "/æm/"},
        ]}],
    }
    jh_dict = {
        "excuse": {"id": "excuse", "w": "excuse", "kind": "word", "senses": [{"pos": "n.", "zh": "借口"}], "src": "atlas", "aid": "excuse", "m": 14},
        "nba": {"id": "nba", "w": "NBA", "kind": "abbr", "senses": [{"pos": "", "zh": "美职篮"}], "src": "textbook"},
        "mrs": {"id": "mrs", "w": "Mrs.", "kind": "abbr", "senses": [{"pos": "", "zh": "太太"}], "src": "textbook"},
        "gina": {"id": "gina", "w": "Gina", "kind": "name", "senses": [{"pos": "", "zh": "吉娜"}], "src": "textbook"},
        "mom": {"id": "mom", "w": "mom", "kind": "word", "senses": [{"pos": "n.", "zh": "妈妈"}], "src": "ecdict"},
        "am": {"id": "am", "w": "am", "kind": "word", "senses": [{"pos": "v.", "zh": "是"}], "src": "ecdict"},
    }
    sh_book = {
        "id": "sh-wy-b1", "stage": "sh", "edition": "wy", "editionName": "外研版", "publisher": "",
        "grade": 10, "term": "b1", "volume": "必修 第一册",
        "units": [{"name": "UNIT 1", "words": [
            {"id": "graduate", "hw": "graduate", "senses": [{"pos": "v.", "zh": "毕业"}], "req": True, "ipa": "/ˈɡrædʒueɪt/"},
            {"id": "update", "hw": "update", "senses": [{"pos": "n.", "zh": "最新消息"}], "req": True, "ipa": "/ˈʌpdeɪt/"},
            {"id": "million", "hw": "million", "senses": [{"pos": "num.", "zh": "许多"}], "req": True, "ipa": "/ˈmɪljən/"},
            {"id": "memorise", "hw": "memorise", "senses": [{"pos": "v.", "zh": "记住"}], "req": True, "ipa": "/ˈmeməraɪz/"},
            {"id": "dynasty", "hw": "dynasty", "senses": [{"pos": "n.", "zh": "朝代"}], "req": True, "ipa": "/ˈdɪnəsti/"},
            {"id": "excerpt", "hw": "excerpt", "senses": [{"pos": "n.", "zh": "摘录"}], "req": False, "ipa": "/ˈeksɜːpt/"},
            {"id": "pm", "hw": "pm", "senses": [{"pos": "", "zh": "下午"}], "req": True, "ipa": "/ˌpiːˈem/"},
        ]}],
    }
    sh_dict = {
        "graduate": {"id": "graduate", "w": "graduate", "kind": "word", "senses": [{"pos": "n.", "zh": "毕业生"}], "src": "atlas", "aid": "graduate", "m": 14},
        "update": {"id": "update", "w": "update", "kind": "word", "senses": [{"pos": "v.", "zh": "更新"}], "src": "atlas", "aid": "update", "m": 14},
        "million": {"id": "million", "w": "million", "kind": "word", "senses": [{"pos": "num.", "zh": "百万"}], "src": "atlas", "aid": "million", "m": 14},
        "memorise": {"id": "memorise", "w": "memorise", "kind": "word", "senses": [{"pos": "v.", "zh": "记住"}], "src": "ecdict"},
        "dynasty": {"id": "dynasty", "w": "dynasty", "kind": "word", "senses": [{"pos": "n.", "zh": "朝代"}], "src": "ecdict"},
        "excerpt": {"id": "excerpt", "w": "excerpt", "kind": "word", "senses": [{"pos": "n.", "zh": "摘录"}], "src": "ecdict"},
        "pm": {"id": "pm", "w": "pm", "kind": "word", "senses": [{"pos": "", "zh": "下午"}], "src": "ecdict"},
    }
    cat = {
        "version": "202612152300", "dictChunks": 1,
        "stages": [
            {"code": "ps", "name": "小学", "editions": [{"code": "pep", "name": "人教版", "publisher": "", "books": [
                {"id": "ps-pep-3a", "title": "三上", "grade": 3, "units": 1, "words": 2, "req": 2, "qa": True}
            ]}]},
            {"code": "jh", "name": "初中", "editions": [{"code": "pep", "name": "人教版", "publisher": "", "books": [
                {"id": "jh-pep-7a", "title": "七上", "grade": 7, "units": 1, "words": 6, "req": 4, "qa": True}
            ]}]},
            {"code": "sh", "name": "高中", "editions": [{"code": "wy", "name": "外研版", "publisher": "", "books": [
                {"id": "sh-wy-b1", "title": "必修一", "grade": 10, "units": 1, "words": 7, "req": 6, "qa": True}
            ]}]},
        ],
    }
    (bdir / "catalog.json").write_text(json.dumps(cat), encoding="utf-8")
    for bid, book, bdict in (("ps-pep-3a", ps_book, ps_dict), ("jh-pep-7a", jh_book, jh_dict), ("sh-wy-b1", sh_book, sh_dict)):
        (bdir / f"books/{bid}.json").write_text(json.dumps(book), encoding="utf-8")
        (bdir / f"books/{bid}.dict.json").write_text(json.dumps(bdict), encoding="utf-8")
    (bdir / "dict/0.json").write_text(json.dumps({**ps_dict, **jh_dict, **sh_dict}), encoding="utf-8")
    return bdir


def test_preview_subset_republish_preserves_corrected_recordings_even_without_external_cache(tmp_path):
    """回归（阻断 1）：三册完整个人预览仅重发小学时，初高中保留册 excuse/graduate/update/million 的正确 wr-local-* 双音与例句必须完整保留（即使外部 local-audio 缓存丢失），支持不同子集顺序和幂等重跑。"""
    bdir = _make_three_book_subset_build(tmp_path)
    amedia = tmp_path / "atlas"
    laudio = tmp_path / "local"
    prev_dir = tmp_path / "out" / "publish-local-preview"

    for folder in ("audio/uk", "audio/us", "audio/ex"):
        (amedia / folder).mkdir(parents=True, exist_ok=True)
        for aid in ("ruler", "excuse", "graduate", "update", "million", "p-m"):
            (amedia / folder / f"{aid}.mp3").write_bytes(_DECODABLE_MP3)

    plan = pronunciation.plan_local_audio(["ps-pep-3a", "jh-pep-7a", "sh-wy-b1"], build_dir=bdir)
    for it in plan:
        for acc in ("uk", "us"):
            p = laudio / f"audio/{acc}/{it['aid']}.mp3"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(_DECODABLE_MP3)

    # 1) 全量三册预览发布
    full_manifest = publish.main(
        ["ps-pep-3a", "jh-pep-7a", "sh-wy-b1"],
        build_dir=bdir, publish_dir=prev_dir, atlas_media=amedia, forge_media=tmp_path / "no-forge",
        local_preview=True, local_audio=laudio, controlled_plan={},
    )
    orig_jh_book = (prev_dir / "data/books/jh-pep-7a.json").read_text(encoding="utf-8")
    orig_sh_book = (prev_dir / "data/books/sh-wy-b1.json").read_text(encoding="utf-8")

    # 2) 仅重发小学册（带缓存）-> 四词保持 m=14 且 manifest 完全一致
    sub1 = publish.main(
        ["ps-pep-3a"],
        build_dir=bdir, publish_dir=prev_dir, atlas_media=amedia, forge_media=tmp_path / "no-forge",
        local_preview=True, local_audio=laudio, controlled_plan={},
    )
    assert sub1 == full_manifest
    jh_d = json.loads((prev_dir / "data/books/jh-pep-7a.dict.json").read_text(encoding="utf-8"))
    sh_d = json.loads((prev_dir / "data/books/sh-wy-b1.dict.json").read_text(encoding="utf-8"))
    assert jh_d["excuse"]["m"] == 14 and is_local_only_audio(jh_d["excuse"]["aid"])
    for wid in ("graduate", "update", "million"):
        assert sh_d[wid]["m"] == 14 and is_local_only_audio(sh_d[wid]["aid"])
        assert (prev_dir / f"media/audio/uk/{sh_d[wid]['aid']}.mp3").is_file()
        assert (prev_dir / f"media/audio/us/{sh_d[wid]['aid']}.mp3").is_file()
        assert (prev_dir / f"media/audio/ex/{sh_d[wid]['aid']}.mp3").is_file()
    assert (prev_dir / "data/books/jh-pep-7a.json").read_text(encoding="utf-8") == orig_jh_book
    assert (prev_dir / "data/books/sh-wy-b1.json").read_text(encoding="utf-8") == orig_sh_book

    # 3) 外部 local_audio 缓存缺失时，已验证的保留媒体不得被静默清除（并覆盖不同子集顺序与重复运行）
    empty_local = tmp_path / "empty-local"
    for subset in (["ps-pep-3a"], ["sh-wy-b1"], ["jh-pep-7a"], ["ps-pep-3a"]):
        sub_next = publish.main(
            subset,
            build_dir=bdir, publish_dir=prev_dir, atlas_media=amedia, forge_media=tmp_path / "no-forge",
            local_preview=True, local_audio=empty_local, controlled_plan={},
        )
        jh_d2 = json.loads((prev_dir / "data/books/jh-pep-7a.dict.json").read_text(encoding="utf-8"))
        sh_d2 = json.loads((prev_dir / "data/books/sh-wy-b1.dict.json").read_text(encoding="utf-8"))
        assert jh_d2["excuse"]["m"] == 14
        assert sh_d2["graduate"]["m"] == 14 and sh_d2["update"]["m"] == 14 and sh_d2["million"]["m"] == 14
        assert sub_next == full_manifest

    # 4) 交叉输入：把个人预览目录转作默认常规子集重发 -> 0 个人文件、0 个人引用（含全局分块）
    publish.main(
        ["ps-pep-3a"],
        build_dir=bdir, publish_dir=prev_dir, atlas_media=amedia, forge_media=tmp_path / "no-forge",
        local_preview=False, local_audio=laudio, controlled_plan={},
    )
    assert pronunciation.validate_distributable_dir(prev_dir) == []


def test_old_preview_subset_migrates_eight_reviewed_items_and_safe_fallback_without_cache(tmp_path):
    """回归（阻断 2）：旧版 6f30f15 个人预览仅重发小学册时，有新缓存则 8 个调整词与 3 个排除词全部与干净全量包一致；无新缓存时绝不回流过期旧音或旧 Atlas 错音。"""
    import shutil

    bdir = _make_three_book_subset_build(tmp_path)
    amedia = tmp_path / "atlas"
    laudio = tmp_path / "local"
    clean_prev = tmp_path / "out" / "clean-preview"
    old_prev = tmp_path / "out" / "old-preview"

    for folder in ("audio/uk", "audio/us", "audio/ex"):
        (amedia / folder).mkdir(parents=True, exist_ok=True)
        for aid in ("ruler", "excuse", "graduate", "update", "million", "p-m"):
            (amedia / folder / f"{aid}.mp3").write_bytes(_DECODABLE_MP3)

    plan = {it["word_id"]: it for it in pronunciation.plan_local_audio(["ps-pep-3a", "jh-pep-7a", "sh-wy-b1"], build_dir=bdir)}
    for it in plan.values():
        for acc in ("uk", "us"):
            p = laudio / f"audio/{acc}/{it['aid']}.mp3"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(_DECODABLE_MP3)

    # 先打一份干净最新全量预览作为真值对照
    publish.main(
        ["ps-pep-3a", "jh-pep-7a", "sh-wy-b1"],
        build_dir=bdir, publish_dir=clean_prev, atlas_media=amedia, forge_media=tmp_path / "no-forge",
        local_preview=True, local_audio=laudio, controlled_plan={},
    )

    # 构造 6f30f15 形态旧预览目录：7 词用旧提示词 aid，million 用旧 Atlas aid=million m=14
    shutil.copytree(clean_prev, old_prev)
    stale_prompts = {
        ("jh-pep-7a", "nba"): ("N B A", "N B A"),
        ("jh-pep-7a", "mrs"): ("Missus", "Missus"),
        ("jh-pep-7a", "gina"): ("Gina", "Gina"),
        ("jh-pep-7a", "mom"): ("mom", "mom"),
        ("sh-wy-b1", "memorise"): ("memorise", "memorise"),
        ("sh-wy-b1", "dynasty"): ("dynasty", "dynasty"),
        ("sh-wy-b1", "excerpt"): ("excerpt", "excerpt"),
    }
    for (bid, wid), (old_uk, old_us) in stale_prompts.items():
        old_aid = pronunciation.local_aid_for(wid, old_uk, old_us)
        dp = old_prev / f"data/books/{bid}.dict.json"
        d = json.loads(dp.read_text(encoding="utf-8"))
        # 删除新 aid 文件，换回旧 aid 文件
        cur_aid = d[wid]["aid"]
        for acc in ("uk", "us"):
            (old_prev / f"media/audio/{acc}/{cur_aid}.mp3").unlink(missing_ok=True)
            (old_prev / f"media/audio/{acc}/{old_aid}.mp3").write_bytes(_DECODABLE_MP3)
        d[wid]["aid"] = old_aid
        d[wid]["m"] = 6
        dp.write_text(json.dumps(d), encoding="utf-8")

    # million 退回旧 Atlas aid=million m=14
    sh_dp = old_prev / "data/books/sh-wy-b1.dict.json"
    sh_d = json.loads(sh_dp.read_text(encoding="utf-8"))
    cur_mil = sh_d["million"]["aid"]
    for acc in ("uk", "us", "ex"):
        (old_prev / f"media/audio/{acc}/{cur_mil}.mp3").unlink(missing_ok=True)
        (old_prev / f"media/audio/{acc}/million.mp3").write_bytes(_DECODABLE_MP3)
    sh_d["million"]["aid"] = "million"
    sh_d["million"]["m"] = 14
    sh_dp.write_text(json.dumps(sh_d), encoding="utf-8")

    # 拷贝一份测“无外部缓存时的安全降级”
    old_prev_nocache = tmp_path / "out" / "old-preview-nocache"
    shutil.copytree(old_prev, old_prev_nocache)

    # 场景 A：有当前 local_audio 缓存，仅重发小学 -> 8 个调整词与 3 个排除词全部与干净包一致
    publish.main(
        ["ps-pep-3a"],
        build_dir=bdir, publish_dir=old_prev, atlas_media=amedia, forge_media=tmp_path / "no-forge",
        local_preview=True, local_audio=laudio, controlled_plan={},
    )
    for bid, wids in (
        ("jh-pep-7a", ("excuse", "nba", "mrs", "gina", "mom")),
        ("sh-wy-b1", ("graduate", "update", "million", "memorise", "dynasty", "excerpt")),
    ):
        got = json.loads((old_prev / f"data/books/{bid}.dict.json").read_text(encoding="utf-8"))
        want = json.loads((clean_prev / f"data/books/{bid}.dict.json").read_text(encoding="utf-8"))
        for wid in wids:
            assert got[wid]["aid"] == want[wid]["aid"], f"{bid}:{wid} aid 未迁移"
            assert got[wid]["m"] == want[wid]["m"], f"{bid}:{wid} m 不一致"

    # 场景 B：无当前 local_audio 缓存 -> 过期 7 词与旧 Atlas million 不得回流，已验证的 excuse/graduate/update 仍保留
    publish.main(
        ["ps-pep-3a"],
        build_dir=bdir, publish_dir=old_prev_nocache, atlas_media=amedia, forge_media=tmp_path / "no-forge",
        local_preview=True, local_audio=tmp_path / "missing-cache", controlled_plan={},
    )
    jh_nc = json.loads((old_prev_nocache / "data/books/jh-pep-7a.dict.json").read_text(encoding="utf-8"))
    sh_nc = json.loads((old_prev_nocache / "data/books/sh-wy-b1.dict.json").read_text(encoding="utf-8"))
    assert jh_nc["excuse"]["m"] == 14
    assert sh_nc["graduate"]["m"] == 14 and sh_nc["update"]["m"] == 14
    for wid in ("nba", "mrs", "gina", "mom"):
        assert jh_nc[wid].get("m", 0) == 0
        assert not is_local_only_audio(jh_nc[wid].get("aid") or "")
    for wid in ("memorise", "dynasty", "excerpt"):
        assert sh_nc[wid].get("m", 0) == 0
        assert not is_local_only_audio(sh_nc[wid].get("aid") or "")
    assert sh_nc["million"]["m"] == 8 and sh_nc["million"]["aid"] == "million"


def test_sh_wy_b2_am_rule_never_falls_back_to_verb_am():
    """八册规则回归：sh-wy-b2 上午义 am (atlas_alias -> a-m) 在本机补读计划中绝不回退到动词 am 录音。"""
    entry = {"id": "am", "w": "am", "kind": "word", "senses": [{"pos": "", "zh": "午前，上午"}], "src": "ecdict"}
    assert pronunciation.resolve_local_prompts("sh-wy-b2", "am", entry, ["am"]) is None
    assert pronunciation.resolve_local_prompts("jh-pep-7a", "am", entry, ["am"]) == ("am", "am")


def test_ear_audited_abbreviations_and_unit_heteronyms():
    """实听纠音回归：缩写尾点保留（U.S.A./C.B.A.）、MR/FIFA/mm/read/close/use 及同册跨单元异读（record/survey/increase）。"""
    assert pronunciation.auto_say_prompts("USA") == ("U.S.A.", "U.S.A.")
    assert pronunciation.auto_say_prompts("CBA") == ("C.B.A.", "C.B.A.")
    assert pronunciation.auto_say_prompts("FIFA") == ("feefa", "feefa")
    assert pronunciation.auto_say_prompts("MR") == ("M R", "M R")
    assert pronunciation.auto_say_prompts("Mr.") == ("Mister", "Mister")

    rules = pronunciation.load_rules()
    # 默认 Word Atlas read 为 /red/：现在式 read 排除词光并用 reed，过去式 ps-pep-6b 直用词光 /red/
    r_read_pres = pronunciation.rule_for_entry("ps-pep-5a", "read", ["read"], rules)
    assert r_read_pres is not None and r_read_pres.action == "exclude_atlas_word"
    assert (r_read_pres.local_uk_prompt, r_read_pres.local_us_prompt) == ("reed", "reed")
    assert pronunciation.rule_for_entry("ps-pep-6b", "read", ["read"], rules) is None

    # 同册跨单元异读（book#Unit Name）
    assert pronunciation.rule_for_unit_word("jh-yl-9a", "Unit 4", "record", "record", rules) is None
    r_rec_v = pronunciation.rule_for_unit_word("jh-yl-9a", "Unit 6", "record", "record", rules)
    assert r_rec_v is not None and (r_rec_v.local_uk_prompt, r_rec_v.local_us_prompt) == ("record", "record")

    assert pronunciation.rule_for_unit_word("jh-hj-9a", "Unit 5", "survey", "survey", rules) is None
    r_srv_v = pronunciation.rule_for_unit_word("jh-hj-9a", "Unit 7", "survey", "survey", rules)
    assert r_srv_v is not None and (r_srv_v.local_uk_prompt, r_srv_v.local_us_prompt) == ("sur-vay", "sur-vay")

    assert pronunciation.rule_for_unit_word("jh-yl-9b", "Unit 4", "increase", "increase", rules) is None
    r_inc_v = pronunciation.rule_for_unit_word("jh-yl-9b", "Unit 2", "increase", "increase", rules)
    assert r_inc_v is not None and (r_inc_v.local_uk_prompt, r_inc_v.local_us_prompt) == ("increase", "increase")

    # 第二组实听分义正反例：buffet/advocate/separate/suspect/export/extract/defect/abuse/refuse
    assert pronunciation.rule_for_entry("sh-pep-x1", "buffet", ["buffet"], rules).local_uk_prompt == "buffit"
    assert pronunciation.rule_for_entry("sh-yl-x1", "buffet", ["buffet"], rules) is None
    assert pronunciation.rule_for_entry("sh-pep-x1", "advocate", ["advocate"], rules).local_uk_prompt == "advo-kate"
    assert pronunciation.rule_for_entry("sh-bsd-b2", "advocate", ["advocate"], rules) is None
    assert pronunciation.rule_for_entry("jh-pep-9", "separate", ["separate"], rules).local_uk_prompt == "separate"
    assert pronunciation.rule_for_entry("jh-yl-8b", "separate", ["separate"], rules) is None
    assert pronunciation.rule_for_entry("jh-yl-9a", "suspect", ["suspect"], rules) is None
    assert pronunciation.rule_for_entry("sh-pep-x2", "suspect", ["suspect"], rules).local_uk_prompt == "suspect"
    assert pronunciation.rule_for_entry("sh-hj-b3", "export", ["export"], rules).local_uk_prompt == "ex-port"
    assert pronunciation.rule_for_entry("sh-pep-x1", "extract", ["extract"], rules).local_uk_prompt == "ex-tract"
    r_def = pronunciation.rule_for_entry("sh-wy-x3", "defect", ["defect"], rules)
    assert r_def is not None and r_def.action == "exclude_atlas_word"
    assert (r_def.local_uk_prompt, r_def.local_us_prompt) == ("dih-fect", "dih-fect")
    assert pronunciation.rule_for_entry("sh-pep-x3", "abuse", ["abuse"], rules).local_uk_prompt == "abyooss"
    assert pronunciation.rule_for_entry("sh-yl-x2", "abuse", ["abuse"], rules) is None
    assert pronunciation.rule_for_entry("jh-pep-8a", "refuse", ["refuse"], rules) is None

    # 第三组实听纠音：月份缩写、单位缩写与 jh-bsd-7b graduate 名词优先
    assert pronunciation.auto_say_prompts("Jun.") == ("June", "June")
    assert pronunciation.auto_say_prompts("Jul.") == ("July", "July")
    assert pronunciation.rule_for_entry("ps-jj-4b", "jun", ["Jun."], rules).atlas_aid == "june"
    assert pronunciation.rule_for_entry("ps-jj-4b", "jul", ["Jul."], rules).atlas_aid == "july"
    r_sec = pronunciation.rule_for_entry("jh-yl-8a", "sec", ["sec"], rules)
    assert r_sec is not None and r_sec.action == "exclude_atlas_word"
    assert (r_sec.local_uk_prompt, r_sec.local_us_prompt) == ("sec", "sec")
    assert pronunciation.rule_for_entry("jh-bsd-9", "cm", ["cm"], rules).atlas_aid == "centimetre"
    r_grad_n = pronunciation.rule_for_entry("jh-bsd-7b", "graduate", ["graduate"], rules)
    assert r_grad_n is not None and r_grad_n.action == "exclude_atlas_word"
    assert (r_grad_n.local_uk_prompt, r_grad_n.local_us_prompt) == ("gradjewit", "gradjuut")
    assert pronunciation.rule_for_entry("sh-wy-b1", "graduate", ["graduate"], rules).local_uk_prompt == "gradjooate"

    # 第四组实听短语纠音（仅本地补读，不动常规包与原三册）：lead/row/tear/close/desert/content/snowman
    phrase_checks = [
        ("jh-bsd-8b", "lead_to", "lead to", "leed to"),
        ("jh-hj-7b", "lead_(sb.)_to", "lead (sb.) to", "leed somebody to"),
        ("jh-yl-9a", "take_the_lead", "take the lead", "take the leed"),
        ("sh-hj-x2", "have_a_row_with", "have a row with", "have a rauw with"),
        ("sh-bsd-x4", "tear-stained", "tear-stained", "tier stained"),
        ("sh-pep-x1", "wear_and_tear", "wear and tear", "wear and tare"),
        ("sh-yl-x1", "tear_apart", "tear apart", "tare apart"),
        ("sh-yl-x4", "tear_down", "tear down", "tare down"),
        ("jh-wy-8a", "close_down", "close down", "cloze down"),
        ("jh-bsd-9", "the_gobi_desert", "the Gobi Desert", "the Gobi dezzert"),
        ("sh-wy-b2", "to_one's_heart's_content", "to one's heart's content", "to one's heart's cun-tent"),
        ("ps-pep-5b", "snowman", "snowman", "snow man"),
        ("ps-pep-5b", "make_a_snowman", "make a snowman", "make a snow man"),
        ("jh-hj-7a", "make_snowmen", "make snowmen", "make snow men"),
        ("ps-wy1-1b", "miaow", "miaow", "meow"),
        ("jh-yl-7b", "miaow", "miaow", "meow"),
        ("sh-hj-b3", "chang'e-4", "Chang'e-4", "Chang uh Four"),
        ("jh-wy-7a", "ac_milan", "AC Milan", "A C Milan"),
        ("sh-pep-b3", "the_ob-gyn_department", "the OB-GYN department", "the O B G Y N department"),
        ("sh-bsd-b1", "graduate_from", "graduate from", "gradjooate from"),
        ("jh-pep-9", "separate_from", "separate from", "sepuh-rate from"),
    ]
    for bid, wid, hw, prompt in phrase_checks:
        r = pronunciation.rule_for_entry(bid, wid, [hw], rules)
        assert r is not None and r.action == "local_prompt"
        assert (r.local_uk_prompt, r.local_us_prompt) == (prompt, prompt)
    # 独立英美提示项：record player 与动词首义 contrast
    r_rp = pronunciation.rule_for_entry("jh-bsd-8b", "record_player", ["record player"], rules)
    assert r_rp is not None and r_rp.action == "local_prompt"
    assert (r_rp.local_uk_prompt, r_rp.local_us_prompt) == ("record player", "reckord player")
    for bid in ("sh-hj-b2", "sh-yl-x3"):
        r_con = pronunciation.rule_for_entry(bid, "contrast", ["contrast"], rules)
        assert r_con is not None and r_con.action == "local_prompt"
        assert (r_con.local_uk_prompt, r_con.local_us_prompt) == ("cun-trahst", "cun-trast")
    # used / used to / be used to / get used to / be/get used to 全部 12 处均读 /juːst/（仅个人本机补读）
    used_checks = [
        ("jh-bsd-9", "used", "used", "yoost"),
        ("jh-bsd-8b", "used_to", "used to", "yoost to"),
        ("jh-hj-7b", "used_to", "used to", "yoost to"),
        ("jh-pep-8b", "used_to", "used to", "yoost to"),
        ("jh-wy-9b", "used_to", "used to", "yoost to"),
        ("jh-yl-8b", "used_to", "used to", "yoost to"),
        ("sh-bsd-x1", "used_to", "used to", "yoost to"),
        ("jh-pep-8b", "be_used_to", "be used to", "be yoost to"),
        ("jh-bsd-9", "get_used_to", "get used to", "get yoost to"),
        ("jh-hj-9b", "get_used_to", "get used to", "get yoost to"),
        ("jh-pep-9", "get_used_to", "get used to", "get yoost to"),
        ("jh-yl-8b", "be/get_used_to", "be/get used to", "be yoost to || get yoost to"),
    ]
    for bid, wid, hw, prompt in used_checks:
        r_u = pronunciation.rule_for_entry(bid, wid, [hw], rules)
        assert r_u is not None and r_u.action == "local_prompt"
        assert (r_u.local_uk_prompt, r_u.local_us_prompt) == (prompt, prompt)
    # 实听动名词对照：sh-yl-b3 protest（动词）、sh-hj-b3 import（ihm-port）、四册动词 decrease（decrease/dih-crease）、三处“嘘”（shhh）
    r_protest = pronunciation.rule_for_entry("sh-yl-b3", "protest", ["protest"], rules)
    assert r_protest is not None and r_protest.action == "exclude_atlas_word"
    assert (r_protest.local_uk_prompt, r_protest.local_us_prompt) == ("protest", "protest")
    assert pronunciation.rule_for_entry("sh-bsd-b2", "protest", ["protest"], rules) is None
    assert pronunciation.rule_for_entry("sh-pep-b2", "protest", ["protest"], rules) is None

    r_import = pronunciation.rule_for_entry("sh-hj-b3", "import", ["import"], rules)
    assert r_import is not None and r_import.action == "local_prompt"
    assert (r_import.local_uk_prompt, r_import.local_us_prompt) == ("ihm-port", "ihm-port")
    assert pronunciation.rule_for_entry("sh-yl-b3", "import", ["import"], rules) is None
    assert pronunciation.rule_for_entry("sh-pep-b3", "import", ["import"], rules) is None

    for bid in ("sh-yl-x2", "sh-wy-x2", "sh-hj-b1", "sh-hj-x3"):
        r_dec = pronunciation.rule_for_entry(bid, "decrease", ["decrease"], rules)
        assert r_dec is not None and r_dec.action == "exclude_atlas_word"
        assert (r_dec.local_uk_prompt, r_dec.local_us_prompt) == ("decrease", "dih-crease")
    assert pronunciation.rule_for_entry("sh-bsd-x1", "decrease", ["decrease"], rules) is None
    assert pronunciation.rule_for_entry("sh-pep-x2", "decrease", ["decrease"], rules) is None

    for bid, wid in (("ps-yl-3b", "shh"), ("ps-wy1-6a", "sh"), ("jh-wy-8a", "ssh")):
        r_sh = pronunciation.rule_for_entry(bid, wid, [wid], rules)
        assert r_sh is not None and r_sh.action == "local_prompt"
        assert (r_sh.local_uk_prompt, r_sh.local_us_prompt) == ("shhh", "shhh")

    for bid, wid, hw, uk_p, us_p in (
        ("ps-pep-5b", "reading_a_book", "reading a book", "reeding a book", "reading a book"),
        ("jh-pep-7b", "enjoy_reading", "enjoy reading", "enjoy reeding", "enjoy reading"),
        ("jh-yl-7a", "reading_room", "reading room", "reeding room", "reading room"),
    ):
        r_rd = pronunciation.rule_for_entry(bid, wid, [hw], rules)
        assert r_rd is not None and r_rd.action == "local_prompt"
        assert (r_rd.local_uk_prompt, r_rd.local_us_prompt) == (uk_p, us_p)
    assert pronunciation.rule_for_entry("jh-yl-7a", "reading", ["reading"], rules) is None
    r_dna = pronunciation.rule_for_entry("jh-bsd-9", "dna", ["DNA"], rules)
    assert r_dna is not None and r_dna.action == "local_prompt"
    assert (r_dna.local_uk_prompt, r_dna.local_us_prompt) == ("D.N.A.", "D.N.A.")
    for bid, wid, uk_p, us_p in (
        ("jh-pep-9", "clerk", "clerk", "clerk"),
        ("jh-pep-7a", "tomato", "tomato", "tomato"),
        ("sh-pep-x3", "vase", "varz", "vase"),
        ("sh-wy-b1", "schedule", "schedule", "schedule"),
    ):
        r_acc = pronunciation.rule_for_entry(bid, wid, [wid], rules)
        assert r_acc is not None and r_acc.action == "local_prompt"
        assert (r_acc.local_uk_prompt, r_acc.local_us_prompt) == (uk_p, us_p)
    for bid, wid, hw, prompt in (
        ("ps-wy-6b", "taikonaut", "taikonaut", "tie konaut"),
        ("ps-wy1-6b", "taikonaut", "taikonaut", "tie konaut"),
        ("jh-pep-8b", "the_yangtze_river", "the Yangtze River", "the Yang tsee River"),
        ("ps-pep1-6a", "the_yangtze_river", "the Yangtze River", "the Yang tsee River"),
        ("sh-pep-b2", "yangtze_river_dolphin", "Yangtze River Dolphin", "Yang tsee River Dolphin"),
        ("jh-bsd-9", "reuse", "reuse", "ree-yooz"),
        ("ps-yl-6a", "tangyuan", "tangyuan", "tang yuan"),
        ("ps-yl-5b", "jiaozi", "jiaozi", "jow dzuh"),
        ("jh-hj-7a", "'d_like_to", "'d like to", "would like to"),
        ("jh-wy-7b", "queen_elizabeth_i", "Queen Elizabeth I", "Queen Elizabeth the First"),
        ("jh-wy-9a", "vostok_i", "Vostok I", "Vostok One"),
        ("jh-wy-8b", "hergé", "Hergé", "air j'ai"),
        ("jh-wy-9a", "niépce", "Niépce", "nee eps"),
        ("sh-pep-b3", "buñol", "Buñol", "boo noll"),
        ("sh-wy-x4", "i_ching", "I Ching", "Ee Ching"),
        ("sh-bsd-x1", "associate_with", "associate with", "associ-ate with"),
    ):
        r_fin = pronunciation.rule_for_entry(bid, wid, [hw], rules)
        assert r_fin is not None and r_fin.action == "local_prompt"
        assert (r_fin.local_uk_prompt, r_fin.local_us_prompt) == (prompt, prompt)

    # 40 处专名/地名/机构实听本机提示（含大小写敏感如 Three gorges Dam、Ee lon Musk 与英美分轨）
    for bid, wid, hw, uk_p, us_p in (
        ("jh-pep-8a", "weld_quay", "Weld Quay", "Weld Quay", "Weld Key"),
        ("jh-pep-8a", "huangguoshu_waterfall", "Huangguoshu Waterfall", "Hwang gwo shoo Waterfall", "Hwang gwo shoo Waterfall"),
        ("sh-pep-b3", "huangguoshu_waterfall", "Huangguoshu Waterfall", "Hwang gwo shoo Waterfall", "Hwang gwo shoo Waterfall"),
        ("jh-pep-8a", "tara", "Tara", "Tar uh", "Tara"),
        ("jh-pep-9", "cali", "Cali", "Karly", "Kah lee"),
        ("jh-wy-8a", "mina", "Mina", "Meena", "Mina"),
        ("jh-wy-8a", "dinah", "Dinah", "Dinah", "Dye na"),
        ("jh-wy-8a", "mumbai", "Mumbai", "Mumbai", "Mum bye"),
        ("sh-hj-b3", "mumbai", "Mumbai", "Mumbai", "Mum bye"),
        ("jh-wy-9a", "three_gorges_dam", "Three Gorges Dam", "Three Gorges Dam", "Three gorges Dam"),
        ("jh-wy-9a", "ludwig_guttmann", "Ludwig Guttmann", "Loodvig Gutman", "Ludvig Gutman"),
        ("sh-pep-b1", "neuschwanstein_castle", "Neuschwanstein Castle", "Noy shvahn shtine Castle", "Neuschwanstein Castle"),
        ("sh-pep-b2", "saint_basil's_cathedral", "Saint Basil's Cathedral", "Saint Basil's Cathedral", "Saint Bazzles Cathedral"),
        ("sh-pep-b2", "lux_aurumque", "Lux Aurumque", "Lux Aurumque", "Lucks awe rumk"),
        ("sh-hj-b1", "the_renaissance", "the Renaissance", "the ruh nay suns", "the Renaissance"),
        ("sh-pep-x3", "the_renaissance", "the Renaissance", "the ruh nay suns", "the Renaissance"),
        ("sh-pep-x1", "elon_musk", "Elon Musk", "Elon Musk", "Ee lon Musk"),
        ("sh-pep-x2", "the_jet_propulsion_laboratory", "the Jet Propulsion Laboratory", "the Jet Propulsion Laboratry", "the Jet Propulsion Laboratory"),
        ("sh-yl-x2", "william_bernbach", "William Bernbach", "William Burn bark", "William Burn baak"),
        ("jh-pep-8b", "qomolangma", "Qomolangma", "Cho muh loong muh", "Cho muh loong muh"),
        ("sh-hj-b2", "qomolangma", "Qomolangma", "Cho muh loong muh", "Cho muh loong muh"),
        # 无印刷音标专名补听 20 处代表项（Donald Duck / Kesz Valdez / 渤海 / 杭州 / 冼星海 / 邹韬奋等）
        ("jh-pep-8b", "donald_duck", "Donald Duck", "Donald Duck", "Donuld Duck"),
        ("jh-pep-8b", "hangzhou_national_tea_museum", "Hangzhou National Tea Museum", "Hong Joe National Tea Museum", "Hangzhou National Tea Museum"),
        ("jh-wy-8a", "bohai_sea", "Bohai Sea", "Bo high Sea", "Bo high Sea"),
        ("sh-hj-x2", "kesz_valdez", "Kesz Valdez", "Kess Val dess", "Kess Val dess"),
        ("sh-pep-b3", "the_wenhai_scholarship", "the Wenhai Scholarship", "the Wen high Scholarship", "the Wen high Scholarship"),
        ("sh-yl-x1", "xian_xinghai", "Xian Xinghai", "She en shinghigh", "She en shinghigh"),
        ("sh-pep-b3", "soyuz", "Soyuz 11", "Saw yooz eleven", "Saw yooz eleven"),
        ("jh-hj-8a", "t'ai_chi", "t'ai chi", "tai chi", "tai chi"),
        ("jh-bsd-9", "macau", "Macau", "Macao", "Macao"),
        ("sh-pep-x2", "heimlich_manoeuvre", "Heimlich manoeuvre", "Hyme lick manoeuvre", "Hyme lick manoeuvre"),
        ("sh-pep-x3", "giotto_di_bondone", "Giotto di Bondone", "Jotto di bon don eh", "Jotto di bon don eh"),
        ("sh-wy-x4", "sinologist", "Sinologist", "Sigh nologist", "Sigh nologist"),
        ("sh-pep-x2", "kazak", "Kazak", "Kuh Zack", "Kuh Zack"),
        ("sh-hj-b2", "pili_village", "Pili village", "Pee lee village", "Pee lee village"),
        ("sh-hj-b3", "zhongshan_suit", "Zhongshan suit", "Jong shahn suit", "Zhongshan suit"),
        ("jh-wy-9a", "sports_school_of_putuo_district_of_shanghai", "Sports School of Putuo District of Shanghai", "Sports School of Poo twah District of Shanghai", "Sports School of Poo twah District of Shanghai"),
        ("sh-hj-x2", "les_demoiselles_d'avignon", "Les Demoiselles d'Avignon", "Lay dem wah zell davin yon", "Les Demoiselles d'Avignon"),
        ("sh-hj-x2", "favoured", "favoured", "favored", "favored"),
        ("sh-bsd-b3", "contented", "contented", "cun-tented", "cun-tented"),
        ("jh-bsd-8b", "parlour", "parlour", "parlor", "parlour"),
        ("sh-wy-x1", "in_favour_of", "in favour of", "in favor of", "in favor of"),
        ("jh-yl-9a", "local_colour", "local colour", "local colour", "local color"),
        ("ps-yl-3a", "what_colour", "What colour ...?", "What colour?", "What color?"),
        ("sh-yl-x2", "zou_taofen", "Zou Taofen", "Dzoe Tao fun", "Dzoe Tao fun"),
    ):
        r_voice = pronunciation.rule_for_entry(bid, wid, [hw], rules)
        assert r_voice is not None and r_voice.action == "local_prompt"
        assert (r_voice.local_uk_prompt, r_voice.local_us_prompt) == (uk_p, us_p)

    # 负例：in the lead / close to / 名词册 contrast / 正常罗马数字专名保持不受影响
    assert pronunciation.rule_for_entry("sh-wy-b1", "in_the_lead", ["in the lead"], rules) is None
    assert pronunciation.rule_for_entry("jh-pep-8a", "close_to", ["close to"], rules) is None
    assert pronunciation.rule_for_entry("sh-pep-b2", "contrast", ["contrast"], rules) is None
    assert pronunciation.rule_for_entry("sh-wy-x1", "contrast", ["contrast"], rules) is None
    assert pronunciation.rule_for_entry("sh-bsd-x3", "iv_needle", ["IV needle"], rules) is None
    assert pronunciation.rule_for_entry("sh-hj-b2", "world_war_ii", ["World War II"], rules) is None
    assert pronunciation.rule_for_entry("sh-hj-x1", "richard_iii", ["Richard III"], rules) is None


def test_auto_say_prompts_sb_sth_and_multi_slash_phrases():
    """回归：sb.'s / sb./sth. / sb/sth 绝不残留字母 sb/sth，N 路斜线短语全部扩为完整短语。"""
    cases = {
        "take sb.'s place": "take somebody's place",
        "take sb.'s temperature": "take somebody's temperature",
        "keep sb./sth. away": "keep somebody away||keep something away",
        "remind sb of sb/sth": "remind somebody of somebody||remind somebody of something",
        "absorbed in sth/sb": "absorbed in something||absorbed in somebody",
        "at the mercy of sb/sth": "at the mercy of somebody||at the mercy of something",
        "weigh on sb/sth": "weigh on somebody||weigh on something",
        "keep pace with sb/sth": "keep pace with somebody||keep pace with something",
        "in good / bad shape": "in good shape||in bad shape",
        "scare sb / sth away": "scare somebody away||scare something away",
        "set sb / sth apart": "set somebody apart||set something apart",
        "good/bad-tempered": "good-tempered||bad-tempered",
        "here is/are ...": "here is||here are",
        "have breakfast/lunch/dinner": "have breakfast||have lunch||have dinner",
        "in the morning/afternoon/evening": "in the morning||in the afternoon||in the evening",
        "by train/bus/ship/bike": "by train||by bus||by ship||by bike",
    }
    for hw, expected in cases.items():
        got = pronunciation.auto_say_prompts(hw)
        assert got == (expected, expected), f"{hw!r} -> {got!r} != {expected!r}"


def test_local_voice_variant26_rules_and_shared_aids():
    """回归：39 个词头 / 50 处本机补音提示全部落库，且 memorise、dynasty 与既有 sh-wy-b1 共用相同 AID。"""
    rules = pronunciation.load_rules()
    expected = [
        ("jh-bsd-8a", "pyjama", "pyjama", "pajama", "pajama"),
        ("jh-bsd-8b", "landmine", "landmine", "land mine", "land mine"),
        ("jh-bsd-8b", "teenage", "teenage", "teen age", "teen age"),
        ("jh-pep-8b", "the_ming_dynasty", "the Ming Dynasty", "the Ming dinnasty", "the Ming Dynasty"),
        ("jh-pep-9", "saint", "saint", "saynt", "saint"),
        ("jh-pep-9", "teenage", "teenage", "teen age", "teen age"),
        ("jh-wy-9a", "sui_and_tang_dynasties", "Sui and Tang Dynasties", "Sui and Tang dinnasties", "Sui and Tang Dynasties"),
        ("jh-yl-7b", "dynasty", "dynasty", "dinnasty", "dynasty"),
        ("jh-yl-9a", "teenage", "teenage", "teen age", "teen age"),
        ("sh-bsd-b1", "hotpot", "hotpot", "hot pot", "hot pot"),
        ("sh-bsd-b2", "digitise", "digitise", "digitise", "digitize"),
        ("sh-bsd-b2", "overuse", "overuse", "over-yooz", "over-yooz"),
        ("sh-bsd-b3", "sculptor", "sculptor", "sculptor", "skulpt er"),
        ("sh-bsd-b3", "yoghurt", "yoghurt", "yogurt", "yogurt"),
        ("sh-bsd-b3", "memorise", "memorise", "memorise", "memorize"),
        ("sh-bsd-x1", "unrecyclable", "unrecyclable", "un-recyclable", "unrecyclable"),
        ("sh-bsd-x1", "scenic", "scenic", "scenic", "see nick"),
        ("sh-bsd-x2", "energise", "energise", "energise", "energize"),
        ("sh-bsd-x2", "incorporate", "incorporate", "incorporate", "incorpor-ate"),
        ("sh-hj-b1", "the_tang_dynasty", "the Tang Dynasty", "the Tang dinnasty", "the Tang Dynasty"),
        ("sh-hj-b1", "yoghurt", "yoghurt", "yogurt", "yogurt"),
        ("sh-hj-x1", "ringtone", "ringtone", "ringtone", "ring tone"),
        ("sh-hj-x2", "sculptor", "sculptor", "sculptor", "skulpt er"),
        ("sh-hj-x3", "cybercrime", "cybercrime", "sighber crime", "sighber crime"),
        ("sh-pep-b1", "teenage", "teenage", "teen age", "teen age"),
        ("sh-pep-b1", "dynasty", "dynasty", "dinnasty", "dynasty"),
        ("sh-pep-b2", "troll", "troll", "trol", "troll"),
        ("sh-pep-b2", "cyberbully", "cyberbully", "sighber bully", "cyberbully"),
        ("sh-pep-b3", "commercialise", "commercialise", "commercialise", "commercialize"),
        ("sh-pep-b3", "nachos", "nachos", "natch owes", "natch owes"),
        ("sh-pep-b3", "spacewalk", "spacewalk", "space walk", "space walk"),
        ("sh-pep-x1", "nanobot", "nanobot", "nano bot", "nano bot"),
        ("sh-pep-x3", "sculptor", "sculptor", "sculptor", "skulpt er"),
        ("sh-pep-x3", "methane", "methane", "mee thane", "methane"),
        ("sh-pep-x3", "cinquain", "cinquain", "sing cane", "sing cane"),
        ("sh-pep-x4", "categorise", "categorise", "categorise", "categorize"),
        ("sh-wy-b2", "yoghurt", "yoghurt", "yogurt", "yogurt"),
        ("sh-wy-b2", "poutine", "poutine", "poo tin", "poutine"),
        ("sh-wy-b3", "sculptor", "sculptor", "sculptor", "skulpt er"),
        ("sh-wy-x1", "cybercrime", "cybercrime", "sighber crime", "sighber crime"),
        ("sh-wy-x2", "primeval", "primeval", "prime evil", "primeval"),
        ("sh-wy-x2", "detox", "detox", "detox", "dee tox"),
        ("sh-wy-x2", "emphasise", "emphasise", "emphasise", "emphasize"),
        ("sh-wy-x2", "vertebrate", "vertebrate", "vertebrit", "vertebrate"),
        ("sh-wy-x4", "megadrought", "megadrought", "mega drought", "mega drought"),
        ("sh-wy-x4", "barreleye", "barreleye", "barrel eye", "barrel eye"),
        ("sh-yl-b3", "webcam", "webcam", "web cam", "webcam"),
        ("sh-yl-x1", "dynasty", "dynasty", "dinnasty", "dynasty"),
        ("sh-yl-x1", "finale", "finale", "finale", "fih nah lee"),
        ("sh-yl-x1", "unforgiving", "unforgiving", "un-forgiving", "un-forgiving"),
    ]
    assert len(expected) == 50
    for bid, wid, hw, uk_p, us_p in expected:
        r = pronunciation.rule_for_entry(bid, wid, [hw], rules)
        assert r is not None and r.action == "local_prompt", f"missing rule: {bid}/{wid}"
        assert (r.local_uk_prompt, r.local_us_prompt) == (uk_p, us_p)

    # memorise 与 dynasty 与既有 sh-wy-b1 产生完全一致的共享 AID
    r_mem_old = pronunciation.rule_for_entry("sh-wy-b1", "memorise", ["memorise"], rules)
    r_mem_new = pronunciation.rule_for_entry("sh-bsd-b3", "memorise", ["memorise"], rules)
    assert r_mem_old and r_mem_new
    assert pronunciation.local_aid_for("memorise", r_mem_old.local_uk_prompt, r_mem_old.local_us_prompt) == (
        pronunciation.local_aid_for("memorise", r_mem_new.local_uk_prompt, r_mem_new.local_us_prompt)
    )
    r_dyn_old = pronunciation.rule_for_entry("sh-wy-b1", "dynasty", ["dynasty"], rules)
    assert r_dyn_old
    base_dyn_aid = pronunciation.local_aid_for("dynasty", r_dyn_old.local_uk_prompt, r_dyn_old.local_us_prompt)
    for bid in ("jh-yl-7b", "sh-pep-b1", "sh-yl-x1"):
        r_dyn = pronunciation.rule_for_entry(bid, "dynasty", ["dynasty"], rules)
        assert r_dyn
        assert pronunciation.local_aid_for("dynasty", r_dyn.local_uk_prompt, r_dyn.local_us_prompt) == base_dyn_aid


def test_local_voice_phrase26_and_paper_phrases26_audio_stability():
    """回归：6 处短语本机提示全部落库，bring good luck to ... 去掉单点噪声，其余 9 处两改三点保持原 AID 不变。"""
    rules = pronunciation.load_rules()
    phrase_cases = [
        ("jh-pep-8a", "have_to_do_with", "have to do with", "have to do with", "have too do with"),
        ("sh-hj-b1", "peanut_butter", "peanut butter", "peanut butter", "peanut buhtter"),
        ("sh-hj-b3", "neon_light", "neon light", "knee on light", "neon light"),
        ("sh-pep-b3", "in_tears", "in tears", "in tiers", "in tiers"),
        ("sh-pep-x4", "conflict_with", "conflict with", "cun-flict with", "cun-flict with"),
        ("sh-pep-x4", "the_haka", "the haka", "the haaka", "the haka"),
    ]
    for bid, wid, hw, uk_p, us_p in phrase_cases:
        r = pronunciation.rule_for_entry(bid, wid, [hw], rules)
        assert r is not None and r.action == "local_prompt"
        assert (r.local_uk_prompt, r.local_us_prompt) == (uk_p, us_p)

    # bring good luck to ... 双轨均只读 bring good luck to（无末尾单点）
    assert pronunciation.auto_say_prompts("bring good luck to ...") == ("bring good luck to", "bring good luck to")
    assert pronunciation.auto_say_prompts("in one's opinion") == ("in one's opinion", "in one's opinion")

    # 9 处扫描双点还原三点：自动朗读提示词完全一致，避免改变已正确短语音
    for old_hw, new_hw in (
        ("talk to..", "talk to ..."),
        ("be good with..", "be good with ..."),
        ("either ... or..", "either ... or ..."),
        ("listen to..", "listen to ..."),
        ("shout at..", "shout at ..."),
        ("shout to..", "shout to ..."),
        ("on the one hand ... on the other hand..", "on the one hand ... on the other hand ..."),
        ("at the heart of..", "at the heart of ..."),
        ("be based on..", "be based on ..."),
    ):
        assert pronunciation.auto_say_prompts(old_hw) == pronunciation.auto_say_prompts(new_hw)

    # billion 9 处单数位置全部走 exclude_atlas_word（与 million 相同：常规包不播错音 billions，本机按单数 billion 合成）
    for bid in ("jh-bsd-8b", "jh-wy-8a", "jh-yl-9b", "sh-bsd-x1", "sh-hj-b2", "sh-hj-x1", "sh-pep-b1", "sh-wy-b3", "sh-yl-b3"):
        r_b = pronunciation.rule_for_entry(bid, "billion", ["billion"], rules)
        assert r_b is not None and r_b.action == "exclude_atlas_word"
        assert (r_b.local_uk_prompt, r_b.local_us_prompt) == ("billion", "billion")

    # dove（sh-wy-x3 鸽子 /dʌv/）排除词光动词过去式 /dəʊv/，本机按 duv/duv 合成
    r_dove = pronunciation.rule_for_entry("sh-wy-x3", "dove", ["dove"], rules)
    assert r_dove is not None and r_dove.action == "exclude_atlas_word"
    assert (r_dove.local_uk_prompt, r_dove.local_us_prompt) == ("duv", "duv")

    # gramme（sh-pep-x4 英语克）别名映射至 Atlas gram（不复用 gram 例句音）
    r_gramme = pronunciation.rule_for_entry("sh-pep-x4", "gramme", ["gramme"], rules)
    assert r_gramme is not None and r_gramme.action == "atlas_alias" and r_gramme.atlas_aid == "gram"

    # guarantee（5 册）词光英音误读 darrantee，常规排除错词音保留例句，本机双轨用 guarantee
    for bid in ("sh-bsd-x3", "sh-hj-x1", "sh-pep-x3", "sh-wy-x1", "sh-yl-x1"):
        r_g = pronunciation.rule_for_entry(bid, "guarantee", ["guarantee"], rules)
        assert r_g is not None and r_g.action == "exclude_atlas_word"
        assert (r_g.local_uk_prompt, r_g.local_us_prompt) == ("guarantee", "guarantee")

    # premier（3 册）、pyramid（4 册）、zipper（1 册）常规排除词光错轨保留例句，本机双轨用原拼写
    for bid, wid in (
        ("sh-bsd-x4", "premier"),
        ("sh-pep-x4", "premier"),
        ("sh-yl-x4", "premier"),
        ("jh-hj-8a", "pyramid"),
        ("sh-pep-b2", "pyramid"),
        ("sh-wy-x4", "pyramid"),
        ("sh-yl-x3", "pyramid"),
        ("jh-pep-9", "zipper"),
    ):
        r_x = pronunciation.rule_for_entry(bid, wid, [wid], rules)
        assert r_x is not None and r_x.action == "exclude_atlas_word"
        assert (r_x.local_uk_prompt, r_x.local_us_prompt) == (wid, wid)

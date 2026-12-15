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
                    {"id": "wind_up", "hw": "wind up", "kind": "phrase", "senses": [{"pos": "", "zh": "上发条；结束"}], "req": True},
                ],
            }
        ],
    }
    sh_dict = {
        "pm": {"id": "pm", "w": "pm", "kind": "word", "senses": [{"pos": "", "zh": "下午"}], "src": "ecdict"},
        "graduate": {"id": "graduate", "w": "graduate", "kind": "word", "senses": [{"pos": "n.", "zh": "毕业生"}], "src": "atlas", "aid": "graduate", "m": 14},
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
                {"id": "sh-wy-b1", "title": "必修一", "grade": 10, "units": 1, "words": 3, "req": 3, "qa": True}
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

    # Seed verified Word Atlas MP3s for ruler, excuse, graduate, p-m, and a-m (am must NEVER steal a-m!)
    for folder in ("audio/uk", "audio/us", "audio/ex"):
        (amedia / folder).mkdir(parents=True, exist_ok=True)
        for aid in ("ruler", "excuse", "graduate", "p-m", "a-m"):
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

    # 1) Default distributable publish
    dist_manifest = publish.main(
        ["jh-pep-7a", "sh-wy-b1"],
        build_dir=bdir,
        publish_dir=dist_dir,
        atlas_media=amedia,
        forge_media=tmp_path / "no-forge",
        local_preview=False,
        local_audio=laudio,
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
    # graduate (v.) excludes Word Atlas noun uk+us, keeps ex (8)
    assert sh_dist["graduate"]["m"] == 8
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

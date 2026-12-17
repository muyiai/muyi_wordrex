"""Tests for compact, auditable external SVG art packs and inbox importer."""

import csv
import json
from pathlib import Path

import pytest

from tw import art_packs, illustrations
from tw.art.ink import CORAL, GOLD, INK, box, card, oval, star


def _sample_book(build_dir: Path):
    (build_dir / "books").mkdir(parents=True, exist_ok=True)
    book = {
        "id": "ps-test-3b",
        "stage": "ps",
        "edition": "test",
        "editionName": "测试版",
        "publisher": "",
        "grade": 3,
        "term": "b",
        "volume": "三下",
        "units": [
            {
                "name": "Unit 1",
                "words": [
                    {"id": "airport", "hw": "airport", "senses": [{"pos": "n.", "zh": "机场"}], "req": True},
                    {"id": "leo", "hw": "Leo", "kind": "name", "senses": [{"pos": "", "zh": "利奥（男名）"}], "req": False},
                ],
            }
        ],
    }
    (build_dir / "books" / "ps-test-3b.json").write_text(json.dumps(book, ensure_ascii=False), encoding="utf-8")
    return book


def test_pack_group_lossless_and_compact():
    scenes = {
        f"w2_item_{i}": card(
            box(-50, -30, 100, 60, 10, GOLD) + star(i * 2, -10, 12, CORAL) + oval(0, 12, 20, 10, INK, None),
            "pool" if i % 2 == 0 else "butter",
            65,
            76,
        )
        for i in range(12)
    }
    raw_bytes = sum(len(s.encode("utf-8")) for s in scenes.values())
    packed = art_packs.pack_group(scenes)
    packed_bytes = len(json.dumps(packed, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    assert packed_bytes < raw_bytes * 0.25
    assert packed["format"] == "wordrex-art-pack-v1"
    for name, orig in scenes.items():
        assert art_packs._expand_entry(packed["scenes"][name], packed["macros"]) == orig


def test_import_inbox_validates_renders_and_protects_pilot(tmp_path):
    build_dir = tmp_path / "build"
    book = _sample_book(build_dir)
    packs_dir = tmp_path / "packs"
    plan_copy = tmp_path / "illustrations.tsv"
    plan_copy.write_text(illustrations.PLAN.read_text(encoding="utf-8"), encoding="utf-8")
    with plan_copy.open(encoding="utf-8") as f:
        initial_rows = sum(1 for _ in csv.DictReader(f, delimiter="\t"))

    w_air = book["units"][0]["words"][0]
    w_leo = book["units"][0]["words"][1]

    scenes_jsonl = tmp_path / "scenes.jsonl"
    scenes_jsonl.write_text(
        "\n".join(
            [
                json.dumps({"scene": "w2_airport", "group": "w2_travel", "svg": card(box(-40, -20, 80, 40, 8, GOLD), "pool")}),
                json.dumps({"scene": "name_w2_leo", "group": "w2_names", "svg": card(box(-50, -30, 100, 60, 10, CORAL), "butter")}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    bindings_tsv = tmp_path / "bindings.tsv"
    bindings_tsv.write_text(
        "book\tunit\tid\tsense\tscene\n"
        f"ps-test-3b\tUnit 1\tairport\t{illustrations.sense_id(w_air)}\tw2_airport\n"
        f"ps-test-3b\tUnit 1\tleo\t{illustrations.sense_id(w_leo)}\tname_w2_leo\n",
        encoding="utf-8",
    )

    res = art_packs.import_inbox(
        scenes_jsonl,
        bindings_tsv,
        packs_dir=packs_dir,
        plan_path=plan_copy,
        build_dir=build_dir,
        workers=2,
    )
    assert res["importedScenes"] == 2
    assert res["addedBindings"] == 2
    assert res["totalBindings"] == initial_rows + 2
    loaded = art_packs.load_all(packs_dir)
    assert set(loaded) == {"w2_airport", "name_w2_leo"}

    # Rejects overwriting core 844 scene
    bad_core = tmp_path / "bad_core.jsonl"
    bad_core.write_text(json.dumps({"scene": "ruler", "group": "x", "svg": card(box(-10, -10, 20, 20, 4, GOLD))}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="核心 844"):
        art_packs.import_inbox(bad_core, None, packs_dir=packs_dir, plan_path=plan_copy, build_dir=build_dir, allow_unused=True)

    # Rejects unsafe <text> or external URL
    bad_svg = tmp_path / "bad_svg.jsonl"
    bad_svg.write_text(json.dumps({"scene": "w2_bad", "group": "x", "svg": '<text x="0" y="0">hi</text>'}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="禁止的 SVG 标签"):
        art_packs.import_inbox(bad_svg, None, packs_dir=packs_dir, plan_path=plan_copy, build_dir=build_dir, allow_unused=True)

    # Rejects name/word mismatch in bindings
    bad_bind = tmp_path / "bad_bind.tsv"
    bad_bind.write_text(
        "book\tunit\tid\tsense\tscene\n"
        f"ps-test-3b\tUnit 1\tairport\t{illustrations.sense_id(w_air)}\tname_w2_leo\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="人名/普通词画稿隔离"):
        art_packs.import_inbox(None, bad_bind, packs_dir=packs_dir, plan_path=plan_copy, build_dir=build_dir)

    # Rejects mutating pilot 3-book row
    with plan_copy.open(encoding="utf-8") as f:
        first_pilot = next(csv.DictReader(f, delimiter="\t"))
    bad_pilot = tmp_path / "bad_pilot.tsv"
    bad_pilot.write_text(
        "book\tunit\tid\tsense\tscene\n"
        f"{first_pilot['book']}\t{first_pilot['unit']}\t{first_pilot['id']}\t{first_pilot['sense']}\tw2_airport\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="禁止改写原三册既有映射"):
        art_packs.import_inbox(None, bad_pilot, packs_dir=packs_dir, plan_path=plan_copy, build_dir=build_dir)


def test_import_inbox_additive_pack_name_preserves_existing_pack_bytes(tmp_path):
    build_dir = tmp_path / "build"
    book = _sample_book(build_dir)
    packs_dir = tmp_path / "packs"
    plan_copy = tmp_path / "illustrations.tsv"
    plan_copy.write_text(illustrations.PLAN.read_text(encoding="utf-8"), encoding="utf-8")

    w_air = book["units"][0]["words"][0]
    w_leo = book["units"][0]["words"][1]

    s1 = tmp_path / "s1.jsonl"
    s1.write_text(json.dumps({"scene": "w2_first", "group": "base_pack", "svg": card(box(-40, -20, 80, 40, 8, GOLD), "pool")}) + "\n", encoding="utf-8")
    b1 = tmp_path / "b1.tsv"
    b1.write_text(f"book\tunit\tid\tsense\tscene\nps-test-3b\tUnit 1\tairport\t{illustrations.sense_id(w_air)}\tw2_first\n", encoding="utf-8")
    art_packs.import_inbox(s1, b1, packs_dir=packs_dir, plan_path=plan_copy, build_dir=build_dir, workers=2)
    base_pack = packs_dir / "base_pack.json"
    before_bytes = base_pack.read_bytes()

    # Import second batch with pack_name override even if JSONL specifies group="base_pack"
    s2 = tmp_path / "s2.jsonl"
    s2.write_text(json.dumps({"scene": "name_w2_second", "group": "base_pack", "svg": card(box(-50, -30, 100, 60, 10, CORAL), "butter")}) + "\n", encoding="utf-8")
    b2 = tmp_path / "b2.tsv"
    b2.write_text(f"book\tunit\tid\tsense\tscene\nps-test-3b\tUnit 1\tleo\t{illustrations.sense_id(w_leo)}\tname_w2_second\n", encoding="utf-8")
    res = art_packs.import_inbox(s2, b2, packs_dir=packs_dir, plan_path=plan_copy, build_dir=build_dir, pack_name="additive_pack", workers=2)

    assert res["packsWritten"] == 1
    assert base_pack.read_bytes() == before_bytes
    assert (packs_dir / "additive_pack.json").is_file()
    assert set(art_packs.load_all(packs_dir)) == {"w2_first", "name_w2_second"}


def test_meaning26_pack_counts_and_multisense_rebinds_contract():
    from collections import defaultdict

    art = illustrations.artwork()
    plan = illustrations.plan()
    cv2 = art_packs.load_pack(art_packs.PACKS_DIR / "classroom_v2.json")
    m26 = art_packs.load_pack(art_packs.PACKS_DIR / "meaning26.json")

    assert len(cv2) == 6271
    assert len(m26) == 20
    assert len(art) == 7135
    assert len(plan) == 31851
    assert len({k[2] for k in plan}) == 9419
    assert len(set(plan.values())) == 7135

    by_wid: dict[str, set[str]] = defaultdict(set)
    for (_, _, wid, _), sc in plan.items():
        by_wid[wid].add(sc)
    assert sum(1 for scs in by_wid.values() if len(scs) > 1) == 638

    # 原三册 908 绑定数不变
    pilot_rows = [k for k in plan if k[0] in {"ps-pep-3a", "jh-pep-7a", "sh-wy-b1"}]
    assert len(pilot_rows) == 908

    # 重点多义分图与 consider / fly / in 3 项独立 sense 迁移均精确命中
    assert plan[("sh-pep-b1", "Unit 2", "check_out", "704a933aa85e3a5f")] == "w2_hotel_checkout_269612d59"
    assert plan[("jh-bsd-8a", "Unit 3", "jumper", "ae82836fd4b9f1a0")] == "w2_jump_d438d1ad9"
    assert plan[("jh-hj-9a", "Unit 2", "consider", "36e09ceb6784ef68")] == "w2_consider_03cddaf4c"
    assert plan[("ps-jj-4a", "Unit 2", "fly", "497992d17b9a651a")] == "w2_fly_b6a2fd5d0"
    assert plan[("jh-wy-8b", "Module 1", "in", "7bbc4df39f59f134")] == "using"
    assert plan[("jh-hj-7b", "Unit 5", "drop", "426625631e432143")] == "w2_drop_08316fdc4"
    assert plan[("jh-hj-8b", "Unit 1", "raise", "f46ca7a8b972bad6")] == "w2_raise_funds_a67636111"
    assert plan[("jh-hj-9b", "Unit 1", "trade", "c8d7bc9605420101")] == "w2_trade_334d95867"
    for wid in ("check_out", "doctor", "jumper", "button", "stress", "observe", "memory", "come_down", "take_up", "saw"):
        assert len(by_wid[wid]) >= 2, f"{wid} should have multiple sense-specific scenes"

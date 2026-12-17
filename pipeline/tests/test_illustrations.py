"""Offline art coverage, media isolation and lossless republishing."""

import base64
import csv
import hashlib
import io
import json
import os
import socket
from pathlib import Path
from xml.etree import ElementTree

import pytest
from PIL import Image
from tw import dicts, forge, illustrations, publish, vendor
from tw.art.ink import svg
from tw.audio_files import is_valid_audio

# 可解码合成 MP3 测试音频（由 ffmpeg 生成 50ms 440Hz 单声道 24kHz MP3，仅用于测试，非官方发音）
_DECODABLE_TEST_MP3 = base64.b64decode(
    "SUQzBAAAAAAAIlRTU0UAAAAOAAADTGF2ZjYyLjMuMTAwAAAAAAAAAAAAAAD/84TAAAAAAAAAAAAASW5mbwAAAA8AAAAFAAACoABtbW1tbW1tbW1tbW1tbW1tbW1tkpKSkpKSkpKSkpKSkpKSkpKSkpK2tra2tra2tra2tra2tra2tra2ttvb29vb29vb29vb29vb29vb29vb//////////////////////////8AAAAATGF2YzYyLjExAAAAAAAAAAAAAAAAJARQAAAAAAAAAqDT7PnDAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/80TEABJQbngfWBgAVkluAXeu9YdU6Y6g7T26FsDW02tNaTOUBHQBrrd+NxiWSiMSykpLGAPg+D4P1Ag7Ln+CDpzp85y/nOnlwQdKAMP5MEOX93+GOlUwCFDC4eqxzUH/80TECRRJMmwBnIAAZjtrHsj8DEGfLGBhVAHwkCZxIBhsKJY0abM4FkoNtQsJ/FJCUhCxAf8ZkZUmiLEC/8xJ0ipkXi9/+Yl0upA038qEgaEoS/4NKgEAJKAwIBAIBAH/80TEChUpen5Zm2gA/MfNqYmFh5hh+fyzGMnR9kWYodn30xMOQORC8CGwExi4n+JSBMxO/8ATxjCUDs/8TA8HMKyX//L5LuS5gaf/5cNJoZpm//SkMBhFFZNySACCrVb/80TECBR4bqBfzxgDvcMRzGkQYW0I6EhENJaodWfPXtdYhPo1uBQV4MN6CiugorgSbkFHZBR2IMdiCuigpsIJNhBT4QU+KDfFBfiivyO+Ed8I7//8f/RMQU1FMy4xMDD/80TECQAAA0gAAAAAqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqo="
)


def _build_fixture(tmp_path: Path):
    build_dir = tmp_path / "build"
    (build_dir / "books").mkdir(parents=True)
    (build_dir / "dict").mkdir(parents=True)
    ps_book = {
        "id": "ps-pep-3a",
        "stage": "ps",
        "edition": "test",
        "editionName": "测试",
        "publisher": "",
        "grade": 3,
        "term": "a",
        "volume": "三上",
        "units": [
            {
                "name": "Unit 1",
                "words": [
                    {"id": "ruler", "hw": "ruler", "senses": [{"pos": "", "zh": "尺子"}], "req": True},
                    {"id": "crayon", "hw": "crayon", "senses": [{"pos": "", "zh": "蜡笔"}], "req": True},
                ],
            },
            {
                "name": "Unit 2",
                "words": [
                    {
                        "id": "orange",
                        "hw": "orange",
                        "senses": [{"pos": "", "zh": "橙色；橙色的"}],
                        "req": True,
                    },
                    {"id": "mum", "hw": "mum", "senses": [], "req": True},
                ],
            },
        ],
    }
    ps_dict = {
        "ruler": {
            "id": "ruler",
            "w": "ruler",
            "kind": "word",
            "senses": [{"pos": "n.", "zh": "尺子"}],
            "src": "atlas",
            "aid": "ruler",
            "m": 31,
        },
        "crayon": {
            "id": "crayon",
            "w": "crayon",
            "kind": "word",
            "senses": [{"pos": "n.", "zh": "蜡笔"}],
            "src": "ecdict",
        },
        "orange": {
            "id": "orange",
            "w": "orange",
            "kind": "word",
            "senses": [{"pos": "n.", "zh": "橙"}],
            "src": "atlas",
            "aid": "orange",
            "m": 31,
        },
        "mum": {
            "id": "mum",
            "w": "mum",
            "kind": "word",
            "senses": [{"pos": "n.", "zh": "妈妈"}],
            "src": "ecdict",
        },
    }
    jh_book = {
        "id": "jh-pep-7a",
        "stage": "jh",
        "edition": "test",
        "editionName": "测试",
        "publisher": "",
        "grade": 7,
        "term": "a",
        "volume": "七上",
        "units": [
            {
                "name": "Starter Unit 2",
                "words": [
                    {"id": "orange", "hw": "orange", "senses": [{"pos": "n.", "zh": "橙子"}], "req": True},
                ],
            },
            {
                "name": "Unit 1",
                "words": [
                    {"id": "green", "hw": "green", "senses": [{"pos": "adj.", "zh": "绿色的"}], "req": True},
                    {
                        "id": "green",
                        "hw": "Green",
                        "kind": "name",
                        "senses": [{"pos": "", "zh": "格林（姓）"}],
                        "req": True,
                    },
                ],
            },
            {
                "name": "Unit 3",
                "words": [
                    {"id": "watch", "hw": "watch", "senses": [{"pos": "n.", "zh": "表；手表"}], "req": True},
                ],
            },
            {
                "name": "Unit 5",
                "words": [
                    {
                        "id": "watch",
                        "hw": "watch",
                        "senses": [{"pos": "v.", "zh": "注视；观看"}],
                        "req": True,
                    },
                    {"id": "gas", "hw": "gas", "senses": [{"pos": "n.", "zh": "汽油"}], "req": True},
                ],
            },
        ],
    }
    jh_dict = {
        "orange": {
            "id": "orange",
            "w": "orange",
            "kind": "word",
            "senses": [{"pos": "n.", "zh": "橙"}],
            "src": "atlas",
            "aid": "orange",
            "m": 31,
        },
        "green": {
            "id": "green",
            "w": "green",
            "kind": "word",
            "senses": [{"pos": "adj.", "zh": "绿色的"}],
            "src": "atlas",
            "aid": "green",
            "m": 31,
        },
        "watch": {
            "id": "watch",
            "w": "watch",
            "kind": "word",
            "senses": [{"pos": "v.", "zh": "观看"}],
            "src": "atlas",
            "aid": "watch",
            "m": 31,
        },
        "gas": {
            "id": "gas",
            "w": "gas",
            "kind": "word",
            "senses": [{"pos": "n.", "zh": "气体"}],
            "src": "atlas",
            "aid": "gas",
            "m": 15,
        },
    }
    catalog = {
        "version": "202612151200",
        "dictChunks": 1,
        "stages": [
            {
                "code": "ps",
                "name": "小学",
                "editions": [
                    {
                        "code": "test",
                        "name": "测试",
                        "publisher": "",
                        "books": [
                            {
                                "id": "ps-pep-3a",
                                "title": "三上",
                                "grade": 3,
                                "units": 2,
                                "words": 4,
                                "req": 4,
                                "qa": True,
                            },
                        ],
                    }
                ],
            },
            {
                "code": "jh",
                "name": "初中",
                "editions": [
                    {
                        "code": "test",
                        "name": "测试",
                        "publisher": "",
                        "books": [
                            {
                                "id": "jh-pep-7a",
                                "title": "七上",
                                "grade": 7,
                                "units": 4,
                                "words": 6,
                                "req": 6,
                                "qa": True,
                            },
                        ],
                    }
                ],
            },
        ],
    }
    (build_dir / "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
    (build_dir / "books" / "ps-pep-3a.json").write_text(json.dumps(ps_book), encoding="utf-8")
    (build_dir / "books" / "ps-pep-3a.dict.json").write_text(json.dumps(ps_dict), encoding="utf-8")
    (build_dir / "books" / "jh-pep-7a.json").write_text(json.dumps(jh_book), encoding="utf-8")
    (build_dir / "books" / "jh-pep-7a.dict.json").write_text(json.dumps(jh_dict), encoding="utf-8")
    (build_dir / "dict" / "0.json").write_text(json.dumps({**ps_dict, **jh_dict}), encoding="utf-8")
    return build_dir


def test_is_valid_audio_accepts_decodable_mp3_and_rejects_fake_or_html(tmp_path):
    good = tmp_path / "good.mp3"
    good.write_bytes(_DECODABLE_TEST_MP3)
    assert is_valid_audio(good) is True

    fake_id3 = tmp_path / "fake.mp3"
    fake_id3.write_bytes(b"ID3fake-mp3-audio")
    assert is_valid_audio(fake_id3) is False

    html = tmp_path / "err.mp3"
    html.write_text("<html>404 Not Found</html>", encoding="utf-8")
    assert is_valid_audio(html) is False

    empty = tmp_path / "empty.mp3"
    empty.write_bytes(b"")
    assert is_valid_audio(empty) is False


def test_subset_publish_preserves_unselected_book_catalog_metadata(tmp_path):
    """新 build 同时更新 A 与 B 但仅重发 A 时，B 的目录字数、单元数、书名与分组必须保留旧出版物元数据，不得串用新 build 元数据。"""
    import shutil

    build_dir = _build_fixture(tmp_path)
    media_dir = tmp_path / "media"
    pub_dir = tmp_path / "publish"
    # 1) 初次全量发布 A(ps-pep-3a) 与 B(jh-pep-7a)（测试夹具显式注入空受控表，生产无自动豁免）
    publish.main(
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        controlled_plan={},
    )
    init_cat = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))
    init_b_book = json.loads((pub_dir / "data/books/jh-pep-7a.json").read_text(encoding="utf-8"))
    init_b_words = sum(len(u["words"]) for u in init_b_book["units"])

    # 2) 新 build 同时改动 A 与 B（B 的词数、单元数、书名、分版与学段名均变化）
    new_build = tmp_path / "build_v2"
    shutil.copytree(build_dir, new_build)
    a_v2 = json.loads((new_build / "books/ps-pep-3a.json").read_text(encoding="utf-8"))
    a_v2["units"][0]["words"].append({"id": "arm", "hw": "arm", "senses": [{"pos": "n.", "zh": "胳膊"}]})
    (new_build / "books/ps-pep-3a.json").write_text(json.dumps(a_v2, ensure_ascii=False), encoding="utf-8")
    a_dict_v2 = json.loads((new_build / "books/ps-pep-3a.dict.json").read_text(encoding="utf-8"))
    a_dict_v2["arm"] = {"id": "arm", "w": "arm", "src": "atlas", "aid": "arm", "m": 1, "senses": []}
    (new_build / "books/ps-pep-3a.dict.json").write_text(
        json.dumps(a_dict_v2, ensure_ascii=False), encoding="utf-8"
    )

    b_v2 = json.loads((new_build / "books/jh-pep-7a.json").read_text(encoding="utf-8"))
    b_v2["units"].append(
        {"name": "Unit 99", "words": [{"id": "new_b", "hw": "newb", "senses": [{"pos": "n.", "zh": "新词"}]}]}
    )
    (new_build / "books/jh-pep-7a.json").write_text(json.dumps(b_v2, ensure_ascii=False), encoding="utf-8")

    cat_v2 = json.loads((new_build / "catalog.json").read_text(encoding="utf-8"))
    cat_v2["version"] = "202604200000"
    cat_v2["stages"][0]["editions"][0]["books"][0].update(
        {"title": "三年级上册·新版", "words": 5, "units": 2}
    )
    cat_v2["stages"][1]["name"] = "初中·新学段名"
    cat_v2["stages"][1]["editions"][0]["code"] = "wy"
    cat_v2["stages"][1]["editions"][0]["name"] = "外研版"
    cat_v2["stages"][1]["editions"][0]["books"][0].update(
        {"title": "七年级上册·新版", "words": 7, "units": 5, "req": 6}
    )
    (new_build / "catalog.json").write_text(json.dumps(cat_v2, ensure_ascii=False), encoding="utf-8")

    # 3) 仅子集重发 A(ps-pep-3a)
    publish.main(
        book_ids=["ps-pep-3a"],
        build_dir=new_build,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        controlled_plan={},
    )
    after_cat = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))
    after_a_book = json.loads((pub_dir / "data/books/ps-pep-3a.json").read_text(encoding="utf-8"))
    after_b_book = json.loads((pub_dir / "data/books/jh-pep-7a.json").read_text(encoding="utf-8"))

    # A 使用新 build 元数据与新正文
    assert [s["code"] for s in after_cat["stages"]] == ["ps", "jh"]
    a_meta = after_cat["stages"][0]["editions"][0]["books"][0]
    assert a_meta["id"] == "ps-pep-3a"
    assert a_meta["title"] == "三年级上册·新版"
    assert a_meta["words"] == 5
    assert sum(len(u["words"]) for u in after_a_book["units"]) == 5

    # B 未选中：正文仍为旧书，目录元数据（字数、单元数、书名、版本与学段名）必须与旧出版物完全一致
    assert after_b_book == init_b_book
    jh_stage = after_cat["stages"][1]
    assert jh_stage["name"] == init_cat["stages"][1]["name"]
    assert jh_stage["editions"][0]["code"] == init_cat["stages"][1]["editions"][0]["code"]
    assert jh_stage["editions"][0]["name"] == init_cat["stages"][1]["editions"][0]["name"]
    b_meta = jh_stage["editions"][0]["books"][0]
    assert b_meta == init_cat["stages"][1]["editions"][0]["books"][0]
    assert b_meta["words"] == init_b_words

    # 4) 重复子集重发 A 必须幂等
    m1 = (pub_dir / "manifest.json").read_bytes()
    publish.main(
        book_ids=["ps-pep-3a"],
        build_dir=new_build,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        controlled_plan={},
    )
    assert (pub_dir / "manifest.json").read_bytes() == m1

    # 5) 反向子集重发：仅重发 B（靠后学段 jh），保留 A（靠前学段 ps），学段顺序仍保持 ps 在 jh 之前
    b_dict_v2 = json.loads((new_build / "books/jh-pep-7a.dict.json").read_text(encoding="utf-8"))
    b_dict_v2["new_b"] = {"id": "new_b", "w": "newb", "src": "ecdict", "m": 0, "senses": []}
    (new_build / "books/jh-pep-7a.dict.json").write_text(
        json.dumps(b_dict_v2, ensure_ascii=False), encoding="utf-8"
    )
    publish.main(
        book_ids=["jh-pep-7a"],
        build_dir=new_build,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        controlled_plan={},
    )
    rev_cat = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))
    assert [s["code"] for s in rev_cat["stages"]] == ["ps", "jh"]
    assert rev_cat["stages"][0]["editions"][0]["books"][0]["title"] == "三年级上册·新版"
    assert rev_cat["stages"][1]["editions"][0]["code"] == "wy"
    assert rev_cat["stages"][1]["editions"][0]["books"][0]["words"] == 7


PS = "ps-pep-3a"
JH = "jh-pep-7a"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def book_at(root, bid):
    return root / "data" / "books" / f"{bid}.json"


def word_in(book, unit, index=0):
    return next(u for u in book["units"] if u["name"] == unit)["words"][index]


def offline_release(root, ids=None):
    return publish.main(
        ids,
        build_dir=root / "build",
        publish_dir=root / "release",
        atlas_media=root / "vendor",
        forge_media=root / "forge",
        controlled_plan={},
    )


def no_network(*args, **kwargs):
    pytest.fail("Artwork must be derived exclusively from the local drawing library")


def test_registry_contains_only_self_contained_paths():
    scenes = illustrations.artwork()
    index = illustrations.plan()
    assert set(scenes) == set(index.values())
    assert len(index) == len(set(index))
    allowed = {"svg", "defs", "linearGradient", "stop", "clipPath", "g", "path", "rect", "ellipse"}
    for key, scene in scenes.items():
        doc = ElementTree.fromstring(svg(scene))
        for node in doc.iter():
            assert node.tag.rsplit("}", 1)[-1] in allowed, key
            assert all("href" not in name for name in node.attrib), key
            assert all("://" not in str(value) for value in node.attrib.values()), key


def test_three_pilot_books_and_all_rows_are_indexed():
    with illustrations.PLAN.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for bid, count in [(PS, 64), (JH, 433), ("sh-wy-b1", 411)]:
        assert sum(r["book"] == bid for r in rows) == count
    assert sum(r["scene"].startswith("name_") for r in rows if r["book"] == JH) == 28
    assert len(illustrations.plan()) == len(rows)


def test_same_spelling_different_senses_and_names(tmp_path):
    build = _build_fixture(tmp_path)
    primary = read(build / "books" / f"{PS}.json")
    junior = read(build / "books" / f"{JH}.json")
    scene = illustrations.scene_for
    assert scene(PS, "Unit 2", word_in(primary, "Unit 2")) == "orange_color"
    assert scene(JH, "Starter Unit 2", word_in(junior, "Starter Unit 2")) == "orange_fruit"
    assert scene(JH, "Unit 3", word_in(junior, "Unit 3")) == "wristwatch"
    assert scene(JH, "Unit 5", word_in(junior, "Unit 5")) == "watching"
    green = word_in(junior, "Unit 1", 1)
    assert scene(JH, "Unit 1", green) == "name_green"
    assert scene(JH, "Unit 1", {**green, "kind": "word"}) is None
    assert scene(JH, "Unit 1", word_in(junior, "Unit 1")) is None


def test_modified_sense_or_unreviewed_edition_gets_no_fallback(tmp_path):
    build = _build_fixture(tmp_path)
    book = read(build / "books" / f"{PS}.json")
    w = word_in(book, "Unit 1")
    assert illustrations.scene_for(PS, "Unit 1", w) == "ruler"
    assert illustrations.scene_for(PS, "Unit 1", {**w, "req": False}) == "ruler"
    assert illustrations.scene_for(PS, "Unit 9", w) is None
    assert illustrations.scene_for("new-edition", "Unit 1", w) is None
    for change in ({"hw": "Ruler"}, {"kind": "name"}, {"senses": [{"pos": "n.", "zh": "统治者"}]}):
        assert illustrations.scene_for(PS, "Unit 1", {**w, **change}) is None
    w.update(senses=[], img="ruler", art="wr1-" + "a" * 24)
    illustrations.illustrate(book, tmp_path / "art", dry_run=True)
    assert "art" not in w and "img" not in w
    assert not (tmp_path / "art").exists()


def test_deterministic_art_no_network_with_decode_and_repair(tmp_path, monkeypatch):
    build = _build_fixture(tmp_path)
    out = tmp_path / "standalone"
    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    monkeypatch.setattr(vendor.requests, "Session", no_network)
    dry = illustrations.main([PS], dry_run=True, build_dir=build, target=out)
    assert not out.exists()
    rows = illustrations.main([PS], build_dir=build, target=out)
    assert rows == dry == read(out / "inventory.json")
    for row in rows:
        data = (out / "art" / (row["art"] + ".webp")).read_bytes()
        assert row["art"] == "wr1-" + hashlib.sha256(data).hexdigest()[:24]
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            assert image.format == "WEBP"
            assert image.size == (640, 400)
            assert image.getpixel((0, 0))[3] == 0
            assert image.getpixel((320, 200))[3] == 255
    damaged = out / "art" / (rows[0]["art"] + ".webp")
    original = damaged.read_bytes()
    damaged.write_bytes(b"damaged")
    illustrations.render.cache_clear()
    assert illustrations.main([PS], build_dir=build, target=out) == rows
    assert damaged.read_bytes() == original
    with pytest.raises(ValueError):
        illustrations.main(["no-such-book"], build_dir=build, target=out)


def test_legacy_image_commands_render_locally_only(monkeypatch):
    calls = []
    monkeypatch.setattr(illustrations, "main", lambda ids=None, **kw: calls.append((ids, kw)))
    monkeypatch.setattr(vendor.requests, "Session", no_network)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    vendor.main(images=True, book_ids=[PS])
    forge.main(["images", "--dry-run"])
    assert calls == [([PS], {}), (None, {"dry_run": True})]


def test_dictionary_index_never_advertises_legacy_images(tmp_path, monkeypatch):
    index = tmp_path / "index.json"
    rows = [[str(mask), "", "", "", "", "", mask] for mask in range(16)]
    index.write_text(json.dumps({"words": rows}), encoding="utf-8")
    monkeypatch.setattr(dicts, "ATLAS_INDEX_JSON", index)
    # Bypass the process-wide cache so this fixture cannot affect other books.
    audio = dicts.atlas_media.__wrapped__()
    assert audio == {str(mask): mask & (2 | 4 | 8) for mask in range(16)}


def test_media_fetch_only_requests_audio(tmp_path, monkeypatch):
    calls = []
    (tmp_path / "enriched.json").write_text(json.dumps({"ruler": {"src": "atlas", "aid": "ruler"}}))

    class Session:
        def get(self, url, **kw):
            calls.append(url)
            return type("Missing", (), {"status_code": 404})()

    monkeypatch.setattr(vendor, "OUT", tmp_path)
    monkeypatch.setattr(vendor, "VENDOR", tmp_path / "media")
    monkeypatch.setattr(vendor.requests, "Session", Session)
    vendor.fetch_media(workers=1)
    assert sorted(url.split("public/atlas/")[1] for url in calls) == [
        "audio/ex/ruler.mp3",
        "audio/uk/ruler.mp3",
        "audio/us/ruler.mp3",
    ]


def test_no_legacy_images_or_bits_in_output_even_with_cached_files(tmp_path, monkeypatch):
    build = _build_fixture(tmp_path)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    # Deliberately wrong, but decodable, image left by an older exporter.
    other = illustrations.render("panda")[1]
    for folder in ("vendor/img", "vendor/thumb", "forge/img", "release/media/img"):
        directory = tmp_path / folder
        directory.mkdir(parents=True)
        (directory / "ruler.webp").write_bytes(other)
    initial = read(build / "books" / f"{PS}.json")
    result = offline_release(tmp_path)
    out = tmp_path / "release"
    assert all(p.startswith("media/art/") for p in result if p.startswith("media/"))
    assert all((out / p).read_bytes() != other for p in result if p.endswith(".webp"))
    book = read(book_at(out, PS))
    for u in book["units"]:
        for w in u["words"]:
            key = w.pop("art")
            assert (out / "media" / "art" / (key + ".webp")).is_file()
    assert book == initial
    assert word_in(read(book_at(out, JH)), "Unit 1", 1)["art"].startswith("wr1n-")
    for doc in (out / "data").rglob("*.json"):
        if doc.name.endswith(".dict.json") or doc.parent.name == "dict":
            assert all(not (e.get("m", 0) & 1) for e in read(doc).values())
    assert result == offline_release(tmp_path)


def test_publication_changes_version_with_content_not_wall_clock(tmp_path):
    build = _build_fixture(tmp_path)
    out = tmp_path / "release"
    first = offline_release(tmp_path)
    first_version = read(out / "data" / "catalog.json")["version"]
    assert first == offline_release(tmp_path)
    old = read(book_at(out, PS))
    old_key = word_in(old, "Unit 1")["art"]
    src = build / "books" / f"{PS}.json"
    draft = read(src)
    word_in(draft, "Unit 1").update(senses=[{"pos": "n.", "zh": "统治者"}], img="ruler", art=old_key)
    src.write_text(json.dumps(draft))
    second = offline_release(tmp_path)
    assert first_version != read(out / "data" / "catalog.json")["version"]
    updated = word_in(read(book_at(out, PS)), "Unit 1")
    assert "img" not in updated and "art" not in updated
    assert f"media/art/{old_key}.webp" not in second
    assert second == offline_release(tmp_path)


def test_subset_preserves_recordings_and_correctly_rebuilds_art(tmp_path):
    _build_fixture(tmp_path)
    for accent in ("us", "uk", "ex"):
        path = tmp_path / "vendor" / "audio" / accent
        path.mkdir(parents=True)
        for aid in ("ruler", "watch"):
            (path / (aid + ".mp3")).write_bytes(_DECODABLE_TEST_MP3)
        (path / "orange.mp3").write_bytes(b"not audio")
    first = offline_release(tmp_path, [PS, JH])
    out = tmp_path / "release"
    files = [x for x in first if x.endswith(".mp3")]
    assert len(files) == 6
    for file in (tmp_path / "vendor").rglob("*.mp3"):
        file.unlink()
    for f in (out / "media" / "art").glob("*.webp"):
        f.write_bytes(b"damaged")
    second = offline_release(tmp_path, [PS])
    assert second == first
    for bid, wid in ((PS, "ruler"), (JH, "watch")):
        d = read(out / "data" / "books" / f"{bid}.dict.json")
        assert d[wid]["m"] == 14
        assert d["orange"]["m"] == 0
    assert all((out / f).read_bytes() == _DECODABLE_TEST_MP3 for f in files)


@pytest.mark.parametrize("damage", ["missing", "corrupt", "missingbook"])
def test_incomplete_existing_book_fails_closed(tmp_path, damage):
    _build_fixture(tmp_path)
    offline_release(tmp_path)
    out = tmp_path / "release"
    old = (out / "manifest.json").read_bytes()
    other = out / "data" / "books" / f"{JH}.dict.json"
    if damage == "corrupt":
        other.write_text("oops")
    elif damage == "missingbook":
        book_at(out, JH).unlink()
    else:
        other.unlink()
    with pytest.raises(ValueError):
        offline_release(tmp_path, [PS])
    assert (out / "manifest.json").read_bytes() == old


def test_failed_swap_restores_previous_release(tmp_path, monkeypatch):
    _build_fixture(tmp_path)
    first = offline_release(tmp_path)
    out = tmp_path / "release"
    swap = os.replace

    def fail_new(src, dest):
        if Path(src).name.endswith(".staging") and Path(dest) == out:
            raise OSError("test publish rollback")
        swap(src, dest)

    monkeypatch.setattr(os, "replace", fail_new)
    with pytest.raises(OSError, match="rollback"):
        offline_release(tmp_path, [JH])
    assert read(out / "manifest.json") == first
    assert all((out / f).is_file() for f in first)

import io
import json
from pathlib import Path

from PIL import Image

from tw import atlas_images, publish, vendor


def _make_webp_bytes(color=(120, 180, 140), size=(64, 64)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="WEBP")
    return buf.getvalue()


def _sample_index() -> dict:
    return {
        "id": "word-atlas-open",
        "version": 1,
        "words": [
            ["ruler", "ruler", "n. 尺子；直尺", "/ˈruːlə/", 0, 0, 31, "n. 统治者"],
            ["orange", "orange", "n. 橙；橙子", "/ˈɒrɪndʒ/", 0, 0, 31, "adj. 橙色的|n. 橙色"],
            ["bear", "bear", "v. 忍受；承受；承担", "/beə/", 0, 0, 15, "n. 熊|v. 带有；具有"],
            ["green", "green", "adj. 绿色的", "/ɡriːn/", 0, 0, 31, "adj. 环保的|n. 绿色"],
            ["brown", "brown", "adj. 棕色的；褐色的", "/braʊn/", 0, 0, 31, "n. 棕色；褐色"],
            ["watch", "watch", "v. 观看；注视", "/wɒtʃ/", 0, 0, 31, "n. 手表|v. 照看；留意"],
            ["in", "in", "prep. 在……里面；在……中", "/ɪn/", 0, 0, 31, "prep. 在……期间|adv. 在里面"],
            ["found", "found", "v. 创立；建立", "/faʊnd/", 0, 0, 15, "v. 找到（find的过去式及分词）"],
            ["bat", "bat", "n. 蝙蝠", "/bæt/", 0, 0, 15, "n. 球棒；球拍|v. 用球棒击球"],
            ["march", "march", "v. 齐步行进；坚定地走", "/mɑːtʃ/", 0, 0, 15, "n. 游行；行军"],
            ["chicken", "chicken", "n. 鸡", "/ˈtʃɪkɪn/", 0, 0, 31, "n. 鸡肉"],
            ["free", "free", "adj. 免费的", "/friː/", 0, 0, 31, "adj. 自由的"],
            ["cool", "cool", "adj. 凉的；凉爽的", "/kuːl/", 0, 0, 31, "adj. 冷静的"],
            ["gas", "gas", "n. 气体", "/ɡæs/", 0, 0, 15, "n. 燃气；天然气|n. 汽油（美式）"],
            ["petrol", "petrol", "n. 汽油", "/ˈpetrəl/", 0, 0, 15, ""],
            ["mother", "mother", "n. 母亲；妈妈", "/ˈmʌðə/", 0, 0, 31, "v. 像母亲般照顾"],
            ["maths", "maths", "n. 数学", "/mæθs/", 0, 0, 31, ""],
            ["television", "television", "n. 电视；电视节目", "/ˈtelɪvɪʒn/", 0, 0, 31, "n. 电视机"],
            ["basin", "basin", "n. 洗脸盆；盆", "/ˈbeɪsn/", 0, 0, 15, "n. 流域|n. 盆地"],
            ["terrace", "terrace", "n. 露台；室外平台", "/ˈterəs/", 0, 0, 15, "n. 梯田；阶地"],
            ["stage", "stage", "n. 阶段；时期", "/steɪdʒ/", 0, 0, 15, "n. 舞台"],
            ["channel", "channel", "n. 频道；渠道", "/ˈtʃænl/", 0, 0, 15, "n. 水道；海峡"],
            ["platform", "platform", "n. 站台；月台", "/ˈplætfɔːm/", 0, 0, 15, "n. 讲台；高台"],
            ["sheet", "sheet", "n. 床单", "/ʃiːt/", 0, 0, 15, "n. 一张；薄片"],
            ["strike", "strike", "n. 罢工", "/straɪk/", 0, 0, 15, "v. 击打；撞击"],
            ["crash", "crash", "n. 撞车；坠毁；碰撞", "/kræʃ/", 0, 0, 15, "v. 崩溃；暴跌"],
            ["site", "site", "n. 地点；场址；遗址", "/saɪt/", 0, 0, 15, "n. 网站"],
            ["phone", "phone", "n. 电话；手机", "/fəʊn/", 0, 0, 31, "v. 给……打电话"],
            ["colour", "colour", "n. 颜色；色彩", "/ˈkʌlə/", 0, 0, 31, "v. 给……涂色"],
            ["grace", "grace", "n. 优雅；优美", "/ɡreɪs/", 0, 0, 15, ""],
            ["bill", "bill", "n. 账单", "/bɪl/", 0, 0, 15, "n. 法案"],
        ],
    }


def _idx_map() -> dict[str, list]:
    return {row[0]: row for row in _sample_index()["words"]}


def test_pins_keep_dictionary_commit_and_pin_images_separately():
    assert vendor.ATLAS_COMMIT == "0f1bae41fe5428f0f44781e60282525407b5ae46"
    assert atlas_images.ATLAS_IMAGE_COMMIT == "7791e1a1d03e1bb314d22c4dc33330f94603c7f9"
    assert vendor.ATLAS_IMAGE_COMMIT == atlas_images.ATLAS_IMAGE_COMMIT


def test_is_valid_webp_validates_real_files_and_rejects_corrupt(tmp_path):
    good = tmp_path / "good.webp"
    good.write_bytes(_make_webp_bytes())
    assert atlas_images.is_valid_webp(good) is True

    empty = tmp_path / "empty.webp"
    empty.write_bytes(b"")
    assert atlas_images.is_valid_webp(empty) is False

    html = tmp_path / "html.webp"
    html.write_text("<html>404 Not Found</html>", encoding="utf-8")
    assert atlas_images.is_valid_webp(html) is False

    truncated = tmp_path / "trunc.webp"
    truncated.write_bytes(_make_webp_bytes()[:24])
    assert atlas_images.is_valid_webp(truncated) is False

    png_as_webp = tmp_path / "fake.webp"
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color=(0, 0, 0)).save(buf, format="PNG")
    png_as_webp.write_bytes(buf.getvalue())
    assert atlas_images.is_valid_webp(png_as_webp) is False


def test_sense_alignment_positive_negative_and_aliases():
    idx = _idx_map()

    def entry(aid, src="atlas"):
        return {"id": aid, "w": aid, "src": src, "aid": aid, "m": 31} if aid else {"id": "x", "w": "x", "src": "ecdict"}

    # 正例：课本释义与词光首义一致
    assert atlas_images.resolve_word_image(
        {"id": "ruler", "hw": "ruler", "senses": [{"pos": "", "zh": "尺子"}]}, entry("ruler"), idx
    )[0] == "ruler"
    assert atlas_images.resolve_word_image(
        {"id": "orange", "hw": "orange", "senses": [{"pos": "n.", "zh": "橙子"}]}, entry("orange"), idx
    )[0] == "orange"
    assert atlas_images.resolve_word_image(
        {"id": "watch", "hw": "watch", "senses": [{"pos": "v.", "zh": "注视；观看"}]}, entry("watch"), idx
    )[0] == "watch"
    assert atlas_images.resolve_word_image(
        {"id": "in", "hw": "in", "senses": [{"pos": "prep.", "zh": "在……里"}]}, entry("in"), idx
    )[0] == "in"
    assert atlas_images.resolve_word_image(
        {"id": "found", "hw": "found", "senses": [{"pos": "v.", "zh": "创立，创建"}]}, entry("found"), idx
    )[0] == "found"
    assert atlas_images.resolve_word_image(
        {"id": "phone", "hw": "phone", "senses": [{"pos": "n.", "zh": "电话；电话机"}]}, entry("phone"), idx
    )[0] == "phone"
    assert atlas_images.resolve_word_image(
        {"id": "green", "hw": "green", "senses": [{"pos": "adj. & n.", "zh": "绿色（的）"}]}, entry("green"), idx
    )[0] == "green"
    assert atlas_images.resolve_word_image(
        {"id": "color", "hw": "color", "senses": [{"pos": "n.", "zh": "（= colour）颜色"}]}, entry("colour"), idx
    )[0] == "colour"

    # 保守同义/缩写别名
    assert atlas_images.resolve_word_image(
        {"id": "gas", "hw": "gas", "senses": [{"pos": "n.", "zh": "汽油"}]}, entry("gas"), idx
    )[0] == "petrol"
    assert atlas_images.resolve_word_image(
        {"id": "gas", "hw": "gas", "senses": [{"pos": "n.", "zh": "气体"}]}, entry("gas"), idx
    )[0] == "gas"
    assert atlas_images.resolve_word_image(
        {"id": "mum", "hw": "mum", "senses": []}, entry(None), idx
    )[0] == "mother"
    assert atlas_images.resolve_word_image(
        {"id": "mom", "hw": "mom", "senses": [{"pos": "n.", "zh": "（= mum）妈妈"}]}, entry(None), idx
    )[0] == "mother"
    assert atlas_images.resolve_word_image(
        {"id": "math", "hw": "math", "senses": [{"pos": "n.", "zh": "（= maths）数学"}]}, entry(None), idx
    )[0] == "maths"
    assert atlas_images.resolve_word_image(
        {"id": "tv", "hw": "TV", "kind": "abbr", "senses": []}, entry(None), idx
    )[0] == "television"

    # 反例：跨义项、人名/姓氏、多词短语、无词光图 -> 保守回退为 None
    blocked_cases = [
        ({"id": "orange", "hw": "orange", "senses": [{"pos": "", "zh": "橙色；橙色的"}]}, entry("orange")),
        ({"id": "bear", "hw": "bear", "senses": [{"pos": "", "zh": "熊"}]}, entry("bear")),
        ({"id": "green", "hw": "Green", "kind": "name", "senses": [{"pos": "", "zh": "格林（姓）"}]}, entry("green")),
        ({"id": "brown", "hw": "Brown", "kind": "name", "senses": [{"pos": "", "zh": "布朗（姓）"}]}, entry("brown")),
        ({"id": "grace", "hw": "Grace", "kind": "name", "senses": [{"pos": "", "zh": "格雷丝（女名）"}]}, entry("grace")),
        ({"id": "bill", "hw": "Bill", "kind": "name", "senses": [{"pos": "", "zh": "比尔（男名）"}]}, entry("bill")),
        ({"id": "watch", "hw": "watch", "senses": [{"pos": "n.", "zh": "表；手表"}]}, entry("watch")),
        ({"id": "in", "hw": "in", "senses": [{"pos": "prep.", "zh": "（表示使用语言、材料等）用；以"}]}, entry("in")),
        ({"id": "found", "hw": "found", "senses": [{"pos": "", "zh": "）找到；发现"}]}, entry("found")),
        ({"id": "bat", "hw": "bat", "senses": [{"pos": "n.", "zh": "球棒；球拍"}]}, entry("bat")),
        ({"id": "march", "hw": "March", "senses": [{"pos": "n.", "zh": "三月"}]}, entry("march")),
        ({"id": "chicken", "hw": "chicken", "senses": [{"pos": "n.", "zh": "鸡肉"}]}, entry("chicken")),
        ({"id": "free", "hw": "free", "senses": [{"pos": "adj.", "zh": "空闲的"}]}, entry("free")),
        ({"id": "cool", "hw": "cool", "senses": [{"pos": "adj.", "zh": "妙极的；酷的"}]}, entry("cool")),
        ({"id": "basin", "hw": "basin", "senses": [{"pos": "n.", "zh": "盆地，低洼地"}]}, entry("basin")),
        ({"id": "terrace", "hw": "terrace", "senses": [{"pos": "n.", "zh": "梯田"}]}, entry("terrace")),
        ({"id": "stage", "hw": "stage", "senses": [{"pos": "n.", "zh": "舞台"}]}, entry("stage")),
        ({"id": "channel", "hw": "channel", "senses": [{"pos": "n.", "zh": "海峡"}]}, entry("channel")),
        ({"id": "platform", "hw": "platform", "senses": [{"pos": "n.", "zh": "高台，平台"}]}, entry("platform")),
        ({"id": "sheet", "hw": "sheet", "senses": [{"pos": "n.", "zh": "（冰或水等的）一大片"}]}, entry("sheet")),
        ({"id": "strike", "hw": "strike", "senses": [{"pos": "v.", "zh": "划（火柴）"}]}, entry("strike")),
        ({"id": "crash", "hw": "crash", "senses": [{"pos": "v.", "zh": "暴跌"}]}, entry("crash")),
        ({"id": "site", "hw": "site", "senses": [{"pos": "n.", "zh": "网站"}]}, entry("site")),
        ({"id": "pencil_box", "hw": "pencil box", "kind": "phrase", "senses": [{"pos": "", "zh": "铅笔盒"}]}, entry(None)),
        ({"id": "crayon", "hw": "crayon", "senses": [{"pos": "", "zh": "蜡笔"}]}, entry(None)),
    ]
    for word, ent in blocked_cases:
        aid, _ = atlas_images.resolve_word_image(word, ent, idx)
        assert aid is None, f"expected None for {word['hw']} ({word['senses']}), got {aid}"


def _build_fixture(tmp_path: Path):
    build_dir = tmp_path / "build"
    (build_dir / "books").mkdir(parents=True)
    (build_dir / "dict").mkdir(parents=True)
    index_path = tmp_path / "vendor" / "atlas-images-index.json"
    index_path.parent.mkdir(parents=True)
    index_path.write_text(json.dumps(_sample_index(), ensure_ascii=False), encoding="utf-8")

    ps_book = {
        "id": "ps-test-3a", "stage": "ps", "edition": "test", "editionName": "测试", "publisher": "",
        "grade": 3, "term": "a", "volume": "三上",
        "units": [
            {"name": "Unit 1", "words": [
                {"id": "ruler", "hw": "ruler", "senses": [{"pos": "", "zh": "尺子"}], "req": True},
                {"id": "crayon", "hw": "crayon", "senses": [{"pos": "", "zh": "蜡笔"}], "req": True},
            ]},
            {"name": "Unit 2", "words": [
                {"id": "orange", "hw": "orange", "senses": [{"pos": "", "zh": "橙色；橙色的"}], "req": True},
                {"id": "mum", "hw": "mum", "senses": [], "req": True},
            ]},
        ],
    }
    ps_dict = {
        "ruler": {"id": "ruler", "w": "ruler", "kind": "word", "senses": [{"pos": "n.", "zh": "尺子"}], "src": "atlas", "aid": "ruler", "m": 31},
        "crayon": {"id": "crayon", "w": "crayon", "kind": "word", "senses": [{"pos": "n.", "zh": "蜡笔"}], "src": "ecdict"},
        "orange": {"id": "orange", "w": "orange", "kind": "word", "senses": [{"pos": "n.", "zh": "橙"}], "src": "atlas", "aid": "orange", "m": 31},
        "mum": {"id": "mum", "w": "mum", "kind": "word", "senses": [{"pos": "n.", "zh": "妈妈"}], "src": "ecdict"},
    }
    jh_book = {
        "id": "jh-test-7a", "stage": "jh", "edition": "test", "editionName": "测试", "publisher": "",
        "grade": 7, "term": "a", "volume": "七上",
        "units": [
            {"name": "Starter Unit 2", "words": [
                {"id": "orange", "hw": "orange", "senses": [{"pos": "n.", "zh": "橙子"}], "req": True},
            ]},
            {"name": "Unit 1", "words": [
                {"id": "green", "hw": "green", "senses": [{"pos": "adj.", "zh": "绿色的"}], "req": True},
                {"id": "green", "hw": "Green", "kind": "name", "senses": [{"pos": "", "zh": "格林（姓）"}], "req": True},
            ]},
            {"name": "Unit 3", "words": [
                {"id": "watch", "hw": "watch", "senses": [{"pos": "n.", "zh": "表；手表"}], "req": True},
            ]},
            {"name": "Unit 5", "words": [
                {"id": "watch", "hw": "watch", "senses": [{"pos": "v.", "zh": "注视；观看"}], "req": True},
                {"id": "gas", "hw": "gas", "senses": [{"pos": "n.", "zh": "汽油"}], "req": True},
            ]},
        ],
    }
    jh_dict = {
        "orange": {"id": "orange", "w": "orange", "kind": "word", "senses": [{"pos": "n.", "zh": "橙"}], "src": "atlas", "aid": "orange", "m": 31},
        "green": {"id": "green", "w": "green", "kind": "word", "senses": [{"pos": "adj.", "zh": "绿色的"}], "src": "atlas", "aid": "green", "m": 31},
        "watch": {"id": "watch", "w": "watch", "kind": "word", "senses": [{"pos": "v.", "zh": "观看"}], "src": "atlas", "aid": "watch", "m": 31},
        "gas": {"id": "gas", "w": "gas", "kind": "word", "senses": [{"pos": "n.", "zh": "气体"}], "src": "atlas", "aid": "gas", "m": 15},
    }
    catalog = {
        "version": "202612151200",
        "dictChunks": 1,
        "stages": [
            {"code": "ps", "name": "小学", "editions": [{"code": "test", "name": "测试", "publisher": "", "books": [
                {"id": "ps-test-3a", "title": "三上", "grade": 3, "units": 2, "words": 4, "req": 4, "qa": True},
            ]}]},
            {"code": "jh", "name": "初中", "editions": [{"code": "test", "name": "测试", "publisher": "", "books": [
                {"id": "jh-test-7a", "title": "七上", "grade": 7, "units": 4, "words": 6, "req": 6, "qa": True},
            ]}]},
        ],
    }
    (build_dir / "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
    (build_dir / "books" / "ps-test-3a.json").write_text(json.dumps(ps_book), encoding="utf-8")
    (build_dir / "books" / "ps-test-3a.dict.json").write_text(json.dumps(ps_dict), encoding="utf-8")
    (build_dir / "books" / "jh-test-7a.json").write_text(json.dumps(jh_book), encoding="utf-8")
    (build_dir / "books" / "jh-test-7a.dict.json").write_text(json.dumps(jh_dict), encoding="utf-8")
    (build_dir / "dict" / "0.json").write_text(json.dumps({**ps_dict, **jh_dict}), encoding="utf-8")
    return build_dir, index_path


class _FakeResp:
    def __init__(self, status_code: int, content: bytes):
        self.status_code = status_code
        self.content = content

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _FakeSession:
    def __init__(self, routes: dict[str, tuple[int, bytes]]):
        self.routes = routes
        self.calls: list[str] = []

    def get(self, url: str, timeout=60):
        self.calls.append(url)
        status, body = self.routes.get(url, (404, b"not found"))
        return _FakeResp(status, body)


def test_fetch_images_selective_resumable_and_repairs_corrupt(tmp_path):
    build_dir, index_path = _build_fixture(tmp_path)
    media_dir = tmp_path / "media"
    webp = _make_webp_bytes()
    base = atlas_images.ATLAS_IMAGE_RAW
    session = _FakeSession({
        base + "CONTENT_LICENSE.md": (200, b"Word Atlas contributors - CC BY 4.0\n"),
        base + "public/atlas/img/ruler.webp": (200, webp),
        base + "public/atlas/img/mother.webp": (200, webp),
        base + "public/atlas/img/orange.webp": (200, webp),
    })

    # 只选 ps-test-3a：只下 ruler 和别名 mother，不下 orange（橙色被抑制），不请求任何音频
    res1 = atlas_images.fetch_images(
        book_ids=["ps-test-3a"],
        index_path=index_path,
        dest_dir=media_dir,
        build_dir=build_dir,
        session=session,
    )
    assert res1["requested"] == 2
    assert res1["downloaded"] == 2
    assert res1["cached"] == 0
    assert res1["failed"] == {}
    assert all("audio/" not in u for u in session.calls)
    assert not (media_dir / "img" / "orange.webp").exists()
    assert atlas_images.is_valid_webp(media_dir / "img" / "ruler.webp")
    assert atlas_images.is_valid_webp(media_dir / "img" / "mother.webp")

    # 二次运行：零网络图片请求，全部命中缓存
    calls_before = len(session.calls)
    res2 = atlas_images.fetch_images(
        book_ids=["ps-test-3a"],
        index_path=index_path,
        dest_dir=media_dir,
        build_dir=build_dir,
        session=session,
    )
    assert res2["cached"] == 2
    assert res2["downloaded"] == 0
    assert len(session.calls) == calls_before

    # 损坏缓存文件：自动识别并重下修复
    (media_dir / "img" / "ruler.webp").write_bytes(b"corrupted-payload")
    res3 = atlas_images.fetch_images(
        book_ids=["ps-test-3a"],
        index_path=index_path,
        dest_dir=media_dir,
        build_dir=build_dir,
        session=session,
    )
    assert res3["repaired"] == 1
    assert res3["downloaded"] == 1
    assert atlas_images.is_valid_webp(media_dir / "img" / "ruler.webp")


def test_publish_images_only_reconciles_bits_handles_missing_and_preserves_audio(tmp_path):
    build_dir, index_path = _build_fixture(tmp_path)
    media_dir = tmp_path / "media"
    img_dir = media_dir / "img"
    img_dir.mkdir(parents=True)
    webp = _make_webp_bytes()
    for aid in ("ruler", "mother", "orange", "green", "watch"):
        (img_dir / f"{aid}.webp").write_bytes(webp)
    # 故意让 petrol 缺失（测试缺图回退）
    # 故意不放任何音频（测试只装图时清空音频位）

    pub_dir = tmp_path / "publish"
    manifest1 = publish.main(
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )

    ps_book = json.loads((pub_dir / "data/books/ps-test-3a.json").read_text(encoding="utf-8"))
    ps_dict = json.loads((pub_dir / "data/books/ps-test-3a.dict.json").read_text(encoding="utf-8"))
    jh_book = json.loads((pub_dir / "data/books/jh-test-7a.json").read_text(encoding="utf-8"))
    jh_dict = json.loads((pub_dir / "data/books/jh-test-7a.dict.json").read_text(encoding="utf-8"))

    # 只装图时：音频位 2|4|8 全部为 0，媒体目录无音频文件
    assert all((e.get("m", 0) & (2 | 4 | 8)) == 0 for e in ps_dict.values())
    assert all((e.get("m", 0) & (2 | 4 | 8)) == 0 for e in jh_dict.values())
    assert not any(k.startswith("media/audio/") for k in manifest1)

    # 小学：ruler 有图，orange(橙色) 无图且被抑制，mum 走别名 mother
    assert ps_dict["ruler"]["m"] == 1
    assert "img" not in ps_book["units"][0]["words"][0]
    assert ps_dict["orange"]["m"] == 0
    assert ps_book["units"][1]["words"][0]["img"] == ""
    assert ps_book["units"][1]["words"][1]["img"] == "mother"

    # 初中：orange(橙子) 有图；green 有图而 Green(姓) 抑制；watch Unit 3 抑制而 Unit 5 有图；gas(petrol 缺图) 回退空串
    assert jh_dict["orange"]["m"] == 1
    assert jh_dict["green"]["m"] == 1
    assert "img" not in jh_book["units"][1]["words"][0]
    assert jh_book["units"][1]["words"][1]["img"] == ""
    assert jh_dict["watch"]["m"] == 1
    assert jh_book["units"][2]["words"][0]["img"] == ""
    assert "img" not in jh_book["units"][3]["words"][0]
    assert jh_book["units"][3]["words"][1]["img"] == ""
    assert jh_dict["gas"]["m"] == 0

    # 二次发布幂等：manifest 完全一致，changed 为空
    prev_manifest = tmp_path / "prev-manifest.json"
    prev_manifest.write_text((pub_dir / "manifest.json").read_text(encoding="utf-8"), encoding="utf-8")
    publish.main(
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    assert publish.changed(prev_manifest, pub_dir / "manifest.json") == []

    # 放入真实音频后重跑：保留真实音频位与文件，不回退
    uk_audio = media_dir / "audio" / "uk" / "ruler.mp3"
    uk_audio.parent.mkdir(parents=True, exist_ok=True)
    uk_audio.write_bytes(b"ID3fake-mp3-audio")
    manifest_audio = publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    ps_dict_audio = json.loads((pub_dir / "data/books/ps-test-3a.dict.json").read_text(encoding="utf-8"))
    pub_catalog = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))
    assert ps_dict_audio["ruler"]["m"] == (1 | 2)
    assert "media/audio/uk/ruler.mp3" in manifest_audio
    # 子集发布只含 ps-test-3a
    assert [b["id"] for s in pub_catalog["stages"] for e in s["editions"] for b in e["books"]] == ["ps-test-3a"]

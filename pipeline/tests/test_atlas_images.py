import base64
import io
import json
from pathlib import Path

from PIL import Image

from tw import atlas_images, publish, vendor

# 可解码合成 MP3 测试音频（由 ffmpeg 生成 50ms 440Hz 单声道 24kHz MP3，仅用于测试，非官方发音）
_DECODABLE_TEST_MP3 = base64.b64decode(
    "SUQzBAAAAAAAIlRTU0UAAAAOAAADTGF2ZjYyLjMuMTAwAAAAAAAAAAAAAAD/84TAAAAAAAAAAAAASW5mbwAAAA8AAAAFAAACoABtbW1tbW1tbW1tbW1tbW1tbW1tkpKSkpKSkpKSkpKSkpKSkpKSkpK2tra2tra2tra2tra2tra2tra2ttvb29vb29vb29vb29vb29vb29vb//////////////////////////8AAAAATGF2YzYyLjExAAAAAAAAAAAAAAAAJARQAAAAAAAAAqDT7PnDAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/80TEABJQbngfWBgAVkluAXeu9YdU6Y6g7T26FsDW02tNaTOUBHQBrrd+NxiWSiMSykpLGAPg+D4P1Ag7Ln+CDpzp85y/nOnlwQdKAMP5MEOX93+GOlUwCFDC4eqxzUH/80TECRRJMmwBnIAAZjtrHsj8DEGfLGBhVAHwkCZxIBhsKJY0abM4FkoNtQsJ/FJCUhCxAf8ZkZUmiLEC/8xJ0ipkXi9/+Yl0upA038qEgaEoS/4NKgEAJKAwIBAIBAH/80TEChUpen5Zm2gA/MfNqYmFh5hh+fyzGMnR9kWYodn30xMOQORC8CGwExi4n+JSBMxO/8ATxjCUDs/8TA8HMKyX//L5LuS5gaf/5cNJoZpm//SkMBhFFZNySACCrVb/80TECBR4bqBfzxgDvcMRzGkQYW0I6EhENJaodWfPXtdYhPo1uBQV4MN6CiugorgSbkFHZBR2IMdiCuigpsIJNhBT4QU+KDfFBfiivyO+Ed8I7//8f/RMQU1FMy4xMDD/80TECQAAA0gAAAAAqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqo="
)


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
            ["resource", "resource", "n. 资源；财力；人力", "/rɪˈzɔːs/", 0, 0, 15, ""],
            ["arm", "arm", "n. 手臂", "/ɑːm/", 0, 0, 31, "n. 扶手；臂状部件|v. 武装；提供装备"],
            ["father", "father", "n. 父亲；爸爸", "/ˈfɑːðə/", 0, 0, 31, ""],
            ["grandfather", "grandfather", "n. 祖父；外祖父", "/ˈɡrænfɑːðə/", 0, 0, 31, ""],
            ["grandmother", "grandmother", "n. 祖母；外祖母", "/ˈɡrænmʌðə/", 0, 0, 31, ""],
            ["mister", "mister", "n. 先生", "/ˈmɪstə/", 0, 0, 15, ""],
            ["find", "find", "v. 找到；发现", "/faʊnd/", 0, 0, 31, "v. 觉得；认为|n. 发现物"],
            ["lost", "lost", "adj. 迷路的；丢失的", "/lɒst/", 0, 0, 31, "adj. 困惑的|v. 丢失"],
            ["her", "her", "pron. 她（宾格）", "/hɜː/", 0, 0, 31, "det. 她的"],
            ["million", "million", "num. 一百万", "/ˈmɪljən/", 0, 0, 31, ""],
            ["quality", "quality", "n. 质量；品质", "/ˈkwɒləti/", 0, 0, 31, "n. 特质；品德|adj. 优质的"],
            ["hint", "hint", "n. 暗示；提示", "/hɪnt/", 0, 0, 15, "v. 暗示|n. 少许"],
            ["welcome", "welcome", "v. 欢迎；欣然接受", "/ˈwelkəm/", 0, 0, 31, "adj. 受欢迎的|n. 欢迎"],
            ["contact", "contact", "n. 联系；接触", "/ˈkɒntækt/", 0, 0, 31, "v. 联系；联络"],
            ["sigh", "sigh", "v. 叹气；叹息", "/saɪ/", 0, 0, 15, "n. 叹气；叹息"],
            ["harm", "harm", "n. 伤害；损害", "/hɑːm/", 0, 0, 15, "v. 伤害；损害"],
            ["atlantic", "Atlantic", "n. 大西洋", "/ətˈlæntɪk/", 0, 0, 15, "adj. 大西洋的"],
            ["graduate", "graduate", "n. 大学毕业生", "/ˈɡrædʒuət/", 0, 0, 15, "v. 毕业；获得学位"],
            ["base", "base", "n. 底部；基础", "/beɪs/", 0, 0, 15, "n. 基地|v. 以…为依据"],
            ["distance", "distance", "n. 距离；间距", "/ˈdɪstəns/", 0, 0, 31, "n. 疏远|v. 使疏远；撇清关系"],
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
    assert atlas_images.resolve_word_image(
        {"id": "dad", "hw": "dad", "senses": [{"pos": "n.", "zh": "爸爸"}]}, entry(None), idx
    )[0] == "father"
    assert atlas_images.resolve_word_image(
        {"id": "grandpa", "hw": "grandpa", "senses": [{"pos": "n.", "zh": "（外）祖父；爷爷；外公；姥爷"}]}, entry(None), idx
    )[0] == "grandfather"
    assert atlas_images.resolve_word_image(
        {"id": "grandma", "hw": "grandma", "senses": [{"pos": "n.", "zh": "（外）祖母；奶奶；外婆；姥姥"}]}, entry(None), idx
    )[0] == "grandmother"
    assert atlas_images.resolve_word_image(
        {"id": "mr", "hw": "Mr.", "kind": "abbr", "senses": [{"pos": "", "zh": "（用于男子的姓氏或姓名前）先生"}]}, entry(None), idx
    )[0] == "mister"

    # 实图核验后的同义与词性转类正例（arm 胳膊=手臂、contact/sigh/harm/Atlantic/graduate、jh find 跨行截断）
    assert atlas_images.resolve_word_image(
        {"id": "arm", "hw": "arm", "senses": [{"pos": "", "zh": "胳膊"}]}, entry("arm"), idx
    )[0] == "arm"
    assert atlas_images.resolve_word_image(
        {"id": "contact", "hw": "contact", "senses": [{"pos": "v.", "zh": "联系，联络"}]}, entry("contact"), idx
    )[0] == "contact"
    assert atlas_images.resolve_word_image(
        {"id": "sigh", "hw": "sigh", "senses": [{"pos": "n.", "zh": "叹气，叹息"}]}, entry("sigh"), idx
    )[0] == "sigh"
    assert atlas_images.resolve_word_image(
        {"id": "harm", "hw": "harm", "senses": [{"pos": "v.", "zh": "伤害，损害"}]}, entry("harm"), idx
    )[0] == "harm"
    assert atlas_images.resolve_word_image(
        {"id": "atlantic", "hw": "Atlantic", "senses": [{"pos": "adj.", "zh": "大西洋的"}]}, entry("atlantic"), idx
    )[0] == "atlantic"
    assert atlas_images.resolve_word_image(
        {"id": "graduate", "hw": "graduate", "senses": [{"pos": "v.", "zh": "毕业"}]}, entry("graduate"), idx
    )[0] == "graduate"
    assert atlas_images.resolve_word_image(
        {"id": "find", "hw": "find", "senses": [{"pos": "v.", "zh": "（过去式、过去分词"}]},
        entry("find"), idx, book_id="jh-pep-7a"
    )[0] == "find"

    # resource 实图为从水塘取水：外研高一教学资料义退回无图，其他教材自然资源义仍正常配图
    assert atlas_images.resolve_word_image(
        {"id": "resource", "hw": "resource", "senses": [{"pos": "n.", "zh": "资料，（教学）资源"}]},
        entry("resource"), idx, book_id="sh-wy-b1"
    )[0] is None
    assert atlas_images.resolve_word_image(
        {"id": "resource", "hw": "resource", "senses": [{"pos": "n.", "zh": "自然资源；水资源"}]},
        entry("resource"), idx, book_id="sh-pep-b2"
    )[0] == "resource"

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
        ({"id": "her", "hw": "her", "senses": [{"pos": "pron.", "zh": "她的"}]}, entry("her")),
        ({"id": "million", "hw": "million", "senses": [{"pos": "num.", "zh": "许多，无数"}]}, entry("million")),
        ({"id": "quality", "hw": "quality", "senses": [{"pos": "n.", "zh": "素质，品德"}]}, entry("quality")),
        ({"id": "hint", "hw": "hint", "senses": [{"pos": "n.", "zh": "有益的建议"}]}, entry("hint")),
        ({"id": "welcome", "hw": "welcome", "senses": [{"pos": "adj.", "zh": "受欢迎的"}]}, entry("welcome")),
        ({"id": "lost", "hw": "lost", "senses": []}, entry("lost")),
        ({"id": "base", "hw": "base", "senses": [{"pos": "v.", "zh": "以……为基础"}]}, entry("base")),
        ({"id": "distance", "hw": "distance", "senses": [{"pos": "v.", "zh": "使与……保持距离， 撇清和……的关系"}]}, entry("distance")),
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
    (index_path.parent / "IMAGES_COMMIT").write_text(atlas_images.ATLAS_IMAGE_COMMIT + "\n", encoding="utf-8")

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

    # 放入可解码合成测试音频后对 ps-test-3a 执行子集发布：保留真实音频，同时不得误删已发布的另一册 jh-test-7a 与其资源
    uk_audio = media_dir / "audio" / "uk" / "ruler.mp3"
    uk_audio.parent.mkdir(parents=True, exist_ok=True)
    uk_audio.write_bytes(_DECODABLE_TEST_MP3)
    cat_before = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))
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
    # 已存在的他书 jh-test-7a 及其图片均被保留，catalog.version 随内容变化自动刷新
    assert [b["id"] for s in pub_catalog["stages"] for e in s["editions"] for b in e["books"]] == ["ps-test-3a", "jh-test-7a"]
    assert (pub_dir / "data/books/jh-test-7a.json").is_file()
    assert "media/img/watch.webp" in manifest_audio
    assert pub_catalog["version"] != cat_before["version"]

    # 干净空目录子集发布：只含选中的 ps-test-3a
    clean_pub = tmp_path / "clean-publish"
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=clean_pub,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    clean_catalog = json.loads((clean_pub / "data/catalog.json").read_text(encoding="utf-8"))
    assert [b["id"] for s in clean_catalog["stages"] for e in s["editions"] for b in e["books"]] == ["ps-test-3a"]


def test_publish_version_refreshes_on_image_install_and_stays_idempotent(tmp_path):
    build_dir, index_path = _build_fixture(tmp_path)
    media_dir = tmp_path / "media"
    pub_dir = tmp_path / "publish"

    # 第一次：同一份 build，本地尚无任何图片
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    v_no_img = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))["version"]
    d_no_img = json.loads((pub_dir / "data/books/ps-test-3a.dict.json").read_text(encoding="utf-8"))
    assert d_no_img["ruler"]["m"] == 0

    # 第二次：同一份 build，仅装图后再发布 -> version 必须变化以刷新客户端按版本号缓存
    (media_dir / "img").mkdir(parents=True)
    (media_dir / "img/ruler.webp").write_bytes(_make_webp_bytes())
    (media_dir / "img/mother.webp").write_bytes(_make_webp_bytes())
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    v_with_img = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))["version"]
    d_with_img = json.loads((pub_dir / "data/books/ps-test-3a.dict.json").read_text(encoding="utf-8"))
    assert d_with_img["ruler"]["m"] == 1
    assert v_with_img != v_no_img

    # 第三次：无变化再次发布 -> version 与 manifest 完全幂等
    prev_m = tmp_path / "m2.json"
    prev_m.write_text((pub_dir / "manifest.json").read_text(encoding="utf-8"), encoding="utf-8")
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    v_repeat = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))["version"]
    assert v_repeat == v_with_img
    assert publish.changed(prev_m, pub_dir / "manifest.json") == []


def test_is_valid_audio_accepts_decodable_mp3_and_rejects_fake_or_html(tmp_path):
    good = tmp_path / "good.mp3"
    good.write_bytes(_DECODABLE_TEST_MP3)
    assert atlas_images.is_valid_audio(good) is True

    fake_id3 = tmp_path / "fake.mp3"
    fake_id3.write_bytes(b"ID3fake-mp3-audio")
    assert atlas_images.is_valid_audio(fake_id3) is False

    html = tmp_path / "err.mp3"
    html.write_text("<html>404 Not Found</html>", encoding="utf-8")
    assert atlas_images.is_valid_audio(html) is False

    empty = tmp_path / "empty.mp3"
    empty.write_bytes(b"")
    assert atlas_images.is_valid_audio(empty) is False


def test_publish_subset_preserves_existing_published_media_when_source_cache_empty(tmp_path):
    """R1 回归：源缓存为空时重发单册，已发布目录内有效图片/音频（独占与共享）绝不能丢失；损坏文件与错图仍不保留。"""
    build_dir, index_path = _build_fixture(tmp_path)
    media_dir = tmp_path / "media"
    (media_dir / "img").mkdir(parents=True)
    (media_dir / "audio/uk").mkdir(parents=True)
    webp = _make_webp_bytes()
    for aid in ("ruler", "mother", "orange", "green", "watch"):
        (media_dir / "img" / f"{aid}.webp").write_bytes(webp)
    (media_dir / "audio/uk/ruler.mp3").write_bytes(_DECODABLE_TEST_MP3)
    (media_dir / "audio/uk/orange.mp3").write_bytes(_DECODABLE_TEST_MP3)

    pub_dir = tmp_path / "publish"
    publish.main(
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    assert json.loads((pub_dir / "data/books/ps-test-3a.dict.json").read_text())["ruler"]["m"] == (1 | 2)

    # 源缓存完全不可用（空目录），仅重发 ps-test-3a：
    # 1) 独占有效图(ruler/mother)与音频(ruler.mp3)必须继续保留；
    # 2) 与 jh-test-7a 共享的 orange.mp3 在 ps-test-3a 仍保留音频位，且 orange(橙色) 仍绝不误配橙子图！
    empty_src = tmp_path / "empty-src"
    manifest_after = publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=empty_src,
        forge_media=empty_src,
        index_path=index_path,
    )
    ps_book = json.loads((pub_dir / "data/books/ps-test-3a.json").read_text())
    ps_dict = json.loads((pub_dir / "data/books/ps-test-3a.dict.json").read_text())
    assert ps_dict["ruler"]["m"] == (1 | 2)
    assert ps_dict["orange"]["m"] == 2  # 仅有共享音频，绝不回退错图
    assert ps_book["units"][1]["words"][0]["img"] == ""
    assert ps_book["units"][1]["words"][1]["img"] == "mother"
    assert "media/img/ruler.webp" in manifest_after
    assert "media/img/mother.webp" in manifest_after
    assert "media/audio/uk/ruler.mp3" in manifest_after

    # 单独只有 ps-test-3a 一册时，目标目录独占媒体重发同样不丢失
    solo_pub = tmp_path / "solo-publish"
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=solo_pub,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    solo_manifest = publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=solo_pub,
        atlas_media=empty_src,
        forge_media=empty_src,
        index_path=index_path,
    )
    assert "media/img/ruler.webp" in solo_manifest
    assert "media/audio/uk/ruler.mp3" in solo_manifest

    # 目标目录里的损坏文件不得保留
    (solo_pub / "media/img/ruler.webp").write_bytes(b"corrupt-webp")
    (solo_pub / "media/audio/uk/ruler.mp3").write_bytes(b"<html>corrupt-audio</html>")
    solo_corrupt = publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=solo_pub,
        atlas_media=empty_src,
        forge_media=empty_src,
        index_path=index_path,
    )
    assert "media/img/ruler.webp" not in solo_corrupt
    assert "media/audio/uk/ruler.mp3" not in solo_corrupt
    assert json.loads((solo_pub / "data/books/ps-test-3a.dict.json").read_text())["ruler"]["m"] == 0


def test_publish_subset_fails_closed_on_corrupt_or_missing_preserved_book(tmp_path):
    """R3 回归：未选中旧册缺 dict、缺 book、catalog 不符或 JSON 损坏时必须报错且目标目录字节零改动。"""
    import pytest

    build_dir, index_path = _build_fixture(tmp_path)
    media_dir = tmp_path / "media"
    (media_dir / "img").mkdir(parents=True)
    for aid in ("ruler", "mother", "orange", "green", "watch"):
        (media_dir / "img" / f"{aid}.webp").write_bytes(_make_webp_bytes())

    def snapshot_dir(root: Path) -> dict[str, bytes]:
        return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}

    def make_base_pub(name: str) -> Path:
        p = tmp_path / name
        publish.main(
            build_dir=build_dir, publish_dir=p, atlas_media=media_dir,
            forge_media=tmp_path / "no-forge", index_path=index_path,
        )
        return p

    # 1) 未选中旧册缺 dict.json
    p1 = make_base_pub("pub-missing-dict")
    (p1 / "data/books/jh-test-7a.dict.json").unlink()
    before1 = snapshot_dir(p1)
    with pytest.raises(ValueError, match="jh-test-7a"):
        publish.main(book_ids=["ps-test-3a"], build_dir=build_dir, publish_dir=p1,
                     atlas_media=media_dir, forge_media=tmp_path / "no-forge", index_path=index_path)
    assert snapshot_dir(p1) == before1

    # 2) 未选中旧册缺 book.json
    p2 = make_base_pub("pub-missing-book")
    (p2 / "data/books/jh-test-7a.json").unlink()
    before2 = snapshot_dir(p2)
    with pytest.raises(ValueError, match="jh-test-7a"):
        publish.main(book_ids=["ps-test-3a"], build_dir=build_dir, publish_dir=p2,
                     atlas_media=media_dir, forge_media=tmp_path / "no-forge", index_path=index_path)
    assert snapshot_dir(p2) == before2

    # 3) catalog 与磁盘孤立文件不符
    p3 = make_base_pub("pub-orphan-file")
    (p3 / "data/books/orphan-book.json").write_text("{}", encoding="utf-8")
    before3 = snapshot_dir(p3)
    with pytest.raises(ValueError, match="orphan-book"):
        publish.main(book_ids=["ps-test-3a"], build_dir=build_dir, publish_dir=p3,
                     atlas_media=media_dir, forge_media=tmp_path / "no-forge", index_path=index_path)
    assert snapshot_dir(p3) == before3

    # 4) 未选中旧册 JSON 损坏
    p4 = make_base_pub("pub-bad-json")
    (p4 / "data/books/jh-test-7a.dict.json").write_text("{corrupt", encoding="utf-8")
    before4 = snapshot_dir(p4)
    with pytest.raises(ValueError, match="jh-test-7a"):
        publish.main(book_ids=["ps-test-3a"], build_dir=build_dir, publish_dir=p4,
                     atlas_media=media_dir, forge_media=tmp_path / "no-forge", index_path=index_path)
    assert snapshot_dir(p4) == before4


def test_image_index_missing_corrupt_or_wrong_commit_never_falls_back_to_unverified_aid(tmp_path):
    """索引缺失、损坏或版本标记不符时，词光条目不得未经词义核验回退 aid（如 bear 错图），但保留合法无图与 gen 路径。"""
    bear_word = {"id": "bear", "hw": "bear", "senses": [{"pos": "", "zh": "熊"}]}
    bear_entry = {"id": "bear", "w": "bear", "src": "atlas", "aid": "bear", "m": 15}
    gen_entry = {"id": "crayon", "w": "crayon", "src": "gen", "aid": "tw-crayon", "m": 1}

    # 空索引绝不放行 bear，但保留 gen 合法路径
    assert atlas_images.resolve_word_image(bear_word, bear_entry, {})[0] is None
    assert atlas_images.resolve_word_image({"id": "crayon", "hw": "crayon", "senses": []}, gen_entry, {})[0] == "tw-crayon"

    # 损坏 JSON 索引返回空
    bad_idx = tmp_path / "bad" / "atlas-images-index.json"
    bad_idx.parent.mkdir(parents=True)
    bad_idx.write_text("{broken", encoding="utf-8")
    assert atlas_images.load_image_index(bad_idx) == {}

    # 缺少版本标记文件 IMAGES_COMMIT 时拒绝加载，避免误用未核对版本的索引
    no_marker_dir = tmp_path / "no-marker"
    no_marker_dir.mkdir(parents=True)
    no_marker_idx = no_marker_dir / "atlas-images-index.json"
    no_marker_idx.write_text(json.dumps(_sample_index()), encoding="utf-8")
    assert atlas_images.load_image_index(no_marker_idx) == {}

    # 版本标记不符（旧 commit）拒绝加载，且 ensure_image_index 自动重新拉取固定版本
    stale_dir = tmp_path / "stale"
    stale_dir.mkdir(parents=True)
    stale_idx = stale_dir / "atlas-images-index.json"
    stale_idx.write_text(json.dumps(_sample_index()), encoding="utf-8")
    (stale_dir / "IMAGES_COMMIT").write_text("0f1bae41fe5428f0f44781e60282525407b5ae46\n", encoding="utf-8")
    assert atlas_images.load_image_index(stale_idx) == {}

    base = atlas_images.ATLAS_IMAGE_RAW
    session = _FakeSession({
        base + "public/atlas/index.json": (200, json.dumps(_sample_index()).encode("utf-8")),
        base + "CONTENT_LICENSE.md": (200, b"Word Atlas contributors - CC BY 4.0\n"),
    })
    reloaded = atlas_images.ensure_image_index(index_path=stale_idx, session=session)
    assert "ruler" in reloaded
    assert (stale_dir / "IMAGES_COMMIT").read_text(encoding="utf-8").strip() == atlas_images.ATLAS_IMAGE_COMMIT
    assert len(session.calls) == 2


def test_legacy_vendor_media_prepares_pinned_image_index_and_preserves_images_with_audio(tmp_path, monkeypatch):
    """旧全量 vendor --media 路径同时准备固定版插画索引，确保后续 publish 保留合法图与音频且不误配错义词。"""
    build_dir, _ = _build_fixture(tmp_path)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    enriched = {
        "ruler": {"id": "ruler", "w": "ruler", "src": "atlas", "aid": "ruler", "m": 31},
        "orange": {"id": "orange", "w": "orange", "src": "atlas", "aid": "orange", "m": 31},
    }
    (out_dir / "enriched.json").write_text(json.dumps(enriched), encoding="utf-8")

    vendor_root = tmp_path / "vendor_legacy"
    wa_dir = vendor_root / "word-atlas"
    monkeypatch.setattr(vendor, "VENDOR", vendor_root)
    monkeypatch.setattr(vendor, "OUT", out_dir)
    monkeypatch.setattr(atlas_images, "ATLAS_IMAGES_INDEX", wa_dir / "atlas-images-index.json")

    webp = _make_webp_bytes()
    idx_bytes = json.dumps(_sample_index()).encode("utf-8")
    routes = {
        vendor.ATLAS_RAW + "data/word-atlas.json": (200, b"[]"),
        vendor.ATLAS_RAW + "public/atlas/index.json": (200, idx_bytes),
        vendor.ATLAS_RAW + "LICENSE": (200, b"MIT"),
        vendor.ATLAS_IMAGE_RAW + "public/atlas/index.json": (200, idx_bytes),
        vendor.ATLAS_IMAGE_RAW + "CONTENT_LICENSE.md": (200, b"Word Atlas contributors - CC BY 4.0\n"),
        vendor.ECDICT_RAW + "ecdict.csv": (200, b"word,phonetic,definition,translation,pos,collins,oxford,tag,bnc,frq,exchange,detail,audio\n"),
        vendor.ECDICT_RAW + "lemma.en.txt": (200, b""),
        vendor.ECDICT_RAW + "LICENSE": (200, b"MIT"),
    }
    for aid in ("ruler", "orange"):
        routes[vendor.ATLAS_IMAGE_RAW + f"public/atlas/img/{aid}.webp"] = (200, webp)
        routes[vendor.ATLAS_IMAGE_RAW + f"public/atlas/thumb/{aid}.webp"] = (200, webp)
        routes[vendor.ATLAS_RAW + f"public/atlas/audio/uk/{aid}.mp3"] = (200, _DECODABLE_TEST_MP3)
        routes[vendor.ATLAS_RAW + f"public/atlas/audio/us/{aid}.mp3"] = (200, _DECODABLE_TEST_MP3)
        routes[vendor.ATLAS_RAW + f"public/atlas/audio/ex/{aid}.mp3"] = (200, _DECODABLE_TEST_MP3)

    fake_sess = _FakeSession(routes)
    monkeypatch.setattr(vendor.requests, "Session", lambda: fake_sess)

    vendor.main(media=True)
    assert (wa_dir / "atlas-images-index.json").is_file()
    assert (wa_dir / "IMAGES_COMMIT").read_text(encoding="utf-8").strip() == atlas_images.ATLAS_IMAGE_COMMIT

    pub_dir = tmp_path / "pub_legacy"
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=wa_dir / "media",
        forge_media=tmp_path / "no-forge",
        index_path=wa_dir / "atlas-images-index.json",
    )
    ps_dict = json.loads((pub_dir / "data/books/ps-test-3a.dict.json").read_text(encoding="utf-8"))
    # ruler 保留插画 + 三轨可解码测试音频；orange(橙色) 抑制错图但保留音频
    assert ps_dict["ruler"]["m"] == (1 | 2 | 4 | 8)
    assert ps_dict["orange"]["m"] == (2 | 4 | 8)


def test_publish_with_legacy_images_but_missing_index_warns_and_protects_existing_published_images(tmp_path, capsys):
    """本地有旧图但缺固定索引时：首次发布保守无图并明确提示 --images 迁移命令；覆盖已有有图发布目录时 fail closed 不清空既有正确配图。"""
    import pytest

    build_dir, index_path = _build_fixture(tmp_path)
    media_dir = tmp_path / "media"
    (media_dir / "img").mkdir(parents=True)
    (media_dir / "audio/uk").mkdir(parents=True)
    (media_dir / "img/ruler.webp").write_bytes(_make_webp_bytes())
    (media_dir / "img/mother.webp").write_bytes(_make_webp_bytes())
    (media_dir / "audio/uk/ruler.mp3").write_bytes(_DECODABLE_TEST_MP3)

    missing_idx = tmp_path / "no-index" / "atlas-images-index.json"

    # 1) 首次发布（目标目录为空）且本地已有旧图但缺固定索引：严格不配未验证图，保留音频，并输出明确迁移提示
    fresh_pub = tmp_path / "fresh-pub"
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=fresh_pub,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=missing_idx,
    )
    out_text = capsys.readouterr().out
    assert "vendor --images" in out_text
    fresh_dict = json.loads((fresh_pub / "data/books/ps-test-3a.dict.json").read_text(encoding="utf-8"))
    assert fresh_dict["ruler"]["m"] == 2  # 仅音频，不回退未校验图片

    # 2) 纯无媒体离线模式（既无索引也无本地图片）：正常无图成功，不报错也不误报迁移警告
    offline_pub = tmp_path / "offline-pub"
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=offline_pub,
        atlas_media=tmp_path / "empty-media",
        forge_media=tmp_path / "no-forge",
        index_path=missing_idx,
    )
    offline_out = capsys.readouterr().out
    assert "vendor --images" not in offline_out
    assert json.loads((offline_pub / "data/books/ps-test-3a.dict.json").read_text(encoding="utf-8"))["ruler"]["m"] == 0

    # 3) 目标目录已存在合法已发布配图，但本次缺失有效固定索引：必须 fail closed 报错并保留原目录字节完全不变
    existing_pub = tmp_path / "existing-pub"
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=build_dir,
        publish_dir=existing_pub,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    before = {str(p.relative_to(existing_pub)): p.read_bytes() for p in sorted(existing_pub.rglob("*")) if p.is_file()}
    with pytest.raises(ValueError, match="vendor --images"):
        publish.main(
            book_ids=["ps-test-3a"],
            build_dir=build_dir,
            publish_dir=existing_pub,
            atlas_media=media_dir,
            forge_media=tmp_path / "no-forge",
            index_path=missing_idx,
        )
    after = {str(p.relative_to(existing_pub)): p.read_bytes() for p in sorted(existing_pub.rglob("*")) if p.is_file()}
    assert after == before


def test_subset_publish_preserves_unselected_book_catalog_metadata(tmp_path):
    """新 build 同时更新 A 与 B 但仅重发 A 时，B 的目录字数、单元数、书名与分组必须保留旧出版物元数据，不得串用新 build 元数据。"""
    import shutil

    build_dir, index_path = _build_fixture(tmp_path)
    media_dir = tmp_path / "media"
    (media_dir / "img").mkdir(parents=True)
    for aid in ("ruler", "mother", "orange", "watch"):
        (media_dir / "img" / f"{aid}.webp").write_bytes(_make_webp_bytes())

    pub_dir = tmp_path / "publish"
    # 1) 初次全量发布 A(ps-test-3a) 与 B(jh-test-7a)
    publish.main(
        build_dir=build_dir,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    init_cat = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))
    init_b_book = json.loads((pub_dir / "data/books/jh-test-7a.json").read_text(encoding="utf-8"))
    init_b_words = sum(len(u["words"]) for u in init_b_book["units"])

    # 2) 新 build 同时改动 A 与 B（B 的词数、单元数、书名、分版与学段名均变化）
    new_build = tmp_path / "build_v2"
    shutil.copytree(build_dir, new_build)
    a_v2 = json.loads((new_build / "books/ps-test-3a.json").read_text(encoding="utf-8"))
    a_v2["units"][0]["words"].append({"id": "arm", "hw": "arm", "senses": [{"pos": "n.", "zh": "胳膊"}]})
    (new_build / "books/ps-test-3a.json").write_text(json.dumps(a_v2, ensure_ascii=False), encoding="utf-8")
    a_dict_v2 = json.loads((new_build / "books/ps-test-3a.dict.json").read_text(encoding="utf-8"))
    a_dict_v2["arm"] = {"id": "arm", "w": "arm", "src": "atlas", "aid": "arm", "m": 1, "senses": []}
    (new_build / "books/ps-test-3a.dict.json").write_text(json.dumps(a_dict_v2, ensure_ascii=False), encoding="utf-8")

    b_v2 = json.loads((new_build / "books/jh-test-7a.json").read_text(encoding="utf-8"))
    b_v2["units"].append({"name": "Unit 99", "words": [{"id": "new_b", "hw": "newb", "senses": [{"pos": "n.", "zh": "新词"}]}]})
    (new_build / "books/jh-test-7a.json").write_text(json.dumps(b_v2, ensure_ascii=False), encoding="utf-8")

    cat_v2 = json.loads((new_build / "catalog.json").read_text(encoding="utf-8"))
    cat_v2["version"] = "202604200000"
    cat_v2["stages"][0]["editions"][0]["books"][0].update({"title": "三年级上册·新版", "words": 5, "units": 2})
    cat_v2["stages"][1]["name"] = "初中·新学段名"
    cat_v2["stages"][1]["editions"][0]["code"] = "wy"
    cat_v2["stages"][1]["editions"][0]["name"] = "外研版"
    cat_v2["stages"][1]["editions"][0]["books"][0].update({"title": "七年级上册·新版", "words": 99, "units": 9})
    (new_build / "catalog.json").write_text(json.dumps(cat_v2, ensure_ascii=False), encoding="utf-8")

    # 3) 仅子集重发 A(ps-test-3a)
    publish.main(
        book_ids=["ps-test-3a"],
        build_dir=new_build,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    after_cat = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))
    after_a_book = json.loads((pub_dir / "data/books/ps-test-3a.json").read_text(encoding="utf-8"))
    after_b_book = json.loads((pub_dir / "data/books/jh-test-7a.json").read_text(encoding="utf-8"))

    # A 使用新 build 元数据与新正文
    assert [s["code"] for s in after_cat["stages"]] == ["ps", "jh"]
    a_meta = after_cat["stages"][0]["editions"][0]["books"][0]
    assert a_meta["id"] == "ps-test-3a"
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
        book_ids=["ps-test-3a"],
        build_dir=new_build,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    assert (pub_dir / "manifest.json").read_bytes() == m1

    # 5) 反向子集重发：仅重发 B（靠后学段 jh），保留 A（靠前学段 ps），学段顺序仍保持 ps 在 jh 之前
    b_dict_v2 = json.loads((new_build / "books/jh-test-7a.dict.json").read_text(encoding="utf-8"))
    b_dict_v2["new_b"] = {"id": "new_b", "w": "newb", "src": "ecdict", "m": 0, "senses": []}
    (new_build / "books/jh-test-7a.dict.json").write_text(json.dumps(b_dict_v2, ensure_ascii=False), encoding="utf-8")
    publish.main(
        book_ids=["jh-test-7a"],
        build_dir=new_build,
        publish_dir=pub_dir,
        atlas_media=media_dir,
        forge_media=tmp_path / "no-forge",
        index_path=index_path,
    )
    rev_cat = json.loads((pub_dir / "data/catalog.json").read_text(encoding="utf-8"))
    assert [s["code"] for s in rev_cat["stages"]] == ["ps", "jh"]
    assert rev_cat["stages"][0]["editions"][0]["books"][0]["title"] == "三年级上册·新版"
    assert rev_cat["stages"][1]["editions"][0]["code"] == "wy"
    assert rev_cat["stages"][1]["editions"][0]["books"][0]["words"] == 99

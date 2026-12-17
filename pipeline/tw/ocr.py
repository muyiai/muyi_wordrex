"""扫描版教材的 OCR：没有文字层的书，把书后几十页渲染成图片，用 macOS Vision（tools/ocr）识别，
结果缓存到 out/ocr/<bookId>.json。extract 读到缓存时，用识别出的行代替 PDF 文字层，后面的规则照常用。

Vision 把同一行的英文和中文识别成两段（family | 家庭），这里按「同一水平带、水平间距不大」合成一行；
双栏页两栏之间的间距大，不会被合到一起。
"""
import json
import os
import platform
import re
import statistics
import subprocess
import tempfile
from pathlib import Path

import fitz

from .paths import OCR_DIR, OUT, PDF_DIR, PIPELINE

TOOL = PIPELINE / "tools" / "ocr"


def resolve_tool() -> Path:
    """选择与当前 CPU 架构匹配的 Vision OCR 可执行文件，绝不覆盖受控 arm64 tools/ocr。"""
    env_tool = os.environ.get("WORDREX_OCR_TOOL")
    if env_tool:
        return Path(env_tool)
    arch = platform.machine()
    if arch != "arm64":
        alt = OUT / "tools" / f"ocr-{arch}"
        if alt.is_file() and os.access(alt, os.X_OK):
            return alt
    return TOOL
DPI = 300
BACK_PAGES = 40  # 书后单词表一般在最后 10~25 页
BATCH = 20
ROW_GAP = 0.12  # 同一行两段之间的最大水平间距（页宽的比例）
REF_GAP = 0.40  # 单元号可以离得更远
# 单元标题里的数字常被认成字母：Unit s -> Unit 5，Unitg -> Unit 9
HEADING_DIGIT = str.maketrans({"s": "5", "S": "5", "l": "1", "I": "1", "o": "0", "O": "0", "z": "2", "Z": "2", "了": "3", "&": "8", "g": "9", "G": "9"})
REF_RE = re.compile(r"^[Uu]\d{1,2}$")  # 沪教小学总表的单元号 U3/u3：接在词条行末尾
# 扫描版分栏页码引用（p.1、P.I、P.l、P.G、p.s、P5、PS、P-4、P.？等），绝不与右栏新词条合并
OCR_PAGE_REF_RE = re.compile(r"^[pP][.:-]?\s*(?:\d{1,3}|[IlGsS5？?]{1,2}|gl|la|so)$", re.I)
HEADING_RE = re.compile(r"^(Unit|Module|Lesson)[ .]*([sSlIoOzZ了&gG\d]{1,2})[-—:：·.]*$", re.I)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
# 字体 ToUnicode CMap 损坏时会把中文映射到希伯来/阿拉伯/天城/古吉拉特/藏/埃塞俄比亚/汉字扩展A 等区段
GARBLED_CMAP_RE = re.compile(r"[\u0500-\u1fff\u2c00-\u2fff\u3400-\u4dbfǗ]")
STRUCTURAL_RE = re.compile(
    r"^(Unit|Module|Lesson|Project|Recycle|Starter|Welcome|Vocabulary|Word ?List|Words)\b", re.I
)


def _x_overlaps(a, b, med_h):
    """实质性水平重叠：排除相邻栏、同行相邻框及极小边缘轻擦。"""
    ov = min(a[2], b[2]) - max(a[0], b[0])
    min_w = min(a[2] - a[0], b[2] - b[0])
    return ov > 0 and ov >= min(min_w * 0.2, med_h * 0.5)


def is_tall_noise(o, others, med_h):
    """仅过滤有充分几何/上下文证据的超高 OCR 噪声（低置信度大水印、竖向误识长条、横向实质重叠且跨多行框），
    保护正常的大字号横向标题与独立正文行（含双栏相邻高框、同行多框与边缘轻擦）。"""
    bbox = o["bbox"]
    x1, y1, x2, y2 = bbox
    w, h = x2 - x1, y2 - y1
    if h <= med_h * 3.5:
        return False
    text = o["text"].strip()
    if h <= w and (HEADING_RE.match(text) or STRUCTURAL_RE.match(text)):
        return False
    if o.get("conf", 1.0) < 0.5 or (h > w * 2 and len(text) > 1):
        return True
    normal_ys = sorted(
        center(t) for t in others
        if t is not o
        and (t["bbox"][3] - t["bbox"][1]) <= med_h * 2.5
        and y1 <= center(t) <= y2
        and _x_overlaps(bbox, t["bbox"], med_h)
    )
    if not normal_ys:
        return False
    rows = 1 + sum(1 for a, b in zip(normal_ys, normal_ys[1:]) if b - a > med_h * 0.6)
    return rows >= 2


def pages_to_ocr(doc):
    """书后 BACK_PAGES 页里没有文字层的页。整本扫描的书就是全部；有文字层的书里偶尔也有一页是图片
    （外研初中七上的预备篇词表第 4 页）。"""
    return [i for i in range(max(0, len(doc) - BACK_PAGES), len(doc)) if len(doc[i].get_text().strip()) < 20]


def cache_path(book_id):
    return OCR_DIR / f"{book_id}.json"


def run_book(book_id):
    """识别一本书后面没有文字层的页，缓存每页的识别行（坐标换算成 PDF 的点）。已有缓存就跳过。"""
    out = cache_path(book_id)
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    doc = fitz.open(PDF_DIR / f"{book_id}.pdf")
    pages = pages_to_ocr(doc)
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        images = {}
        for i in pages:
            path = Path(tmp) / f"{i}.png"
            doc[i].get_pixmap(dpi=DPI, colorspace=fitz.csGRAY).save(path)
            images[str(path)] = i
        paths = list(images)
        for k in range(0, len(paths), BATCH):
            proc = subprocess.run([str(resolve_tool()), *paths[k:k + BATCH]], capture_output=True, text=True, check=True)
            for line in proc.stdout.splitlines():
                r = json.loads(line)
                scale = 72 / DPI
                result[images[r["image"]]] = [
                    {"text": l["text"], "conf": l["conf"],
                     "bbox": [l["x"] * scale, l["y"] * scale, (l["x"] + l["w"]) * scale, (l["y"] + l["h"]) * scale]}
                    for l in r.get("lines", [])
                ]
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return {str(k): v for k, v in result.items()}


def cjk_cache_path(book_id):
    return OCR_DIR / f"{book_id}-cjk.json"


def page_needs_cjk_overlay(page):
    """有文字层但中文释义因字体 CMap 损坏（如沪教初中/高中）或中文为内嵌小图（如译林初中）无法直接读出的页。"""
    txt = page.get_text("text")
    if len(txt.strip()) < 20:
        return False
    if len(GARBLED_CMAP_RE.findall(txt)) >= 10:
        return True
    return len(CJK_RE.findall(txt)) < 15 and len(page.get_images()) >= 20


def load_cjk_overlay(book_id):
    """{页号: [识别行]}，用于文字层缺字/乱码页叠加真实印刷中文释义。"""
    path = cjk_cache_path(book_id)
    if not path.exists():
        return {}
    return {int(k): v for k, v in json.loads(path.read_text(encoding="utf-8")).items()}


def run_cjk_overlay(book_id, page_indices=None):
    """对存在中文 CMap 损坏或图片中文释义的文字层页执行 Vision OCR 并缓存到 out/ocr/<bookId>-cjk.json。"""
    doc = fitz.open(PDF_DIR / f"{book_id}.pdf")
    if page_indices is None:
        start = max(0, len(doc) // 2)
        page_indices = [i for i in range(start, len(doc)) if page_needs_cjk_overlay(doc[i])]
    if not page_indices:
        doc.close()
        return {}
    existing = load_cjk_overlay(book_id)
    missing = [i for i in page_indices if i not in existing]
    if not missing:
        doc.close()
        return existing
    result = {str(k): v for k, v in existing.items()}
    dpi = 250
    with tempfile.TemporaryDirectory() as tmp:
        images = {}
        for i in missing:
            path = Path(tmp) / f"{i}.png"
            doc[i].get_pixmap(dpi=dpi, colorspace=fitz.csGRAY).save(path)
            images[str(path)] = i
        paths = list(images)
        for k in range(0, len(paths), BATCH):
            proc = subprocess.run([str(resolve_tool()), *paths[k:k + BATCH]], capture_output=True, text=True, check=True)
            for line in proc.stdout.splitlines():
                r = json.loads(line)
                scale = 72 / dpi
                result[str(images[r["image"]])] = [
                    {"text": l["text"], "conf": l["conf"],
                     "bbox": [l["x"] * scale, l["y"] * scale, (l["x"] + l["w"]) * scale, (l["y"] + l["h"]) * scale]}
                    for l in r.get("lines", [])
                ]
    doc.close()
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    cjk_cache_path(book_id).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return {int(k): v for k, v in result.items()}


def load(book_id):
    """{页号: [识别行]}，没有缓存时返回空 dict。"""
    path = cache_path(book_id)
    if not path.exists():
        return {}
    return {int(k): v for k, v in json.loads(path.read_text(encoding="utf-8")).items()}


def page_lines(observations, page_width):
    """识别行 -> 与 PDF 文字层同样结构的行（span 列表）。

    先按垂直方向分成水平带（同一视觉行），带内从左到右，再在这些地方断开成几行：
    间距太大（双栏的两栏之间）；或者一段英文接在中文/页码后面（右栏的下一个词条）。
    单元号 U3 离词条远（沪教小学），而且常常比词条高一两个点，单独放宽。
    """
    if len(observations) >= 10:
        med_h = statistics.median(o["bbox"][3] - o["bbox"][1] for o in observations)
        observations = [o for o in observations if not is_tall_noise(o, observations, med_h)]
    # 仅在带 p.N 页码栏的页面（如人教初中扫描版）过滤右侧页码栏里的独立页码误识（P.I、P.l、P.G、p.s、PS、P5、P-4、P.？）
    has_p_refs = sum(1 for o in observations if re.fullmatch(r"[pP]\.\s*\d{1,3}", o["text"].strip())) >= 3
    if has_p_refs:
        observations = [
            o for o in observations
            if not (o["bbox"][0] > page_width * 0.35 and OCR_PAGE_REF_RE.fullmatch(o["text"].strip()))
        ]
    # 双栏专名表偶见 Vision 把左右两栏同行合并为一个超宽框（如 WWF 世界自然基金会（...） Bill Bryson 比尔·布赖森），按中线拆分
    split_obs = []
    for o in observations:
        x0, y0, x1, y1 = o["bbox"]
        t = o["text"].strip()
        if x0 < page_width * 0.35 and x1 > page_width * 0.55:
            m_two = re.match(r"^(.+?[）)])\s+([A-Z][A-Za-z.' -]{2,}\s+[\u4e00-\u9fff].*)$", t)
            if m_two:
                # 按前缀视觉宽度比例定位右栏起点，避免右栏首词被蓝字检测判成缩进黑字
                frac = m_two.start(2) / max(1, len(t))
                split_x = max(x0 + 40.0, x0 + (x1 - x0) * frac)
                split_obs.append({**o, "text": m_two.group(1), "bbox": [x0, y0, split_x - 4.0, y1]})
                split_obs.append({**o, "text": m_two.group(2), "bbox": [split_x, y0, x1, y1]})
                continue
        # 双栏中缝处偶见左栏页码与右栏词条/标题被 Vision 合并（如北师大初中「20 Unit 3」「13 tape /tep/ n. 磁带」「70 Places and Names」）
        if page_width * 0.40 <= x0 <= page_width * 0.495:
            m_num = re.match(r"^(\d{1,3})\s+([A-Za-z*].+)$", t)
            if m_num and (
                re.search(r"[\u4e00-\u9fff]|/", m_num.group(2))
                or re.match(r"^(?:(?:Unit|Lesson)\s*\d+|Places(?:\s+and\s+Names)?|[A-Z])$", m_num.group(2), re.I)
            ):
                split_x = max(x0 + 18.0, page_width * 0.495)
                split_obs.append({**o, "text": m_num.group(1), "bbox": [x0, y0, min(x1, split_x - 2.0), y1]})
                split_obs.append({**o, "text": m_num.group(2), "bbox": [split_x, y0, max(x1, split_x + 20.0), y1]})
                continue
        split_obs.append(o)
    observations = split_obs
    bands = []
    for o in sorted(observations, key=center):
        if bands and bands[-1][0]["bbox"][1] <= center(o) <= bands[-1][0]["bbox"][3]:
            bands[-1].append(o)
        else:
            bands.append([o])
    rows = []
    for band in bands:
        row = []
        for o in sorted(band, key=lambda o: o["bbox"][0]):
            text = o["text"].strip()
            if re.fullmatch(r"€\d+", text):
                text = "e" + text[1:]  # 扫描版 €99 -> e99 -> egg（必须在分栏/新词条判断前还原）
            elif re.match(r"^0\.[A-Z]", text):
                text = "O. " + text[2:]  # 扫描版 0.Henry -> O. Henry
            gap = o["bbox"][0] - row[-1]["bbox"][2] if row else 0
            is_ref = bool(REF_RE.match(text))
            row_has_cjk = any(re.search(r"[\u4e00-\u9fff]", r["text"]) for r in row)
            crosses_mid = bool(row) and row[0]["bbox"][0] < page_width * 0.45 and o["bbox"][0] > page_width * 0.475
            is_en_start = re.match(r"[A-Za-z*]", text) is not None or re.match(r"90\s+[a-z]", text) is not None
            # 双栏页绝不把左栏词条与右栏英文词条/单元标题，或左栏中文与右栏中文并到同一行
            crosses_col_en = (
                bool(row)
                and row[-1]["bbox"][2] < page_width * 0.475
                and o["bbox"][0] > page_width * 0.475
                and gap > page_width * 0.045
                and not is_ref
                and is_en_start
            )
            crosses_col_cjk = (
                crosses_mid
                and row_has_cjk
                and gap > page_width * 0.045
                and not is_ref
            )
            is_cjk_gloss = (
                bool(row)
                and not crosses_mid
                and not row_has_cjk
                and re.match(r"[\u4e00-\u9fff（(]", text) is not None
                and not any(HEADING_RE.match(r["text"].strip()) for r in row)
            )
            max_gap = REF_GAP if is_ref else (0.32 if is_cjk_gloss else ROW_GAP)
            too_far = gap > page_width * max_gap
            after_num = (bool(row) and bool(re.fullmatch(r"\d{1,3}", row[-1]["text"].strip()))
                         and gap > page_width * 0.05)
            after_page_ref = (
                bool(row)
                and row[-1]["bbox"][0] > page_width * 0.35
                and bool(OCR_PAGE_REF_RE.fullmatch(row[-1]["text"].strip()))
            )
            new_entry = (is_en_start and not is_ref
                         and any(re.search(r"[\u4e00-\u9fff]|[\d）)]\s*$", r["text"]) for r in row))
            if row and (crosses_col_en or crosses_col_cjk or too_far or after_num or after_page_ref or new_entry):
                rows.append(row)
                row = []
            row.append(o)
        rows.append(row)
    lines = []
    for row in sorted(rows, key=lambda r: (center(r[0]), r[0]["bbox"][0])):
        spans = []
        for o in row:
            text = o["text"].strip()
            raw_heading = ""
            m = HEADING_RE.match(text)
            if m:
                raw_heading = text
                text = f"{m.group(1).capitalize()} {m.group(2).translate(HEADING_DIGIT)}"
            elif re.fullmatch(r"€\d+", text):
                text = "e" + text[1:]  # 扫描版 €99 -> e99 -> egg
            elif re.match(r"^0\.[A-Z]", text):
                text = "O. " + text[2:]  # 扫描版 0.Henry -> O. Henry
            span = {"text": text + " ", "font": "OCR", "flags": 0, "size": o["bbox"][3] - o["bbox"][1],
                    "bbox": tuple(o["bbox"])}
            if raw_heading:
                span["raw_heading"] = raw_heading
            spans.append(span)
        lines.append(spans)
    return lines


def center(o):
    return (o["bbox"][1] + o["bbox"][3]) / 2


def main(ids=None):
    books = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    if ids:
        books = [b for b in books if b["id"] in ids]
    for b in books:
        pdf = PDF_DIR / f"{b['id']}.pdf"
        if not pdf.exists() or cache_path(b["id"]).exists():
            continue
        if not pages_to_ocr(fitz.open(pdf)):
            continue
        pages = run_book(b["id"])
        print(f"ocr: {b['id']} {len(pages)} 页 {sum(len(v) for v in pages.values())} 行")

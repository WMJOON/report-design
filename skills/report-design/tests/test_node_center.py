#!/usr/bin/env python3
"""Architecture node names without a subtitle sit on the box's optical centre (v0.9.7).

Run: `.venv/bin/python tests/test_node_center.py`. For A4, A4 landscape and 16:9 at label 100/85/70%:
- the SVG is rasterised the way the renderer embeds it (svglib -> PDF -> pdftoppm, 144 dpi) and the ink centre of
  each subtitle-less name is within 1px of its box centre
- boxes of the same height put their names on one baseline
- nodes with a subtitle keep the old placement (baseline 7pt + title size below the box top)
- v0.9.11: in a row that has a subtitled node, every name takes that baseline; centring is for subtitle-less rows
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from reportlab.graphics import renderPDF

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import render_md as rm  # noqa: E402
import svg_diagrams as sd  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

DPI = 144
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


tokens, _ = load_design_system("slide", "editorial")
rm.register_fonts(tokens, Path.home() / "Library" / "Fonts")
PAL = dict(tokens["diagram_palette"], viz=tokens.get("viz_palette", {}), concepts=None)

NO_SUB = """eyebrow: 가상 상담 구조
- group 고객 채널 | 2
- group 상담 처리 | 3 *
- group 외부 연동 | 4
- 고객 | 1,1
- 앱 | 2,1
- 웹 채팅 | 2,2
- 전화 | 2,3
- 상담 배정 | 3,1 *
- 자동 응답 | 3,2
- 상담사 | 3,3
- 주문 API | 4,1
- 배송 추적기 | 4,2
- 고객 > 앱 | 접속
- 앱 > 상담 배정 | 문의
- 웹 채팅 > 자동 응답 | 질문
- 상담 배정 > 주문 API | 조회
"""
MIXED = """eyebrow: 가상 혼합
- 고객 | 1,1
- 상담 서버 | 배정과 응답 | 2,1
- 이력 | 2,2
- 고객 > 상담 서버 | 문의
"""


def nodes(svg_text, title_size):
    """(rect, text_y, text) for every node title: bold text of the title size inside a white node rect."""
    rects = [tuple(float(v) for v in m.groups()) for m in re.finditer(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"[^>]*fill="#FFFFFF"', svg_text)]
    out = []
    for m in re.finditer(r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)"[^>]*font-weight="bold"[^>]*>([^<]+)</text>',
                         svg_text):
        x, y, fs, t = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
        if abs(fs - title_size) > 0.011:
            continue
        box = [r for r in rects if r[0] <= x <= r[0] + r[2] and r[1] <= y <= r[1] + r[3]]
        if box:
            out.append((min(box, key=lambda r: r[2] * r[3]), y, t))
    return out


def raster(svg_text):
    d = Path(tempfile.mkdtemp())
    (d / "f.svg").write_text(svg_text, encoding="utf-8")
    drawing = rm._load_svg_drawing(d / "f.svg")
    renderPDF.drawToFile(drawing, str(d / "f.pdf"))
    subprocess.run(["pdftoppm", "-png", "-r", str(DPI), "-singlefile", str(d / "f.pdf"), str(d / "f")], check=True)
    svg_w = float(re.search(r'<svg[^>]*width="([\d.]+)"', svg_text).group(1))
    return Image.open(d / "f.png").convert("L"), drawing.width / svg_w * DPI / 72.0


def ink_centre(img, k, rect, text_x):
    x, y, w, h = rect
    x0, x1 = int((text_x - 1) * k), int((x + w - 4) * k)
    y0, y1 = int((y + 2) * k), int((y + h - 2) * k)
    rows = [r for r in range(y0, y1) if any(img.getpixel((c, r)) < 110 for c in range(x0, x1))]
    return (rows[0] + rows[-1] + 1) / 2.0 if rows else None


LADDER = {False: None, True: {"title": 10.5, "zone": 10.5, "body": 9.0, "caption": 8.0}}  # 16:9 ladder render_md passes
TITLE = {False: sd.DOC_SIZES["title"], True: 10.5}  # architecture node title: A4 size, 16:9 = body
CASES = [("A4", False, 480.0), ("landscape", False, 760.0), ("16:9", True, 860.0)]
for lay, pres, width in CASES:
    for label in (1.0, 0.85, 0.7):
        tag = f"{lay} {int(label * 100)}%"
        svg = sd.build_svg_diagram("architecture", NO_SUB, width, PAL, presentation=pres, label_scale=label, ladder=LADDER[pres])[0]
        size = TITLE[pres] * label
        found = nodes(svg, size)
        check(f"{tag}: all 9 names found", len(found) == 9, [t for _, _, t in found])
        img, k = raster(svg)
        worst = 0.0
        for rect, ty, t in found:
            tx = float(re.search(rf'<text x="([\d.]+)" y="{ty:.2f}"[^>]*>{re.escape(t)}<', svg).group(1))
            c = ink_centre(img, k, rect, tx)
            box_c = (rect[1] + rect[3] / 2) * k
            worst = max(worst, abs(c - box_c) if c is not None else 99)
        check(f"{tag}: name ink centre within 1px of box centre @{DPI}dpi", worst <= 1.0, f"worst {worst:.2f}px")
        offs = {}
        for rect, ty, _ in found:
            offs.setdefault(round(rect[3], 2), []).append(ty - rect[1])
        # SVG coordinates are written with 2 decimals, so offsets may differ by one rounding step (0.01pt)
        check(f"{tag}: same-height boxes share one baseline (within SVG rounding 0.011pt)",
              all(max(v) - min(v) <= 0.011 for v in offs.values()), offs)
    svg = sd.build_svg_diagram("architecture", MIXED, width, PAL, presentation=pres, ladder=LADDER[pres])[0]
    size = TITLE[pres]
    found = {t: (r, y) for r, y, t in nodes(svg, size)}
    r, y = found["상담 서버"]
    check(f"{lay}: node with a subtitle keeps baseline 7pt + title size", abs((y - r[1]) - (7.0 + size)) < 0.011, y - r[1])
    r, y = found["이력"]
    img, k = raster(svg)
    tx = float(re.search(r'<text x="([\d.]+)" y="[\d.]+"[^>]*>이력<', svg).group(1))
    c = ink_centre(img, k, r, tx)
    check(f"{lay}: subtitle-less node in a row without subtitles is centred (v0.9.11: row rule)",
          c is not None and abs(c - (r[1] + r[3] / 2) * k) <= 1.0, c)
    r, y = found["고객"]  # same row as 상담 서버 (which has a subtitle): v0.9.11 puts it on that baseline, not the centre
    check(f"{lay}: subtitle-less node in a row with a subtitle shares its baseline (v0.9.11)",
          abs((y - r[1]) - (7.0 + size)) < 0.011, y - r[1])

sys.exit(1 if fails else 0)

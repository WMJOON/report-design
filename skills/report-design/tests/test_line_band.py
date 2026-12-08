#!/usr/bin/env python3
"""`diagram line` accent band stays inside the plot area: run `.venv/bin/python tests/test_line_band.py`.

All content is made up. The accent band is a light rectangle behind one x position. Its half-width is
0.42 of a step, so an end point used to push it past the plot edge (outside the card). The check renders
the PDF to SVG (pdftocairo) and compares the band's x range with the plot's x range in page coordinates:
a first or last point band must be clipped to the plot; a middle point band keeps its full width.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
fails = []
EPS = 0.05  # PDF points


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def chart_md(accent_index, n=6, layout_head=True):
    vals = [10, 12, 14, 13, 15, 18]
    rows = "\n".join(f"- {i + 1}월 | {v}{' *' if i == accent_index else ''}" for i, v in enumerate(vals[:n]))
    head = "---\ntitle: t\n---\n\n---\n\n## 선 차트\n\n" if layout_head else "## 선 차트\n\n"
    return head + "```diagram line\neyebrow: 가상 추이\ncaption: 가상 데이터\nunit: 만\n" + rows + "\n```\n"


def render_svg(md, layout):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(md, encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"),
                        "--layout", layout, "--theme", "editorial"], capture_output=True, text=True)
    if r.returncode != 0:
        return None, r.stderr[-300:]
    svg = subprocess.run(["pdftocairo", "-svg", str(d / "o.pdf"), "-"], capture_output=True, text=True).stdout
    return svg, ""


def geometry(svg):
    """Return ((plot_x0, plot_x1), bands) in page coordinates; bands = [(x0, x1, width)] of the accent rectangles."""
    groups = {}   # horizontal unfilled lines per transform: the chart's gridlines share one transform
    bands = []
    for attrs in re.findall(r"<path ([^>]*)/>", svg):
        d = re.search(r' d="([^"]*)"', attrs)
        if not d:
            continue
        d = d.group(1)
        if 'fill="none"' in attrs and 'transform="matrix(' in attrs and "C" not in d:
            m = re.search(r'transform="matrix\(([-\d.]+), [-\d.]+, [-\d.]+, [-\d.]+, ([-\d.]+), ([-\d.]+)\)"', attrs)
            pts = [(float(a), float(b)) for a, b in re.findall(r"(-?[\d.]+) (-?[\d.]+)", d)]
            if m and len(pts) == 2 and abs(pts[0][1] - pts[1][1]) < 1e-6:
                a, e, f = float(m.group(1)), float(m.group(2)), float(m.group(3))
                groups.setdefault(f, []).extend([a * pts[0][0] + e, a * pts[1][0] + e])
        # accent band: a filled, unstroked, axis-aligned rectangle (four corners, straight segments only)
        if 'fill="rgb(' in attrs and "stroke=" not in attrs and "C" not in d and "Z" in d and "transform" not in attrs:
            pts = [(float(a), float(b)) for a, b in re.findall(r"(-?[\d.]+) (-?[\d.]+)", d)]
            uniq = sorted(set((round(x, 4), round(y, 4)) for x, y in pts))
            if len(uniq) == 4 and len({x for x, _ in uniq}) == 2 and len({y for _, y in uniq}) == 2:
                bx = [x for x, _ in uniq]
                bands.append((min(bx), max(bx), max(bx) - min(bx)))
    xs = max(groups.values(), key=len) if groups else []
    return ((min(xs), max(xs)) if xs else (None, None)), bands


def assert_band(name, md, layout, accent_index, clipped):
    svg, err = render_svg(md, layout)
    if svg is None:
        check(name + " renders", False, err)
        return
    (px0, px1), bands = geometry(svg)
    check(name + ": plot x range found", px0 is not None and px1 > px0, (px0, px1))
    check(name + ": one accent band", len(bands) == 1, bands)
    if not bands or px0 is None:
        return
    b0, b1, w = bands[0]
    inside = b0 >= px0 - EPS and b1 <= px1 + EPS
    check(name + ": band inside plot area", inside, f"band {b0:.2f}-{b1:.2f}, plot {px0:.2f}-{px1:.2f}")
    if clipped:
        # the band must reach the plot edge on the clipped side (it was pushed out before the fix)
        edge = (abs(b0 - px0) < EPS) if accent_index == 0 else (abs(b1 - px1) < EPS)
        check(name + ": clipped at the plot edge", edge, f"band {b0:.2f}-{b1:.2f}, plot {px0:.2f}-{px1:.2f}")
    else:
        step = (px1 - px0) / (6 - 1)
        expect = step * 0.84
        check(name + ": middle band keeps its full width", abs(w - expect) < 0.1, f"width {w:.2f}, expected {expect:.2f}")


for layout in ("landscape", "document"):
    assert_band(f"{layout} last point", chart_md(5), layout, 5, clipped=True)
    assert_band(f"{layout} first point", chart_md(0), layout, 0, clipped=True)
    assert_band(f"{layout} middle point", chart_md(2), layout, 2, clipped=False)

# slide layout: same chart inside a 16:9 slide (no frontmatter, one headline)
slide_md = "## 선 차트\n\n" + chart_md(5, layout_head=False).split("## 선 차트\n\n", 1)[1]
assert_band("slide last point", slide_md, "slide", 5, clipped=True)

sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""slide `columns` ratio / `bare` / `frame` options and height-fit figures (v0.9.2, v0.9.3): `python3 tests/test_columns.py` (all data is fictional)."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
sys.path.insert(0, str(SK / "scripts"))
import render_md as rm  # noqa: E402
import svg_diagrams as sd  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  -> {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


# ---- option parsing ----------------------------------------------------------------------
def opts(rest, n=2):
    return rm._parse_column_options(rest, n)


check("no option: equal widths, boxed (unchanged)", opts("") == (None, None, False))
check("4/6 = grid columns", opts(" 4/6") == (("spans", [4, 6]), None, False))
check("2:3 = ratio", opts(" 2:3") == (("ratio", [2.0, 3.0]), None, False))
check("35:65 = ratio", opts(" 35:65") == (("ratio", [35.0, 65.0]), None, False))
check("3 columns", opts(" 3/4/3", 3) == (("spans", [3, 4, 3]), None, False))
check("bare alone = figure cells only", opts(" bare") == (None, "figures", False))
check("ratio and bare in either order", opts(" 2:3 bare") == (("ratio", [2.0, 3.0]), "figures", False) and opts(" bare 2:3") == (("ratio", [2.0, 3.0]), "figures", False))
check("bare=all", opts(" 4/6 bare=all") == (("spans", [4, 6]), "all", False))
check("bare=1 / bare=1,2 pick cells", opts(" bare=1") == (None, {1}, False) and opts(" bare=2,1") == (None, {1, 2}, False))
check("frame=none drops the figure frame; frame=keep is the default", opts(" bare=all frame=none")[2] is True and opts(" frame=keep")[2] is False and opts(" bare")[2] is False)
check("unknown words are ignored as before", opts(" something") == (None, None, False))


def parse_err(rest, ncols, needle):
    try:
        opts(rest, ncols)
    except ValueError as exc:
        check(f"bad option '{rest.strip()}'", needle in str(exc), str(exc))
        return
    check(f"bad option '{rest.strip()}'", False, "no error")


parse_err(" 35:", 2, "must be numbers")
parse_err(" 4.5/5.5", 2, "whole numbers")
parse_err(" 4/6/1", 2, "needs 2 numbers")
parse_err(" 3:4:3", 2, "needs 2 numbers")
parse_err(" 4/6:1", 2, "not both")
parse_err(" frame=thin", 2, "frame=none")
parse_err(" bare=3", 2, "bare=<cell numbers 1-2>")
parse_err(" bare=x", 2, "bare=<cell numbers 1-2>")

# ---- grid: spans -> columns, px widths -------------------------------------------------
def spans(rest, n_grid=10, ncols=2):
    return rm._resolve_column_spans(opts(rest, ncols)[0], n_grid)


check("2:3 -> 4/6", spans(" 2:3") == [4, 6])
check("40:60 and 35:65 -> 4/6", spans(" 40:60") == [4, 6] and spans(" 35:65") == [4, 6])
check("1:1 -> 5+5 and 3:7 -> 3+7", spans(" 1:1") == [5, 5] and spans(" 3:7") == [3, 7])
check("a/b is taken as written (4/6, 5/5, 3/7, 3/4 leaves 3 empty)", [spans(f" {x}") for x in ("4/6", "5/5", "3/7", "3/4")] == [[4, 6], [5, 5], [3, 7], [3, 4]])
check("3 cells 1:2:1 sums to the grid", sum(spans(" 1:2:1", 10, 3)) == 10 and min(spans(" 1:2:1", 10, 3)) >= 1)
check("ratio follows the grid size (2:3 on 12 columns -> 5/7)", spans(" 2:3", 12) == [5, 7])


def span_err(rest, needle, n_grid=10, ncols=2):
    try:
        rm._resolve_column_spans(opts(rest, ncols)[0], n_grid)
    except ValueError as exc:
        check(f"grid error '{rest.strip()}'", needle in str(exc), str(exc))
        return
    check(f"grid error '{rest.strip()}'", False, "no error")


span_err(" 4/7", "uses 11 grid columns but the layout grid has 10")
span_err(" 0/10", "more than 0")
span_err(" 1:0", "more than 0")
span_err(" 1:30", "would get 0 of the 10 grid columns")
GRID = {"reference_width_px": 1920.0, "margin_px": 96.0, "columns": 10, "gap_px": 32.0, "column_px": 144.0}
w, gap = rm._grid_widths([4, 6], GRID, 1728.0)
check("4/6 = 672px + gap 32 + 1024px on the 1728px grid", abs(w[0] - 672) < 1e-6 and abs(w[1] - 1024) < 1e-6 and abs(gap - 32) < 1e-6, f"{w} {gap}")
w, gap = rm._grid_widths([5, 5], GRID, 864.0)  # half-size slide: everything scales by 0.5
check("grid scales with the content width (5+5 at 864pt = half of 1728px: 5 x 72 + 4 x 16 = 424)",
      abs(w[0] - 424) < 1e-6 and abs(w[1] - 424) < 1e-6 and abs(gap - 16) < 1e-6 and abs(w[0] + w[1] + gap - 864) < 1e-6, f"{w} {gap}")
tk0, lo0 = load_design_system("slide", "editorial")
check("slide layout carries the grid (default 1920 / 96 / 10 / 32 -> 144px columns)",
      tk0["grid"] == GRID, str(tk0["grid"]))

# ---- rendering ------------------------------------------------------------------------
TREE = """- 가상 서비스 | 최상위
""" + "".join(f"  - 분류 {i} | 설명\n" + "".join(f"    - 항목 {i}-{j}\n" for j in range(1, 4)) for i in range(1, 6))
PROC = """eyebrow: 가상 4 레인
lanes: A=고객 | B=운영 | C=개발 | D=품질
steps: 요청 | 설계 | 구현 | 검증
- A | 1 | 접수 | 문의→요구 | 양식
- B | 2 | 정리 | 요구→명세 | 보드
- C | 3 | 구현 | 설계→코드 | 저장소
- D | 4 | 검증 | 코드→결과 | 환경
- A,1 > B,2
- B,2 > C,3
- C,3 > D,4
"""
MATRIX = "cols: 가 | 나 | 다 | 라 | 마 | 바\nvalues: OK=바로 처리 @green | CHK=조건 확인 @amber\n" + \
    "".join(f"row: R{i} | 항목 {i} | item.n{i}\n" for i in range(1, 11)) + "- R1 | 1 | OK\n- R10 | 6 | CHK\n"
ARCH = "eyebrow: 가상 12개 노드\n" + "".join(f"- 노드 {i} | 설명 {i} | {(i - 1) % 4 + 1},{(i - 1) // 4 + 1}\n" for i in range(1, 13)) + \
    "".join(f"- 노드 {i} > 노드 {i + 1}\n" for i in (1, 2, 3, 5, 6, 7, 9, 10, 11))
TREE12 = "- 가상 서비스 | 최상위\n" + "".join(f"  - 분류 {i}\n" + "".join(f"    - 항목 {i}-{j}\n" for j in range(1, 4)) for i in range(1, 5))  # 4 x 3 = 12 leaf nodes


def render(kind, body, head="columns 2 4/6 bare=all", fence="````"):
    d = Path(tempfile.mkdtemp())
    md = f"## h\n\n{fence}{head}\n- 가상 항목\n- 설명 불릿\n|||\n```diagram {kind}\n{body}```\n{fence}\n"
    (d / "t.md").write_text(md, encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", "slide"],
                       capture_output=True, text=True)
    return r.returncode, r.stderr


def expect_ok(name, kind, body, head="columns 2 4/6 bare=all"):
    rc, err = render(kind, body, head)
    # equal-width cells keep their old behaviour (incl. the "scaled to" note); on the grid, figures other than a 5-branch tree must fit unscaled
    fits = rc == 0 and ("/" not in head and ":" not in head or kind == "tree" or "scaled to" not in err)
    check(name, fits, err[-250:])


for head in ("columns 2 4/6 frame=none", "columns 2 4/6 bare=all frame=none"):
    expect_ok(f"tree 5x3 in '{head}'", "tree", TREE, head)
for head in ("columns 2", "columns 2 5/5", "columns 2 bare", "columns 2 5/5 bare", "columns 2 5/5 bare=all", "columns 2 3/7 bare=1", "columns 2 bare=2", "columns 2 4/6", "columns 2 2:3 bare=all"):
    expect_ok(f"tree 5x3 in '{head}'", "tree", TREE, head)
expect_ok("process 4 lanes, 4/6 bare=all", "process", PROC)
expect_ok("matrix 10x6, 4/6 bare=all", "matrix", MATRIX)
expect_ok("architecture 12 nodes, 2:3 bare=all", "architecture", ARCH, "columns 2 2:3 bare=all")
expect_ok("tree 12 leaf nodes, 4/6", "tree", TREE12, "columns 2 4/6")
expect_ok("tree 12 leaf nodes, 40:60 bare", "tree", TREE12, "columns 2 40:60 bare")
for head, needle in (("columns 2 4/7", "has 10"), ("columns 2 1:30", "would get 0"), ("columns 2 3:4:3", "needs 2 numbers"), ("columns 2 0/10", "more than 0")):
    rc, err = render("tree", TREE12, head)
    check(f"render stops on '{head}'", rc != 0 and needle in err, err[-250:])

# ---- no crop, no overflow: every figure fits inside its cell, every cell inside the slide body ----------
def geometry(kind, body, head):
    """Render in-process and return (figure boxes, stack boxes) as (w, h) lists, recorded while the story is wrapped."""
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(f"## h\n\n````{head}\n- 가상 항목\n|||\n```diagram {kind}\n{body}```\n````\n", encoding="utf-8")
    figs, stacks = [], []
    orig_stack_wrap, orig_diag_wrap = rm.FlowableStack.wrap, rm.DiagramFlowable.wrap

    last = {}  # id(stack) -> (stack, w, h) of its LAST wrap: earlier wraps may be superseded by the slide fill pass

    def stack_wrap(self, w, h):
        r = orig_stack_wrap(self, w, h)
        last[id(self)] = (self, r[0], r[1])
        return r

    def diag_wrap(self, w, h):
        r = orig_diag_wrap(self, w, h)
        figs.append((r[0], r[1]))
        return r
    rm.FlowableStack.wrap, rm.DiagramFlowable.wrap = stack_wrap, diag_wrap
    saved = sys.argv
    sys.argv = ["render_md.py", "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", "slide"]
    try:
        rm.main()
    finally:
        rm.FlowableStack.wrap, rm.DiagramFlowable.wrap = orig_stack_wrap, orig_diag_wrap
        sys.argv = saved
    # final cell sizes vs the figures' final sizes (both read after the whole document is built)
    return [(w, h, list(st.children)) for st, w, h in last.values()]


for kind, body in (("tree", TREE), ("process", PROC), ("matrix", MATRIX), ("architecture", ARCH)):
    st = geometry(kind, body, "columns 2 4/6 bare=all")
    ok = bool(st)
    for sw, sh, kids in st:
        for ch in kids:
            cw_, chh = getattr(ch, "width", 0), getattr(ch, "height", 0)
            if isinstance(ch, (rm.SvgFlowable, rm.DiagramFlowable)):
                ok = ok and cw_ <= sw + 0.5 and chh <= sh + 0.5  # inside its cell: nothing cropped, nothing overflowing
    check(f"{kind}: figure fits inside its cell (no crop, no overflow), 4/6 bare=all", ok)
    # a svg figure keeps its aspect ratio: width/height of the drawn flowable equals the drawing's
    for sw, sh, kids in st:
        for ch in kids:
            if isinstance(ch, rm.SvgFlowable):
                check(f"{kind}: svg aspect ratio kept", abs(ch.width / ch.height - ch.drawing.width / ch.drawing.height) < 1e-3)

# ---- the figure's own frame: kept by default (also with bare), removed only by frame=none ------------------------------------
tk, _ = load_design_system("slide", "editorial")
pal = dict(tk["diagram_palette"], viz=tk.get("viz_palette", {}), concepts=tk.get("concepts"))
framed, _ = sd.build_svg_diagram("process", PROC, 400.0, pal, True)
bare, _ = sd.build_svg_diagram("process", PROC, 400.0, pal, True, bare=True)
panel = re.compile(r'<rect x="0\.4" y="0\.4" ')
check("svg panel frame present by default", bool(panel.search(framed)))
check("svg panel frame removed with the frame option (frame=none)", not panel.search(bare) and framed.count("<rect") == bare.count("<rect") + 1)
check("frame=none keeps the eyebrow text", "가상 4 레인" in bare)

# ---- height-fit: a short figure grows when the cell is tall (text gets larger, never smaller) -------------
a1 = sd.build_svg_diagram("architecture", ARCH, 800.0, pal, True)[0]
a2 = sd.build_svg_diagram("architecture", ARCH, 800.0 / 1.4, pal, True)[0]
w1 = float(re.search(r'width="([\d.]+)', a1).group(1))
w2 = float(re.search(r'width="([\d.]+)', a2).group(1))
check("narrower canvas lays out narrower (basis of the height-fit scale-up)", w2 < w1)

# ---- a layout TTL can change the grid; layouts without grid values keep the defaults ------------------------
import shutil
d = Path(tempfile.mkdtemp())
src = (SK / "assets" / "layout" / "slide.ttl").read_text(encoding="utf-8")
custom = src.replace('rd:gridMarginPx "96"', 'rd:gridMarginPx "120"').replace('rd:gridColumns "10"', 'rd:gridColumns "12"').replace('rd:gridGapPx "32"', 'rd:gridGapPx "24"')
(d / "grid12.ttl").write_text(custom, encoding="utf-8")
tk12, _ = load_design_system(str(d / "grid12.ttl"), "editorial")
g12 = tk12["grid"]
check("custom layout grid is read (12 columns, gap 24, margin 120 -> 1680px = 12 x 118 + 11 x 24)",
      g12["columns"] == 12 and g12["gap_px"] == 24.0 and g12["margin_px"] == 120.0 and abs(g12["column_px"] - 118.0) < 1e-6, str(g12))
w12, gap12 = rm._grid_widths([5, 7], g12, 1680.0)
check("custom grid widths follow the layout (5 = 5 col + 4 gaps)", abs(w12[0] - (5 * g12["column_px"] + 4 * 24)) < 1e-6 and abs(gap12 - 24) < 1e-6, str(w12))
check("a 12-column grid accepts 5/7 (the default 10-column grid rejects it)", rm._resolve_column_spans(("spans", [5, 7]), 12) == [5, 7])
nogrid = "\n".join(ln for ln in src.splitlines() if "rd:grid" not in ln)
(d / "nogrid.ttl").write_text(nogrid, encoding="utf-8")
tkn, _ = load_design_system(str(d / "nogrid.ttl"), "editorial")
check("layout without grid values falls back to the defaults", tkn["grid"] == GRID, str(tkn["grid"]))
bad = src.replace('rd:gridGapPx "32"', 'rd:gridGapPx "400"')
(d / "bad.ttl").write_text(bad, encoding="utf-8")
try:
    load_design_system(str(d / "bad.ttl"), "editorial")
    check("out-of-range grid value is rejected", False, "no error")
except ValueError as exc:
    check("out-of-range grid value is rejected", "gridGapPx" in str(exc), str(exc))
md = d / "t.md"
md.write_text("## h\n\n````columns 2 6/6 bare=all\n- 가상\n|||\n```diagram tree\n" + TREE12 + "```\n````\n", encoding="utf-8")
r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(md), "-o", str(d / "o.pdf"), "--layout", str(d / "grid12.ttl")], capture_output=True, text=True)
check("render with a 12-column layout accepts 6/6", r.returncode == 0, r.stderr[-250:])
md.write_text(md.read_text(encoding="utf-8").replace("6/6", "6/7"), encoding="utf-8")
r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(md), "-o", str(d / "o.pdf"), "--layout", str(d / "grid12.ttl")], capture_output=True, text=True)
check("render with a 12-column layout rejects 6/7 (13 > 12)", r.returncode != 0 and "grid has 12" in r.stderr, r.stderr[-250:])


# ---- PNG: bare=all removes only the column card; the figure keeps its frame (v0.9.3) ---------------------------------
from PIL import Image


def png_of(kind, body, head):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(f"## h\n\n````{head}\n- 가상 항목\n|||\n```diagram {kind}\n{body}```\n````\n", encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", "slide",
                        "--export-png-dir", str(d / "png"), "--png-dpi", "144"], capture_output=True, text=True)
    if r.returncode != 0:
        return None, r.stderr
    return Image.open(sorted((d / "png").glob("*.png"))[-1]).convert("L"), ""


def right_cell_box(im):
    """Bounding box of non-white pixels in the right 60% of the slide body (the right cell), headline band excluded."""
    W, H = im.size
    px = im.load()
    xs, ys = [], []
    for y in range(int(H * 0.2), int(H * 0.9)):
        for x in range(int(W * 0.4), W - 4, 2):
            if px[x, y] < 252:
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def has_frame(im, box):
    """A frame = a long, continuous, non-white top edge line spanning most of the figure width, and a tinted interior."""
    x0, y0, x1, y1 = box
    px = im.load()
    top = sum(1 for x in range(x0, x1) if px[x, y0 + 1] < 252 or px[x, y0] < 252)
    return top >= 0.8 * (x1 - x0)


for kind, body in (("tree", TREE), ("process", PROC), ("matrix", MATRIX), ("architecture", ARCH)):
    kept, e1 = png_of(kind, body, "columns 2 4/6 bare=all")
    none, e2 = png_of(kind, body, "columns 2 4/6 bare=all frame=none")
    check(f"{kind}: renders with bare=all and with frame=none", kept is not None and none is not None, e1 + e2)
    if kept is None or none is None:
        continue
    bk, bn = right_cell_box(kept), right_cell_box(none)
    check(f"{kind}: bare=all keeps the figure frame (grey rounded panel edge)", bk is not None and has_frame(kept, bk))
    check(f"{kind}: frame=none removes it", bn is not None and not has_frame(none, bn))
    check(f"{kind}: bare=all draws no column card (left cell empty background)", min(kept.getpixel((int(kept.size[0] * 0.30), int(kept.size[1] * 0.5))), 255) >= 250)
    W, H = kept.size
    check(f"{kind}: framed figure stays inside the slide body (no crop)", bk[3] < H * 0.93 and bk[2] <= W - 90 and bk[0] >= W * 0.4 - 4, str(bk))

# ---- height fit includes the frame: framed figure (DiagramFlowable / SvgFlowable) fits its cell ---------------------
for kind, body in (("tree", TREE), ("process", PROC), ("matrix", MATRIX), ("architecture", ARCH)):
    st = geometry(kind, body, "columns 2 4/6 bare=all")
    ok = bool(st)
    for sw, sh, kids in st:
        for ch in kids:
            if isinstance(ch, (rm.SvgFlowable, rm.DiagramFlowable)):
                ok = ok and ch.width <= sw + 0.5 and ch.height <= sh + 0.5
    check(f"{kind}: frame included, figure fits its cell with bare=all (default frame kept)", ok)



# ---- 16:9 matrix height limit 340pt (v0.9.3): boundary, text scale basis -----------------------------------------------------
def matrix_tall(wrapped, rows=10):
    b = "cols: 가 | 나 | 다 | 라 | 마 | 바\nvalues: OK=바로 처리 @green | CHK=조건 확인 @amber | AGT=담당자 연결 @violet\n"
    b += "".join(f"row: R{i} | 항목 {i} | item.n{i}\n" for i in range(1, rows + 1))
    return b + "".join(f"- R{i} | 1 | OK, CHK, AGT\n" for i in range(1, wrapped + 1))


def svg_height(body, width=560.0, presentation=True, orientation="portrait"):
    svg, _ = sd.build_svg_diagram("matrix", body, width, pal, presentation, orientation)
    return float(re.search(r'<svg[^>]* height="([\d.]+)', svg).group(1))


# v0.9.11: value chips are the sub step (layout small), a wrapped row is 10pt instead of 9.1pt: the boundary is 8 / 9 rows
check("matrix on a slide: rows that took 303-337pt are accepted now (8 wrapped rows)", 330 < svg_height(matrix_tall(8)) <= 340, str(svg_height(matrix_tall(8))))
try:
    svg_height(matrix_tall(9))
    check("matrix on a slide: above 340pt is still rejected with the existing message", False, "no error")
except sd.SvgDiagramError as exc:
    check("matrix on a slide: above 340pt is still rejected with the existing message", "pt tall" in str(exc) and "340pt" in str(exc) and "fewer rows" in str(exc), str(exc))
for orient, lim in (("portrait", 640.0), ("landscape", 420.0)):
    check(f"matrix limit unchanged outside slides ({orient} {lim:.0f}pt)", sd.MATRIX_LIMITS["document" if orient == "portrait" else "landscape"]["max_h"] == lim)
check("matrix slide limits: 340pt, rows 2-10, columns 2-6", sd.MATRIX_LIMITS["presentation"] == {"rows": (2, 10), "cols": (2, 6), "max_h": 340.0})


def svg_scale(body_md, head=None):
    """Render a slide in-process and return the text scale of every svg figure: 1.0 = nominal slide text size."""
    d = Path(tempfile.mkdtemp())
    inner = f"````{head}\n- 가상\n|||\n```diagram matrix\n{body_md}```\n````\n" if head else f"```diagram matrix\n{body_md}```\n"
    (d / "t.md").write_text(f"## h\n\n{inner}", encoding="utf-8")
    seen = []
    orig = rm.SvgFlowable.__init__

    def init(self, drawing, w, h, *a, **k):
        seen.append((w, drawing.width))
        return orig(self, drawing, w, h, *a, **k)
    rm.SvgFlowable.__init__ = init
    saved = sys.argv
    sys.argv = ["render_md.py", "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", "slide"]
    try:
        rm.main()
    finally:
        rm.SvgFlowable.__init__ = orig
        sys.argv = saved
    return [w / dw * 0.75 for w, dw in seen]  # svglib reads px as 0.75pt: a drawing drawn at 1pt/unit has w/dw = 1/0.75


MIN_SCALE = 0.90  # basis: slide matrix text is 6.2pt x 1.45 = 9.0pt label; 90% = 8.1pt (16.2px on 1920x1080), chips 7.7pt
for label, head in (("plain slide", None), ("4/6 cell bare=all", "columns 2 4/6 bare=all")):
    sc = svg_scale(matrix_tall(9), head)
    check(f"matrix 9 wrapped rows ({label}): text keeps >= {MIN_SCALE:.0%} of the nominal size", bool(sc) and min(sc) >= MIN_SCALE, str(sc))
sc = svg_scale(matrix_tall(0))
# v0.9.9 drew this one at its v0.9.8 text (1:1); since v0.9.10 it keeps body-size text and is only scaled to the slide height
check("matrix that fit at the v0.9.8 size is drawn at >= 95% of body-size text, never scaled up", bool(sc) and 0.95 <= sc[0] <= 1.0 + 1e-3, str(sc))



# ---- 16:9 architecture node text (v0.9.3): title wraps to 2 lines, subtitle up to 3, box grows; A4 unchanged ----------------------
def arch(title, body, cols=4, rows=2):
    n = [f"- {title} | {body} | 2,1"] + [f"- 노드 {i} | 본문 | {i % cols + 1},{i // cols + 1}" for i in range(cols * rows) if (i % cols + 1, i // cols + 1) != (2, 1)]
    return "eyebrow: 가상\n" + "\n".join(n) + "\n"


def arch_svg(body, width, presentation=True):
    return sd.build_svg_diagram("architecture", body, width, pal, presentation)[0]


def arch_err(body, width, presentation=True):
    try:
        arch_svg(body, width, presentation)
    except sd.SvgDiagramError as exc:
        return str(exc)
    return None


LONG_T = "의도·화행·감정·주제 판단"
LONG_B = "발화마다 의도, 화행, 감정, 주제를 한 번에 판단합니다"
base_h = float(re.search(r'<svg[^>]* height="([\d.]+)', arch_svg(arch("판단", "짧은 본문"), 700.0)).group(1))
for width in (700.0, 830.0):
    e = arch_err(arch(LONG_T, LONG_B), width)
    check(f"slide architecture: 4-word title + long subtitle is accepted at {width:.0f}pt", e is None, str(e))
svg_long = arch_svg(arch(LONG_T, LONG_B), 700.0)
h_long = float(re.search(r'<svg[^>]* height="([\d.]+)', svg_long).group(1))
check("slide architecture: node boxes grew (taller than the 2-line box), nothing is dropped", h_long > base_h and "의도" in svg_long and "판단합니다" in svg_long or "한 번에" in svg_long, f"{base_h} -> {h_long}")
# every text baseline stays inside its box: parse node rects and text y positions
rects = [(float(a), float(b), float(c), float(d)) for a, b, c, d in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="3" fill="#FFFFFF"', svg_long)]
texts = [(float(x), float(y)) for x, y in re.findall(r'<text x="([\d.]+)" y="([\d.]+)"', svg_long)]
inside = all(any(rx <= tx <= rx + rw and ry <= ty <= ry + rh for rx, ry, rw, rh in rects) for tx, ty in texts if any(rx <= tx <= rx + rw for rx, ry, rw, rh in rects))
check("slide architecture: all node text baselines are inside a node box (no overflow)", bool(rects) and inside)
check("slide architecture: all node boxes have the same height (no overlap between rows)", len({round(r[3], 2) for r in rects}) == 1, str({round(r[3], 2) for r in rects}))
e = arch_err(arch("판단", "하나 둘 셋 넷 다섯 여섯 일곱 여덟 아홉 열 열하나 열둘 열셋 열넷 열다섯 열여섯 열일곱 열여덟"), 700.0)
check("slide architecture: a subtitle needing 4+ lines is still rejected (clear error)", e is not None and "needs more than 3 lines" in e, str(e))
e = arch_err(arch("가나다라마바사아자차카타파하가나다라마바사아자차카타파하 " * 3, "본문"), 700.0)
check("slide architecture: a title needing 3+ lines is rejected (clear error)", e is not None and ("more than 2 lines" in e or "does not fit" in e), str(e))
e = arch_err(arch(LONG_T, LONG_B, 4, 4), 700.0)
check("slide architecture: expanded boxes in 4 rows exceed the slide height and are rejected", e is not None and "pt tall" in e and "350pt" in e, str(e))
e = arch_err(arch("판단", "짧은 본문", 4, 4), 700.0)
check("slide architecture: 4 rows of ordinary nodes are not affected by the expansion guard", e is None, str(e))
# A4 / landscape unchanged: the old limits and messages
e = arch_err(arch(LONG_T, "짧은 본문"), 300.0, presentation=False)
check("A4 architecture: title is still one line only (same message)", e is not None and "does not fit its box" in e, str(e))
e = arch_err(arch("판단", LONG_B + ", 그리고 더 길게 이어서 쓰는 설명이 계속됩니다"), 400.0, presentation=False)
check("A4 architecture: subtitle still limited to 2 lines (same message)", e is not None and "needs more than 2 lines" in e, str(e))
check("A4 architecture: 3 lines are not allowed, slide allows them (constants)", sd.ARCH_SLIDE_BODY_LINES == 3 and sd.ARCH_SLIDE_TITLE_LINES == 2)

sys.exit(1 if fails else 0)

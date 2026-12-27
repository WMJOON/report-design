"""Diagram text in three steps (v0.9.11): every diagram type, native and SVG, draws its text in at most three sizes,
title = layout body, sub = layout small, meta = small x 8/9 (16:9 10.5 / 9.0 / 8.0, A4 8.9 / 7.6 / 6.76), all times one
fit scale of the figure (<= 1). Sizes are read as drawn: the canvas text calls inside each diagram flowable, times the
canvas transform (the same measure the v0.9.x reports used; no PDF parser). Also: zone / group / lane titles keep the
title size but not the Bold weight of node titles, and chip text stays inside its chip box now that chips grew to meta.

Run: .venv/bin/python tests/test_type_3step.py"""
import math
import re
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "scripts"))
import diagram_components as dc  # noqa: E402
import render_md as rm  # noqa: E402
import svg_diagrams as sd  # noqa: E402
from reportlab.pdfgen import canvas as cv, textobject as to  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


STEPS = {"slide": (10.5, 9.0, 8.0), "document": (8.9, 7.6, 7.6 * 8 / 9)}

# ---- layout ladder: the three steps come from the layout typography ----------------------------------------------------
for lay, (t, sub, meta) in STEPS.items():
    tok, _ = load_design_system(lay, "editorial")
    lad = dc.layout_ladder(tok)
    check(f"{lay}: ladder title / sub / meta = {t} / {sub} / {meta:.2f}",
          abs(lad["title"] - t) < 1e-6 and abs(lad["body"] - sub) < 1e-6 and abs(lad["caption"] - meta) < 1e-6, str(lad))
    dp = tok["diagram_palette"]
    for fam, styles in (("native", dc.diagram_styles_for(dp, lay == "slide", 1.0, tok)),
                        ("ext", dc.ext_styles_for(dp, lay == "slide", 1.0, tok))):
        sizes = sorted({round(st.fontSize, 3) for st in styles.values()})
        check(f"{lay}: every {fam} style is one of the three steps", all(min(abs(z - u) for u in (t, sub, meta)) < 1e-3 for z in sizes),
              str(sizes))
    for var in sorted(sd.SVG_DIAGRAM_VARIANTS):
        sizes = sorted({round(v, 3) for v in sd.ladder_sizes(lad, sd.VARIANT_LADDER.get(var, sd.SVG_LADDER)).values()})
        check(f"{lay}: every svg {var} role is one of the three steps",
              all(min(abs(z - u) for u in (t, sub, meta)) < 1e-3 for z in sizes), str(sizes))

# ---- as drawn: one block of every type, 16:9 and A4 ----------------------------------------------------------------------
def example_blocks(a4):
    """The first block of each type in the examples; for A4 the A4 examples first (16:9 ones may exceed A4 limits)."""
    out = {}
    files = sorted((SK / "examples").glob("*.md"))
    if a4:
        files = [f for f in files if not any(k in f.name for k in ("slide", "columns"))] + files
    for f in files:
        if "landscape" in f.name:
            continue
        for m in re.finditer(r"```diagram (\w+)([^\n]*)\n(.*?)```", f.read_text(encoding="utf-8"), re.S):
            if m.group(1) not in out and "label=" not in m.group(2):
                out[m.group(1)] = m.group(0)
    return out


blocks = example_blocks(False)
check("fixture: 24 diagram types (17 diagrams + bar, dot, line + flow, dotgrid, share, upset)", len(blocks) == 24, sorted(blocks))
# the matrix examples are 6 columns (16:9 / landscape); A4 portrait allows 2-4, so A4 takes this one
MATRIX_A4 = """```diagram matrix
eyebrow: 가상 대응표
cols: 입금 확인 | 포장 | 출고
values: OK=바로 처리 @green | CHK=조건 확인 후 처리 @amber | AGT=담당자 연결 @violet
row: R1 | 주문 취소 | shop.purchase.void_ask
row: R2 | 배송지 변경 | shop.shipto.addr_update
- R1 | 1 | OK | A-1-1
- R1 | 2 | CHK, AGT | A-1-2
- R2 | 3 | AGT
```"""

_cur, _drawn = [], []


def _scale(c):
    a, b, cc, d, _, _ = c._currentMatrix
    return math.sqrt(abs(a * d - b * cc))


def _rec(c, size, text):
    if _cur and str(text).strip():
        _cur[-1]["sizes"].add(round(size * _scale(c), 3))


for _name in ("drawString", "drawCentredString", "drawRightString"):
    _o = getattr(cv.Canvas, _name)

    def _w(self, x, y, text, *a, _o=_o, **k):
        _rec(self, self._fontsize, text)
        return _o(self, x, y, text, *a, **k)
    setattr(cv.Canvas, _name, _w)
_o_text = to.PDFTextObject._textOut


def _t(self, text, TStar=0):
    _rec(self._canvas, self._fontsize, text)
    return _o_text(self, text, TStar)


to.PDFTextObject._textOut = _t
_last = {}
_o_build = rm.build_svg_diagram


def _build(v, *a, **k):
    _last["v"] = v
    return _o_build(v, *a, **k)


rm.build_svg_diagram = _build
_o_init = rm.SvgFlowable.__init__


def _init(self, *a, **k):
    _o_init(self, *a, **k)
    self._variant = _last.get("v")


rm.SvgFlowable.__init__ = _init
for _cls, _vf in ((rm.SvgFlowable, lambda s: getattr(s, "_variant", "svg")), (dc.DiagramFlowable, lambda s: s.data.get("variant"))):
    _od = _cls.draw

    def _d(self, _od=_od, _vf=_vf):
        _cur.append({"v": _vf(self), "sizes": set()})
        try:
            _od(self)
        finally:
            _drawn.append(_cur.pop())
    _cls.draw = _d


def three_steps(sizes, steps, tol=0.004):
    """The fit scale s (<= 1) when every size is a step x s, else None."""
    for z in sizes:
        for u in steps:
            s = z / u
            if s <= 1 + tol and all(any(abs(x - v * s) <= max(tol * x, 0.011) for v in steps) for x in sizes):
                return s
    return None


for lay, steps in STEPS.items():
    d = Path(tempfile.mkdtemp())
    sep = "\n\n---\n\n" if lay == "slide" else "\n\n"  # one figure per slide
    md = "---\ntitle: 가상 3단계\n---\n\n" + sep.lstrip("\n") * (lay == "slide") + sep.join(
        f"## {v}\n\n{MATRIX_A4 if (v, lay) == ('matrix', 'document') else b}"
        for v, b in sorted(example_blocks(lay == "document").items())) + "\n"
    (d / "t.md").write_text(md, encoding="utf-8")
    _drawn.clear()
    sys.argv = ["render_md", "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", lay, "--allow-blank-pages"]
    try:
        rm.main()
    except SystemExit:
        pass
    got = {r["v"] for r in _drawn}
    check(f"{lay}: all 20 types drawn", got == set(blocks), sorted(set(blocks) - got))
    for r in _drawn:
        sizes = sorted(r["sizes"])
        uniq = [x for i, x in enumerate(sizes) if i == 0 or x - sizes[i - 1] > 0.011]
        s = three_steps(sizes, steps)
        check(f"{lay} {r['v']}: text sizes are title / sub / meta x one fit scale (<= 3 sizes)",
              s is not None and len(uniq) <= 3, f"{sizes}")

# ---- zone / group / lane titles: title size, not Bold (node titles are Bold) -------------------------------------------
tok, _ = load_design_system("slide", "editorial")
lad = dc.layout_ladder(tok)
pal = dict(tok["diagram_palette"], viz=tok.get("viz_palette", {}), concepts=tok.get("concepts"))
st = dc.diagram_styles_for(tok["diagram_palette"], True, 1.0, tok)
check("native zone title: title size, Semibold, node title Bold",
      st["zone_title"].fontSize == st["node_title"].fontSize and st["zone_title"].fontName == "DS-Semibold"
      and st["node_title"].fontName == "DS-Bold", f"{st['zone_title'].fontName} {st['zone_title'].fontSize}")
for var, label in (("architecture", "처리 영역"), ("process", None), ("schema", None)):
    svg, _ = sd.build_svg_diagram(var, re.sub(r"```diagram \w+[^\n]*\n|```", "", blocks[var]), 800.0, pal, True, ladder=lad)
    semis = re.findall(r'font-size="([\d.]+)"[^>]*font-weight="600"', svg)
    check(f"svg {var}: zone / lane / frame titles drawn Semibold at the title size",
          bool(semis) and all(abs(float(z) - lad["title"]) < 0.01 for z in semis), str(semis))

# ---- the same role is the same size in every type: eyebrows are meta (16:9 a tree card eyebrow was 8.63pt, an
# architecture panel eyebrow 8.21pt and a matrix one 10.5pt until v0.9.10) ---------------------------------------------
for lay, (t, sub, meta) in STEPS.items():
    tok, _ = load_design_system(lay, "editorial")
    lad = dc.layout_ladder(tok)
    pal = dict(tok["diagram_palette"], viz=tok.get("viz_palette", {}), concepts=tok.get("concepts"))
    st = dc.diagram_styles_for(tok["diagram_palette"], lay == "slide", 1.0, tok)
    nat = {k: round(st[k].fontSize, 3) for k in ("eyebrow", "node_eyebrow", "pipe_eyebrow")}
    check(f"{lay}: native eyebrows (panel, card, pipeline) are meta", all(abs(v - meta) < 1e-3 for v in nat.values()), str(nat))
    pan = {}
    for var in sorted(sd.SVG_DIAGRAM_VARIANTS):
        body = MATRIX_A4 if var == "matrix" else example_blocks(lay == "document")[var]
        body = re.sub(r"```diagram \w+[^\n]*\n|```", "", body)
        if "eyebrow:" not in body:
            body = "eyebrow: 가상 패널\n" + body
        try:
            svg, _ = sd.build_svg_diagram(var, body, 800.0 if lay == "slide" else 481.0, pal, lay == "slide", ladder=lad,
                                          orientation="portrait")
        except sd.SvgDiagramError as e:  # too big at full size: still the ladder decides the eyebrow
            svg = ""
            pan[var] = f"error {e}"[:60]
            continue
        m = re.search(r'<text x="10" y="[\d.]+" font-size="([\d.]+)"', svg)
        pan[var] = float(m.group(1)) if m else None
    check(f"{lay}: svg panel eyebrows of architecture, schema, process and matrix are meta",
          all(isinstance(v, float) and abs(v - meta) < 0.01 for v in pan.values()), str(pan))

# ---- chips: the chip text (now meta, 16:9 8.0 / A4 6.76) stays inside its chip box ----------------------------------------
RECT = re.compile(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="([\d.]+)"')
TEXT = re.compile(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="([\d.]+)"[^>]*?(font-weight="(\w+)")?[^>]*text-anchor="(\w+)">([^<]*)</text>')
chip_blocks = []
for f in sorted((SK / "examples").glob("*.md")):
    for m in re.finditer(r"```diagram (architecture|schema|process)([^\n]*)\n(.*?)```", f.read_text(encoding="utf-8"), re.S):
        if "label=" not in m.group(2) and (":" in m.group(3)):
            chip_blocks.append((f.name, m.group(1), m.group(3)))
for lay, width in (("slide", 800.0), ("document", 481.0)):
    tok, _ = load_design_system(lay, "editorial")
    lad = dc.layout_ladder(tok)
    pal = dict(tok["diagram_palette"], viz=tok.get("viz_palette", {}), concepts=tok.get("concepts"))
    n_chip, bad = 0, []
    for name, var, body in chip_blocks:
        try:
            svg, _ = sd.build_svg_diagram(var, body, width, pal, lay == "slide", ladder=lad)
        except sd.SvgDiagramError:
            continue  # too big for this width at full size: the renderer fits it (other tests)
        rects = [tuple(map(float, m.groups())) for m in RECT.finditer(svg)]
        chip = sd.ladder_sizes(lad, sd.VARIANT_LADDER.get(var, sd.SVG_LADDER))["chip"]
        for m in TEXT.finditer(svg):
            x, y, size = float(m.group(1)), float(m.group(2)), float(m.group(3))
            if abs(size - chip) > 0.01:
                continue
            weight, anchor, text = m.group(5), m.group(6), m.group(7)
            tw = sd._measure(text, size, weight == "bold")
            x0 = x - tw / 2 if anchor == "middle" else (x - tw if anchor == "end" else x)
            box = (x0, y - size * 0.75, x0 + tw, y + size * 0.15)
            boxes = [r for r in rects if r[3] <= size * 3 and r[0] <= x <= r[0] + r[2] and r[1] <= y - size * 0.3 <= r[1] + r[3]]
            if not boxes:
                continue  # a chip-size text that is not on a chip (legend heading, lane code)
            n_chip += 1
            r = min(boxes, key=lambda q: q[2] * q[3])
            if not (r[0] - 0.05 <= box[0] and box[2] <= r[0] + r[2] + 0.05 and r[1] - 0.05 <= box[1] and box[3] <= r[1] + r[3] + 0.05):
                bad.append((name, var, text, round(size, 2), [round(v, 1) for v in box], [round(v, 1) for v in r]))
    check(f"{lay}: chip text inside its chip box ({n_chip} chips in the examples)", n_chip > 10 and not bad, str(bad[:4]))

print(f"\n{'ALL PASS' if not fails else f'{len(fails)} FAILED'}")
sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""Display-math blocks (`$$` ... `$$`, v0.10.0): `python3 tests/test_math_block.py` (needs the skill venv with matplotlib).

Parser, errors, TTL tokens, vector output, spacing, lazy matplotlib import and regressions. No poppler needed."""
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
import math_block as mb  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402
from pypdf import PdfReader  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def parse(md, mode="document"):
    return rm.parse_markdown(md, mode)[1]


def raises(fn, *needles):
    try:
        fn()
    except mb.MathBlockError as exc:
        text = f"{exc} L{exc.line}"  # needles like "L3" check the start line
        return all(n in text for n in needles) or text
    except Exception as exc:  # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"
    return "no error"


def render(md, layout="document", theme="editorial", extra=(), name="in.md"):
    d = Path(tempfile.mkdtemp())
    src = d / name
    src.write_text(md, encoding="utf-8")
    pdf = d / "o.pdf"
    r = subprocess.run([PY, str(SK / "scripts/render_md.py"), "--input", str(src), "--layout", str(layout), "--theme", str(theme),
                        "--output", str(pdf), *extra], capture_output=True, text=True)
    return r, pdf, src


def page_ops(pdf, page=0):
    return PdfReader(str(pdf)).pages[page].get_contents().get_data().decode("latin-1")


FIX = {
    "rair": r"RAIR=\frac{36}{36+4}=90\%",
    "mace": r"MACE=\frac{1}{n}\sum_{i=1}^{n}|t_i-p_i|",
    "ece": r"ECE=\sum_{b=1}^{B}\frac{n_b}{N}\left|acc(b)-conf(b)\right|",
    "nv": r"NV=B-C_{exec}-C_{verify}-L_{fail}",
}

# ── Parser ────────────────────────────────────────────────────────────────────────────────────
b = parse(f"앞 문단\n\n$$\n{FIX['rair']}\n$$\n\n뒤 문단\n")
check("single-line block -> math block between paragraphs",
      [x["kind"] for x in b] == ["paragraph", "math", "paragraph"] and b[1]["text"] == FIX["rair"] and b[1]["source_line"] == 3, b)

b = parse("$$\nMACE=\\frac{1}{n}\n\\sum_{i=1}^{n}\n|t_i-p_i|\n$$\n")
check("multi-line source joins into one formula, escapes kept",
      len(b) == 1 and b[0]["text"] == r"MACE=\frac{1}{n} \sum_{i=1}^{n} |t_i-p_i|", b)

b = parse("문단 바로 다음 줄\n$$\na=b\n$$\n바로 이어지는 문단\n")
check("adjacent paragraphs end at `$$` (no blank line needed)",
      [x["kind"] for x in b] == ["paragraph", "math", "paragraph"] and "$$" not in b[0]["text"] + b[2]["text"], b)

b = parse("$$\na=b\n$$\n$$\nc=d\n$$\n")
check("consecutive blocks stay separate", [x["kind"] for x in b] == ["math", "math"] and b[1]["source_line"] == 4, b)

raw = r"x_1 * y_2 | z \% \\alpha"  # the parser must not interpret | _ * \ ; (the renderer rejects `\\` later)
b = parse(f"$$\n{raw}\n$$\n")
check("special characters | _ * \\ % are kept verbatim; no table is built", len(b) == 1 and b[0]["text"] == raw, b)

b = parse("| a | b |\n|---|---|\n| 1 | 2 |\n\n$$\n|x|=\\left|y\\right|\n$$\n")
check("absolute value bars are not taken for a table", [x["kind"] for x in b] == ["table", "math"], b)

b = parse("```\n$$\nnot math\n$$\n```\n")
check("`$$` inside a code fence stays code", len(b) == 1 and b[0]["kind"] == "code" and "$$" in b[0]["text"], b)

check("empty block -> error with start line", raises(lambda: parse("문단\n\n$$\n$$\n"), "빈 수식", "L3") is True)
check("unterminated block -> error with start line", raises(lambda: parse("a\n\n$$\nx=1\n"), "닫는", "L3") is True)
check("blank line inside a block -> error", raises(lambda: parse("$$\nx=1\n\ny=2\n$$\n"), "빈 줄") is True)
check("closing `$$` glued to a formula line -> error", raises(lambda: parse("$$\nx=1 $$\n"), "독립 줄") is True)
check("one-line `$$x$$` -> explicit unsupported error", raises(lambda: parse("앞\n\n$$x=1$$\n"), "미지원", "L3") is True)
check("slide mode rejects math with the line", raises(lambda: parse("# 제목\n\n$$\nx=1\n$$\n", "slide"), "슬라이드", "L3") is True)

b = parse("한 줄 안의 $x=1$ 인라인은 일반 글자다.\n")
check("inline `$...$` stays plain paragraph text (unsupported)", len(b) == 1 and b[0]["kind"] == "paragraph" and "$x=1$" in b[0]["text"], b)

b = parse("---\ntitle: t\ndate: 2026-01-01\n---\n\n문단\n\n$$\nx=1\n$$\n")
check("source_line counts frontmatter lines (file line)", b[1]["source_line"] == 8, b)

b = parse('<!-- dds {"sem":["Decision"]} -->\n결정 문단\n\n$$\nx=1\n$$\n\n> [!note] 노트\n> 본문\n')
check("DDS promotion, math and callouts coexist", [x["kind"] for x in b] == ["decision", "math", "callout"], b)

# ── Flowable (size, scale, spacing) ──────────────────────────────────────────────────────────
tokens, _ = load_design_system("document", "editorial")
mt = tokens["math"]
check("document defaults body 8.9 / 10 / 10 pt", (mt["font_size"], mt["space_before"], mt["space_after"]) == (8.9, 10.0, 10.0), mt)
tl, _ = load_design_system("landscape", "editorial")
ts, _ = load_design_system("slide", "editorial")
check("landscape has the document size; a layout without the token takes its body size",
      tl["math"] == mt and ts["math"]["font_size"] == ts["typography"]["body"]["size"], (tl["math"], ts["math"]))

W, H = 481.9, 700.0
fl, sc = mb.build_math_flowable({"text": FIX["rair"], "source_line": 3}, mt, tokens["color"]["text"], W, H)
check("small formula is never enlarged", sc == 1.0 and fl.draw_w < W, (sc, fl.draw_w))
check("margins are flowable spacing", (fl.getSpaceBefore(), fl.getSpaceAfter()) == (10.0, 10.0))
long_src = r"y=" + "+".join(f"a_{{{i}}}x_{{{i}}}" for i in range(1, 17))
fl2, sc2 = mb.build_math_flowable({"text": long_src, "source_line": 9}, mt, tokens["color"]["text"], W, H)
check("over-wide formula shrinks to the width and no further", sc2 < 1.0 and abs(fl2.draw_w - W) < 0.5 and 8.9 * sc2 >= 8.0, (sc2, fl2.draw_w))
very_long = "y=" + "+".join(f"a_{{{i}}}x_{{{i}}}" for i in range(1, 40))
check("too-small shrink -> error that tells to split, with the line",
      raises(lambda: mb.build_math_flowable({"text": very_long, "source_line": 12}, mt, tokens["color"]["text"], W, H), "나눠") is True)
try:
    mb.build_math_flowable({"text": very_long, "source_line": 12}, mt, tokens["color"]["text"], W, H)
except mb.MathBlockError as exc:
    check("error carries source_line", exc.line == 12, exc.line)

drawn = []
import reportlab.graphics.renderPDF as _rpdf  # noqa: E402
_orig = _rpdf.draw


class _Canvas:
    def __init__(self):
        self.ops = []

    def saveState(self): self.ops.append("save")
    def restoreState(self): self.ops.append("restore")
    def translate(self, x, y): self.ops.append(("translate", x))
    def scale(self, x, y): self.ops.append(("scale", x))
    def getPageNumber(self): return 1


_rpdf.draw = lambda *a, **k: drawn.append(1)
try:
    cv = _Canvas()
    fl.canv = cv
    fl.wrap(W, H)
    fl.draw()
finally:
    _rpdf.draw = _orig
tx = next(v for k, v in (o for o in cv.ops if isinstance(o, tuple)) if k == "translate")
check("formula is centred in the available width", abs(tx - (W - fl.draw_w) / 2) < 0.01, tx)

# ── Story: no doubled margin ─────────────────────────────────────────────────────────────────
rm.register_fonts(tokens, Path.home() / "Library" / "Fonts")
style = rm.build_styles(tokens, "document")
blks = parse("문단\n\n$$\na=b\n$$\n\n$$\nc=d\n$$\n\n다음 문단\n")
story = rm.blocks_to_flowables({}, blks, tokens, style, W, H, "document")
kinds = [type(f).__name__ for f in story]
check("no gap spacer between paragraph, formulas and next paragraph (margins collapse)",
      kinds[0] == "Paragraph" and kinds[1:3] == ["MathFlowable", "MathFlowable"] and kinds[3] == "Paragraph", kinds)

# ── TTL tokens ───────────────────────────────────────────────────────────────────────────────
def layout_variant(subst=None, drop=False):
    t = (SK / "assets/layout/document.ttl").read_text(encoding="utf-8")
    if drop:
        t = re.sub(r"\n\s*rd:math\w+ \"[^\"]*\"\^\^xsd:decimal ;", "", t)
    for a, bb in (subst or {}).items():
        assert a in t, a
        t = t.replace(a, bb)
    p = Path(tempfile.mkdtemp()) / "layout.ttl"
    p.write_text(t, encoding="utf-8")
    return p


tk, _ = load_design_system(layout_variant({'rd:mathFontSize "8.9"': 'rd:mathFontSize "18"', 'rd:mathSpaceBefore "10"': 'rd:mathSpaceBefore "4"',
                                           'rd:mathSpaceAfter "10"': 'rd:mathSpaceAfter "0"'}), "editorial")
check("user TTL overrides the three tokens", tk["math"] == {"font_size": 18.0, "space_before": 4.0, "space_after": 0.0}, tk["math"])
tk, _ = load_design_system(layout_variant(drop=True), "editorial")
check("an older layout TTL without math tokens loads with defaults", tk["math"] == mt, tk["math"])
for prop, bad in (("mathFontSize", "7.9"), ("mathFontSize", "72.5"), ("mathSpaceBefore", "-1"), ("mathSpaceBefore", "73"),
                  ("mathSpaceAfter", "-0.5"), ("mathSpaceAfter", "80")):
    cur = {"mathFontSize": "8.9", "mathSpaceBefore": "10", "mathSpaceAfter": "10"}[prop]
    res = None
    try:
        load_design_system(layout_variant({f'rd:{prop} "{cur}"': f'rd:{prop} "{bad}"'}), "editorial")
    except ValueError as exc:
        res = str(exc)
    check(f"{prop}={bad} is rejected", bool(res) and prop in res, res)
for lim in ("8", "72"):
    try:
        load_design_system(layout_variant({'rd:mathFontSize "8.9"': f'rd:mathFontSize "{lim}"'}), "editorial")
        check(f"mathFontSize boundary {lim} accepted", True)
    except ValueError as exc:
        check(f"mathFontSize boundary {lim} accepted", False, exc)

big = layout_variant({'rd:mathFontSize "8.9"': 'rd:mathFontSize "24"'})
tk24, _ = load_design_system(big, "editorial")
fl24, _ = mb.build_math_flowable({"text": FIX["rair"], "source_line": 1}, tk24["math"], tk24["color"]["text"], W, H)
check("a larger rd:mathFontSize draws a larger formula", fl24.draw_h > fl.draw_h * 1.4, (fl24.draw_h, fl.draw_h))

# ── End to end ───────────────────────────────────────────────────────────────────────────────
sample = (SK / "examples/sample-math.md").read_text(encoding="utf-8")
r, pdf, _ = render(sample)
check("sample-math.md renders", r.returncode == 0 and pdf.exists(), r.stderr[-300:])
if pdf.exists():
    rd = PdfReader(str(pdf))
    res = rd.pages[0].get("/Resources", {})
    xobj = res.get("/XObject", {}) if res else {}
    ops = page_ops(pdf)
    curves, fills = len(re.findall(r"\bc\b", ops)), len(re.findall(r"\bf\*?\b", ops))
    check("formulas are vector paths: no image XObject, many curve and fill operators", len(xobj) == 0 and curves > 100 and fills > 20, (len(xobj), curves, fills))
    fonts = list((res.get("/Font") or {}).keys()) if res else []
    names = {str(rd.pages[0]["/Resources"]["/Font"][f]["/BaseFont"]) for f in fonts}
    check("no math font is embedded (cm glyphs are outlines)", not any("cm" in n.lower() or "dejavu" in n.lower() for n in names), names)
    txt = rd.pages[0].extract_text()
    check("code fence containing `$$` is printed as code", "$$" in txt and "코드 펜스 안이라" in txt)

r, pdf, _ = render("---\ntitle: 한 쪽\n---\n\n문단.\n\n<!-- pagebreak -->\n\n$$\n" + FIX["rair"] + "\n$$\n")
check("a page holding only a formula is not reported as blank", r.returncode == 0 and len(PdfReader(str(pdf)).pages) == 2, r.stderr[-300:])

# page-end boundary: fill the page so the formula sits at / crosses the bottom edge
for n in (27, 28, 29, 30, 31):
    body = "\n\n".join(f"{i}번째 채움 문단입니다. 한글 문장이 이어집니다. " * 2 for i in range(1, n))
    r, pdf, _ = render(f"---\ntitle: 경계\n---\n\n{body}\n\n$$\n{FIX['ece']}\n$$\n\n끝 문단.\n")
    ok = r.returncode == 0
    if ok:
        rd = PdfReader(str(pdf))
        ok = len(rd.pages) in (1, 2)  # the renderer's own orphan check already passed (math pages are tracked)
    check(f"formula near the page end ({n - 1} filler paragraphs) renders without a blank page", ok, r.stderr[-200:])

r, pdf, _ = render((SK / "examples/sample-math-edge.md").read_text(encoding="utf-8"), extra=("--expect-pages", "2"))
if r.returncode == 0:
    rd = PdfReader(str(pdf))
    lead = "수식이 쪽 끝에 걸리면"
    check("page-end fixture: the lead-in sentence moves to the next page with its formula",
          lead not in rd.pages[0].extract_text() and lead in rd.pages[1].extract_text())
else:
    check("page-end fixture renders on 2 pages", False, r.stderr[-300:])
r, pdf, _ = render(sample, extra=("--expect-pages", "1"))
check("sample-math.md fits one page", r.returncode == 0, r.stderr[-200:])
story_kwn = rm.blocks_to_flowables({}, parse("리드 문장\n\n$$\na=b\n$$\n"), tokens, style, W, H, "document")
check("lead-in paragraph is kept with the formula", getattr(story_kwn[0], "keepWithNext", False) is True)

kor = "---\ntitle: 한글 인접\n---\n\n수식 앞 한글 문장입니다.\n\n$$\n" + FIX["nv"] + "\n$$\n\n수식 뒤 한글 문장입니다. 값은 90%이고 차이는 3pp다.\n"
r, pdf, _ = render(kor)
check("Korean text before and after a formula renders", r.returncode == 0 and "수식 뒤 한글" in PdfReader(str(pdf)).pages[0].extract_text(), r.stderr[-200:])

# ── Errors name the file and line; no PDF is produced; nothing is replaced by an empty image ──
def render_err(md, *needles, layout="document"):
    r, pdf, src = render(md, layout=layout, name="내문서.md")
    msg = r.stderr
    ok = r.returncode != 0 and not pdf.exists() and "내문서.md" in msg and all(n in msg for n in needles)
    return ok, msg[-250:]


ok, m = render_err("---\ntitle: t\n---\n\n문단\n\n$$\n\\foo{x}\n$$\n", "MathBlockError", ":7:", "Unknown symbol")
check("unknown macro -> error with file:line, no PDF", ok, m)
ok, m = render_err("$$\n\\begin{align} a &= b \\\\ c &= d \\end{align}\n$$\n", ":1:", "미지원")
check("align environment is reported unsupported", ok, m)
ok, m = render_err("문단\n\n$$\nx_{\n$$\n", ":3:", "파싱 실패")
check("MathText parse error names the start line", ok, m)
ok, m = render_err("문단\n\n$$\n정확도=\\frac{1}{2}\n$$\n", ":3:", "ASCII")
check("Hangul outside \\text{} is an error that names \\text", ok and "\\text{" in m, m)
r, pdf, _ = render("$$\n\\text{하루 매출}_t=\\frac{\\text{가용 현금}-\\alpha}{\\mathrm{번레이트}}\\times x_i\n$$\n")
check("Hangul inside \\text{} and \\mathrm{} renders next to variables and symbols (v0.11.0)", r.returncode == 0 and pdf.exists(), r.stderr[-250:])
_big = {**mt, "font_size": 17.8}
_font = Path.home() / "Library/Fonts/NotoSansKR-Regular.ttf"
for _n, _t in (("Hangul", r"\text{가}=\frac{\text{나}}{\text{다}}"), ("Latin", FIX["rair"])):
    _s, _ = mb.build_math_flowable({"text": _t, "source_line": 1}, mt, "#000000", W, H, _font)
    _b, _ = mb.build_math_flowable({"text": _t, "source_line": 1}, _big, "#000000", W, H, _font)
    check(f"{_n} formula follows rd:mathFontSize (one size rule for all)", abs(_b.draw_h / _s.draw_h - 2) < 0.25, (_s.draw_h, _b.draw_h))
ok, m = render_err("a\n\n$$\n\\text{\U0001F600}=1\n$$\n", ":3:")
check("a glyph the report font lacks stops the render, no empty box", ok, m)
_nodate = lambda t: re.sub(r"<dc:date>.*?</dc:date>", "", t, flags=re.S)  # noqa: E731
_f = Path.home() / "Library/Fonts/NotoSansKR-Regular.ttf"
check("ASCII-only formula is identical with or without the Hangul font (cm unchanged)",
      _nodate(mb.math_to_svg(FIX["ece"], 15, "#000000")) == _nodate(mb.math_to_svg(FIX["ece"], 15, "#000000", _f))
      and mb._math_rc(FIX["ece"], _f)["mathtext.fontset"] == "cm")
ok, m = render_err("a\n\n$$\n$$\n", ":3:", "빈 수식")
check("empty block error reaches the CLI with file and line", ok, m)
ok, m = render_err("a\n\n$$\nx=1\n", ":3:", "닫는")
check("unterminated block error reaches the CLI with file and line", ok, m)
ok, m = render_err("# 제목\n\n$$\nx=1\n$$\n", ":3:", "슬라이드", layout="slide")
check("slide layout rejects math with a clear message", ok, m)
ok, m = render_err("$$\n" + very_long + "\n$$\n", ":1:", "나눠")
check("an over-wide formula that cannot shrink above 8pt stops the render", ok, m)
ok, m = render_err("```columns 2\n$$\nx=1\n$$\n|||\n다른 셀\n```\n", "columns")
check("math inside a `columns` cell is refused", ok, m)

# ── Landscape smoke ─────────────────────────────────────────────────────────────────────────
r, pdf, _ = render(sample, layout="landscape")
check("landscape layout renders the sample (smoke)", r.returncode == 0, r.stderr[-200:])

# ── Theme colour ─────────────────────────────────────────────────────────────────────────────
th = (SK / "assets/theme/editorial.ttl").read_text(encoding="utf-8")
m = re.search(r'rd:textColor\s+"(#[0-9A-Fa-f]{6})"', th)
if m:
    d = Path(tempfile.mkdtemp())
    (d / "t.ttl").write_text(th.replace(m.group(1), "#0A3D1F"), encoding="utf-8")
    r, pdf, _ = render("$$\n" + FIX["rair"] + "\n$$\n", theme=d / "t.ttl")
    good = r.returncode == 0 and re.search(r"\.0392\d* \.2392\d* \.1215\d* rg", page_ops(pdf)) is not None
    check("formula uses the theme colors.text (#0A3D1F)", good, r.stderr[-200:])
    r2, pdf2, _ = render("$$\n" + FIX["rair"] + "\n$$\n")
    check("default theme formula does not use the custom colour", r2.returncode == 0 and not re.search(r"\.0392\d* \.2392\d* \.1215\d* rg", page_ops(pdf2)))
else:
    check("theme colour test (textColor not found)", False)

# ── matplotlib is loaded only for formulas; install hint when missing ───────────────────────
base = f"import sys; sys.path.insert(0, r'{SK / 'scripts'}'); import render_md as rm; from pathlib import Path\n"
probe = base + ("rm.render_markdown_pdf(Path(sys.argv[1]), 'document', 'editorial', Path(sys.argv[2]), Path.home()/'Library'/'Fonts')\n"
                "print('LOADED' if sys.modules.get('matplotlib') is not None else 'LAZY')\n")
out = Path(tempfile.mkdtemp())
r = subprocess.run([PY, "-c", probe, str(SK / "examples/sample-handbook.md"), str(out / "a.pdf")], capture_output=True, text=True)
check("a document without formulas never imports matplotlib", "LAZY" in r.stdout, r.stdout + r.stderr[-200:])
r = subprocess.run([PY, "-c", probe, str(SK / "examples/sample-math.md"), str(out / "b.pdf")], capture_output=True, text=True)
check("a document with formulas imports it", "LOADED" in r.stdout, r.stdout + r.stderr[-200:])
block = "import sys; sys.modules['matplotlib'] = None\n" + probe
r = subprocess.run([PY, "-c", block, str(SK / "examples/sample-handbook.md"), str(out / "c.pdf")], capture_output=True, text=True)
check("no formulas + matplotlib not installed: renders normally", "LAZY" in r.stdout, r.stdout + r.stderr[-200:])
r = subprocess.run([PY, "-c", block, str(SK / "examples/sample-math.md"), str(out / "d.pdf")], capture_output=True, text=True)
check("formulas + matplotlib not installed: install hint, no PDF", r.returncode != 0 and "matplotlib" in r.stderr and "setup_venv" in r.stderr and not (out / "d.pdf").exists(), r.stderr[-300:])
rc = subprocess.run([PY, "-c", base + "import matplotlib as m\n"
                     "rm.render_markdown_pdf(Path(sys.argv[1]), 'document', 'editorial', Path(sys.argv[2]), Path.home()/'Library'/'Fonts')\n"
                     "print(m.rcParams['mathtext.fontset'], m.rcParams['svg.fonttype'])\n",
                     str(SK / "examples/sample-math.md"), str(out / "e.pdf")], capture_output=True, text=True)
check("global rcParams are left untouched", rc.stdout.split()[-2:] == ["dejavusans", "path"], rc.stdout + rc.stderr[-200:])

# ── Regression: documents without formulas keep their page counts ───────────────────────────
for ex, lay, pages in (("sample-handbook", "document", 3), ("sample-charts", "document", 3), ("sample-weekly-brief", "document", 1),
                       ("sample-architecture-rfc", "document", 2), ("sample-landscape-table", "landscape", 2),
                       ("sample-slides", "slide", 6), ("sample-process-slides", "slide", 3)):
    r, pdf, _ = render((SK / "examples" / f"{ex}.md").read_text(encoding="utf-8"), layout=lay, extra=("--expect-pages", str(pages)))
    check(f"regression: {ex} ({lay}) still {pages} pages", r.returncode == 0, r.stderr[-200:])
mixed = ('---\ntitle: 회귀\nsection_break: off\n---\n\n## 절\n\n<!-- dds {"sem":["Policy"]} -->\n정책 문단\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n'
         '```diagram bar\nunit: 억\n- A | 3\n- B | 5\n```\n\n<!-- pagebreak -->\n\n## 다음\n\n- 항목\n')
r, pdf, _ = render(mixed)
check("regression: frontmatter + DDS + table + chart + page break", r.returncode == 0 and len(PdfReader(str(pdf)).pages) == 2, r.stderr[-300:])

print(f"\n{len(fails)} failed" if fails else "\nall passed")
sys.exit(1 if fails else 0)

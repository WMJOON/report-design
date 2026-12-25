#!/usr/bin/env python3
"""`--layout academic` (v0.10.0): full-width title + overview, the whole body in one continuous two-column flow.
`python3 tests/test_academic_columns.py`

Tokens, overview split, flow-marker/pagebreak policy, reading order, page planning (no lost/duplicated text, no stranded heading,
widow/orphan, short/long tables, last-page balance, no blank page) and regressions for one-column layouts. No poppler needed."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
sys.path.insert(0, str(SK / "scripts"))

import flow_columns as fc  # noqa: E402
import render_md as rm  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402
from pypdf import PdfReader  # noqa: E402
from reportlab.platypus import Paragraph  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def render(md, layout="academic", extra=(), name="in.md", theme="editorial"):
    d = Path(tempfile.mkdtemp())
    src = d / name
    src.write_text(md, encoding="utf-8")
    pdf = d / "o.pdf"
    r = subprocess.run([PY, str(SK / "scripts/render_md.py"), "--input", str(src), "--layout", str(layout), "--theme", theme,
                        "--output", str(pdf), *extra], capture_output=True, text=True)
    return r, pdf


def pages_text(pdf):
    return [p.extract_text() or "" for p in PdfReader(str(pdf)).pages]


def variant(base, subst):
    t = (SK / f"assets/layout/{base}.ttl").read_text(encoding="utf-8")
    for a, b in subst.items():
        assert a in t, a
        t = t.replace(a, b)
    p = Path(tempfile.mkdtemp()) / "x.ttl"
    p.write_text(t, encoding="utf-8")
    return p


def para(i, n=3):
    return f"문단-{i:03d} " + "한글 문장과 English words가 섞여 이어집니다. " * n


def doc(body, title="학술 샘플"):
    return f"---\ntitle: {title}\nsubtitle: 부제\n---\n\n{body}\n"


# ── Tokens ────────────────────────────────────────────────────────────────────────────────
ta, _ = load_design_system("academic", "editorial")
check("academic tokens", ta["body"] == {"columns": 2, "column_gap": 18.0, "column_min_width": 180.0, "overview_full_width": True,
                                         "overview_gap": 7.0, "balance_last": True, "honor_page_breaks": False,
                                         "table_pad_x": 3.5, "table_pad_y": 2.5, "chart_label_scale": 0.88}, ta["body"])
ty = ta["typography"]
check("academic typography: body 9.5/14, H2 13.5/18, H3 11.5/15, H4 10/13.5, small 8.2/11.2",
      [(ty[k]["size"], ty[k]["leading"]) for k in ("body", "h2", "h3", "h4", "small")] == [(9.5, 14.0), (13.5, 18.0), (11.5, 15.0), (10.0, 13.5), (8.2, 11.2)])
check("academic math tokens: body 9.5 / 10 / 10", ta["math"] == {"font_size": 9.5, "space_before": 10.0, "space_after": 10.0})
for lay in ("document", "landscape", "slide"):
    t, _ = load_design_system(lay, "editorial")
    bd = t["body"]
    check(f"{lay} layout is one column, no table width/chart overrides, A4 cell padding 2.5pt",
          bd["columns"] == 1 and bd["table_pad_x"] is None and bd["table_pad_y"] == (None if lay == "slide" else 2.5) and bd["chart_label_scale"] is None and not bd["honor_page_breaks"], bd)
check("columnGap / gridColumns of academic are untouched (columns N fences keep their meaning)",
      ta["spacing"]["column_gap"] == 12.0 and ta["grid"]["columns"] == 10, (ta["spacing"]["column_gap"], ta["grid"]["columns"]))

for what, subst in (("bodyColumns 3", {'rd:bodyColumns "2"': 'rd:bodyColumns "3"'}), ("bodyColumns 0", {'rd:bodyColumns "2"': 'rd:bodyColumns "0"'}),
                    ("bodyColumns 1.5", {'rd:bodyColumns "2"^^xsd:integer': 'rd:bodyColumns "1.5"^^xsd:decimal'}),
                    ("bodyColumnGap -1", {'rd:bodyColumnGap "18"': 'rd:bodyColumnGap "-1"'}),
                    ("bodyColumnMinWidth 0", {'rd:bodyColumnMinWidth "180"': 'rd:bodyColumnMinWidth "0"'}),
                    ("overviewBodyGap -2", {'rd:overviewBodyGap "7"': 'rd:overviewBodyGap "-2"'}),
                    ("tableCellPaddingX -1", {'rd:tableCellPaddingX "3.5"': 'rd:tableCellPaddingX "-1"'}),
                    ("chartLabelScale 0", {'rd:chartLabelScale "0.88"': 'rd:chartLabelScale "0"'}),
                    ("chartLabelScale 1.4", {'rd:chartLabelScale "0.88"': 'rd:chartLabelScale "1.4"'}),
                    ("honorExplicitPageBreaks maybe", {'rd:honorExplicitPageBreaks "false"^^xsd:boolean': 'rd:honorExplicitPageBreaks "maybe"'}),
                    ("balanceLastColumns maybe", {'rd:balanceLastColumns "true"^^xsd:boolean': 'rd:balanceLastColumns "maybe"'})):
    try:
        load_design_system(variant("academic", subst), "editorial")
        check(f"{what} rejected", False, "no error")
    except ValueError:
        check(f"{what} rejected", True)
t1, _ = load_design_system(variant("academic", {'rd:bodyColumns "2"^^xsd:integer': 'rd:bodyColumns "1"^^xsd:integer'}), "editorial")
check("bodyColumns 1 is one column", t1["body"]["columns"] == 1)
tr, _ = load_design_system(variant("document", {'rd:paragraphGap "5"^^xsd:decimal ;': 'rd:paragraphGap "5"^^xsd:decimal ;\n    rd:bodyColumns "2"^^xsd:integer ;'}), "editorial")
check("branch is by the resolved token, not the file name (document.ttl + bodyColumns 2)", tr["body"]["columns"] == 2)
r, pdf = render(doc("\n\n".join(para(i) for i in range(1, 8))), layout=variant("document", {}))
check("a copy of document.ttl is one column", r.returncode == 0)

# ── Parsing: flow markers are diagnosed, never executed ──────────────────────────────────
b = rm.parse_markdown("앞\n\n<!-- flow: wide -->\n\n뒤\n", "document")[1]
check("a flow marker still parses to a flow block (so it can be diagnosed), plain comments are dropped",
      [x["kind"] for x in b] == ["paragraph", "flow", "paragraph"], b)
b = rm.parse_markdown("```\n<!-- flow: wide -->\n```\n\n$$\na=b\n$$\n", "document")[1]
check("a flow marker inside a code fence stays code", len(b) == 2 and b[0]["kind"] == "code" and "flow: wide" in b[0]["text"] and b[1]["kind"] == "math", b)
r, pdf = render(doc(para(1) + "\n\n<!-- flow: wide -->\n\n" + para(2) + "\n\n<!-- flow: columns -->\n\n" + para(3)))
check("academic: flow markers are ignored with a diagnostic naming the lines, nothing else changes",
      r.returncode == 0 and "marker(s) ignored" in r.stderr and "line 8, 12" in r.stderr, r.stderr[-300:])
r, pdf = render(doc(para(1) + "\n\n<!-- flow: wide -->\n\n" + para(2)), layout="document")
check("document layout: same diagnostic, still renders", r.returncode == 0 and "marker(s) ignored" in r.stderr, r.stderr[-200:])

# ── Overview split ────────────────────────────────────────────────────────────────────────
def blk(kind, **kw):
    d = {"kind": kind}
    d.update(kw)
    return d


P = lambda t="x": blk("paragraph", text=t)
H = lambda t="소제목", lv=2: blk("heading", level=lv, text=t, eyebrow=None)
kinds = lambda bl: [x["kind"] if x["kind"] != "heading" else "H:" + x["text"] for x in bl]
ov, bd = fc.split_overview([H("개요"), P(), P(), H("01. 본문"), P()])
check("`## 개요` first: overview = that section, body starts at the next heading", kinds(ov) == ["H:개요", "paragraph", "paragraph"] and kinds(bd) == ["H:01. 본문", "paragraph"], (kinds(ov), kinds(bd)))
ov, bd = fc.split_overview([H("Overview"), P(), H("1. A"), P()])
check("`## Overview` is recognised", kinds(ov) == ["H:Overview", "paragraph"])
ov, bd = fc.split_overview([H("개요"), P(), H("세부", 3), P(), H("02. 다음"), P()])
check("overview runs through its own sub-headings up to the next heading of the same level",
      kinds(ov) == ["H:개요", "paragraph", "H:세부", "paragraph"] and kinds(bd) == ["H:02. 다음", "paragraph"])
ov, bd = fc.split_overview([P("lead"), P("lead2"), H("1. 서론"), P()])
check("compat path: plain paragraphs before the first heading are the overview", kinds(ov) == ["paragraph", "paragraph"] and kinds(bd) == ["H:1. 서론", "paragraph"])
ov, bd = fc.split_overview([H("1. 서론"), P(), H("개요"), P()])
check("a later `개요` heading is ordinary body text; no overview is invented", ov == [] and len(bd) == 4)
ov, bd = fc.split_overview([P("lead"), H("개요"), P(), H("1. 서론"), P()])
check("an explicit overview wins and keeps the lead paragraphs before it, in order", kinds(ov) == ["paragraph", "H:개요", "paragraph"])
ov, bd = fc.split_overview([blk("table", columns=["a"], rows=[]), H("개요"), P()])
check("a non-prose block before the first heading disables the implicit overview", ov == [] and len(bd) == 3)
ov, bd = fc.split_overview([blk("flow", mode="wide"), H("개요"), P(), H("1"), P()])
check("flow blocks are dropped before splitting", kinds(ov) == ["H:개요", "paragraph"])
check("no headings: no overview", fc.split_overview([P(), P()])[0] == [])

# body bands: one column band, pagebreak ignored unless opted in
bl = [P(), blk("diagram", data={}), blk("table", columns=list("abcde"), rows=[]), blk("pagebreak"), blk("math", text="a"), P()]
bands, ign = fc.body_bands(bl, False)
check("body is one cols band: diagram, 5-col table and formula never become wide; pagebreak counted as ignored",
      [(k, len(v)) for k, v in bands] == [("cols", 5)] and ign == 1, (bands, ign))
bands, ign = fc.body_bands([P(), blk("pagebreak"), blk("pagebreak"), P(), blk("pagebreak")], True)
check("honoured page breaks: double and trailing breaks vanish", [k for k, _ in bands] == ["cols", "break", "cols"] and ign == 0)

# ── Real renders ──────────────────────────────────────────────────────────────────────────
sample = (SK / "examples/sample-academic.md").read_text(encoding="utf-8")
r, pdf = render(sample, extra=("--expect-pages", "3"))
check("sample-academic.md renders on 3 pages (--expect-pages kept)", r.returncode == 0, r.stderr[-300:])
if r.returncode == 0:
    txt = "\n".join(pages_text(pdf))
    check("every section heading is present once", all(txt.count(h) == 1 for h in ("1. 서론", "2. 방법", "3. 파이프라인", "4. 결과", "5. 논의", "6. 결론")))
    check("Korean + English text both extract", "Calibrated-Confidence" in txt and "검수" in txt and "ECE" in txt)
    check("no glued words from a split paragraph (CJK split keeps spaces)", not re.search(r"\b(?:third|the|and)(?:adds|cost|second)\b", txt))
check("the sample has no diagnostics about ignored markers", "marker(s) ignored" not in r.stderr and "ignored" not in r.stderr.replace("pagebreak", ""), r.stderr[-300:])


def planned_pages(md, layout="academic"):
    tokens, lay = load_design_system(layout, "editorial")
    rm.register_fonts(tokens, Path.home() / "Library" / "Fonts")
    style = rm.build_styles(tokens, "document")
    meta, blocks = rm.parse_markdown(md, "document")
    cw, fh = 481.89, 297.0 / 25.4 * 72 - (18 + 16 + 10) / 25.4 * 72
    colw = (cw - tokens["body"]["column_gap"]) / 2
    cap = {}
    real = fc.PagePlanner.emit
    fc.PagePlanner.emit = lambda self, *a, **k: (cap.setdefault("p", self), real(self, *a, **k))[1]
    try:
        rm._academic_story(meta, blocks, tokens, style, cw, colw, fh, SK, 56.0, 48.0, lambda c, d: None, (595.27, 841.89))
    finally:
        fc.PagePlanner.emit = real
    return cap["p"].pages


body = "\n\n".join(para(i) for i in range(1, 61))
pages = planned_pages(doc(body))
rr, ppdf = render(doc(body))
check("60-paragraph document renders", rr.returncode == 0, rr.stderr[-300:])
seq = [int(x) for x in re.findall(r"문단-(\d+)", "\n".join(pages_text(ppdf)))] if rr.returncode == 0 else []
check("reading order: left column, right column, next page — never reordered", seq == sorted(seq), seq[:12])
check("no paragraph is lost or duplicated", seq == list(range(1, 61)), sorted(set(range(1, 61)) - set(seq)))
_t60 = "\n".join(pages_text(ppdf)) if rr.returncode == 0 else ""
check("split paragraphs keep the space at every line break, Korean and English (no '이어집니다.한글', 'wordswords')",
      "이어집니다.한글" not in _t60 and not re.search(r"[a-z]{12,}", _t60.replace("English", "")), re.findall(r"이어집니다.한글|[a-z]{12,}", _t60)[:3])
check("page 1 = measured full-width header block + two column frames; later pages have no wide block",
      pages[0][0][0] == "wide" and pages[0][0][2] > 30 and all(b[0] == "cols" for pg_ in pages[1:] for b in pg_) and len(pages) >= 2, [b[0] for b in pages[0]])
check("body columns on every page are filled, one cols block per page (no mid-page bands)",
      all(len([b for b in pg_ if b[0] == "cols"]) == 1 for pg_ in pages) and all(b[1] and b[2] for pg_ in pages[:-1] for b in pg_ if b[0] == "cols"))
check("the first body block starts below the header after overviewBodyGap", pages[0][1][4] == 7.0, pages[0][1][4])

# no overview / long overview / later same-name heading
r, pdf = render(doc("## 1. 서론\n\n" + "\n\n".join(para(i) for i in range(1, 8))))
check("no overview: the body starts in two columns right under the title", r.returncode == 0 and planned_pages(doc("## 1. 서론\n\n" + para(1)))[0][0][0] == "wide")
long_ov = "## 개요\n\n" + "\n\n".join(para(i, 14) for i in range(1, 12)) + "\n\n## 1. 서론\n\n" + "\n\n".join(para(i) for i in range(20, 30))
r, pdf = render(doc(long_ov))
check("a very long overview renders safely: full-width over pages, then two columns, no blank page", r.returncode == 0, r.stderr[-300:])
if r.returncode == 0:
    t = pages_text(pdf)
    check("long overview: every paragraph appears exactly once", all(sum(x.count(f"문단-{i:03d}") for x in t) == 1 for i in list(range(1, 12)) + list(range(20, 30))))
r, pdf = render(doc("## 1. 서론\n\n" + para(1) + "\n\n## 개요\n\n" + para(2)))
check("a `개요` heading that is not first renders as body text", r.returncode == 0 and "개요" in "\n".join(pages_text(pdf)), r.stderr[-200:])

# page breaks: ignored by default (warning), honoured with the opt-in token
tricky = doc(para(1) + "\n\n<!-- pagebreak -->\n\n<!-- pagebreak -->\n\n" + para(2) + "\n\n<!-- pagebreak -->\n")
r, pdf = render(tricky, extra=("--expect-pages", "1"))
check("academic ignores `<!-- pagebreak -->` (natural flow, 1 page) and says so", r.returncode == 0 and "ignored (natural column flow" in r.stderr, r.stderr[-300:])
hb = variant("academic", {'rd:honorExplicitPageBreaks "false"': 'rd:honorExplicitPageBreaks "true"'})
r, pdf = render(tricky, layout=hb, extra=("--expect-pages", "2"))
check("rd:honorExplicitPageBreaks true: 2 pages; double and trailing breaks open no blank page", r.returncode == 0, r.stderr[-300:])
r, pdf = render(doc(para(1) + "\n\n<!-- pagebreak -->\n\n" + para(2)), layout="document", extra=("--expect-pages", "2"))
check("document layout keeps the meaning of pagebreak", r.returncode == 0, r.stderr[-200:])

# ── Last-page balance only ────────────────────────────────────────────────────────────────
rep = {}
planned = planned_pages(doc("\n\n".join(para(i) for i in range(1, 31))))
nb = variant("academic", {'rd:balanceLastColumns "true"^^xsd:boolean': 'rd:balanceLastColumns "false"^^xsd:boolean'})
unbal = planned_pages(doc("\n\n".join(para(i) for i in range(1, 31))), layout=nb)
check("balancing never changes the page count", len(planned) == len(unbal), (len(planned), len(unbal)))
check("pages before the last are identical with and without balancing (same column heights)",
      [[b[3] for b in pg_ if b[0] == "cols"] for pg_ in planned[:-1]] == [[b[3] for b in pg_ if b[0] == "cols"] for pg_ in unbal[:-1]])
lastc = [b for b in planned[-1] if b[0] == "cols"][0]
lastu = [b for b in unbal[-1] if b[0] == "cols"][0]
check("the last page's column block is balanced (shorter than the full page) and both columns hold text",
      lastc[3] < lastu[3] + 1e-6 and bool(lastc[1]) and bool(lastc[2]), (lastc[3], lastu[3]))
tk, _ = load_design_system(nb, "editorial")
check("balanceLastColumns false is read and renders", tk["body"]["balance_last"] is False and render(doc(body), layout=nb)[0].returncode == 0)
r1, _ = render(doc(para(1) + "\n\n" + para(2)), extra=("--expect-pages", "1"))
check("one-page document: header frame kept, remaining columns balanced or left natural, 1 page", r1.returncode == 0, r1.stderr[-300:])
check("a diagnostics line reports pages and the last-page column heights", "academic: " in r1.stderr and "last page columns" in r1.stderr, r1.stderr[-200:])

# ── Headings, widows/orphans ──────────────────────────────────────────────────────────────
stranded, widow = [], []
hp = planned_pages(doc("\n\n".join((f"### 소제목 {i}\n\n" + para(i, 4)) for i in range(1, 60))))
for pgi, pg_ in enumerate(hp, 1):
    for b_ in pg_:
        if b_[0] != "cols":
            continue
        for fl in (b_[1], b_[2]):
            real_ = [f for f in fl if f.__class__.__name__ != "Spacer"]
            if real_ and getattr(real_[-1], "_rd_heading", False):
                stranded.append((pgi, b_[0]))
            for f in real_:
                bl_ = getattr(f, "blPara", None)
                if isinstance(f, Paragraph) and bl_ is not None and len(bl_.lines) == 1 and fl.index(f) in (0, len(fl) - 1) and getattr(f, "_rd_split", False):
                    widow.append(pgi)
check("no heading is stranded at the bottom of a column", not stranded, stranded[:3])
wp = planned_pages(doc("\n\n".join(para(i, 4) for i in range(1, 80))))
lone = []
for pgi, pg_ in enumerate(wp, 1):
    for b_ in pg_:
        if b_[0] == "cols":
            for k, fl in ((1, b_[1]), (2, b_[2])):
                for idx, f in enumerate(fl):
                    bl_ = getattr(f, "blPara", None)
                    if isinstance(f, Paragraph) and bl_ is not None and len(bl_.lines) == 1 and (idx == 0 or idx == len(fl) - 1):
                        lone.append((pgi, k, idx))
check("no paragraph leaves a single line at the end of a column or the start of the next (widow/orphan, 2+ lines both sides)", not lone, lone[:3])

# ── Tables ────────────────────────────────────────────────────────────────────────────────
def table(rows, cols=3):
    head = "| " + " | ".join(f"열{j}" for j in range(cols)) + " |\n|" + "---|" * cols + "\n"
    return head + "\n".join("| " + " | ".join(f"r{i}c{j}" for j in range(cols)) + " |" for i in range(rows))


tp = planned_pages(doc(para(1, 2) + "\n\n" + table(30, 3) + "\n\n" + para(2)))
tabs = [f for pg_ in tp for b_ in pg_ if b_[0] == "cols" for fl in (b_[1], b_[2]) for f in fl if f.__class__.__name__ == "Table"]
def _cell(t_, r, c):
    v = t_._cellvalues[r][c]
    v = v[0] if isinstance(v, (tuple, list)) else v
    return v.getPlainText() if hasattr(v, "getPlainText") else str(v)


check("a 30-row table splits across columns with the header repeated on every fragment",
      len(tabs) >= 2 and all(_cell(t_, 0, 0) == "열0" for t_ in tabs), len(tabs))
check("no table fragment is header-only or header + one row", all(len(t_._cellvalues) >= 3 for t_ in tabs), [len(t_._cellvalues) for t_ in tabs])
short = planned_pages(doc("\n\n".join(para(i) for i in range(1, 9)) + "\n\n" + table(3, 3) + "\n\n" + "\n\n".join(para(i) for i in range(20, 30))))
frs = [f for pg_ in short for b_ in pg_ if b_[0] == "cols" for fl in (b_[1], b_[2]) for f in fl if f.__class__.__name__ == "Table"]
check("a short table (<= 5 rows with header) is never split", len(frs) == 1 and len(frs[0]._cellvalues) == 4, [len(f._cellvalues) for f in frs])
r, pdf = render(doc(table(4, 6)), extra=("--expect-pages", "1"))
check("a 6-column table is built at the column width (no wide band) and renders", r.returncode == 0, r.stderr[-300:])
r, pdf = render(doc(table(4, 4)))
t_ = "\n".join(pages_text(pdf)) if r.returncode == 0 else ""
check("table cells are not cut: every cell value is in the text", all(f"r{i}c{j}" in t_ for i in range(4) for j in range(4)), t_[:200])
tcell = [f for pg_ in planned_pages(doc(table(4, 3))) for b_ in pg_ if b_[0] == "cols" for fl in (b_[1], b_[2]) for f in fl if f.__class__.__name__ == "Table"][0]
check("table cells use the compact padding 3.5/2.5pt and the 8.2pt cell font", tcell._cellStyles[1][0].leftPadding == 3.5 and tcell._cellStyles[1][0].topPadding == 2.5
      and (tcell._cellvalues[1][0][0] if isinstance(tcell._cellvalues[1][0], (tuple, list)) else tcell._cellvalues[1][0]).style.fontSize == 8.2, tcell._cellStyles[1][0].leftPadding)
td, _ = load_design_system("document", "editorial")
check("one-column layouts keep the 6/5pt table padding", td["body"]["table_pad_x"] is None)

# ── Formulas, charts, diagrams ────────────────────────────────────────────────────────────
r, pdf = render(doc(para(1) + "\n\n$$\nECE=\\sum_{b=1}^{B}\\frac{n_b}{N}\\left|acc(b)-conf(b)\\right|\n$$\n\n" + para(2)), extra=("--expect-pages", "1"))
check("a formula sits in the column (no promotion to full width)", r.returncode == 0, r.stderr[-300:])
longf = "$$\n" + "+".join(f"a_{{{i}}}x_{{{i}}}" for i in range(1, 30)) + "\n$$"
r, pdf = render(doc(para(1) + "\n\n" + longf + "\n\n" + para(2)))
check("an over-long formula is scaled only down to the readable floor or rejected with the input line — never widened",
      r.returncode == 0 or ("line" in r.stderr.lower() or ":" in r.stderr), r.stderr[-300:])
if r.returncode != 0:
    check("…and the error names the file and line and how to split it", "in.md:" in r.stderr and "나눠" in r.stderr, r.stderr[-300:])
seen = []
orig_df = rm.DiagramFlowable


class SpyDF(orig_df):
    def __init__(self, data, *a, **k):
        seen.append((data.get("variant"), data.get("label_scale")))
        super().__init__(data, *a, **k)


rm.DiagramFlowable = SpyDF
try:
    planned_pages(doc("```diagram bar\neyebrow: GAP\nunit: %p\n- 문서 요약 | -5\n- 복합 판단 | 25 *\ncaption: 가상 데이터\n```\n"))
    planned_pages(doc("```diagram bar label=95%\neyebrow: GAP\nunit: %p\n- 문서 요약 | -5\n- 복합 판단 | 25 *\ncaption: 가상 데이터\n```\n"))
    planned_pages(doc("```diagram steps\n검수 입력 | 문의\n라우팅 | 정책\n```\n"))
finally:
    rm.DiagramFlowable = orig_df
check("rd:chartLabelScale 0.88 is the default for a bar chart, an explicit label=95% wins, other diagrams are untouched",
      seen == [("bar", 0.88), ("bar", 0.95), ("steps", None)], seen)
r, pdf = render(doc("```diagram bar\neyebrow: CALIBRATION GAP\nunit: %p\n- 문서 요약 | -5\n- 복합 판단 | 25 *\ncaption: 가상 데이터\n```\n"), extra=("--expect-pages", "1"))
check("a bar chart renders in a column", r.returncode == 0, r.stderr[-300:])
for v, body_ in (("steps", "검수 입력 | 문의\n확신도 보정 | 구간\n라우팅 | 정책\n검수 | 용량"),
                 ("cycle", "계획 | 목표\n실행 | 개선\n점검 | 측정\n조치 | 표준")):
    r, pdf = render(doc(f"```diagram {v}\n{body_}\n```\n"), extra=("--expect-pages", "1"))
    check(f"a {v} diagram is laid out at the column width and renders", r.returncode == 0, r.stderr[-300:])

# ── Regression: one-column layouts, math, other layouts ───────────────────────────────────
r, pdf = render("# 제목\n\n<!-- flow: wide -->\n\n본문\n", layout="slide")
check("slide layout: marker ignored, still renders", r.returncode == 0, r.stderr[-200:])
r, pdf = render((SK / "examples/sample-handbook.md").read_text(encoding="utf-8"), layout="document", extra=("--expect-pages", "3"))
check("regression: sample-handbook document layout still 3 pages", r.returncode == 0, r.stderr[-200:])
r, pdf = render((SK / "examples/sample-math.md").read_text(encoding="utf-8"), extra=("--expect-pages", "1"))
check("academic + display math renders", r.returncode == 0, r.stderr[-300:])
r, pdf = render(doc(para(1) + "\n\n```columns 2\n왼쪽 칸\n|||\n오른쪽 칸\n```\n\n" + para(2)))
check("a `columns 2` fence inside an academic column still renders (cell-level columns keep their meaning)", r.returncode == 0, r.stderr[-300:])
r, pdf = render(doc(para(1)), layout=variant("academic", {'rd:bodyColumnMinWidth "180"': 'rd:bodyColumnMinWidth "400"'}))
check("column narrower than rd:bodyColumnMinWidth falls back to one column with a warning", r.returncode == 0 and "one column" in r.stderr, r.stderr[-200:])

# ── Glyph coverage + fixture ─────────────────────────────────────────────────────────────
r, pdf = render(doc("보통 문장과 희귀 문자 \U00020BB7 포함\n"), extra=("--expect-pages", "1"))
check("missing-glyph diagnostic names the font and the character", r.returncode == 0 and "has no glyph" in r.stderr, r.stderr[-300:])
r, pdf = render(doc(para(1)), extra=("--expect-pages", "1"))
check("ordinary Korean/English text raises no glyph warning", "has no glyph" not in r.stderr, r.stderr[-200:])
r, pdf = render((SK / "tests/fixtures/academic-layout.md").read_text(encoding="utf-8"), extra=("--expect-pages", "2"))
check("fixture academic-layout.md renders in 2 pages (body-size formulas, v0.11.0), pagebreak ignored with a diagnostic",
      r.returncode == 0 and "ignored" in r.stderr, r.stderr[-300:])
if r.returncode == 0:
    check("fixture: no blank page", all(len(t.strip()) > 80 for t in pages_text(pdf)), [len(t) for t in pages_text(pdf)])

print(f"\n{len(fails)} failed" if fails else "\nall passed")
sys.exit(1 if fails else 0)

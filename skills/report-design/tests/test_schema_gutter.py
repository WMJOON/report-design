#!/usr/bin/env python3
"""Column gaps and edge routes of schema / architecture (v0.9.10).

Run: `.venv/bin/python tests/test_schema_gutter.py`.
- the gap between columns holds the longest label of an edge between neighbouring columns with >= EDGE_MIN_RUN of line on
  each side of its white-out box; inputs whose old gap was wide enough keep it (same bytes)
- a path that would cross a table / node is re-routed through the gaps and the channels between rows
- a wider gap that overflows the cell is fitted by the v0.9.10 ratio fit (not an error)
- an unavoidable crossing keeps the old path and warns
"""
import contextlib
import io
import re
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import render_md as rm  # noqa: E402
import svg_diagrams as sd  # noqa: E402
from diagram_components import diagram_text_factor, slide_ladder  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


TOK = {lay: load_design_system(lay, "editorial")[0] for lay in ("slide", "document")}
rm.register_fonts(TOK["slide"], Path.home() / "Library" / "Fonts")

CAP = {}
_route, _label_box, _arrow = sd._route, sd._Svg.label_box, sd._Svg.arrow


def rec_route(edges, boxes, gutter, *rest):
    CAP.update(boxes=boxes, gutter=gutter)
    return _route(edges, boxes, gutter, *rest)


def rec_label(self, x, y, t, size, fill, bold=True):
    CAP.setdefault("labels", []).append((x, y, t, size, bold))
    return _label_box(self, x, y, t, size, fill, bold)


def rec_arrow(self, pts, color, sw, dashed=False):
    CAP.setdefault("paths", []).append([tuple(p) for p in pts])
    return _arrow(self, pts, color, sw, dashed)


sd._route, sd._Svg.label_box, sd._Svg.arrow = rec_route, rec_label, rec_arrow


def build(variant, body, width, lay="slide", fit=1.0):
    CAP.clear()
    tok = TOK[lay]
    pal = dict(tok["diagram_palette"], viz=tok.get("viz_palette", {}), concepts=None)
    sd.build_svg_diagram(variant, body, width, pal, presentation=lay == "slide", text_factor=diagram_text_factor(tok),
                         ladder=slide_ladder(tok), fit_scale=fit)
    return dict(CAP)


def build_fit(variant, body, width, lay="slide"):
    """As the renderer does (v0.9.10): on an overflow, lay out again at text x available / needed."""
    fit = 1.0
    for _ in range(6):
        try:
            cap = build(variant, body, width, lay, fit)
            return cap, fit
        except sd.SvgOverflow as exc:
            fit *= min(exc.avail / exc.need, 0.98) * 0.998
    raise AssertionError("no fit")


def runs(cap):
    """(label, left run, right run) for every label on a horizontal straight edge: line length beside the white-out box."""
    out = []
    for x, y, t, size, bold in cap.get("labels", []):
        tw = sd._label_width(t, size, bold)
        for pts in cap["paths"]:
            if len(pts) == 2 and abs(pts[0][1] - pts[1][1]) < 0.01 and abs(pts[0][1] - (y + 2.2)) < 0.05:
                lo, hi = min(pts[0][0], pts[1][0]), max(pts[0][0], pts[1][0])
                if lo <= x <= hi:
                    out.append((t, (x - tw / 2 - PAD) - lo, hi - (x + tw / 2 + PAD)))
    return out


def crossings(cap):
    rects = [(b["x"], b["y"], b["w"], b["h"]) for b in cap["boxes"].values()]
    return [p for p in cap["paths"] if sd.path_hits(p, rects)]


SCHEMA = """eyebrow: SCHEMA · 가상 주문 구조
- table 주문 | public | 1,1
  - id | PK | uuid
  - customer_id | FK | uuid
- table 주문 품목 | public | 2,1
  - id | PK | uuid
  - order_id | FK | uuid
- table 상품 | public | 3,1
  - id | PK | uuid
  - name | NN | text
- table 고객 | public | 1,2
  - id | PK | uuid
  - email | UQ | text
- table 배송 | public | 2,2
  - id | PK | uuid
- 주문 품목 > 주문 | order_item_code
- 고객 > 상품 | 관심 상품
- 배송 > 주문 | 주문 참조
"""
ARCH = """eyebrow: ARCH · 가상 흐름
- group 접수 영역 | 1
- group 처리 영역 | 2-3
- 접수 | 요청 수신 | 1,1
- 검증 | 형식 확인 | 2,1
- 저장 | 이력 기록 | 3,1
- 알림 | 결과 안내 | 1,2
- 집계 | 통계 | 2,2
- 접수 > 검증 | request_payload_check
- 알림 > 저장 | 결과 반영
"""
RUN, PAD = getattr(sd, "EDGE_MIN_RUN", 10.0), getattr(sd, "LABEL_BOX_PAD", 2.5)  # (defaults: run against older code)
MIN = RUN - 0.01

# ── 1. gap: label with >= EDGE_MIN_RUN of line on each side ───────────────────────────────────────────────────────
for variant, body, width, name in (("schema", SCHEMA, 858.0, "schema 16:9 full width"),
                                   ("schema", SCHEMA, 508.0, "schema 16:9 4/6 cell (ratio fit)"),
                                   ("schema", SCHEMA, 481.0, "schema A4 (ratio fit)"),
                                   ("architecture", ARCH, 858.0, "architecture 16:9 with zones")):
    cap, fit = build_fit(variant, body, width, "document" if "A4" in name else "slide")
    print(f"     ({name}: text at {fit:.0%})")
    r = runs(cap)
    long = [x for x in r if x[0] in ("order_item_code", "request_payload_check")]
    check(f"{name}: the long label sits on a straight edge", len(long) == 1, r)
    check(f"{name}: >= {RUN:g}pt of line on both sides of every straight-edge label",
          all(a >= MIN and b >= MIN for _, a, b in r), [(t, round(a, 1), round(b, 1)) for t, a, b in r])
    check(f"{name}: no path crosses a box", not crossings(cap), crossings(cap))

e = ""
try:
    build("schema", SCHEMA, 508.0)
except sd.SvgOverflow as exc:
    e = exc
check("4/6 cell at 100%: the gap overflows as SvgOverflow on the label width", isinstance(e, sd.SvgOverflow)
      and "gap between columns" in str(e) and e.need < 100 and e.avail > 0, e)

# ── 2. unaffected inputs keep the old gap (bytes) ─────────────────────────────────────────────────────────────────
ex = (SK / "examples" / "sample-architecture-schema.md").read_text(encoding="utf-8")
blocks = re.findall(r"```diagram (schema|architecture)\n(.*?)```", ex, re.S)
for variant, body in blocks:
    for lay, width in (("slide", 858.0), ("document", 481.0)):
        try:
            cap = build_fit(variant, body, width, lay)[0]
        except AssertionError:
            continue
        check(f"example {variant} ({lay}): no path crosses a box", not crossings(cap), crossings(cap))
if not hasattr(sd, "_edge_gutter"):
    check("_edge_gutter exists", False)
    print(f"\n{len(fails)} failed")
    sys.exit(1)
old_s = sd._edge_gutter(50.0, 200.0, {"a": 1, "b": 2}, [{"src": "a", "dst": "b", "label": "짧음", "focal": False}], 9.0, "t")
check("short label (16pt + 25 < old 50pt gap): the old gap is returned unchanged", old_s == 50.0, old_s)
same_col = sd._edge_gutter(30.0, 200.0, {"a": 1, "b": 1}, [{"src": "a", "dst": "b", "label": "아주 긴 세로선 라벨입니다", "focal": False}],
                           9.0, "t")
check("a label within one column does not widen the gap", same_col == 30.0, same_col)
far = sd._edge_gutter(30.0, 200.0, {"a": 1, "b": 3}, [{"src": "a", "dst": "b", "label": "아주 긴 라벨 두 열 건너기", "focal": False}],
                      9.0, "t")
check("a label over 2+ columns does not widen the gap", far == 30.0, far)
lw = sd._label_width("order_item_code", 9.0)
wide = sd._edge_gutter(30.0, 400.0, {"a": 1, "b": 2}, [{"src": "a", "dst": "b", "label": "order_item_code", "focal": False}], 9.0, "t")
check("neighbouring columns: gap = label + 2 x (min run + box pad)", abs(wide - (lw + 2 * (RUN + PAD))) < 1e-6)

# ── 3. unavoidable crossing warns and keeps the old path ──────────────────────────────────────────────────────────
ONE_ROW = """- table A | t | 1,1
  - id | PK | uuid
- table B | t | 2,1
  - id | PK | uuid
- table C | t | 3,1
  - id | PK | uuid
- A > C | 건너뛰기
"""
buf = io.StringIO()
with contextlib.redirect_stderr(buf):
    cap = build("schema", ONE_ROW, 858.0)
check("one row, A > C over B: no free route -> warning", "A > C crosses a box" in buf.getvalue(), buf.getvalue())

# ── 4. render: the 4/6 cell is fitted by the ratio fit and renders ────────────────────────────────────────────────
deck = "## S\n\n````columns 2 4/6\n- 가상\n|||\n```diagram schema\n" + SCHEMA + "```\n````\n"
with tempfile.TemporaryDirectory() as tmp:
    md = Path(tmp) / "s.md"
    md.write_text(deck, encoding="utf-8")
    buf = io.StringIO()
    err = ""
    with contextlib.redirect_stderr(buf):
        try:
            rm.render_markdown_pdf(md, "slide", "editorial", Path(tmp) / "s.pdf", Path.home() / "Library" / "Fonts")
        except Exception as exc:  # noqa: BLE001
            err = str(exc)
    m = re.search(r"text fitted to (\d+)%", buf.getvalue())
    check("4/6 cell renders through the v0.9.10 ratio fit", not err and m and int(m.group(1)) >= 60, (err, buf.getvalue()))

print(f"\n{len(fails)} failed" if fails else "\nALL PASS")
sys.exit(1 if fails else 0)

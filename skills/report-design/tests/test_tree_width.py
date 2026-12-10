#!/usr/bin/env python3
"""Tree second-level count follows the cell width; wrap=on puts an overflowing row in two rows (v0.9.8).

Run: `.venv/bin/python tests/test_tree_width.py`.
- tree_l1_limit: >= 6 Hangul title characters per card line, never below the old 5, at most 8 in one row
- parse: up to 8 children (16 with wrap=on); wrap= is tree-only
- a half 16:9 cell holds 5, the full width 8; 6 in a half cell stops with a hint, or wraps to 3 + 3 with wrap=on
- wrap=on on a tree that fits one row changes nothing
"""
import sys
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import diagram_components as dc  # noqa: E402
import render_md as rm  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


def err_of(fn):
    try:
        fn()
    except Exception as e:  # noqa: BLE001
        return str(e)
    return ""


TOK = {lay: load_design_system(lay, "editorial")[0] for lay in ("slide", "document")}
rm.register_fonts(TOK["slide"], Path.home() / "Library" / "Fonts")
NAMES = ["주문", "배송", "결제", "회원", "혜택", "상담", "정산", "리뷰", "쿠폰", "포인트", "알림", "문의", "환불", "교환",
         "선물", "구독", "광고"]


def tree(n):
    return "eyebrow: TREE\n- 가상 서비스 | 전체 분류\n" + "".join(f"  - {x} 분류\n    - {x} 조회\n" for x in NAMES[:n])


def flow(n, avail, wrap=False, lay="slide"):
    data = rm.parse_diagram_block("tree", tree(n), lay, 1.0, wrap)
    f = dc.DiagramFlowable(data, TOK[lay], presentation=lay == "slide")
    f.wrap(avail, 2000)
    return f


# ---- 1. limit from the readability floor ---------------------------------------------------------------------------------
S = 1.35
lim = dc.tree_l1_limit
for w, want in ((818, 8), (468, 5), (374, 5), (226, 5)):
    check(f"16:9 inner width {w}pt holds {want}", lim(w, 10.5, 10 * S, 7 * S, 5, 8) == want, lim(w, 10.5, 10 * S, 7 * S, 5, 8))
check("A4 full width (475pt) holds 6", lim(475, 9.07, 10, 7, 5, 8) == 6, lim(475, 9.07, 10, 7, 5, 8))
check("A4 landscape full width (722pt) holds 8", lim(722, 9.07, 10, 7, 5, 8) == 8, lim(722, 9.07, 10, 7, 5, 8))
check("never below the old fixed limit (narrow cell keeps 5)", lim(100, 10.5, 13.5, 9.45, 5, 8) == 5)

# ---- 2. parse caps --------------------------------------------------------------------------------------------------------
check("8 children parse", err_of(lambda: rm.parse_diagram_block("tree", tree(8), "slide")) == "")
e = err_of(lambda: rm.parse_diagram_block("tree", tree(9), "slide"))
check("9 children rejected without wrap (cap 8)", "requires 2 to 8" in e, e)
check("9 children parse with wrap=on", err_of(lambda: rm.parse_diagram_block("tree", tree(9), "slide", 1.0, True)) == "")
e = err_of(lambda: rm.parse_diagram_block("tree", tree(17), "slide", 1.0, True))
check("17 children rejected with wrap=on (cap 16)", "requires 2 to 16" in e, e)
check("wrap=on parsed out of the options", rm._split_wrap_option(" wrap=on label=85%", "tree") == (" label=85%", True))
check("wrap=off accepted", rm._split_wrap_option(" wrap=off", "tree")[1] is False)
e = err_of(lambda: rm._split_wrap_option(" wrap=on", "steps"))
check("wrap=on is tree-only", "tree only" in e, e)

# ---- 3. width-dependent check and two-row layout ------------------------------------------------------------------------
HALF, FULL = 374 + 40, 818 + 40  # avail widths: inner + 2 x 20pt slide frame padding
check("half 16:9 cell: 5 children render", err_of(lambda: flow(5, HALF)) == "")
e = err_of(lambda: flow(6, HALF))
check("half 16:9 cell: 6 children stop and suggest wrap=on / a wider cell", "holds 5" in e and "wrap=on" in e, e)
check("full 16:9 width: 8 children render in one row", "rows" not in flow(8, FULL)._layout.get("detail", {}) and
      err_of(lambda: flow(8, FULL)) == "")
fw = flow(6, HALF, wrap=True)
rows = fw._layout["detail"].get("rows")
check("half cell + wrap=on: 6 children in two rows of 3", rows is not None and [len(r["l1"]) for r in rows] == [3, 3],
      rows and [len(r["l1"]) for r in rows])
check("two rows are taller than one row of 5", fw.height > flow(5, HALF).height, (fw.height, flow(5, HALF).height))
f11 = flow(11, FULL, wrap=True)
check("full width + wrap=on: 11 children -> 6 + 5", [len(r["l1"]) for r in f11._layout["detail"]["rows"]] == [6, 5])
e = err_of(lambda: flow(11, HALF, wrap=True))
check("half cell + wrap=on: 11 children (6 per row > 5) stop", "fewer nodes" in e, e)
a, b = flow(5, HALF), flow(5, HALF, wrap=True)
check("wrap=on on a tree that fits changes nothing", a.height == b.height and "rows" not in b._layout["detail"])
T3 = lambda n: "eyebrow: T\n- 가상 | 분류\n" + "".join(f"  - {x}\n" + "".join(f"    - {x}{j}\n" for j in range(3)) for x in NAMES[:n])  # noqa: E731


def flow3(n, avail, wrap):
    f = dc.DiagramFlowable(rm.parse_diagram_block("tree", T3(n), "slide", 1.0, wrap), TOK["slide"], presentation=True)
    f.wrap(avail, 2000)


e = err_of(lambda: flow3(6, HALF, True))
check("16:9 two rows: 3 third-level nodes each stop (slide would scale to ~73%)", "at most 2 third-level" in e, e)
check("16:9 wrap=on with 3 third-level nodes that fits one row still renders", err_of(lambda: flow3(5, HALF, True)) == "")
check("A4 full width: 6 children render", err_of(lambda: flow(6, 475 + 24, lay="document")) == "")

print(f"\n{'ALL PASS' if not fails else str(len(fails)) + ' FAIL'}")
sys.exit(1 if fails else 0)

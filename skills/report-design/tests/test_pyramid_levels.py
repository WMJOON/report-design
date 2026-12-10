#!/usr/bin/env python3
"""pyramid takes 3-6 levels on A4 and 16:9 (v0.9.8): `.venv/bin/python tests/test_pyramid_levels.py`.

- 5 and 6 levels parse and render on 16:9 (full width and a half cell) and A4 without scaling the text
- 7 levels stop; funnel keeps its limits (16:9 4, A4 6)
- band text sizes do not depend on the level count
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
LV = ["치명 | S5 | 서비스 전체 중단", "높음 | S4 | 핵심 기능 장애", "보통 | S3 | 일부 기능 저하", "낮음 | S2 | 우회 가능",
      "정보 | S1 | 기록만", "관찰 | S0 | 추적 대상", "기타 | S- | 분류 전"]


def body(n, variant="pyramid"):
    return f"eyebrow: {variant.upper()}\n" + "".join(f"- {x}\n" for x in LV[:n])


def flow(n, avail, lay="slide"):
    f = dc.DiagramFlowable(rm.parse_diagram_block("pyramid", body(n), lay), TOK[lay], presentation=lay == "slide")
    f.wrap(avail, 2000)
    return f


for lay in ("slide", "document"):
    for n in (5, 6):
        check(f"{lay}: pyramid {n} levels parse", err_of(lambda n=n, lay=lay: rm.parse_diagram_block("pyramid", body(n), lay)) == "")
    e = err_of(lambda lay=lay: rm.parse_diagram_block("pyramid", body(7), lay))
    check(f"{lay}: pyramid 7 levels stop", "requires 3 to 6 levels" in e, e)
e = err_of(lambda: rm.parse_diagram_block("funnel", body(5, "funnel"), "slide"))
check("16:9 funnel keeps 3-4 levels", "requires 3 to 4 levels" in e, e)

FULL, HALF = 818 + 40, 374 + 40
SLIDE_BODY = 348.0  # slide body height under a headline (render_md slide fit)
for name, avail in (("full width", FULL), ("half cell", HALF)):
    f6 = flow(6, avail)
    check(f"16:9 {name}: 6 levels fit the slide body without scaling ({f6.height:.0f}pt <= {SLIDE_BODY:.0f})", f6.height <= SLIDE_BODY,
          f6.height)
f4, f6 = flow(4, FULL), flow(6, FULL)
check("band title size does not depend on the level count", f4.xs["c_title"].fontSize == f6.xs["c_title"].fontSize)
d4, d6 = f4._layout["detail"], f6._layout["detail"]
check("top band keeps the same text width at 4 and 6 levels", abs(d4["bands"][0]["tw"] - d6["bands"][0]["tw"]) < 1e-6)
check("A4: 6 levels render", err_of(lambda: flow(6, 475 + 24, "document")) == "")

print(f"\n{'ALL PASS' if not fails else str(len(fails)) + ' FAIL'}")
sys.exit(1 if fails else 0)

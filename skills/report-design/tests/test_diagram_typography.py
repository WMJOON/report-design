#!/usr/bin/env python3
"""16:9 diagram text ladder from the layout body / small sizes; height fit keeps text fixed (v0.9.7).

Run: `.venv/bin/python tests/test_diagram_typography.py`.
- 16:9: node titles = body, group / zone = body, subtitles and edge labels = small, caption = small x 8/9 (native and SVG
  architecture / schema); A4 and A4 landscape unchanged. process text = A4 x body / 8.9, matrix keeps A4 text (dense grids)
- architecture / schema fill a taller height-fit cell by widening row gaps (at most doubled)
- in a height-fit cell an SVG figure is never scaled up; when it must shrink it is laid out wider so it still spans the cell
- a slide process absorbs height differences in its lane padding (4..36pt) before any scaling; below 85% it is an error
"""
import re
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import diagram_components as dc  # noqa: E402
import render_md as rm  # noqa: E402
import svg_diagrams as sd  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


tok = {lay: load_design_system(lay, "editorial")[0] for lay in ("document", "landscape", "slide")}
rm.register_fonts(tok["slide"], Path.home() / "Library" / "Fonts")
PAL = dict(tok["slide"]["diagram_palette"], viz=tok["slide"].get("viz_palette", {}), concepts=None)

# ---- 1. 16:9 ladder from the layout's body / small sizes ---------------------------------------------------------------
L = dc.slide_ladder(tok["slide"])
check("16:9 ladder = body 10.5 / zone 10.5 / small 9 / caption 8", L == {"title": 10.5, "zone": 10.5, "body": 9.0, "caption": 8.0}, L)
check("no typography -> no ladder (A4 ladder used)", dc.slide_ladder({}) is None)
check("A4 text factor is exactly 1.0 (process text)", dc.diagram_text_factor(tok["document"]) == 1.0)
check("A4 landscape text factor is exactly 1.0", dc.diagram_text_factor(tok["landscape"]) == 1.0)
tf = dc.diagram_text_factor(tok["slide"])

# ---- 2. native: A4 unchanged, 16:9 roles on the ladder -------------------------------------------------------------------
dp = tok["slide"]["diagram_palette"]
a4_old, a4_new = dc._diagram_styles(dp, False), dc.diagram_styles_for(dp, False, 1.0, tok["document"])
check("native A4 sizes identical to v0.9.6", all(a4_old[k].fontSize == a4_new[k].fontSize and a4_old[k].leading == a4_new[k].leading for k in a4_old))
x_old, x_new = dc._ext_styles(dp, False), dc.ext_styles_for(dp, False, 1.0, tok["document"])
check("native A4 extended sizes identical to v0.9.6", all(x_old[k].fontSize == x_new[k].fontSize for k in x_old))
sl = dc.diagram_styles_for(dp, True, 1.0, tok["slide"])
xs = dc.ext_styles_for(dp, True, 1.0, tok["slide"])
for role, want in (("node_title", 10.5), ("zone_title", 10.5), ("node_body", 9.0), ("caption", 8.0)):
    check(f"native 16:9 {role} = {want}pt", abs(sl[role].fontSize - want) < 1e-9, sl[role].fontSize)
check("native 16:9 extended title = 10.5pt (timeline, gantt, compare ...)", abs(xs["title"].fontSize - 10.5) < 1e-9, xs["title"].fontSize)
check("native 16:9 extended body = 9pt", abs(xs["body"].fontSize - 9.0) < 1e-9, xs["body"].fontSize)
check("native hierarchy kept: node_title_sm / node_title as on A4",
      abs(sl["node_title_sm"].fontSize / sl["node_title"].fontSize - a4_new["node_title_sm"].fontSize / a4_new["node_title"].fontSize) < 1e-9)
check("all native 16:9 roles defined in the ladder map", set(dc.NATIVE_LADDER) == set(a4_new) and set(dc.EXT_LADDER) == set(x_new))

# ---- 3. SVG -------------------------------------------------------------------------------------------------------------
ARCH = "eyebrow: A\n- group 채널 | 1\n- 고객 앱 | 주문 요청 | 1,1\n- 주문 API | 요청 검증 | 2,1\n- 고객 앱 > 주문 API | 주문\n"
legacy = sd.build_svg_diagram("architecture", ARCH, 400, PAL, presentation=False)[0]
check("SVG A4 output identical (ladder ignored off slides)", sd.build_svg_diagram("architecture", ARCH, 400, PAL, False, text_factor=1.0, ladder=L)[0] == legacy)
svg16 = sd.build_svg_diagram("architecture", ARCH, 800, PAL, presentation=True, text_factor=tf, ladder=L)[0]
sz = lambda svg, t: float(re.search(rf'font-size="([\d.]+)"[^>]*>{t}<', svg).group(1))  # noqa: E731
check("SVG 16:9 node title = 10.5pt (same as native)", sz(svg16, "고객 앱") == 10.5, sz(svg16, "고객 앱"))
check("SVG 16:9 subtitle = 9pt", sz(svg16, "주문 요청") == 9.0, sz(svg16, "주문 요청"))
check("SVG 16:9 edge label = 9pt", sz(svg16, "주문") == 9.0, sz(svg16, "주문"))
check("SVG 16:9 group label = 10.5pt", re.search(r'font-size="10.50"[^>]*>채널<', svg16) is not None)
MATRIX_BODY = re.search(r"```diagram matrix\n(.*?)```", (SK / "examples" / "sample-columns-grid.md").read_text(encoding="utf-8"), re.S).group(1)
m_new = sd.build_svg_diagram("matrix", MATRIX_BODY, 600, PAL, presentation=True, text_factor=tf, ladder=L)[0]
m_old = sd.build_svg_diagram("matrix", MATRIX_BODY, 600, PAL, presentation=True)[0]
check("SVG 16:9 matrix keeps A4 text (exception)", m_new == m_old)

# ---- 3b. architecture / schema fill a taller cell by row gaps (at most 2x) -------------------------------------------------
ARCH3 = ARCH + "- 결제 | 승인 | 1,2\n- 정산 | 대금 | 1,3\n"


def hh(svg):
    return float(re.search(r'<svg[^>]*height="([\d.]+)"', svg).group(1))


a0 = hh(sd.build_svg_diagram("architecture", ARCH3, 800, PAL, True, ladder=L)[0])
a1 = hh(sd.build_svg_diagram("architecture", ARCH3, 800, PAL, True, ladder=L, stretch_h=a0 + 20)[0])
check("architecture: taller cell filled by row gaps", abs(a1 - (a0 + 20)) < 0.6, (a0, a1))
a2 = hh(sd.build_svg_diagram("architecture", ARCH3, 800, PAL, True, ladder=L, stretch_h=a0 + 2000)[0])
check("architecture: row gaps at most doubled, rest stays below (top-aligned)", a0 + 20 < a2 < a0 + 2000 - 100, (a0, a2))
one = sd.build_svg_diagram("architecture", ARCH, 800, PAL, True, ladder=L)[0]
check("architecture: one row has no gap to widen", one == sd.build_svg_diagram("architecture", ARCH, 800, PAL, True, ladder=L, stretch_h=hh(one) + 50)[0])
# a narrow column wraps the first subtitle to 3 lines ("expanded"): natural height passes the 350pt readability guard, the
# stretched one is taller than 350pt and must not trip it (the guard judges the natural height)
EXP = "eyebrow: E\n- group 채널 | 1\n- 고객 앱 | 주문 요청을 받는 첫 화면이며 길게 쓴 부제 | 1,1\n- 노드2 | 승인 | 1,2\n- 노드3 | 승인 | 1,3\n"
e0 = hh(sd.build_svg_diagram("architecture", EXP, 130, PAL, True, ladder=L)[0])
try:
    e1 = hh(sd.build_svg_diagram("architecture", EXP, 130, PAL, True, ladder=L, stretch_h=e0 + 300)[0])
    check("architecture: expanded (wrapped) text still renders when stretched past the 350pt guard",
          e1 > sd.ARCH_SLIDE_EXPANDED_MAX_H + 50, (e0, e1))
except sd.SvgDiagramError as exc:
    check("architecture: expanded (wrapped) text still renders when stretched past the 350pt guard", False, exc)
SCH = "eyebrow: S\n- table 고객 | public | 1,1\n  - id | PK | uuid\n- table 주문 | public | 1,2\n  - customer_id | FK | uuid\n- 주문 > 고객 | 참조\n"
s0 = hh(sd.build_svg_diagram("schema", SCH, 800, PAL, True, ladder=L)[0])
s1 = hh(sd.build_svg_diagram("schema", SCH, 800, PAL, True, ladder=L, stretch_h=s0 + 15)[0])
check("schema: taller cell filled by row gaps", abs(s1 - (s0 + 15)) < 0.6, (s0, s1))

# ---- 4. process lane padding absorbs the height ---------------------------------------------------------------------------
PROC = """eyebrow: PROCESS · 가상 3 레인
lanes: CUS=고객 | OPS=운영팀 | DEV=개발팀
steps: 요청 | 정리 | 구현 | 출시
- CUS | 1 | 요청 접수 | 문의 정리 | 요청 양식
- OPS | 2 | 요구 정리 | 명세 작성 | 기획 보드 *
- DEV | 3 | 구현 | 코드 작성 | 저장소
- DEV | 4 | 출시 | 배포 | 배포 도구
- CUS,1 > OPS,2
- OPS,2 > DEV,3 | focal
- DEV,3 > DEV,4
"""  # 3 lanes: base lane padding 10pt (4 lanes start at the 4pt minimum)


def h(svg):
    return float(re.search(r'<svg[^>]*height="([\d.]+)"', svg).group(1))


base = h(sd.build_svg_diagram("process", PROC, 860, PAL, True, text_factor=tf)[0])
taller = h(sd.build_svg_diagram("process", PROC, 860, PAL, True, text_factor=tf, proc_fit=(base + 30, True))[0])
check("process stretches its lanes to a taller cell", abs(taller - (base + 30)) < 0.6, (base, taller))
capped = h(sd.build_svg_diagram("process", PROC, 860, PAL, True, text_factor=tf, proc_fit=(base + 500, True))[0])
check("lane padding growth is capped (36pt)", abs(capped - (base + 3 * (sd.PROCESS_MAX_LANE_PAD - 10.0))) < 0.6, (base, capped))
nostretch = h(sd.build_svg_diagram("process", PROC, 860, PAL, True, text_factor=tf, proc_fit=(base + 30, False))[0])
check("full-width slide: no stretch", abs(nostretch - base) < 0.01)
shorter = h(sd.build_svg_diagram("process", PROC, 860, PAL, True, text_factor=tf, proc_fit=(base - 12, False))[0])
check("process compresses its lanes when too tall", abs(shorter - (base - 12)) < 0.6, (base, shorter))
floor = h(sd.build_svg_diagram("process", PROC, 860, PAL, True, text_factor=tf, proc_fit=(base - 200, False))[0])
check("lane padding never below 4pt", abs(floor - (base - 3 * (10.0 - sd.PROCESS_MIN_LANE_PAD))) < 0.6, (base, floor))

# ---- 5. cells: no upscaling, the figure spans its cell -----------------------------------------------------------------------
drawn = []
orig_build, orig_init = rm.build_svg_diagram, rm.SvgFlowable.__init__
last = {}


def build(variant, body, width, *a, **k):
    last.update(variant=variant, width=width)
    return orig_build(variant, body, width, *a, **k)


def init(self, d, w, hh):
    orig_init(self, d, w, hh)
    drawn.append((last["variant"], last["width"], w))


def render(md, expect_error=None):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(md, encoding="utf-8")
    saved = sys.argv
    sys.argv = ["render_md.py", "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", "slide"]
    rm.build_svg_diagram, rm.SvgFlowable.__init__ = build, init
    try:
        rm.main()
        return ""
    except Exception as e:  # noqa: BLE001
        return str(e)
    finally:
        rm.build_svg_diagram, rm.SvgFlowable.__init__ = orig_build, orig_init
        sys.argv = saved


GRID = (SK / "examples" / "sample-columns-grid.md").read_text(encoding="utf-8")
drawn.clear()
err = render(GRID)
check("columns grid sample renders", err == "", err)
check("no SVG figure is scaled up (drawn width <= layout width)", drawn and all(w <= lw + 0.01 for _, lw, w in drawn), drawn)
cell_ws = {round(w, 1) for _, _, w in drawn}
check("every SVG figure spans its cell (no narrower figure)", len(cell_ws) == 1, drawn)
saved_min = rm.PROCESS_MIN_FIT
rm.PROCESS_MIN_FIT = 0.99  # the 4-lane sample needs ~90%: force the error path
err = render(GRID)
rm.PROCESS_MIN_FIT = saved_min
check("a process that would shrink below the limit is a clear error", "diagram(process)" in err and "Use fewer lanes or a wider cell" in err, err)

sys.exit(1 if fails else 0)

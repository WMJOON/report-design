#!/usr/bin/env python3
"""Diagram text ladder from the layout body / small sizes on every layout (v0.9.9; 16:9 only in v0.9.7-v0.9.8); height fit
keeps text fixed (v0.9.7); an overflowing SVG figure is fitted by a computed ratio (v0.9.10).

Run: `.venv/bin/python tests/test_diagram_typography.py`.
- every layout: node titles = body, group / zone = body, subtitles and edge labels = small, caption = small x 8/9, native and
  SVG (architecture, schema, process, matrix): A4 / A4 landscape 8.9 / 8.9 / 7.6 / 6.76, 16:9 10.5 / 10.5 / 9 / 8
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
A4L = {"title": 8.9, "zone": 8.9, "body": 7.6, "caption": 7.6 * 8 / 9}
for lay in ("document", "landscape"):
    check(f"{lay} ladder = body 8.9 / zone 8.9 / small 7.6 / caption 6.76 (v0.9.9)", dc.layout_ladder(tok[lay]) == A4L, dc.layout_ladder(tok[lay]))
check("A4 text factor is exactly 1.0 (process text)", dc.diagram_text_factor(tok["document"]) == 1.0)
check("A4 landscape text factor is exactly 1.0", dc.diagram_text_factor(tok["landscape"]) == 1.0)
tf = dc.diagram_text_factor(tok["slide"])

# ---- 2. native: A4 unchanged, 16:9 roles on the ladder -------------------------------------------------------------------
dp = tok["slide"]["diagram_palette"]
a4_old, a4_new = dc._diagram_styles(dp, False), dc.diagram_styles_for(dp, False, 1.0, tok["document"])
x_old, x_new = dc._ext_styles(dp, False), dc.ext_styles_for(dp, False, 1.0, tok["document"])
check("no tokens -> the old fixed A4 ladder", all(a4_old[k].fontSize == v.fontSize for k, v in dc.diagram_styles_for(dp, False).items()))
for lay in ("document", "landscape"):
    na = dc.diagram_styles_for(dp, False, 1.0, tok[lay])
    xa = dc.ext_styles_for(dp, False, 1.0, tok[lay])
    for role, want in (("node_title", 8.9), ("zone_title", 8.9), ("node_body", 7.6), ("caption", 7.6 * 8 / 9)):
        check(f"native {lay} {role} = {want:.2f}pt (v0.9.9: body / small)", abs(na[role].fontSize - want) < 1e-9, na[role].fontSize)
    check(f"native {lay} extended title = 8.9pt, body = 7.6pt", abs(xa["title"].fontSize - 8.9) < 1e-9 and abs(xa["body"].fontSize - 7.6) < 1e-9,
          (xa["title"].fontSize, xa["body"].fontSize))
    check(f"native {lay} title never above body", max(st.fontSize for st in na.values()) <= 8.9 + 1e-9 and max(st.fontSize for st in xa.values()) <= 8.9 + 1e-9)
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
LA4 = dc.layout_ladder(tok["document"])
svga4 = sd.build_svg_diagram("architecture", ARCH, 400, PAL, False, text_factor=1.0, ladder=LA4)[0]
svg16 = sd.build_svg_diagram("architecture", ARCH, 800, PAL, presentation=True, text_factor=tf, ladder=L)[0]
sz = lambda svg, t: float(re.search(rf'font-size="([\d.]+)"[^>]*>{t}<', svg).group(1))  # noqa: E731
check("SVG 16:9 node title = 10.5pt (same as native)", sz(svg16, "고객 앱") == 10.5, sz(svg16, "고객 앱"))
check("SVG 16:9 subtitle = 9pt", sz(svg16, "주문 요청") == 9.0, sz(svg16, "주문 요청"))
check("SVG 16:9 edge label = 9pt", sz(svg16, "주문") == 9.0, sz(svg16, "주문"))
check("SVG 16:9 group label = 10.5pt", re.search(r'font-size="10.50"[^>]*>채널<', svg16) is not None)
check("SVG A4 node title = 8.9pt (v0.9.9)", sz(svga4, "고객 앱") == 8.9, sz(svga4, "고객 앱"))
check("SVG A4 subtitle = 7.6pt", sz(svga4, "주문 요청") == 7.6, sz(svga4, "주문 요청"))
check("SVG A4 edge label = 7.6pt", sz(svga4, "주문") == 7.6, sz(svga4, "주문"))
check("SVG A4 group label = 8.9pt", re.search(r'font-size="8.90"[^>]*>채널<', svga4) is not None)
fs = lambda svg: [float(x) for x in re.findall(r'font-size="([\d.]+)"', svg)]  # noqa: E731
MATRIX_SMALL = "eyebrow: M\ncols: 주문 | 배송\nvalues: OK=가능 @green | NO=불가 @amber\nrow: R1 | 접수\nrow: R2 | 처리\n- R1 | 1 | OK\n- R2 | 2 | NO\n"
try:
    m16 = sd.build_svg_diagram("matrix", MATRIX_SMALL, 800, PAL, presentation=True, text_factor=tf, ladder=L)[0]
    check("SVG 16:9 matrix: largest text = 10.5pt (v0.9.9: no exception)", max(fs(m16)) == 10.5, sorted(set(fs(m16))))
    check("SVG 16:9 matrix row name = 10.5pt (the row title = body)", sz(m16, "접수") == 10.5, sz(m16, "접수"))
    ma4 = sd.build_svg_diagram("matrix", MATRIX_SMALL, 500, PAL, presentation=False, text_factor=1.0, ladder=LA4)[0]
    check("SVG A4 matrix: largest text = 8.9pt", max(fs(ma4)) == 8.9, sorted(set(fs(ma4))))
    check("SVG A4 matrix row name = 8.9pt", sz(ma4, "접수") == 8.9, sz(ma4, "접수"))
except sd.SvgDiagramError as exc:
    check("SVG matrix (small body) builds", False, exc)
p16 = sd.build_svg_diagram("process", PROC_SMALL, 860, PAL, True, text_factor=tf, ladder=L)[0] if (PROC_SMALL := (
    "eyebrow: P\nlanes: CUS=고객 | OPS=운영팀\nsteps: 요청 | 정리 | 출시\n- CUS | 1 | 요청 접수 | 문의 정리\n- OPS | 2 | 요구 정리 | 명세 작성\n"
    "- OPS | 3 | 출시 | 배포\n- CUS,1 > OPS,2\n- OPS,2 > OPS,3\n")) else ""
check("SVG 16:9 process node title = 10.5pt (v0.9.9: no exception)", sz(p16, "요청 접수") == 10.5, sz(p16, "요청 접수"))
check("SVG 16:9 process subtitle = 9pt", sz(p16, "문의 정리") == 9.0, sz(p16, "문의 정리"))
pa4 = sd.build_svg_diagram("process", PROC_SMALL, 500, PAL, False, text_factor=1.0, ladder=LA4)[0]
check("SVG A4 process node title = 8.9pt, subtitle = 7.6pt", (sz(pa4, "요청 접수"), sz(pa4, "문의 정리")) == (8.9, 7.6), (sz(pa4, "요청 접수"), sz(pa4, "문의 정리")))
check("v0.9.10: no v0.9.8-size fallback left (ratio fit instead)", not hasattr(rm, "LEGACY_OVERFLOW_ERRORS") and rm.SVG_FIT_PASSES == 3)
MATRIX_BODY = re.search(r"```diagram matrix\n(.*?)```", (SK / "examples" / "sample-columns-grid.md").read_text(encoding="utf-8"), re.S).group(1)
try:
    sd.build_svg_diagram("matrix", MATRIX_BODY, 600, PAL, presentation=True, text_factor=tf, ladder=L)
    check("16:9 10x6 matrix overflows at body size (SvgOverflow carries need / avail)", False, "no overflow")
except sd.SvgOverflow as exc:
    check("16:9 10x6 matrix overflows at body size (SvgOverflow carries need / avail)", exc.need > exc.avail > 0, (exc.need, exc.avail))
m_fit = sd.build_svg_diagram("matrix", MATRIX_BODY, 600, PAL, presentation=True, text_factor=tf, ladder=L, fit_scale=0.8)[0]
check("fit_scale multiplies the ladder (matrix row name 10.5 x 0.8 = 8.4pt)", abs(max(fs(m_fit)) - 8.4) < 1e-6, max(fs(m_fit)))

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
    out = orig_build(variant, body, width, *a, **k)
    last.update(variant=variant, width=width, top=max(float(x) for x in re.findall(r'font-size="([\d.]+)"', out[0])))
    return out


def init(self, d, w, hh):
    orig_init(self, d, w, hh)
    drawn.append((last["variant"], last["width"], w, last["top"] * w / last["width"]))  # largest text as drawn (pt)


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
check("no SVG figure is scaled up (drawn width <= layout width)", drawn and all(w <= lw + 0.01 for _, lw, w, _t in drawn), drawn)
cell_ws = {round(w, 1) for _, _, w, _t in drawn}
# v0.9.10: the overflowing 4-lane process and 10x6 matrix in the 6-of-10 cell are fitted by ratio, not drawn at v0.9.8 sizes
# v0.9.9 drew them at v0.9.8 text, scaled to the cell: largest text 7.25pt (process) and 6.2pt (matrix) as drawn
for var, old in (("process", 7.25), ("matrix", 6.2)):
    tops = [t for v, _, _, t in drawn if v == var]
    check(f"columns grid 16:9 {var}: largest text as drawn above v0.9.9 ({old}pt), at most body 10.5pt",
          bool(tops) and all(old < t <= 10.5 + 1e-6 for t in tops), tops)
check("every SVG figure spans its cell (no narrower figure)", len(cell_ws) == 1, drawn)
saved_passes = rm.SVG_FIT_PASSES
rm.SVG_FIT_PASSES = 0  # no ratio step allowed: the overflowing figures must stop with the fit error
err = render(GRID)
rm.SVG_FIT_PASSES = saved_passes
check("an overflow that cannot be fitted is a clear error (space, needed scale, alternatives)",
      "does not fit its" in err and "needs about" in err and "wider cell" in err, err)

# label=NN% x fit scale, 4.0pt floor kept (v0.9.10)
GRID_L = GRID.replace("```diagram matrix\n", "```diagram matrix label=80%\n", 1)
drawn.clear()
err = render(GRID_L)
check("label=80% matrix in the cell still renders (label x fit)", err == "", err)
mins = []
orig_b2 = rm.build_svg_diagram


def build_min(variant, body, width, *a, **k):
    out = orig_b2(variant, body, width, *a, **k)
    if variant == "matrix":
        mins.append(min(float(x) for x in re.findall(r'font-size="([\d.]+)"', out[0])))
    return out


rm.build_svg_diagram = build_min
try:
    sys.argv, saved = ["r"], sys.argv
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(GRID_L, encoding="utf-8")
    sys.argv = ["render_md.py", "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", "slide"]
    rm.main()
finally:
    rm.build_svg_diagram, sys.argv = orig_b2, saved
check("label x fit: the matrix layout text never goes below 4.0pt", mins and min(mins) >= 4.0 - 1e-6, mins)
LONG = "가상의 아주 긴 설명 " * 30
BAD = f"""# 바닥

```diagram process
eyebrow: P
lanes: CUS=고객 | OPS=운영팀
steps: 요청 | 정리 | 출시
- CUS | 1 | 요청 접수 | {LONG}
- OPS | 2 | 요구 정리 | 명세 작성
- OPS | 3 | 출시 | 배포
- CUS,1 > OPS,2
- OPS,2 > OPS,3
```
"""
err = render(BAD)
check("a text that needs less than the 4.0pt floor is an error naming the floor", "does not fit its" in err and "4.0pt" in err, err)

sys.exit(1 if fails else 0)

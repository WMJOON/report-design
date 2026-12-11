#!/usr/bin/env python3
"""Parallel stems (v0.9.12) for architecture: edges that leave one node side and run down (or up) the same gap between
columns side by side.

Run: `.venv/bin/python tests/test_parallel_stems.py`.
- any two vertical runs that overlap in height are >= STEM_PITCH apart: 6pt = 12px on a 1920px slide at 1:1
  (diagram-design rule 3), measured on every pair in SVG coordinates, not per lane
- every label is nearer its own line than any other line, its text crosses no line and its white-out box masks no
  other line; no 'drawn on the line' warning; the stems of one group do not cross
- a lone vertical line whose label has no side place moves within its gap instead of carrying the label on the line
- a lane whose runs do not overlap in height keeps the v0.9.11 route exactly (3pt nudge), so other figures are unchanged
- a cell too narrow for every label (mixed up/down stems) keeps the text >= 85% and warns instead of shrinking further
"""
import contextlib
import io
import sys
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


TOK = load_design_system("slide", "editorial")[0]
rm.register_fonts(TOK, Path.home() / "Library" / "Fonts")
PAL = dict(TOK["diagram_palette"], viz=TOK.get("viz_palette", {}), concepts=None)
PX = 0.497  # pt per px on a 1920px slide (858pt of 16:9 content over 1728px)
CELL = 508.4  # width of the diagram cell of a `columns 2 4/6` slide (pt)

CAP = {}
_draw, _label_box = sd._draw_edges, sd._Svg.label_box


def rec_draw(svg, routed, boxes=None, warn=True):
    out = _draw(svg, routed, boxes, warn)
    CAP.update(svg=svg, routed=[(e, list(p)) for e, p in routed], boxes=boxes, labels=list(CAP.get("pending", [])))
    CAP["pending"] = []
    return out


def rec_label(self, x, y, t, size, fill, bold=True):
    CAP.setdefault("pending", []).append({"x": x, "y": y, "t": t, "size": size, "bold": bold})
    return _label_box(self, x, y, t, size, fill, bold)


sd._draw_edges, sd._Svg.label_box = rec_draw, rec_label


def build(body, width=CELL):
    CAP.clear()
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        svg, _ = sd.build_svg_diagram("architecture", body, width, PAL, presentation=True,
                                      text_factor=diagram_text_factor(TOK), ladder=slide_ladder(TOK))
    return dict(CAP), err.getvalue(), svg


def text_box(lb):
    tw = sd._label_width(lb["t"], lb["size"], lb["bold"])
    nl = len(sd._label_lines(lb["t"]))
    return (lb["x"] - tw / 2, lb["y"] - lb["size"] * 0.95 - (nl - 1) * lb["size"] * 1.2, lb["x"] + tw / 2, lb["y"] + lb["size"] * 0.4)


def dist(bx, a, b):
    dx = max(min(a[0], b[0]) - bx[2], bx[0] - max(a[0], b[0]), 0.0)
    dy = max(min(a[1], b[1]) - bx[3], bx[1] - max(a[1], b[1]), 0.0)
    return (dx * dx + dy * dy) ** 0.5


def hits(box, a, b):
    return sd._seg_hits(a, b, (box[0], box[1], box[2] - box[0], box[3] - box[1]))


HEAD = "- group 입력 | 1\n- group 1차 처리 | 2\n- group 결과 | 3\n"
FAN3 = HEAD + """- 주문 취소 | 1,1
- 항목 확인 | 2,1
- 이전 단계로 | 3,1
- 하던 단계 계속 | 3,2
- 다시 확인 | 3,3
- 주문 취소 > 항목 확인
- 항목 확인 > 이전 단계로 | 동의
- 항목 확인 > 하던 단계 계속 | 보류
- 항목 확인 > 다시 확인 | 수정"""
FAN3_LONG = HEAD + """- 무관한 요청 | 1,1
- 범위 안내 | 2,1
- 같은 안내 | 3,1
- 다음 대기 | 3,2
- 종료 안내 | 3,3
- 무관한 요청 > 범위 안내
- 범위 안내 > 같은 안내 | 답 대기 중
- 범위 안내 > 다음 대기 | 아니면
- 범위 안내 > 종료 안내 | 연속 3회"""
FAN2 = HEAD + """- 요청 | 1,1
- 분기 | 2,1
- 첫째 결과 | 3,2
- 둘째 결과 | 3,3
- 요청 > 분기
- 분기 > 첫째 결과 | 조건 맞음
- 분기 > 둘째 결과 | 조건 틀림"""
CONVERGE = HEAD + """- 짧은 반응 | 1,1
- 이어 말하기 | 1,2
- 짧은 수긍 | 1,3
- 잠시 대기 | 2,1
- 동의 처리 | 2,3
- 묶어 분류 | 3,1
- 다시 묻기 | 3,2
- 짧은 반응 > 잠시 대기
- 이어 말하기 > 잠시 대기 | 아니면
- 짧은 수긍 > 잠시 대기
- 짧은 수긍 > 동의 처리 | 답으로 읽힘
- 잠시 대기 > 묶어 분류 | 이어 옴
- 잠시 대기 > 다시 묻기 | 안 이어짐"""
MIXED = HEAD + """- 가벼운 요청 | 1,1
- 확인 질문 | 1,3
- 맞춤 응답 | 2,1
- 확인 응답 | 2,3
- 같은 안내 | 3,1
- 다음 대기 | 3,2
- 연결 확인 | 3,3
- 가벼운 요청 > 맞춤 응답
- 확인 질문 > 확인 응답
- 맞춤 응답 > 같은 안내 | 답 대기 중
- 맞춤 응답 > 다음 대기 | 아니면
- 확인 응답 > 같은 안내 | 답 대기 중
- 확인 응답 > 다음 대기 | 아니면
- 확인 응답 > 연결 확인 | 사람 원함"""


def check_figure(name, body, width=CELL, n_parallel=1, max_cross=0):
    cap, err, _ = build(body, width)
    routed = cap["routed"]
    vs = [(n, a, b) for n, (_, pts) in enumerate(routed) for a, b in zip(pts, pts[1:]) if abs(a[0] - b[0]) < 0.01]
    pairs = [(abs(a[0] - c[0]), n, m) for i, (n, a, b) in enumerate(vs) for (m, c, d) in vs[i + 1:]
             if n != m and min(max(a[1], b[1]), max(c[1], d[1])) - max(min(a[1], b[1]), min(c[1], d[1])) > 0.5]
    check(f"{name}: {n_parallel}+ pair(s) of vertical runs share a height", len(pairs) >= n_parallel, len(pairs))
    gap = min([p[0] for p in pairs] + [99.0])
    check(f"{name}: parallel runs >= 12px apart (min {gap / PX:.1f}px)", gap / PX >= 11.99, gap)
    cross = sum(sd._path_cross(p, q) for i, (_, p) in enumerate(routed) for _, q in routed[i + 1:])
    check(f"{name}: line crossings <= {max_cross}, none on top of another", cross <= max_cross, cross)
    check(f"{name}: no 'drawn on the line' warning", "drawn on the line" not in err, err.strip()[:200])
    labelled = [n for n, (e, _) in enumerate(routed) if e["label"]]  # labels are drawn in edge order
    for n, lb in zip(labelled, cap["labels"]):
        own = [routed[n][1]]
        rest = [pts for m, (_, pts) in enumerate(routed) if m != n]
        tb = text_box(lb)
        if any(abs(a[1] - b[1]) < 0.01 and tb[1] <= a[1] <= tb[3] + 2.5 and min(a[0], b[0]) <= lb["x"] <= max(a[0], b[0])
               for a, b in zip(own[0], own[0][1:])):
            continue  # a label on its horizontal line keeps its v0.9.11 place (on the line, white-out box)
        d_own = min(dist(tb, a, b) for pts in own for a, b in zip(pts, pts[1:]))
        d_other = min([dist(tb, a, b) for pts in rest for a, b in zip(pts, pts[1:])] + [99.0])
        check(f"{name} '{lb['t']}': nearest line is its own ({d_own:.1f} < {d_other:.1f}pt)", d_own < d_other, (d_own, d_other))
        mask = (tb[0] - sd.LABEL_BOX_PAD, tb[1], tb[2] + sd.LABEL_BOX_PAD, tb[3])
        check(f"{name} '{lb['t']}': white-out box masks no other line",
              not any(hits(mask, a, b) for pts in rest for a, b in zip(pts, pts[1:])))
    return cap, err


check_figure("fan of 3 from one node side (4/6 cell)", FAN3)
check_figure("fan of 3, longer labels (4/6 cell)", FAN3_LONG)
check_figure("fan of 2, both vertical (4/6 cell)", FAN2)
check_figure("two sources into one node side (4/6 cell)", CONVERGE)
check_figure("fan of 3 (full 16:9 width)", FAN3, 858.0)
# one crossing is left: the two upper ports of the target and the source are at the same height (see the report)
check_figure("mixed up/down stems (full 16:9 width)", MIXED, 858.0, 2, max_cross=1)

# the lone vertical line '안 이어짐' (잠시 대기 > 다시 묻기) moved within its gap: label beside it, not on it
cap, _ = build(CONVERGE)[:2]
lone = next(pts for e, pts in cap["routed"] if e["label"] == "안 이어짐")
lb = next(lb for lb in cap["labels"] if lb["t"] == "안 이어짐")
vx = next(a[0] for a, b in zip(lone, lone[1:]) if abs(a[0] - b[0]) < 0.01)
tb = text_box(lb)
side_gap = min(abs(tb[0] - vx), abs(tb[2] - vx)) / PX
check(f"lone vertical line: label beside it, text {side_gap:.1f}px from the line (6-10px)", 6.0 <= side_gap <= 10.0, side_gap)

# mixed up/down stems in a 4/6 cell: too narrow for every label at >= 85% text -> warned, text not shrunk below 85%
cap, err, svg = build(MIXED)
import re  # noqa: E402
sizes = [float(v) for v in re.findall(r'font-size="([\d.]+)"', svg)]
full = sd.ladder_sizes(slide_ladder(TOK), sd.SVG_LADDER)["label"]
lab = [lb["size"] for lb in cap["labels"]]
check("narrow mixed case: label text kept >= 85% of the layout size", min(lab) >= full * sd.STEM_FIT_MIN - 1e-6, (min(lab), full))
check("narrow mixed case: labels left on their line are warned", "drawn on the line" in err, err[:120])
vs = [(a, b) for _, pts in cap["routed"] for a, b in zip(pts, pts[1:]) if abs(a[0] - b[0]) < 0.01]
gaps = [abs(a[0] - c[0]) for i, (a, b) in enumerate(vs) for c, d in vs[i + 1:]
        if min(max(a[1], b[1]), max(c[1], d[1])) - max(min(a[1], b[1]), min(c[1], d[1])) > 0.5]
check("narrow mixed case: stems still >= 12px apart", min(gaps) / PX >= 11.99, min(gaps))

# the gap between columns widens when the stems and the label beside them need it (second layout)
def col_gap(cap):
    b = cap["boxes"]
    return min(o["x"] - (a["x"] + a["w"]) for a in b.values() for o in b.values() if o["col"] == a["col"] + 1)


cap_new = build(FAN3_LONG)[0]
_sg = sd._stem_gutter
sd._stem_gutter = lambda gutter, *a, **k: gutter  # the gap without the v0.9.12 request
cap_old = build(FAN3_LONG)[0]
sd._stem_gutter = _sg
check(f"gap between columns widened for the stems and labels ({col_gap(cap_old):.1f} -> {col_gap(cap_new):.1f}pt)",
      col_gap(cap_new) > col_gap(cap_old) + 1.0, (col_gap(cap_old), col_gap(cap_new)))

# the 85% floor is of the layout size: a figure already fitted to 90% may give up only 5% more for the gap request
sd._FIT["scale"] = 0.9
try:
    sd._stem_gutter(50.0, (100.0, 50.0, 40.0), 160.0, "t")  # (80 - 50) / 50 = 0.6 relative, 0.54 absolute -> no fit
    ok = True
except sd.SvgOverflow:
    ok = False
try:
    sd._stem_gutter(50.0, (85.0, 50.0, 40.0), 160.0, "t")  # (80 - 35) / 50 = 0.9 relative, 0.81 absolute -> no fit
    ok2 = True
except sd.SvgOverflow:
    ok2 = False
sd._FIT["scale"] = 1.0
try:
    sd._stem_gutter(50.0, (85.0, 50.0, 40.0), 160.0, "t")  # 0.9 at full size -> the text gets smaller (ratio fit)
    ok3 = False
except sd.SvgOverflow:
    ok3 = True
check("85% floor is absolute: no further shrink below it, a fit above it", ok and ok2 and ok3, (ok, ok2, ok3))

# a lane whose runs do not share a height keeps the v0.9.11 route (3pt nudge), point for point
boxes = {"A": {"x": 10, "y": 10, "w": 60, "h": 20, "col": 1, "row": 1},
         "B": {"x": 10, "y": 110, "w": 60, "h": 20, "col": 1, "row": 3},
         "C": {"x": 110, "y": 60, "w": 60, "h": 20, "col": 2, "row": 2},
         "D": {"x": 110, "y": 160, "w": 60, "h": 20, "col": 2, "row": 4}}
edges = [{"src": "A", "dst": "C", "label": "가", "focal": False, "dashed": False},
         {"src": "B", "dst": "D", "label": "나", "focal": False, "dashed": False}]
old = sd._route(edges, boxes, 40.0)
new = sd._route(edges, boxes, 40.0, 9.0, 5.0, {})
check("lane without height overlap: route identical to v0.9.11", [p for _, p in old] == [p for _, p in new],
      ([p for _, p in old], [p for _, p in new]))

print()
print("ALL PASS" if not fails else f"{len(fails)} FAIL")
sys.exit(1 if fails else 0)

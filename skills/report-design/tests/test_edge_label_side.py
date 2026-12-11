#!/usr/bin/env python3
"""Edge labels beside vertical lines (v0.9.11, diagram-design rule 2) for architecture and schema.

Run: `.venv/bin/python tests/test_edge_label_side.py`.
- a label on a vertical segment sits beside the line: its text box does not cross any line, its text starts
  LABEL_SIDE_GAP (4pt = 8px on a 1920px slide, rule 2 asks 6-10px) from the line, it keeps a white-out box (mask) and
  it does not overlap a node
- right side first; with the right side taken (a node there) the left; with both taken the label goes on the line
  with a stderr warning
- a label on a horizontal segment keeps the old place (on the line, white-out box)
- process edges carry no labels, so process is unchanged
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
PX = 0.497  # pt per px on a 1920px slide; the 16:9 content width 858pt is drawn 1:1 at width 858

CAP = {}
_draw, _label_box = sd._draw_edges, sd._Svg.label_box


def rec_draw(svg, routed, boxes=None, warn=True):
    out = _draw(svg, routed, boxes, warn)  # v0.9.12: may move a lone vertical line, so record the drawn points
    CAP.update(svg=svg, routed=[(e, list(p)) for e, p in routed], boxes=boxes)
    return out


def rec_label(self, x, y, t, size, fill, bold=True):
    n0 = len(self.out)
    r = _label_box(self, x, y, t, size, fill, bold)
    CAP.setdefault("labels", []).append({"x": x, "y": y, "t": t, "size": size, "bold": bold, "out": self.out[n0:]})
    return r


sd._draw_edges, sd._Svg.label_box = rec_draw, rec_label


def build(variant, body, width=858.0):
    CAP.clear()
    sd.build_svg_diagram(variant, body, width, PAL, presentation=True, text_factor=diagram_text_factor(TOK),
                         ladder=slide_ladder(TOK))
    return dict(CAP)


def text_box(lb):
    """Text extent of a label (without the white-out pad)."""
    tw = sd._label_width(lb["t"], lb["size"], lb["bold"])
    nl = len(sd._label_lines(lb["t"]))
    extra = (nl - 1) * lb["size"] * 1.2
    return (lb["x"] - tw / 2, lb["y"] - lb["size"] * 0.95 - extra, lb["x"] + tw / 2, lb["y"] + lb["size"] * 0.4)


def vertical_segs(cap):
    return [(a, b) for _, pts in cap["routed"] for a, b in zip(pts, pts[1:]) if abs(a[0] - b[0]) < 0.5]


def crosses(box, segs):
    return [s for s in segs if any(sd._seg_hits(a, b, (box[0], box[1], box[2] - box[0], box[3] - box[1])) for a, b in [s])]


ARCH = """eyebrow: 가상 · 단계 흐름
- 1. 요청 받기 | 1,1
- 2. 상태 알림 | 1,2
- 3. 다른 경로 | 1,3
- 4. 마무리 | 1,4
- 완료 | 2,2 *
- 우회 안내 | 2,4
- 1. 요청 받기 > 2. 상태 알림 | 오래 걸림
- 1. 요청 받기 > 완료 | 처리됨
- 2. 상태 알림 > 완료 | 처리됨
- 2. 상태 알림 > 3. 다른 경로 | 안 기다림
- 3. 다른 경로 > 4. 마무리 | 넘겨짐
- 3. 다른 경로 > 우회 안내 | 넘김 실패 ~dashed
- 우회 안내 > 4. 마무리 ~dashed"""
SCHEMA = """eyebrow: SCHEMA · 가상
- table 고객 | public | 1,1
  - id | PK | uuid
- table 주문 | public | 1,2 *
  - id | PK | uuid
  - customer_id | FK | uuid
- 주문 > 고객 | 고객 참조"""

ZONE = """eyebrow: 가상 · 영역 옆
- group 처리 영역 | 2 *
- 접수 | 고객 문의 | 1,1
- 되묻기 | 추가 정보 | 1,2
- 판단 | 의도 확인 | 2,1 *
- 답변 | 안내 | 2,2
- 판단 > 되묻기 | 정보가 부족하면 되묻기 ~dashed
- 판단 > 답변 | 확인됨"""

for variant, body, n_vert in (("architecture", ARCH, 3), ("schema", SCHEMA, 1), ("architecture", ZONE, 2)):
    cap = build(variant, body)
    segs = [(a, b) for _, pts in cap["routed"] for a, b in zip(pts, pts[1:])]
    vsegs = vertical_segs(cap)
    nodes = [(b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]) for b in cap["boxes"].values()]
    beside = 0
    hsegs = [(a, b) for a, b in segs if abs(a[1] - b[1]) < 0.5]
    for lb in cap["labels"]:
        tb = text_box(lb)
        own_h = [(a, b) for a, b in hsegs if tb[1] <= a[1] <= tb[3] and min(a[0], b[0]) <= lb["x"] <= max(a[0], b[0])]
        if own_h:  # a label on a horizontal segment sits on it (white-out box), as before; it crosses no vertical line
            check(f"{variant} '{lb['t']}': on its horizontal line, crosses no vertical line", not crosses(tb, vsegs), tb)
            continue
        check(f"{variant} '{lb['t']}': text box crosses no line", not crosses(tb, segs), tb)
        mask = (tb[0] - sd.LABEL_BOX_PAD, tb[1], tb[2] + sd.LABEL_BOX_PAD, tb[3])
        borders = [((rx, ry), (rx, ry + rh)) for rx, ry, rw, rh, _ in cap["svg"].regions] + \
                  [((rx + rw, ry), (rx + rw, ry + rh)) for rx, ry, rw, rh, _ in cap["svg"].regions]
        check(f"{variant} '{lb['t']}': mask covers no zone border", not crosses(mask, borders), mask)
        check(f"{variant} '{lb['t']}': white-out mask drawn", lb["out"] and lb["out"][0].startswith("<rect"), lb["out"][:1])
        hit = [q for q in nodes if tb[2] > q[0] and q[2] > tb[0] and tb[3] > q[1] and q[3] > tb[1]]
        check(f"{variant} '{lb['t']}': no node overlap", not hit, hit)
        near = [a for a, b in vsegs if min(a[1], b[1]) <= (tb[1] + tb[3]) / 2 <= max(a[1], b[1])
                and min(abs(tb[0] - a[0]), abs(tb[2] - a[0])) < 12.0]
        if near:
            beside += 1
            gap = min(min(abs(tb[0] - a[0]), abs(tb[2] - a[0])) for a in near) / PX
            check(f"{variant} '{lb['t']}': gap to its vertical line {gap:.1f}px within 6-10px", 6.0 <= gap <= 10.0, gap)
    check(f"{variant}: {n_vert} label(s) beside vertical lines", beside == n_vert, beside)

# right side taken -> left; both taken -> on the line with a warning
cap = build("architecture", ARCH)
svg0 = cap["svg"]
seg = [(100.0, 40.0), (100.0, 140.0)]
e = {"src": "가", "dst": "나", "label": "옆 라벨", "focal": False, "dashed": False}
lw = sd._label_width("옆 라벨", svg0.s["label"], False)


def place(boxes):
    svg = sd._Svg(svg0.w, svg0.p, svg0.s)
    CAP.clear()
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        _draw(svg, [(dict(e), list(seg))], boxes)
    lb = svg.out
    import re
    t = [ln for ln in lb if ">옆 라벨<" in ln][0]
    return float(re.search(r'x="([\d.]+)"', t).group(1)), err.getvalue()


right = {"R": {"x": 104.0, "y": 30.0, "w": 80.0, "h": 120.0}}
x, _ = place({})
check("free: right side", x > 100.0 + sd.LABEL_SIDE_GAP, x)
x, _ = place(right)
check("right side taken by a node: left side", x < 100.0 - sd.LABEL_SIDE_GAP, x)
both = dict(right, L={"x": 16.0, "y": 30.0, "w": 80.0, "h": 120.0})
x, err = place(both)
check("both sides taken: on the line with a warning", abs(x - 100.0) < 0.01 and "no free place beside" in err, (x, err))

# horizontal segment: label stays centred on the line (old place)
svg = sd._Svg(svg0.w, svg0.p, svg0.s)
_draw(svg, [(dict(e), [(40.0, 80.0), (200.0, 80.0)])], {})
import re  # noqa: E402
t = [ln for ln in svg.out if ">옆 라벨<" in ln][0]
check("horizontal segment: label centred on the line", abs(float(re.search(r'x="([\d.]+)"', t).group(1)) - 120.0) < 0.01)

print()
print("ALL PASS" if not fails else f"{len(fails)} FAIL")
sys.exit(1 if fails else 0)

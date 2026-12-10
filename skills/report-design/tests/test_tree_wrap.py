#!/usr/bin/env python3
"""Two-row tree (wrap=on) connector shape (v0.9.8).

Run: `.venv/bin/python tests/test_tree_wrap.py`.
- a spine drops from the root's centre; each row is centred and its bus runs from its first to its last card centre
- no connector leaves the card area into the frame margin
- row 1 with an even count: the spine is at the root's centre x and both buses are symmetric about it
- an odd total puts the extra card in row 2 (9 -> 4 + 5) so row 1 is even; 6 -> 3 + 3 steps half a slot to a gap
- no connector crosses a card
- a tree that fits one row draws exactly as without wrap=on
"""
import sys
from pathlib import Path

from reportlab.pdfgen import canvas as rl_canvas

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


TOK = {lay: load_design_system(lay, "editorial")[0] for lay in ("slide", "document")}
rm.register_fonts(TOK["slide"], Path.home() / "Library" / "Fonts")

LINES, BOXES = [], []
_line, _box = dc._draw_line, dc._draw_box


def rec_line(c, x1, y1, x2, y2, *a, **k):
    LINES.append((min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))
    return _line(c, x1, y1, x2, y2, *a, **k)


def rec_box(c, x, y, w, h, *a, **k):
    BOXES.append((x, y, x + w, y + h))
    return _box(c, x, y, w, h, *a, **k)


dc._draw_line, dc._draw_box = rec_line, rec_box


def tree(n, kids=1):
    return "eyebrow: TREE\n- 가상 본부 | 전체 조율\n" + "".join(
        f"  - 팀 {i} | 가상 업무 {i}\n" + "".join(f"    - 파트 {i}-{k}\n" for k in range(1, kids + 1)) for i in range(1, n + 1))


def draw(n, avail, lay="slide", wrap=True, kids=1):
    """Draw one tree; return (detail, lines, boxes) with boxes[0] = the root card."""
    data = rm.parse_diagram_block("tree", tree(n, kids), lay, 1.0, wrap)
    f = dc.DiagramFlowable(data, TOK[lay], presentation=lay == "slide")
    f.wrap(avail, 3000)
    c = rl_canvas.Canvas("/dev/null", pagesize=(avail + 100, 3000))
    LINES.clear()
    BOXES.clear()
    f.drawOn(c, 0, 0)
    tree_boxes = [b for b in BOXES if b[2] - b[0] < avail - 1]  # drop the frame panel
    return f._layout["detail"], list(LINES), tree_boxes


def crosses(seg, box, eps=0.6):
    x1, y1, x2, y2 = seg
    bx1, by1, bx2, by2 = box[0] + eps, box[1] + eps, box[2] - eps, box[3] - eps
    return x1 < bx2 and x2 > bx1 and y1 < by2 and y2 > by1


HALF, CELL46, FULL, A4 = 414.0, 508.0, 858.0, 481.0
CASES = [("16:9 half", HALF, "slide", n) for n in (6, 7, 9)] + [("16:9 4/6", CELL46, "slide", n) for n in (6, 7, 9)] + \
        [("16:9 full", FULL, "slide", 9), ("A4", A4, "document", 7), ("A4", A4, "document", 9)]
for label, avail, lay, n in CASES:
    det, lines, boxes = draw(n, avail, lay, kids=2 if lay == "document" else 1)
    name = f"{label} {n}"
    if "rows" not in det:
        check(f"{name}: two rows expected", False, "fits one row")
        continue
    counts = [len(r["l1"]) for r in det["rows"]]
    root = boxes[0]
    cx = (root[0] + root[2]) / 2.0
    left, right = min(b[0] for b in boxes), max(b[2] for b in boxes)
    check(f"{name}: connectors stay inside the card area (no frame margin)",
          all(s[0] >= left - 0.01 and s[2] <= right + 0.01 for s in lines), (left, right))
    check(f"{name}: no connector crosses a card", not any(crosses(s, b) for s in lines for b in boxes),
          [(s, b) for s in lines for b in boxes if crosses(s, b)][:2])
    horiz = sorted((s for s in lines if abs(s[1] - s[3]) < 0.01 and s[2] - s[0] > det["w1"]), key=lambda s: -s[1])
    buses = horiz[:2]  # the two row buses are the longest top-most horizontal lines (child stubs are shorter than a card)
    vert_spine = [s for s in lines if abs(s[0] - s[2]) < 0.01 and abs(s[3] - buses[0][1]) < 0.01 and abs(s[1] - buses[1][1]) < 0.01]
    check(f"{name}: one spine joins row 1's bus to row 2's bus", len(vert_spine) == 1, vert_spine)
    if counts[0] % 2 == 0:
        sx = vert_spine[0][0] if vert_spine else None
        check(f"{name}: spine at the root's centre x ({counts})", sx is not None and abs(sx - cx) < 0.05, (sx, cx))
        check(f"{name}: both buses symmetric about the root", all(abs((b[0] + b[2]) / 2 - cx) < 0.05 for b in buses),
              [((b[0] + b[2]) / 2, cx) for b in buses])
    else:
        slot = det["w1"] + det["gap"]
        sx = vert_spine[0][0] if vert_spine else None
        check(f"{name}: odd row 1 ({counts}) steps half a slot to the nearest gap", sx is not None and abs(cx - slot / 2 - sx) < 0.05)
        check(f"{name}: rows still centred", all(abs((b[0] + b[2]) / 2 - cx) < 0.05 for b in buses))

det9 = draw(9, HALF)[0]
check("9 children -> 4 + 5 (row 1 even)", [len(r["l1"]) for r in det9["rows"]] == [4, 5], [len(r["l1"]) for r in det9["rows"]])
det7 = draw(7, HALF)[0]
check("7 children -> 4 + 3", [len(r["l1"]) for r in det7["rows"]] == [4, 3])
det6 = draw(6, HALF)[0]
check("6 children -> 3 + 3", [len(r["l1"]) for r in det6["rows"]] == [3, 3])
check("card width still follows ceil(n/2) (9 in a half cell = width of 5)", abs(det9["w1"] - (det9["rows"][1]["l1"][0]["h"] and
      (HALF - 40 - det9["gap"] * 4) / 5)) < 1.0, det9["w1"])

# a tree that fits one row: wrap=on changes nothing (same lines and boxes)
a, b = draw(5, HALF, wrap=False), draw(5, HALF, wrap=True)
check("one-row tree: wrap=on draws the same connectors and cards", a[1] == b[1] and a[2] == b[2])

print(f"\n{len(fails)} failed" if fails else "\nALL PASS")
sys.exit(1 if fails else 0)

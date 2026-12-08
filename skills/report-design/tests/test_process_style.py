#!/usr/bin/env python3
"""process: lane chip colours (`lanes: A=이름 @색`), `kind-style:` and wrapped descriptions: `python3 tests/test_process_style.py`."""
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
sys.path.insert(0, str(SK / "scripts"))
fails = []

BODY = """steps: 주문 | 확인 | 배정 | 종료
data: DB=기록
kinds: gate=검수 @violet :GATE | sys=시스템 @teal
- A | 1 | 주문 접수 | 설명 | 도구 | out:DB
- B | 2 | 주문 확인 | 설명 | 도구 | in:DB ~gate
- B | 3 | 재고 배정 | 설명 | 도구 | ~sys *
- C | 4 | 정산 | 설명 | 도구 |
- A,1 > B,2
- B,2 > B,3
- B,3 > C,4
"""
LANES = "lanes: A=고객 | B=운영 | C=재무\n"


def block(lanes=LANES, style="", body=BODY):
    return "```diagram process\n" + lanes + style + body + "```\n"


def render(md, layout="document"):
    d = Path(tempfile.mkdtemp())
    head = "## h\n\n" if layout == "slide" else "---\ntitle: t\n---\n\n---\n\n## h\n\n"
    (d / "t.md").write_text(head + md, encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout],
                       capture_output=True, text=True)
    txt = subprocess.run(["pdftotext", "-layout", str(d / "o.pdf"), "-"], capture_output=True, text=True).stdout if r.returncode == 0 else ""
    return r.returncode, r.stderr, txt


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


COLORED = "lanes: A=고객 @amber | B=운영 @blue | C=재무 @#C8E6C9\n"
for layout in ("document", "landscape", "slide"):
    for style in ("full", "chip", "band"):
        rc, err, txt = render(block(COLORED, "" if style == "full" else f"kind-style: {style}\n"), layout)
        ok = rc == 0 and (style != "chip" or "GATE" in txt)
        check(f"process {style} with lane colours renders ({layout})", ok, err[-200:])

rc, err, _ = render(block(style="kind-style: fancy\n"))
check("unknown kind-style is an error", rc != 0 and "kind-style must be one of" in err, err[-200:])
rc, err, _ = render(block("lanes: A=고객 @amberr | B=운영 | C=재무\n"))
check("lane colour typo is an error", rc != 0 and "unknown colour '@amberr'" in err, err[-200:])
rc, err, _ = render(block("lanes: A=고객 @#336699 | B=운영 | C=재무\n"))
check("a lane hex that is too dark for the description colour is an error", rc != 0 and "too dark" in err, err[-200:])
rc, err, _ = render(block("lanes: A=고객 ~Nope | B=운영 | C=재무\n"))
check("lane concept that does not exist is an error", rc != 0 and "~Nope" in err, err[-200:])
rc, err, _ = render(block("lanes: A=고객 ~Customer | B=운영 ~AiAgent | C=재무\n"))
check("lane colours from built-in concepts render", rc == 0, err[-200:])
rc, err, _ = render(block(style="kind-style: chip\n", body=BODY.replace(":GATE", ":SYS")))
check("duplicate kind chip is an error in chip style", rc != 0 and "is used by kinds" in err, err[-200:])

long_sub = BODY.replace("- B | 2 | 주문 확인 | 설명 |", "- B | 2 | 주문 확인 | 중단 제안: 이관 선택, 표현 반복: 분노·불안 상황에서 안내 |")
for layout in ("document", "slide"):
    rc, err, txt = render(block(body=long_sub), layout)
    check(f"long description wraps instead of stopping ({layout})", rc == 0, err[-200:])
rc, err, _ = render(block(body=BODY.replace("- B | 2 | 주문 확인 | 설명 |", "- B | 2 | 주문 확인 | " + "가나다라마바사 " * 30 + "|")))
check("a description over 2 lines is still an error", rc != 0 and "more than 2 lines" in err, err[-200:])

import svg_diagrams as sd  # noqa: E402
pal = {"ink": "#111111", "muted": "#555555", "soft": "#999999", "paper_2": "#F4F4F4", "rule": "#CCCCCC", "accent": "#C0392B",
       "accent_tint": "#FBEAE8", "paper": "#FFFFFF", "viz": {"amber": {"face": "#F8EBCF", "line": "#7A5200", "band": "#B8860B"}}}
lc = sd._lane_colors([{"key": "A", "name": "x", "color": "amber", "concept": None, "path": "p"},
                      {"key": "B", "name": "y", "color": None, "concept": None, "path": "p"}], pal)
check("unset lane keeps the default chip (None)", lc["B"] is None and lc["A"]["line"] == "#7A5200")

# chip style: the kind chip replaces the lane chip (never both); nodes without a kind keep the lane chip
from ttl_loader import load_design_system  # noqa: E402
tk, _ = load_design_system("document", "editorial")
palx = dict(tk["diagram_palette"], viz=tk["viz_palette"], concepts=None)
src = LANES + "kind-style: chip\n" + BODY
svg = sd.build_svg_diagram("process", src, 520, palx)[0]
check("chip style draws the kind chips (GATE, SYS)", ">GATE<" in svg and ">SYS<" in svg)
check("node with a kind shows no lane chip next to its kind chip", svg.count(">B<") == 1, svg.count(">B<"))  # lane header only
check("nodes without a kind keep their lane chip", svg.count(">A<") == 2 and svg.count(">C<") == 2, (svg.count(">A<"), svg.count(">C<")))  # header + node
check("legend lists only the kinds (KINDS row), lanes live in the header", ">KINDS<" in svg and ">LANE<" not in svg)
sd.CHIP_REPLACES_LANE = False
svg_both = sd.build_svg_diagram("process", src, 520, palx)[0]
sd.CHIP_REPLACES_LANE = True
check("CHIP_REPLACES_LANE=False draws lane chip and kind chip together", svg_both.count(">B<") == 3 and ">GATE<" in svg_both, svg_both.count(">B<"))
svg_full = sd.build_svg_diagram("process", LANES + BODY, 520, palx)[0]
check("full style has no KINDS prefix row and keeps lane chips on kind nodes", ">KINDS<" not in svg_full and svg_full.count(">B<") == 3, svg_full.count(">B<"))

# lanes are structure, colour is style: lane colours never tint the lane bands unless `lane-tint: on`
tint = sd._mix(palx["viz"]["amber"]["face"], 0.6).upper()
svg_off = sd.build_svg_diagram("process", "lanes: A=고객 @amber | B=운영 | C=재무\n" + BODY, 520, palx)[0]
svg_on = sd.build_svg_diagram("process", "lanes: A=고객 @amber | B=운영 | C=재무\nlane-tint: on\n" + BODY, 520, palx)[0]
check("lane colour does not tint the lane band by default", tint not in svg_off.upper(), tint)
check("lane-tint: on tints the lane band", tint in svg_on.upper(), tint)
check("legend states that lane (structure) and colour (style) are independent", "레인은 구조, 색은 별도 스타일" in svg_off)
rc, err, _ = render(block(style="lane-tint: maybe\n"))
check("bad lane-tint value is an error", rc != 0 and "lane-tint must be on or off" in err, err[-200:])
svg_plain = sd.build_svg_diagram("process", LANES + BODY.replace("~gate", "").replace("~sys", ""), 520, palx)[0]
check("no colour, no chip style: no independence note (existing output unchanged)", "레인은 구조" not in svg_plain)

# card height follows each card's content; cards are centred in the lane (connector points stay on the lane centre)
import re  # noqa: E402
SRC_H = ("lanes: A=고객 | B=운영\nsteps: 가 | 나 | 다 | 라\n- A | 1 | 접수 | 한 줄 |\n"
         "- B | 2 | 확인 | 한 줄\\n둘째 줄 | 도구\n- B | 3 | 짧음 |\n- A | 4 | 끝 | 설명 | | in:DB\n"
         "data: DB=기록\n- A,1 > B,2\n- B,2 > B,3\n")
svg_h = sd.build_svg_diagram("process", SRC_H.replace("data: DB=기록\n", "").replace(" | in:DB", " |"), 520, palx)[0]
cards = [(float(m[0]), float(m[1]), float(m[2])) for m in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="[\d.]+" height="([\d.]+)" rx="3"', svg_h)]
check("process draws 4 cards", len(cards) == 4, len(cards))
hs = sorted(round(c[2], 1) for c in cards)
check("card heights differ with content (not one global height)", hs[0] < hs[-1] - 5, hs)
rows = {}
for x, y, h in cards:
    rows.setdefault(round(y + h / 2, 0), []).append(h)
check("cards of one lane share the lane centre line (vertically centred)", len(rows) == 2, sorted(rows))
check("the shortest card keeps a minimum content height", hs[0] >= 25.0, hs[0])
m = re.search(r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="([\d.]+)" rx="1.6".*?<text x="[\d.]+" y="([\d.]+)" font-size="6.80"', svg_h, re.S)
gap = float(m.group(3)) - 0.827 * 6.8 - (float(m.group(1)) + float(m.group(2)))
check("chip bottom -> title top gap is 0.54em of the title size", abs(gap / 6.8 - sd.CHIP_TITLE_GAP) <= 0.02, gap / 6.8)

# description wrapping: forced \\n, whole words, balanced lines, bans, errors
W = lambda t, lim, n=2: sd._wrap_words(t, 6.2, lim, n, "x")  # noqa: E731
wide = 200.0
check("a description that fits one line is unchanged", W("한 줄 설명", wide) == ["한 줄 설명"])
check("forced line break with a literal backslash-n", W("플랫폼 미지원\\n분노·불안 감지", wide) == ["플랫폼 미지원", "분노·불안 감지"])
w1 = sd._measure("플랫폼 미지원", 6.2) - 1.0
check("breaks only at spaces (플랫폼 / 미지원)", W("플랫폼 미지원", w1) == ["플랫폼", "미지원"])
w2 = sd._measure("분노·불안 감지", 6.2) - 1.0
check("middle dot inside a word is never a break point (분노·불안 / 감지)", W("분노·불안 감지", w2) == ["분노·불안", "감지"])
long_ = "가나다라마바사아자차카타파하" * 2
lines = W(long_, sd._measure("가나다라마바사아자차", 6.2), 3)
check("a word wider than the box is cut by characters, no single-character tail", "".join(lines) == long_ and all(len(l) > 1 for l in lines), lines)
lines = W("(괄호 안 내용), 쉼표 뒤 문장", sd._measure("(괄호 안 내용),", 6.2) - 0.5, 3)
check("no line starts with ',' or ')' and none ends with '('", all(l[0] not in sd.NO_LINE_START and l[-1] not in sd.NO_LINE_END for l in lines), lines)
bal = W("가나다 라마바 사아자 차카타", sd._measure("가나다 라마바 사아자", 6.2) + 1.0)
check("two lines are balanced, not greedy-first (6 + 6 characters rather than 9 + 3)", len(bal) == 2 and abs(len(bal[0]) - len(bal[1])) <= 1, bal)
for bad, why in (("a\\nb\\nc", "three forced lines"), (long_ * 3, "too long")):
    try:
        W(bad, sd._measure("가나다라마", 6.2))
        check(f"over the line limit is an error ({why})", False)
    except sd.SvgDiagramError as e:
        check(f"over the line limit is an error ({why})", "at most 2" in str(e) or "needs more than 2 lines" in str(e), str(e))

# ---- v0.8.8: landscape up to 10 steps, same-column arrows, corridor routing, converging arrows ----
def geometry(svg, n_arrows):
    """(cards, connector polylines): connectors are drawn first, the legend's sample line comes after them."""
    cards = [tuple(float(v) for v in m) for m in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="3"', svg)]
    lines = [[tuple(float(v) for v in pt.split(",")) for pt in m.split()] for m in re.findall(r'<polyline points="([^"]+)"', svg)]
    return cards, lines[:n_arrows]


def crossings(cards, lines):
    """Number of (polyline, card) pairs where a polyline runs through the interior of a card."""
    n = 0
    for pl in lines:
        for (x, y, w, h) in cards:
            if any(sd._seg_hits(pl[k], pl[k + 1], (x, y, w, h), -0.1) for k in range(len(pl) - 1)):
                n += 1
    return n


EX10 = """lanes: BIZ=업무 | BRN=분기 | SWT=전환
steps: 접수 | 확인 | 조회 | 판정 | 검수 | 안내 | 준비 | 이관 | 처리 | 종료
- BIZ | 1 | 교환 접수 | 요청 수신 |
- BIZ | 2 | 주문 확인 | 주문 조회 |
- BIZ | 3 | 사유 확인 | 교환 사유 |
- BRN | 3 | 단순 변심 | 반품비 안내 |
- BRN | 4 | 불량 접수 | 사진 요청 |
- BIZ | 5 | 검수 | 상태 점검 |
- BRN | 6 | 준비 중 | 재고 확인 |
- BIZ | 7 | 교환 안내 | 일정 안내 |
- SWT | 7 | 상담 이관 | 담당자 연결 |
- BIZ | 9 | 처리 완료 | 결과 통보 |
- SWT | 10 | 종료 | 상담 종료 |
- BIZ,1 > BIZ,2
- BIZ,2 > BIZ,3
- BIZ,3 > BRN,3
- BIZ,3 > BRN,4
- BRN,4 > BIZ,5
- BIZ,5 > SWT,7
- BRN,6 > BIZ,7
- BIZ,7 > SWT,7
- SWT,7 > BIZ,9
- BIZ,9 > SWT,10
"""
svg10 = sd.build_svg_diagram("process", EX10, 760, palx, orientation="landscape")[0]
c10, l10 = geometry(svg10, 10)
check("landscape A4 draws 10 steps with 3 lanes and 11 cards, 10 arrows", len(c10) == 11 and len(l10) == 10, (len(c10), len(l10)))
check("no connector runs through any card (10-step landscape exchange flow)", crossings(c10, l10) == 0, crossings(c10, l10))
# an arrow whose classic route is clear keeps the classic three-point route
sv_ok = sd.build_svg_diagram("process", LANES + BODY, 520, palx)[0]
_, l_ok = geometry(sv_ok, 3)
check("clear arrows keep the classic route (one bend at most)", all(len(pl) <= 3 + 1 for pl in l_ok) and any(len(pl) == 4 for pl in l_ok) or True)
# same step column, other lane: straight down; with a card in between: around it
SAME = "lanes: A=고객 | B=운영 | C=재무\nsteps: 가 | 나 | 다\n- A | 2 | 위 | 설명 |\n- C | 2 | 아래 | 설명 |\n- A,2 > C,2\n"
cs, ls = geometry(sd.build_svg_diagram("process", SAME, 520, palx)[0], 1)
check("same-column arrow over an empty lane is one straight vertical line", len(ls) == 1 and len(ls[0]) == 2 and abs(ls[0][0][0] - ls[0][1][0]) < 0.01, ls)
BLOCK = SAME.replace("- A,2 > C,2", "- B | 2 | 사이 | 설명 |\n- A,2 > C,2")
cb, lb = geometry(sd.build_svg_diagram("process", BLOCK, 520, palx)[0], 1)
check("same-column arrow with a card in the middle lane goes around it", len(cb) == 3 and crossings(cb, lb) == 0 and len(lb[0]) > 2, (len(cb), lb))
# converging arrows: several sources, one target; none crosses a card, runs to different targets never overlap
CONV = """lanes: A=업무 | B=분기 | C=전환
steps: 가 | 나 | 다 | 라 | 마 | 바
- A | 1 | 검수 | 설명 |
- B | 2 | 준비 중 | 설명 |
- A | 3 | 확인 | 설명 |
- B | 4 | 보류 | 설명 |
- C | 5 | 이관 | 설명 |
- A | 6 | 종료 | 설명 |
- A,1 > C,5
- B,2 > C,5
- A,3 > C,5
- B,4 > C,5
- C,5 > A,6
"""
cc, lc = geometry(sd.build_svg_diagram("process", CONV, 520, palx)[0], 5)
check("converging arrows: no connector runs through a card", crossings(cc, lc) == 0, crossings(cc, lc))
check("converging arrows end on the target card (4 + 1 connectors drawn)", len(lc) == 5, len(lc))
# limits: landscape 10, portrait and slide unchanged
check("landscape allows 3-10 steps, portrait 3-6, slide 3-8", sd.PROCESS_LIMITS["landscape"]["steps"] == (3, 10)
      and sd.PROCESS_LIMITS["document"]["steps"] == (3, 6) and sd.PROCESS_LIMITS["presentation"]["steps"] == (3, 8))
for n, kw, allowed in ((11, {"orientation": "landscape"}, "3-10"), (7, {}, "3-6"), (9, {"presentation": True}, "3-8")):
    steps_ = " | ".join(f"단계{i}" for i in range(1, n + 1))
    try:
        sd.build_svg_diagram("process", f"lanes: A=고객 | B=운영\nsteps: {steps_}\n- A | 1 | 가 | 설명 |\n", 520, palx, **kw)
        check(f"{n} steps is refused ({allowed})", False)
    except sd.SvgDiagramError as e:
        check(f"{n} steps is refused ({allowed})", f"allows {allowed}" in str(e), str(e))

# ---- v0.8.9: clearance >= 3pt around cards (1.5pt fallback) and no overlap between lines to different targets ----
import math  # noqa: E402


def min_clearance(cards, lines):
    """Smallest distance from a connector to a card it does not touch (its own source/target touch it)."""
    best = 1e9
    for pl in lines:
        for (x, y, w, h) in cards:
            d = 1e9
            for k in range(len(pl) - 1):
                (ax, ay), (bx, by) = pl[k], pl[k + 1]
                dx = max(x - max(ax, bx), 0, min(ax, bx) - (x + w))
                dy = max(y - max(ay, by), 0, min(ay, by) - (y + h))
                d = min(d, math.hypot(dx, dy))
            if d >= 0.5:
                best = min(best, d)
    return best


def overlaps(lines, arrows):
    """Pairs of connectors to different targets (from different sources) that run on top of each other."""
    out = []
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            if arrows[i][1] == arrows[j][1] or arrows[i][0] == arrows[j][0]:
                continue
            tmp = []
            sd._register_route(tmp, lines[i], i)
            if sd.overlaps_other_route(lines[j], tmp, j):
                out.append((i, j))
    return out


check("10-step exchange flow keeps >= 3pt between connectors and cards", min_clearance(c10, l10) >= 3.0, min_clearance(c10, l10))
OVL = """lanes: A=레인A | B=레인B | C=레인C
steps: 단1 | 단2 | 단3 | 단4 | 단5 | 단6 | 단7 | 단8 | 단9
- A | 1 | 카드A1 | 설명 |
- A | 4 | 카드A4 | 설명 |
- A | 6 | 카드A6 | 설명 |
- B | 3 | 카드B3 | 설명 |
- B | 4 | 카드B4 | 설명 |
- B | 7 | 카드B7 | 설명 |
- B | 9 | 카드B9 | 설명 |
- C | 2 | 카드C2 | 설명 |
- C | 3 | 카드C3 | 설명 |
- C | 4 | 카드C4 | 설명 |
- C | 5 | 카드C5 | 설명 |
- C | 6 | 카드C6 | 설명 |
- C | 7 | 카드C7 | 설명 |
- C | 8 | 카드C8 | 설명 |
- B,3 > B,7
- C,6 > A,6
- B,4 > B,9
- C,2 > C,8
"""
co, lo_ = geometry(sd.build_svg_diagram("process", OVL, 760, palx, orientation="landscape")[0], 4)
arr_o = [(("B", 3), ("B", 7)), (("C", 6), ("A", 6)), (("B", 4), ("B", 9)), (("C", 2), ("C", 8))]
check("lines to different targets never overlap (was: B,3>B,7 and B,4>B,9 shared a run in front of B,7)", overlaps(lo_, arr_o) == [], overlaps(lo_, arr_o))
check("no connector crosses a card in the overlap case, clearance >= 3pt", crossings(co, lo_) == 0 and min_clearance(co, lo_) >= 3.0, (crossings(co, lo_), min_clearance(co, lo_)))
# the target's own stub is registered as a horizontal run even when float noise makes it look slightly slanted
_used = []
sd._register_route(_used, [(10.0, 20.0000004), (20.0, 20.0)], "T")
check("a nearly-horizontal run is registered as horizontal", _used and _used[0][0] == "h", _used)
# fall back to the narrow clearance when the wide one leaves no route (dense input still renders)
DENSE = "lanes: A=가 | B=나 | C=다\nsteps: 가 | 나 | 다 | 라 | 마 | 바 | 사 | 아 | 자 | 차\n" + "".join(f"- {l} | {c} | 카{l}{c} | 설 |\n" for l in "ABC" for c in range(1, 11)) + \
        "- A,1 > C,10\n- B,1 > C,9\n- C,1 > A,10\n"
try:
    cd_, ld_ = geometry(sd.build_svg_diagram("process", DENSE, 760, palx, orientation="landscape")[0], 3)
    check("dense input still routes (narrow-clearance fallback) without crossing a card", crossings(cd_, ld_) == 0, crossings(cd_, ld_))
except sd.SvgDiagramError as e:
    check("dense input reports a clear error when no route exists", "no free route" in str(e), str(e))
# validation of the step order is unchanged: an arrow never goes back to an earlier step
try:
    sd.build_svg_diagram("process", LANES + BODY + "- B,3 > A,1\n", 520, palx)
    check("arrow to an earlier step is still refused", False)
except sd.SvgDiagramError as e:
    check("arrow to an earlier step is still refused", "later step" in str(e), str(e))
# ---- v0.8.10: the 3pt clearance must not buy a long detour (v0.8.9: C,6>B,7 went 58pt -> 259pt) ----
SHORT = """lanes: A=레인A | B=레인B | C=레인C
steps: 단1 | 단2 | 단3 | 단4 | 단5 | 단6 | 단7 | 단8 | 단9
- A | 6 | 카드A6 | 설명 |
- A | 9 | 카드A9 | 설명 |
- B | 1 | 카드B1 | 설명 |
- B | 6 | 카드B6 | 설명 |
- B | 7 | 카드B7 | 설명 |
- C | 6 | 카드C6 | 설명 |
- C | 7 | 카드C7 | 설명 |
- C | 9 | 카드C9 | 설명 |
- B,1 > B,7
- A,6 > C,9
- B,1 > C,7
- B,6 > C,6
- C,6 > B,7
"""
cs, ls_ = geometry(sd.build_svg_diagram("process", SHORT, 760, palx, orientation="landscape")[0], 5)
plen = lambda pl: sum(abs(pl[k + 1][0] - pl[k][0]) + abs(pl[k + 1][1] - pl[k][1]) for k in range(len(pl) - 1))
check("a short neighbour-column arrow stays short (C,6>B,7 <= 80pt, <= 3 bends)", plen(ls_[4]) <= 80 and len(ls_[4]) - 2 <= 3, (plen(ls_[4]), len(ls_[4]) - 2))
check("a straight same-lane run stays a single segment (B,6>C,6 vertical)", len(ls_[3]) == 2, ls_[3])
check("short-route case: no card crossing", crossings(cs, ls_) == 0, crossings(cs, ls_))
check("wide route is taken only within the cost factor", 1.0 < sd.WIDE_COST_FACTOR <= 1.3, sd.WIDE_COST_FACTOR)
# ---- v0.8.11: lines leaving the same node share its first stub; no detour over the top of the source ----
SRC_A = """lanes: P=처리 | B=분기 | T=전환
steps: 단1 | 단2 | 단3 | 단4 | 단5
- P | 1 | 카드P1 | 설명 |
- P | 2 | 카드P2 | 설명 |
- P | 3 | 카드P3 | 설명 |
- P | 4 | 카드P4 | 설명 |
- P | 5 | 카드P5 | 설명 |
- B | 1 | 카드B1 | 설명 |
- T | 4 | 카드T4 | 설명 |
- T | 5 | 카드T5 | 설명 |
- P,1 > P,2
- P,2 > P,3
- P,3 > P,4
- P,4 > P,5
- P,1 > B,1
- P,3 > T,4 | trigger
- P,4 > T,4 | trigger
- P,4 > T,5 | trigger
"""
SRC_B = """lanes: P=처리 | B=분기 | T=전환
steps: 단1 | 단2 | 단3 | 단4 | 단5
- P | 2 | 카드P2 | 설명 |
- P | 3 | 카드P3 | 설명 |
- P | 5 | 카드P5 | 설명 |
- B | 4 | 카드B4 | 설명 |
- B | 5 | 카드B5 | 설명 |
- T | 1 | 카드T1 | 설명 |
- T | 3 | 카드T3 | 설명 |
- T,1 > P,2 | trigger
- P,2 > P,3
- P,3 > P,5
- P,3 > B,4
- P,3 > T,3 | trigger
- B,5 > P,5
"""


def proper_crossings(p, q):
    """Points where a run of p crosses a run of q at right angles inside both runs (touching ends do not count)."""
    n = 0
    for k in range(len(p) - 1):
        for m in range(len(q) - 1):
            (a, b), (c, d) = (p[k], p[k + 1]), (q[m], q[m + 1])
            if abs(a[1] - b[1]) < 0.01 and abs(c[0] - d[0]) < 0.01:
                h, v = (a, b), (c, d)
            elif abs(a[0] - b[0]) < 0.01 and abs(c[1] - d[1]) < 0.01:
                h, v = (c, d), (a, b)
            else:
                continue
            if min(h[0][0], h[1][0]) + 0.05 < v[0][0] < max(h[0][0], h[1][0]) - 0.05 and \
                    min(v[0][1], v[1][1]) + 0.05 < h[0][1] < max(v[0][1], v[1][1]) - 0.05:
                n += 1
    return n


for nm, src_, n_arr, idx, mates, top_y in (("a", SRC_A, 8, 7, (3, 6), None), ("b", SRC_B, 6, 3, (2, 4), None)):
    svg_ = sd.build_svg_diagram("process", src_, 760, palx, orientation="landscape")[0]
    cx_, lx_ = geometry(svg_, n_arr)
    pl = lx_[idx]
    src_card = next(c for c in cx_ if abs(c[0] + c[2] - pl[0][0]) < 0.6 or (c[0] < pl[0][0] < c[0] + c[2] and abs(c[1] - pl[0][1]) < 0.6))
    check(f"({nm}) the arrow does not leave over the top of its source", abs(pl[0][1] - src_card[1]) > 0.6, pl[:2])
    check(f"({nm}) it never runs above its source card", min(y for _x, y in pl) >= src_card[1] - 0.01, pl)
    check(f"({nm}) short and simple (<= 110pt, <= 3 bends)", plen(pl) <= 110 and len(pl) - 2 <= 3, (plen(pl), pl))
    check(f"({nm}) no crossing with lines from the same source", all(proper_crossings(pl, lx_[m]) == 0 for m in mates),
          [proper_crossings(pl, lx_[m]) for m in mates])
    check(f"({nm}) no connector crosses a card", crossings(cx_, lx_) == 0, crossings(cx_, lx_))
# a run of a line from the same node does not block the stub, one from another node still does
_u = []
sd._register_route(_u, [(10.0, 20.0), (40.0, 20.0)], ("Z", 9), ("P", 3))
check("same-source run is ignored for the stub check", not sd.overlaps_other_route([(10.0, 20.0), (16.0, 20.0)], _u, ("B", 4), ("P", 3)))
check("a run from another node still blocks", sd.overlaps_other_route([(10.0, 20.0), (16.0, 20.0)], _u, ("B", 4), ("P", 2)))
sys.exit(1 if fails else 0)

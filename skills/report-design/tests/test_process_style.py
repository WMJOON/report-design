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
sys.exit(1 if fails else 0)

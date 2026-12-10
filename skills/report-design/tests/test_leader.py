#!/usr/bin/env python3
"""Leader lines (`- 이름 {page=12}`) and table column alignment (`|---:|`, `|:---:|`) (v0.9.6).

Run: `.venv/bin/python tests/test_leader.py`. Parses Markdown blocks, draws LeaderLine on a recording
canvas, and renders A4 / landscape / 16:9 / columns 3 PDFs whose word boxes (`pdftotext -bbox`) show
right-aligned page numbers, dotted leaders and aligned table columns.
"""
import contextlib
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import render_md as rm  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


def blocks(md, mode="document"):
    return rm.parse_markdown(md, mode)[1]


# ── 1. Parsing ───────────────────────────────────────────────────────────────
b = blocks("- 개요 {page=3}\n  - 범위 {page=A-1}\n- 부록\n")[0]
check("{page=N} is split off the item text", b["items"] == ["개요", "범위", "부록"], b["items"])
check("page values and indent levels kept", b.get("leader") == [("3", 0), ("A-1", 1), (None, 0)], b.get("leader"))
b = blocks("- 개요 {page= 12 }\n")[0]
check("spaces inside {page= 12 } are trimmed", b.get("leader") == [("12", 0)], b.get("leader"))
b = blocks("- 1분기 | 매출 | 12\n- 2분기 | 매출 | 15\n")[0]
check("a list item with '| 12' stays a plain list item", "leader" not in b and b["items"][0] == "1분기 | 매출 | 12", b)
b = blocks("- 일반 항목\n- 두 번째 항목\n")[0]
check("plain list has no leader key (unchanged)", "leader" not in b, b)
b = blocks("- 설명에 {page=3}이 들어간 문장\n")[0]
check("{page=..} not at the end is left as text", "leader" not in b, b)

# ── 2. Table alignment parsing ───────────────────────────────────────────────
t = blocks("| a | b | c | d |\n|:---|---:|:---:|---|\n| 1 | 2 | 3 | 4 |\n")[0]
check("table align parsed: left/right/center/left", t.get("align") == ["left", "right", "center", "left"], t.get("align"))
t = blocks("| a | b |\n|---|---|\n| 1 | 2 |\n")[0]
check("table without colons has no align key (unchanged)", "align" not in t, t)
t = blocks("| a | b |\n| :-: | --: |\n| 1 | 2 |\n")[0]
check("short separators with spaces: center/right", t.get("align") == ["center", "right"], t.get("align"))

# ── 3. LeaderLine geometry on a recording canvas ─────────────────────────────
tokens, _ = load_design_system("document", "editorial")
rm.register_fonts(tokens, Path.home() / "Library" / "Fonts")
style = rm.build_styles(tokens, "document")["body"]


class Rec:
    def __init__(self):
        self.ops = []

    def __getattr__(self, name):
        def f(*a, **k):
            self.ops.append((name, a))
        return f


def leader_ops(text, page, width):
    ll = rm.LeaderLine(text, page, style)
    ll.wrap(width, 1000)
    rec = Rec()
    ll.canv = rec
    ll.para.drawOn = lambda *a, **k: None
    ll.draw()
    nums = [a for n, a in rec.ops if n == "drawRightString"]
    dots = [a for n, a in rec.ops if n == "drawString" and a[2] == "."]
    return ll, nums, dots


ll, nums, dots = leader_ops("가상 서비스 개요", "12", 400)
check("page number drawn flush right (x = width)", nums and abs(nums[0][0] - 400) < 0.01, nums)
check("dotted leader present", len(dots) >= 10, len(dots))
check("leader and number share one baseline", dots and all(abs(d[1] - nums[0][1]) < 0.01 for d in dots))
end_x, _ = ll._last_line()
check("leader starts after the name and ends before the number",
      dots and min(d[0] for d in dots) >= end_x and max(d[0] for d in dots) < 400 - ll.num_w, (end_x, dots[:1]))
long = "가상 서비스의 범위와 대상, 용어 정리, 예외 처리 기준을 한 절에 모은 아주 긴 이름"
ll, nums, dots = leader_ops(long, "148", 180)
n_lines = len(ll.para.blPara.lines)
check("long name wraps in a narrow width", n_lines >= 2, n_lines)
_, base = ll._last_line()
check("number and leader sit on the last wrapped line", abs(nums[0][1] - base) < 0.01 and base < ll.height - style.leading,
      (nums[0][1], base, ll.height))
check("wrapped line still gets a leader", len(dots) >= 2, len(dots))
check("name never runs into the number column", ll.text_w <= 180 - ll.num_w - ll.gap - ll.min_lead + 0.01, ll.text_w)

# ── 4. End to end: word boxes from the PDF ───────────────────────────────────
MD_DOC = """---
title: 가상 목차
---

## 목차

- 1. 가상 개요 {page=3}
  - 1.1 범위 {page=4}
- 2. 주문 흐름과 단계별 책임 구분, 예외 처리 기준, 취소와 변경 규칙, 배송 지연 대응, 결제 수단 변경 절차를 모두 담은 아주 긴 절 이름입니다 그래서 가로 문서에서도 줄이 넘어갑니다 {page=128}
- 3. 부록 {page=A-1}

## 표

| 구분 | 건수 | 비율 |
|:---|---:|:---:|
| 조회 | 1,240 | 41% |
| 문의 | 86 | 9% |

```columns 3
- 개요 {page=3}
- 가상 서비스 범위와 대상, 용어와 예외 기준을 정리한 긴 절 이름 {page=15}
|||
- 주문 {page=8}
- 취소 {page=14}
|||
- 용어 {page=A-1}
- 출처 {page=A-4}
```
"""
MD_SLIDE = """## 목차 슬라이드

- 1. 가상 현황 {page=2}
- 2. 주문 흐름 {page=13}

---

## 세 칸

```columns 3
- 현황 {page=2}
- 주문 처리 흐름과 단계별 책임 구분을 정리한 긴 이름 {page=3}
|||
- 그림 1 {page=2}
- 그림 2 {page=10}
|||
| 항목 | 건수 |
|:---|---:|
| 조회 | 1,240 |
| 문의 | 86 |
```
"""


def render_words(md, layout):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(md, encoding="utf-8")
    argv, sys.argv = sys.argv, ["render_md.py", "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rm.main()
    finally:
        sys.argv = argv
    html = subprocess.run(["pdftotext", "-bbox", str(d / "o.pdf"), "-"], capture_output=True, text=True).stdout
    pages = []
    for pg in html.split("<page ")[1:]:
        ws = [(float(a), float(b), float(c), float(e), w) for a, b, c, e, w in
              re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', pg)]
        pages.append(ws)
    return pages


def find(words, text):
    return [w for w in words if w[4] == text]


def right_edges(words, labels):
    return [find(words, t)[0][2] for t in labels if find(words, t)]


def dots_between(words, word):
    """Dot words on the same line as `word`, left of it."""
    return [w for w in words if set(w[4]) == {"."} and abs(w[3] - word[3]) < 2 and w[2] <= word[0]]


for layout in ("document", "landscape"):
    pg = render_words(MD_DOC, layout)[0]
    edges = right_edges(pg, ["3", "4", "128", "A-1"])
    check(f"{layout}: TOC numbers share one right edge", len(edges) == 4 and max(edges) - min(edges) < 0.6, edges)
    n128 = find(pg, "128")
    check(f"{layout}: dotted leader on the numbered line", n128 and len(dots_between(pg, n128[0])) >= 1)
    first = find(pg, "2.")
    tail = find(pg, "넘어갑니다")
    check(f"{layout}: number on the name's last line (A4: name wraps)",
          first and n128 and tail and (layout != "document" or n128[0][1] > first[0][1] + 5) and abs(n128[0][3] - tail[0][3]) < 1,
          (first[:1], n128[:1], tail[:1]))
    # columns 3: each cell's numbers right-aligned within the cell
    ok = True
    for labels in (["8", "14"],):
        ed = right_edges(pg, labels)
        ok = ok and len(ed) == 2 and max(ed) - min(ed) < 0.6
    check(f"{layout}: columns 3 cell numbers right-aligned", ok, right_edges(pg, ["8", "14"]))
    n15 = find(pg, "15")
    check(f"{layout}: columns 3 long name wraps with leader on last line",
          n15 and len(dots_between(pg, n15[0])) >= 1 and find(pg, "개요") and n15[0][1] > find(pg, "개요")[-1][1] + 20
          and abs(n15[0][3] - find(pg, "이름")[-1][3]) < 1, n15[:1])
    # table alignment
    r = right_edges(pg, ["1,240", "86"])
    check(f"{layout}: |---:| column right-aligned", len(r) == 2 and abs(r[0] - r[1]) < 0.6, r)
    cen = [(w[0] + w[2]) / 2 for t in ("41%", "9%") for w in find(pg, t)[:1]]
    check(f"{layout}: |:---:| column centred", len(cen) == 2 and abs(cen[0] - cen[1]) < 0.6, cen)
    lft = [find(pg, t)[0][0] for t in ("조회", "문의") if find(pg, t)]
    check(f"{layout}: |:---| column left-aligned", len(lft) == 2 and abs(lft[0] - lft[1]) < 0.6, lft)

pgs = render_words(MD_SLIDE, "slide")
edges = right_edges(pgs[0], ["2", "13"])
check("slide: TOC numbers share one right edge", len(edges) == 2 and max(edges) - min(edges) < 0.6, edges)
check("slide: leader present", find(pgs[0], "13") and len(dots_between(pgs[0], find(pgs[0], "13")[0])) >= 1)
p2 = pgs[1]
ed = right_edges(p2, ["2", "3"])
check("slide columns 3: numbers in a cell right-aligned", len(ed) == 2 and max(ed) - min(ed) < 0.6, ed)
n3 = find(p2, "3")
check("slide columns 3: long name wraps, leader on its last line",
      n3 and len(dots_between(p2, n3[0])) >= 1 and n3[0][1] > find(p2, "현황")[0][1] + 20, n3[:1])
r = right_edges(p2, ["1,240", "86"])
check("slide columns 3: table |---:| right-aligned", len(r) == 2 and abs(r[0] - r[1]) < 0.6, r)

sys.exit(1 if fails else 0)

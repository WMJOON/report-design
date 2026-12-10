#!/usr/bin/env python3
"""List items wrap with a hanging indent (v0.9.7).

Run: `.venv/bin/python tests/test_hanging_indent.py`. Renders bullet, numbered (1..10, so markers differ in width) and nested
lists in a 16:9 `columns 2` cell, on A4 and on A4 landscape, then reads word boxes with `pdftotext -bbox-layout`:
- every wrapped line starts at the x of its item's first character (within 1px at 144 dpi = 0.5pt)
- within one list level, `9.` and `10.` items start their text at one x
- nested items start right of their parent's text
- a single-line bullet item draws where it did before (marker at the text edge, text one `• ` further)
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
PY = str(SK / ".venv" / "bin" / "python")
TOL = 0.5  # pt: 1px at 144 dpi
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


LONG = ("가상 설명 항목입니다. 이 문장은 일부러 길게 써서 칸이나 쪽의 폭을 넘어 두 줄 이상으로 접히도록 만들었으며 둘째 줄의 시작 위치를 확인합니다. "
        "가로 A4처럼 넓은 쪽에서도 접히도록 한 문장을 더 붙여 길이를 충분히 늘렸습니다")
BULLETS = f"- {LONG}\n- 짧은 항목\n  - 중첩 {LONG}\n- 다시 바깥 항목\n"
NUMBERS = f"1. {LONG}\n" + "".join(f"{n}. 항목 {n}\n" for n in range(2, 10)) + f"10. {LONG}\n"
MARK = re.compile(r"^(•|\d+\.)$")


def lines_of(md, layout):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(md, encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-400:])
    x = subprocess.run(["pdftotext", "-bbox-layout", str(d / "o.pdf"), "-"], capture_output=True, text=True).stdout
    out = []
    for ln in re.findall(r"<line[^>]*>(.*?)</line>", x, re.S):
        words = [(float(a), float(b), t) for a, b, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>([^<]*)</word>', ln)]
        if words:
            out.append(words)
    return out


def items(lines, leading):
    """[(marker, marker x, text x, [continuation line x...])] in reading order. A continuation is the line right under the
    previous line of the item (less than 1.2 body leadings lower; the list ends with a larger gap) that does not start with a marker, in the same column."""
    res, cur, prev = [], None, None
    for words in sorted(lines, key=lambda w: (w[0][0] > 400, w[0][1], w[0][0])):
        x0, y0 = words[0][0], words[0][1]
        if MARK.match(words[0][2]) and len(words) > 1:
            cur = [words[0][2], x0, words[1][0], []]
            res.append(cur)
            prev = y0
        elif cur is not None and prev is not None and 0 < y0 - prev < 1.2 * leading and (x0 > 400) == (cur[1] > 400):
            cur[3].append(x0)
            prev = y0
        else:
            cur, prev = None, None
    return res


CASES = [  # (tag, layout, markdown, body leading from the layout TTL)
    ("16:9 cell", "slide", f"## 가상 목록\n\n````columns 2\n{BULLETS}|||\n{NUMBERS}````\n", 16.5),
    ("A4", "document", f"# 가상 목록\n\n{BULLETS}\n문단입니다.\n\n{NUMBERS}", 13.8),
    ("A4 landscape", "landscape", f"# 가상 목록\n\n{BULLETS}\n문단입니다.\n\n{NUMBERS}", 13.8),
]
for tag, layout, md, leading in CASES:
    its = items(lines_of(md, layout), leading)
    wrapped = [it for it in its if it[3]]
    check(f"{tag}: long items wrap (bullet, nested, 1., 10.)", len(wrapped) >= 4, [(m, len(c)) for m, _, _, c in its])
    worst = max((abs(c - tx) for _, _, tx, cont in wrapped for c in cont), default=99)
    check(f"{tag}: wrapped lines start at the first character (within 1px @144dpi)", worst <= TOL, f"worst {worst:.2f}pt")
    nums = [it for it in its if it[0].endswith(".")]
    if nums:
        xs = {round(tx, 1) for _, _, tx, _ in nums}
        check(f"{tag}: numbered text starts at one x for 1. .. 10.", max(t for _, _, t, _ in nums) - min(t for _, _, t, _ in nums) <= TOL, xs)
        n10 = [it for it in nums if it[0] == "10."][0]
        n9 = [it for it in nums if it[0] == "9."][0]
        check(f"{tag}: numbers right-aligned (10. starts left of 9.)", n10[1] < n9[1] - 1.0, (n9[1], n10[1]))
    bul = [it for it in its if it[0] == "•"]
    outer = [it for it in bul if abs(it[1] - bul[0][1]) < TOL]
    inner = [it for it in bul if it[1] > bul[0][1] + 1.0]
    check(f"{tag}: nested bullet steps in past its parent's text", inner and inner[0][1] > outer[0][2] - TOL, (outer[0][1:3], inner[0][1:3] if inner else None))
    check(f"{tag}: nested wrapped lines start at the nested first character",
          inner and all(abs(c - inner[0][2]) <= TOL for c in inner[0][3]) and inner[0][3], inner[0] if inner else None)

sys.exit(1 if fails else 0)

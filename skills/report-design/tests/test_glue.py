#!/usr/bin/env python3
"""Synthetic page-flow checks for heading + description + figure gluing: run `python3 tests/test_glue.py`.

All content is made up. Covers (1) a heading, its paragraph and a figure stay on one page, (2) a block that
nearly fills (or exceeds) a page is not glued, so it creates neither a blank/orphan page nor an extra page.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
fails = []


def build(md_text, layout):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(md_text, encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout],
                       capture_output=True, text=True)  # no --allow-blank-pages: an orphan page fails the build
    if r.returncode:
        return None, r.stderr[-300:]
    out = subprocess.run(["pdftotext", "-layout", str(d / "o.pdf"), "-"], capture_output=True, text=True).stdout
    return out.split("\f")[:-1], ""


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def doc(filler, body):
    paras = "\n\n".join("앞 장 본문 문단입니다. " * 6 for _ in range(filler))
    return f"---\ntitle: 가상 문서\n---\n\n## 앞 장\n\n{paras}\n\n## 큰 블록\n\n블록 앞 설명 문단입니다.\n\n{body}\n\n## 다음 장\n\n다음 문단입니다.\n"


def table(n):
    rows = "\n".join(f"| 항목 {i} | 가상 설명 문장 {i} | 값 |" for i in range(n))
    return f"| 이름 | 설명 | 값 |\n|---|---|---|\n{rows}"


def bars(n):
    return "```diagram bar\neyebrow: 가상\n" + "\n".join(f"- 가상 항목 {i} | {10 + i * 3}" for i in range(n)) + "\n```"


# 1) a tall table (about a landscape page) after a heading + paragraph: builds, no extra page, no sparse page
for n in (23, 25, 27):  # 2.5pt cell padding since v0.11.0 (17, 19, 21 rows at 5pt)
    pages, err = build(doc(0, table(n)), "landscape")
    check(f"tall table ({n} rows), landscape builds", pages is not None, err)
    if pages:
        check(f"tall table ({n} rows), landscape needs 2 pages", len(pages) == 2, f"{len(pages)} pages")
        check(f"tall table ({n} rows), no sparse page", all(len(p.strip()) > 120 for p in pages), [len(p.strip()) for p in pages])

# 2) heading, description and figure end up on the same page wherever the figure falls
for layout in ("landscape", "document"):
    for filler in range(0, 14, 2):
        pages, err = build(doc(filler, bars(12)), layout)
        if pages is None:
            check(f"figure flow {layout} filler {filler} builds", False, err)
            continue
        h = [i for i, p in enumerate(pages) if "블록 앞 설명 문단" in p]
        f = [i for i, p in enumerate(pages) if "가상 항목 11" in p]
        check(f"description and figure share a page ({layout}, filler {filler})", h == f and len(h) == 1, f"{h} vs {f}")

# 3) the landscape sample keeps its heading with its process figure on page 1 (header subtitle present)
sample = (SK / "examples" / "sample-landscape-diagrams.md").read_text(encoding="utf-8")
pages, err = build(sample, "landscape")
check("landscape sample builds", pages is not None, err)
if pages:
    check("sample page 1 holds heading, description and process figure",
          "1. 주문 처리 흐름" in pages[0] and "PROCESS" in pages[0] and "수령" in pages[0])

# 4) a table that ends on a full page, followed by a small table and an explicit page break, must not leave a blank page
def two_tables(n, m, filler):
    paras = "\n\n".join("앞 장 본문 문단입니다. " * 8 for _ in range(filler))
    return (f"---\ntitle: 가상\n---\n\n## 앞 장\n\n{paras}\n\n### 표 절\n\n**입력**: 가상 설명 줄\n\n{table(n)}\n\n"
            f"#### 작은 표\n\n{table(m)}\n\n<!-- pagebreak -->\n\n## 다음 장\n\n다음 문단입니다.\n")


for n, m, filler in ((14, 3, 3), (14, 3, 5), (15, 2, 2), (15, 2, 4)):
    pages, err = build(two_tables(n, m, filler), "landscape")
    check(f"full-page table + pagebreak, no blank page ({n},{m},{filler})", pages is not None, err)
sys.exit(1 if fails else 0)

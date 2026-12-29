#!/usr/bin/env python3
"""Markdown footnotes: run `python3 tests/test_footnotes.py`. All texts are made up.

Markers become superscripts, definitions are a small list in place (one line each, indented lines joined), code and
formulas are untouched, a missing or unused definition is only warned, and every layout renders.
"""
import contextlib
import io
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))

from pypdf import PdfReader  # noqa: E402
from reportlab.platypus import Paragraph  # noqa: E402

import render_md as rm  # noqa: E402

fails = []
seen = []  # every Paragraph built by the last render
_init = Paragraph.__init__


def _record(self, *a, **kw):
    _init(self, *a, **kw)
    seen.append(self)


Paragraph.__init__ = _record


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def render(md, layout="document"):
    """-> (error or "", stderr, PDF text, paragraphs as (plain text, superscript texts, font size))."""
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(md, encoding="utf-8")
    seen.clear()
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rm.render_markdown_pdf(d / "t.md", layout, "editorial", d / "o.pdf", Path.home() / "Library" / "Fonts")
    except Exception as exc:  # reported by the checks
        return f"{type(exc).__name__}: {exc}", err.getvalue(), "", []
    text = "\n".join(p.extract_text() or "" for p in PdfReader(str(d / "o.pdf")).pages)
    paras = []
    for p in seen:
        frags = getattr(p, "frags", None) or []
        paras.append(("".join(getattr(f, "text", "") for f in frags),
                      [f.text for f in frags if getattr(f, "rise", 0) > 0 and getattr(f, "text", "")], p.style.fontSize))
    return "", err.getvalue(), text, paras


def para(paras, starts):
    return next((p for p in paras if p[0].startswith(starts)), ("", [], 0.0))


FM = "---\ntitle: 가상 각주 문서\n---\n\n"
REPRO = "본문입니다.[^1] 둘째입니다.[^2]\n\n[^1]: 첫째 출처입니다.\n[^2]: 둘째 출처입니다.\n"
SLIDE = "## 가상 슬라이드\n\n"

# the report: two definitions without a blank line between them, in every layout
for layout in ("document", "landscape", "academic", "slide"):
    head = SLIDE if layout == "slide" else "## 절\n\n"
    error, err, text, paras = render(FM + head + REPRO if layout != "slide" else head + REPRO, layout)
    check(f"{layout}: renders", not error, error)
    check(f"{layout}: no literal marker or definition syntax", not error and "[^" not in text, text[:200])
    body = para(paras, "본문입니다")
    check(f"{layout}: markers are superscripts", body[1] == ["1", "2"], body)
    one, two = para(paras, "1. 첫째"), para(paras, "2. 둘째")
    check(f"{layout}: each definition is its own line", one[0] == "1. 첫째 출처입니다." and two[0] == "2. 둘째 출처입니다.",
          (one, two))
    check(f"{layout}: definitions are smaller than the body", 0 < one[2] < body[2], (one[2], body[2]))

# definitions directly under a paragraph, an indented continuation line, a definition containing '|' under a table
error, err, text, paras = render(FM + "## 절\n\n바로 앞 문단.[^a]\n[^a]: 이어지는\n    들여쓴 줄\n\n다음 문단.\n\n"
                                 "| 이름 | 값 |\n|---|---|\n| 가 | 1 |\n[^b]: 표 | 바로 뒤\n\n뒤 문단.[^b]\n")
check("definition right under a paragraph ends the paragraph", not error and para(paras, "바로 앞")[0] == "바로 앞 문단.a",
      para(paras, "바로 앞"))
check("indented line joins its definition", para(paras, "a. ")[0] == "a. 이어지는 들여쓴 줄", para(paras, "a. "))
check("the text after a definition is a new paragraph", para(paras, "다음 문단")[0] == "다음 문단.", para(paras, "다음 문단"))
check("a definition with '|' is not a table row", para(paras, "b. ")[0] == "b. 표 | 바로 뒤", para(paras, "b. "))

# code, inline code, formulas
error, err, text, paras = render(FM + "## 절\n\n코드 `x[^1]` 와 표시[^1]\n\n```\nfence[^1]\n[^2]: in fence\n```\n\n"
                                 "$$\nx^{2} + 1\n$$\n\n[^1]: 정의\n")
check("math document renders", not error, error)
check("inline code keeps its marker", "x[^1]" in text, text)
check("code fence keeps marker and definition", "fence[^1]" in text and "[^2]: in fence" in text, text)
check("the marker outside code is a superscript", para(paras, "코드 ")[1] == ["1"], para(paras, "코드 "))

# missing, unused, repeated: nothing dropped, only warnings
error, err, text, paras = render(FM + "## 절\n\n없는 것[^none] 과 있는 것[^d]\n\n[^d]: 처음\n[^d]: 다시\n[^u]: 안 쓰임\n")
check("warnings do not stop the render", not error, error)
check("a marker without definition stays as written", "[^none]" in text, text)
check("unused and repeated definitions are all listed", all(s in text for s in ("처음", "다시", "안 쓰임")), text)
for label, phrase in (("none", "has no definition"), ("u", "has no rendered marker"), ("d", "defined more than once")):
    lines = [ln for ln in err.splitlines() if f"[^{label}]" in ln and phrase in ln]
    check(f"one warning: [^{label}] {phrase}", len(lines) == 1, err)

# table cell, list, quote, heading, title, columns cell, link-like text
error, err, text, paras = render(
    "---\ntitle: 제목[^1]\n---\n\n## 절[^1]\n\n| 항목[^1] | 값 |\n|---|---|\n| 가상[^1] | 2 |\n\n- 목록[^1]\n\n> 인용[^1]\n\n"
    "```columns 2\n왼쪽[^c]\n\n[^c]: 셀 정의\n|||\n오른쪽[^1]\n```\n\n본문[^1](참고)\n\n> [^q]: 인용 안 정의\n\n[^1]: 정의\n")
check("mixed places render", not error, error)
for start in ("제목", "절", "항목", "가상", "• 목록", "인용1", "왼쪽", "오른쪽", "본문"):
    got = para(paras, start)
    check(f"superscript in {start!r}", got[1] == (["c"] if start == "왼쪽" else ["1"]), got)
check("a definition inside a columns cell is listed", para(paras, "c. ")[0] == "c. 셀 정의", para(paras, "c. "))
check("marker followed by parentheses is not a link", para(paras, "본문")[0] == "본문1(참고)", para(paras, "본문"))
check("a definition inside a quote stays as written", "[^q]: 인용 안 정의" in text, text)
check("title and running footer carry no marker syntax", "[^1]" not in text, text)

# a long named label in a narrow cell still renders
label = "a-very-long-named-footnote-label-2025"
error, err, text, paras = render(FM + f"## 절\n\n```columns 4\n가[^{label}]\n\n[^{label}]: " + "긴 정의 문장이 이어진다. " * 4
                                 + "\n|||\n나\n|||\n다\n|||\n라\n```\n")
check("long label in a quarter-width cell renders", not error and "[^" not in text, error or text)

# nothing leaks into the next render
error, err, text, paras = render(FM + "## 절\n\n표시만[^1] 있는 문서.\n")
check("the next render knows no earlier definition", not error and "[^1]" in text, (error, text))

sys.exit(1 if fails else 0)

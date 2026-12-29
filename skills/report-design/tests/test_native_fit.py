#!/usr/bin/env python3
"""Native diagram ratio fit (v0.9.11).

Run: `.venv/bin/python tests/test_native_fit.py`.
- one ratio helper (ratio_fit.RatioFit) for SVG and native diagrams; SvgOverflow is a FitOverflow
- a native diagram that makes its 16:9 slide overflow is drawn smaller itself (laid out wider, drawn at available /
  needed); the slide body, its text cards, is not shrunk any more
- a diagram that fits is untouched (draw scale 1.0, text scale 1.0)
- a text overflow (bar labels in a narrow A4 cell) is laid out again at a smaller text instead of an error; label=NN%
  multiplies it and the 4.0pt floor holds
- a tree in a 16:9 third cell no longer crashes (it used to be shrunk with the slide to 0%)
- a diagram that cannot fit even at the 4.0pt floor is an error naming the floor and the alternatives
- A4: a diagram taller than the page (LayoutError before) is drawn at the ratio that fits it
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import diagram_components as dc  # noqa: E402
import ratio_fit  # noqa: E402
import render_md as rm  # noqa: E402
import svg_diagrams  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


FM = "---\ntitle: 가상 프로브\n---\n\n"
STEPS = """```diagram steps{opt}
eyebrow: HANDOFF · 가상 흐름
- 01 · UPSTREAM | 목적·맥락·형식 | 누가·언제·어떤 상황에서 사용하는지 먼저 정의 *
- 02 · DOWNSTREAM | 출력 → 다음 입력 | 연결 없는 국소 자동화는 전체 병목을 해소하지 못함
- 03 · ASSET | 재사용 산출물 | 나중에 검색해 찾을 수 있다
foundation: 최소 공통 레이어 | 표준 저장 경로·스키마와 반복 공용 모듈
```
"""
BAR = """```diagram bar{opt}
eyebrow: CHANGE · 가상 영업이익 증감
unit: 억
- 클라우드 | 310
- 구독 서비스 | 180
- 교육 | 25
- 컨설팅 | -60
- 하드웨어 | -240 *
```
"""
TREE = "```diagram tree\neyebrow: TREE · 가상 분류\n- 가상 서비스 | 전체 분류\n" + "".join(
    f"  - 분야 {i} | 가상 {i}\n" + "".join(f"    - 항목 {i}-{k}\n" for k in range(1, 4)) for i in range(1, 6)) + "```\n"


def third(fence, slide=True):
    head = "---\n\n## 가상 슬라이드\n\n" if slide else "## 1. 가상 절\n\n"
    return FM + head + "```columns 3\n- 왼쪽 설명\n|||\n- 가운데\n|||\n" + fence + "```\n"


def render(md, layout):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(md, encoding="utf-8")
    r = subprocess.run([str(SK / ".venv/bin/python"), str(SK / "scripts/render_md.py"), "-i", str(d / "t.md"), "-o",
                        str(d / "o.pdf"), "--layout", layout, "--allow-blank-pages"], capture_output=True, text=True)
    return r.returncode, r.stderr


# 1. one helper
check("SvgOverflow is a ratio_fit.FitOverflow (one overflow type for SVG and native)",
      issubclass(svg_diagrams.SvgOverflow, ratio_fit.FitOverflow))
check("SVG passes = native passes = 3", rm.SVG_FIT_PASSES == ratio_fit.FIT_PASSES == 3)
f = ratio_fit.RatioFit()
f.overflow(0.8, ("h", 100.0, 80.0))
check("RatioFit: first step is the ratio (x0.998 margin)", abs(f.scale - 0.8 * 0.998) < 1e-9, f.scale)
f.overflow(0.95, ("h", 90.0, 80.0))  # same measure again: 100pt at 100%, 90pt at 79.8% -> line through both
s1 = 0.8 * 0.998
want = s1 + (80.0 - 90.0) / ((100.0 - 90.0) / (1.0 - s1))
check("RatioFit: the same measure again uses the line through both measurements", abs(f.scale - want * 0.998) < 1e-6,
      (f.scale, want))
check("RatioFit: stops after 3 passes", f.overflow(0.9, ("h", 85.0, 80.0)) and not f.overflow(0.9, ("h", 82.0, 80.0)))

# 2. 16:9 third cell: the diagram is drawn smaller, the slide is not shrunk
rc, err = render(third(STEPS.format(opt="")), "slide")
m = re.search(r"diagram\(steps\): drawn at (\d+)%", err)
check("16:9 third-cell steps renders", rc == 0, err[-300:])
check("16:9 third-cell steps: the diagram is drawn smaller (laid out wider)", m is not None and 50 <= int(m.group(1)) < 100, err)
check("16:9 third-cell steps: no whole-slide shrink any more", "scaled to" not in err, err)
rc, err = render(third(TREE), "slide")
check("16:9 third-cell tree no longer crashes (blPara)", rc == 0 and "blPara" not in err, err[-300:])
check("16:9 third-cell tree: no whole-slide shrink", "scaled to" not in err, err)

# 3. a fitting diagram is untouched
rc, err = render(FM + "---\n\n## 가상 슬라이드\n\n" + STEPS.format(opt=""), "slide")
check("full-width steps that fits: no fit note, no shrink", rc == 0 and "v0.9.11" not in err and "scaled to" not in err, err)

# 4. width: bar labels in a narrow A4 cell are laid out at a smaller text
rc, err = render(third(BAR.format(opt=""), slide=False), "document")
m = re.search(r"diagram\(bar\): text fitted to (\d+)%", err)
check("A4 third-cell bar renders (was: labels leave too little room)", rc == 0, err[-300:])
check("A4 third-cell bar: text fitted below 100%", m is not None and int(m.group(1)) < 100, err)
rc, err = render(third(BAR.format(opt=" label=80%"), slide=False), "document")
m2 = re.search(r"diagram\(bar\): text fitted to (\d+)%", err)
check("label=80% x fit: still renders, fitted less (the label already shrank the text)",
      rc == 0 and (m2 is None or int(m2.group(1)) >= int(m.group(1))), err[-300:])

# 5. the 4.0pt floor: label x fit x drawing never below it; past it an error
from ttl_loader import load_design_system  # noqa: E402

TOK = load_design_system("slide", "editorial")[0]
rm.register_fonts(TOK, Path.home() / "Library" / "Fonts")
data = rm.parse_diagram_block("steps", STEPS.format(opt="").split("\n", 1)[1].rsplit("```", 1)[0], "slide", 0.8)
fl = dc.DiagramFlowable(data, TOK, presentation=True)
fl.wrap(300.0, 2000.0)
fl.fit_h = fl.nat_h * 0.3
fl.wrap(300.0, 2000.0)
smallest = min(st.fontSize for st in fl._text_styles()) * fl.draw_scale
check("label=80% x drawing scale: the smallest drawn text stays >= 4.0pt", smallest >= 4.0 - 1e-6, smallest)
check("a height the floor cannot reach is flagged (at_floor)", fl.at_floor and fl.nat_h > fl.fit_h, (fl.nat_h, fl.fit_h))
d = Path(tempfile.mkdtemp())
(d / "t.md").write_text(third(STEPS.format(opt="")), encoding="utf-8")
code = ("import sys; sys.path.insert(0, %r); import diagram_components as dc; dc.LABEL_MIN_PT = 9.5; "
        "import render_md as rm; sys.argv = ['r', '-i', %r, '-o', %r, '--layout', 'slide', '--allow-blank-pages']; rm.main()"
        % (str(SK / "scripts"), str(d / "t.md"), str(d / "o.pdf")))  # every text at the floor: the diagram cannot shrink
msg = subprocess.run([str(SK / ".venv/bin/python"), "-c", code], capture_output=True, text=True, cwd=str(SK)).stderr
check("a diagram that does not fit even at the floor is an error naming the floor and the alternatives",
      "text floor" in msg and "wider cell" in msg, msg[-400:])

# 6. A4: taller than the page -> drawn at the ratio that fits (was LayoutError)
PHASES = """```diagram steps
eyebrow: STAGE PROGRESSION · 가상 운영 체계의 4단계 전개
- PHASE 01 | 규약 정의 | 입출력 스키마 분리 | 고정 규칙 + 외부 맥락
- PHASE 02 | 구간 연결 | 선행 → 후행 핸드오프 | 부서 간 이음새 정리
- PHASE 03 | 품질 통제 | 검증 게이트 · 판정 | 자동 점검 + 사람 승인 *
- PHASE 04 | 공용 자산화 | 최소 표준 · 자율 조합 | 공유 → 승격 → 재사용
```
"""
rc, err = render(third(PHASES, slide=False), "document")
check("A4 third-cell steps renders (was LayoutError, too large)", rc == 0, err[-300:])
check("A4 third-cell steps: the cards give up padding and gap, so it fits without being drawn smaller", "drawn at" not in err, err)
TALL = "```diagram steps\neyebrow: LONG · 가상 장문 단계\n" + "".join(
    f"- 0{i} | 가상 단계 {i} | " + "가상 설명 문장을 길게 적어 카드를 높게 만든다 " * 3 + "| items: "
    + "; ".join(["가상 점검 항목을 길게 적는다"] * 3) + "\n"
    for i in range(1, 5)) + "```\n"
rc, err = render(third(TALL, slide=False), "document")
m = re.search(r"diagram\(steps\): drawn at (\d+)%", err)
check("A4 third-cell steps far taller than a page renders", rc == 0, err[-300:])
check("A4 third-cell steps far taller than a page: drawn smaller to fit", m is not None and int(m.group(1)) < 90, err[-300:])

sys.exit(1 if fails else 0)

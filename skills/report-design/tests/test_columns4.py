#!/usr/bin/env python3
"""`columns 4` (v0.9.11): parse range, cell-count check, 16:9 render with mixed figures and text cards,
A4 narrow-cell errors that name the cell width, and the narrow-cell loop fix. `python3 tests/test_columns4.py`
(all data is fictional)."""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
sys.path.insert(0, str(SK / "scripts"))
import render_md as rm  # noqa: E402
import svg_diagrams as sd  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  -> {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def fence(n, cells, rest=""):
    return f"`````columns {n}{rest}\n" + "\n|||\n".join(cells) + "\n`````\n"


def parse(md, mode="slide"):
    return [b for b in rm.parse_markdown(md, mode)[1] if b.get("kind") == "columns"]


def parse_err(md, needle, name):
    try:
        parse(md)
    except ValueError as exc:
        check(name, needle in str(exc), str(exc))
        return
    check(name, False, "no error")


TEXT = ["### 가\n\n- 가상 하나", "### 나\n\n- 가상 둘", "### 다\n\n- 가상 셋", "### 라\n\n- 가상 넷"]

# ---- parsing -----------------------------------------------------------------------------
b = parse(fence(4, TEXT))
check("columns 4 parses as a columns block (was a code block)", len(b) == 1 and b[0]["ncols"] == 4 and len(b[0]["cells"]) == 4)
b2 = parse(fence(2, TEXT[:2])) + parse(fence(3, TEXT[:3]))
check("columns 2 and 3 still parse", [x["ncols"] for x in b2] == [2, 3])
check("4 grid spans and ratios", rm._parse_column_options(" 2/2/3/3", 4)[0] == ("spans", [2, 2, 3, 3])
      and rm._parse_column_options(" 1:1:1:2", 4)[0] == ("ratio", [1.0, 1.0, 1.0, 2.0]))
for tok, want in ((" 3/3/4", "example: 2/2/3/3"), (" 1:2", "example: 1:1:1:2")):
    try:
        rm._parse_column_options(tok, 4)
        check(f"4-cell count error example for '{tok.strip()}'", False, "no error")
    except ValueError as exc:
        check(f"4-cell count error example for '{tok.strip()}'", want in str(exc), str(exc))
check("bare=4 accepted for 4 cells", rm._parse_column_options(" bare=4", 4)[1] == {4})
parse_err(fence(5, TEXT + ["### 마"]), "use 2-4 cells", "columns 5 is an error naming the range")
parse_err(fence(1, TEXT[:1]), "use 2-4 cells", "columns 1 is an error naming the range")
parse_err(fence(4, TEXT[:3]), "found 3 cells", "columns 4 with 3 cells is an error (was a short row)")
parse_err(fence(3, TEXT), "found 4 cells", "columns 3 with 4 cells is an error (the 4th was dropped)")
parse_err(fence(4, TEXT[:3]), "use columns 3", "mismatch message suggests the matching count")

# ---- 16:9 render: 4 figure types + text cards --------------------------------------------
FIG = {
    "bar": "eyebrow: 가상 막대\nunit: 억\n- 가 | 12 *\n- 나 | 9\n- 다 | 5",
    "line": "eyebrow: 가상 선\nseries: 클라우드 | 교육\nunit: %\n- Q1 | 8 | -1\n- Q2 | 10 | 0\n- Q3 | 12 | 1 *\n- Q4 | 11 | 2",
    "timeline": "eyebrow: 가상 일정\n- Q1 | 정의 | 범위\n- Q2 | 시험 | 내부 *\n- Q3 | 공개 | 고객",
    "gantt": "eyebrow: 가상 계획\ncolumns: 1주 | 2주 | 3주\n- 설계 | 1\n- 개발 | 2-3 *",
}
figs = [f"````diagram {k}\n{v}\n````" for k, v in FIG.items()]
HEAD = "---\ntitle: 가상 4칼럼\nsubtitle: 가상 데이터\n---\n\n---\n\n"


def render(md, layout, png=False):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(md, encoding="utf-8")
    cmd = [PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout]
    if png:
        cmd += ["--export-png-dir", str(d / "png")]
    t = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        r = subprocess.CompletedProcess(cmd, -9, "", "TIMEOUT")
    return r, d, time.time() - t


md = HEAD + "## 그림 넷\n\n" + fence(4, figs) + "\n---\n\n## 글 셋과 그림 하나\n\n" + fence(4, TEXT[:3] + [figs[0]])
r, d, _ = render(md, "slide", png=True)
check("16:9 four figures + text cards render", r.returncode == 0, r.stderr[-400:])
pngs = sorted((d / "png").glob("*.png")) if r.returncode == 0 else []
check("16:9 renders cover + 2 slides (no spill)", len(pngs) == 3, str(len(pngs)))

r4, _, _ = render(HEAD + "## 폭\n\n" + fence(4, TEXT, " 2/2/3/3"), "slide")
check("16:9 grid spans 2/2/3/3 render", r4.returncode == 0, r4.stderr[-300:])
r5, _, _ = render(HEAD + "## 비\n\n" + fence(4, TEXT, " 1:1:1:2 bare=all"), "slide")
check("16:9 ratio 1:1:1:2 bare=all renders", r5.returncode == 0, r5.stderr[-300:])

# ---- A4: 4 cells are narrow (about 113pt); text cards fit, wide figures give a cell-width error ----
ra, _, _ = render("---\ntitle: 가상\n---\n\n## 글\n\n" + fence(4, TEXT), "document")
check("A4 four text cards render", ra.returncode == 0, ra.stderr[-300:])
rb, _, _ = render("---\ntitle: 가상\n---\n\n## 그림\n\n" + fence(4, figs), "document")
msg = rb.stderr.strip().splitlines()[-1] if rb.stderr.strip() else ""
check("A4 line chart in a 4th of the width fails, naming the cell width", rb.returncode != 0 and "113pt" in msg and "wider cell" in msg, msg)

# ---- narrow process cell: an error in seconds, not a hang (v0.9.11 loop fix) --------------
PROC = ("lanes: A=가상 고객 | B=가상 운영 | C=가상 재무\nsteps: 주문 | 확인 | 배정 | 포장 | 결제 | 종료\n"
        "- A | 1 | 가상 주문 접수 | 장바구니→주문 | 가상 쇼핑몰\n- B | 2 | 가상 주문 확인 | 주문→승인 | 가상 데스크\n"
        "- B | 3 | 가상 재고 배정 | 승인→피킹표 | 가상 재고 *\n- B | 4 | 가상 포장 | 피킹→출고 | 가상 포장대\n"
        "- C | 5 | 가상 결제 확인 | 출고→청구 | 가상 결제\n- A | 6 | 가상 수령 | 청구→종료 | 가상 앱\n"
        "- A,1 > B,2\n- B,2 > B,3\n- B,3 > B,4\n- B,4 > C,5\n- C,5 > A,6")
rp, _, dt = render("---\ntitle: 가상\n---\n\n## 좁은 칸\n\n" + fence(4, [f"````diagram process\n{PROC}\n````"] + TEXT[:3]), "document")
check("narrow process cell ends quickly", dt < 60, f"{dt:.0f}s")
check("narrow process cell error names its width", rp.returncode != 0 and "wider cell" in rp.stderr, rp.stderr[-300:])
# a negative text width (box narrower than its padding) used to loop forever on the empty remainder
try:
    probe = subprocess.run([PY, "-c", f"import sys; sys.path.insert(0, {str(SK / 'scripts')!r}); import svg_diagrams as sd; "
                            "print(len(sd._cut_long_word('가상글', 8.0, -4.0)))"], capture_output=True, text=True, timeout=20)
    ok = probe.returncode == 0 and probe.stdout.strip() == "3"
except subprocess.TimeoutExpired:
    ok = False
check("_cut_long_word ends at a negative width", ok)

FUN = "eyebrow: 가상 퍼널\n- 방문 | 10,000\n- 관심 | 3,200\n- 가입 | 900 *"
rf, _, _ = render(HEAD + "## 퍼널\n\n" + fence(4, [f"````diagram funnel\n{FUN}\n````"] + TEXT[:3]), "slide")
check("narrow funnel band error names the drawing width", rf.returncode != 0 and "pt drawing width; use a wider cell" in rf.stderr, rf.stderr[-300:])

print(f"\n{'ALL PASS' if not fails else f'{len(fails)} FAIL'}")
sys.exit(1 if fails else 0)

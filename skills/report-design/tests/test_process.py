#!/usr/bin/env python3
"""Error-input and layout checks for `diagram process`: run `python3 tests/test_process.py`."""
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
fails = []

OK = """lanes: A=고객 | B=운영 | C=재무
steps: 주문 | 확인 | 배정 | 종료
data: DB=기록 | LS=목록
kinds: gate=검수 @blue
- A | 1 | 주문 접수 | 설명 | 도구 | out:DB
- B | 2 | 주문 확인 | 설명 | 도구 | in:DB out:LS ~gate
- B | 3 | 재고 배정 | 설명 | 도구 | in:LS *
- C | 4 | 정산 | 설명 | 도구 | in:LS
- A,1 > B,2
- B,2 > B,3
- B,3 > C,4
"""


def render(block, layout="document"):
    d = Path(tempfile.mkdtemp())
    md = d / "t.md"
    head = "## h\n\n" if layout == "slide" else "---\ntitle: t\n---\n\n---\n\n## h\n\n"  # slides: no cover/--- (it would add a blank first slide)
    md.write_text(head + "```diagram process\n" + block + "```\n", encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(md), "-o", str(d / "o.pdf"), "--layout", layout],
                       capture_output=True, text=True)
    return r.returncode, r.stderr


def expect_ok(name, block, layout="document"):
    rc, err = render(block, layout)
    print(("PASS " if rc == 0 else "FAIL ") + name + ("" if rc == 0 else "  -> " + err[-200:]))
    if rc != 0:
        fails.append(name)


def expect_err(name, block, needle, layout="document"):
    rc, err = render(block, layout)
    ok = rc != 0 and "diagram(process)" in err and needle in err
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + err[-250:]))
    if not ok:
        fails.append(name)


expect_ok("valid block, A4", OK)
expect_ok("valid block, 16:9", OK, "slide")
expect_err("unknown lane", OK.replace("- C | 4 |", "- Z | 4 |"), "unknown lane 'Z'")
expect_err("undeclared data code", OK.replace("out:DB", "out:XX", 1), "data code 'XX' is not declared")
expect_err("undefined ~kind", OK.replace("~gate", "~nope"), "kind '~nope' is not defined")
expect_err("step out of range", OK.replace("- C | 4 |", "- C | 9 |"), "outside 1-4")
expect_err("two nodes in one cell", OK.replace("- C | 4 |", "- B | 3 |"), "already holds a node")
expect_err("arrow to an earlier step", OK + "- B,3 > A,1\n", "later step")
expect_ok("arrow that would cross a node is routed around it (was an error before v0.8.8)", OK.replace("- B,2 > B,3\n", "- B,2 > C,4\n"))
expect_err("two focal nodes", OK.replace("- C | 4 | 정산 | 설명 | 도구 | in:LS", "- C | 4 | 정산 | 설명 | 도구 | in:LS *"), "only one node")
expect_err("lane over A4 limit (6)", OK.replace("lanes: A=고객 | B=운영 | C=재무", "lanes: A=고 | B=운 | C=재 | D=가 | E=나 | F=다"), "6 lanes; A4 allows 2-5")
L4 = OK.replace("lanes: A=고객 | B=운영 | C=재무", "lanes: A=고객 | B=운영 | C=재무 | D=가나")
expect_ok("4 lanes, 16:9 (v0.9.2)", L4, "slide")
expect_err("lane over 16:9 limit (5)", OK.replace("lanes: A=고객 | B=운영 | C=재무", "lanes: A=고객 | B=운영 | C=재무 | D=가나 | E=다라"), "5 lanes; 16:9 allows 2-4", "slide")
expect_err("steps over 16:9 limit (9)", OK.replace("steps: 주문 | 확인 | 배정 | 종료", "steps: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9"), "9 steps; 16:9 allows 3-8", "slide")
expect_err("title does not fit its node", OK.replace("주문 접수", "아주아주아주 긴 노드 제목입니다 정말로 아주아주 길어서 넘칩니다"), "does not fit its box")
expect_err("unknown arrow style", OK.replace("- A,1 > B,2", "- A,1 > B,2 | bold"), "arrow style must be")
S8 = "steps: 주문 | 확인 | 배정 | 종료"
expect_ok("valid block, A4 landscape", OK, "landscape")
expect_ok("8 steps, A4 landscape", OK.replace(S8, "steps: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8"), "landscape")
expect_err("7 steps still over A4 portrait limit", OK.replace(S8, "steps: 1 | 2 | 3 | 4 | 5 | 6 | 7"), "7 steps; A4 allows 3-6")
expect_ok("10 steps, A4 landscape", OK.replace(S8, "steps: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10"), "landscape")
expect_err("steps over A4 landscape limit (11)", OK.replace(S8, "steps: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11"), "11 steps; A4 landscape allows 3-10", "landscape")
expect_err("lanes over A4 landscape limit (5)", OK.replace("lanes: A=고객 | B=운영 | C=재무", "lanes: A=고 | B=운 | C=재 | D=가 | E=나"), "5 lanes; A4 landscape allows 2-4", "landscape")
sys.exit(1 if fails else 0)

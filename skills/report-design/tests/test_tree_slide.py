#!/usr/bin/env python3
"""`diagram tree` limits per layout (16:9 allows 5 second-level / 3 third-level nodes since v0.9.2): `python3 tests/test_tree_slide.py`."""
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
fails = []


def tree(n_l1, n_l2):
    out = "eyebrow: 가상 분류\n- 가상 서비스 | 최상위\n"
    for i in range(n_l1):
        out += f"  - 분류 {i + 1} | 설명 {i + 1}\n"
        out += "".join(f"    - 항목 {i + 1}-{j + 1}\n" for j in range(n_l2))
    return out


def render(block, layout):
    d = Path(tempfile.mkdtemp())
    head = "## h\n\n" if layout == "slide" else "---\ntitle: t\n---\n\n---\n\n## h\n\n"
    (d / "t.md").write_text(head + "```diagram tree\n" + block + "```\n", encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout],
                       capture_output=True, text=True)
    return r.returncode, r.stderr


def expect_ok(name, block, layout):
    rc, err = render(block, layout)
    print(("PASS " if rc == 0 else "FAIL ") + name + ("" if rc == 0 else "  -> " + err[-200:]))
    if rc != 0:
        fails.append(name)


def expect_err(name, block, layout, needle):
    rc, err = render(block, layout)
    ok = rc != 0 and "diagram(tree)" in err and needle in err
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + err[-250:]))
    if not ok:
        fails.append(name)


expect_ok("slide 4 x 2 (old maximum)", tree(4, 2), "slide")
expect_ok("slide 5 x 3 (v0.9.2 maximum)", tree(5, 3), "slide")
expect_ok("slide 2 x 1 (minimums kept)", tree(2, 1), "slide")
# v0.9.8: the second-level count follows the width (full 16:9 width 8, half cell 5; see test_tree_width.py)
expect_ok("slide full width 8 second-level nodes (v0.9.8)", tree(8, 1), "slide")
expect_err("slide 9 second-level nodes (cap 8 without wrap=on)", tree(9, 1), "slide", "requires 2 to 8 second-level nodes (found 9)")
expect_err("slide 4 third-level nodes", tree(3, 4), "slide", "requires 1 to 3 third-level nodes (found 4)")
expect_err("slide 1 second-level node (minimum 2)", tree(1, 1), "slide", "requires 2 to 8 second-level nodes (found 1)")
# A4: 3 third-level; second-level count by width (full text width 6, v0.9.8)
expect_ok("A4 5 x 3", tree(5, 3), "document")
expect_ok("A4 full width 6 second-level nodes (v0.9.8)", tree(6, 1), "document")
expect_err("A4 full width 7 second-level nodes", tree(7, 1), "document", "holds 6")
expect_err("A4 4 third-level nodes", tree(3, 4), "document", "requires 1 to 3 third-level nodes (found 4)")
sys.exit(1 if fails else 0)

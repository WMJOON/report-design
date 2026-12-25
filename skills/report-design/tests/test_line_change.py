#!/usr/bin/env python3
"""`diagram line` labels: all / value_title / change / ~dashed (v0.11.0). All content is made up.
Run `.venv/bin/python tests/test_line_change.py`."""
import subprocess
import sys
import tempfile
from pathlib import Path

from pypdf import PdfReader

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import diagram_components as dc  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def render(block, layout="document"):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(f"# 제목\n\n```diagram line\n{block}\n```\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(SK / "scripts/render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"),
                        "--layout", layout], capture_output=True, text=True)
    text = "\n".join(p.extract_text() for p in PdfReader(str(d / "o.pdf")).pages) if (d / "o.pdf").exists() else ""
    return r, text


FULL = "value_title: 건수 (건)\nlabels: all\nchange: 증감률 (%)\n- 1월 | 112\n- 2월 | 175\n- 3월 | 140\n- 4월 | 294 ~dashed"
for layout in ("document", "landscape", "slide"):
    r, t = render(FULL, layout)
    check(f"{layout}: renders with titles", r.returncode == 0 and "건수 (건)" in t and "증감률 (%)" in t, r.stderr[-250:])
    check(f"{layout}: every value is labelled, provisional with *", all(v in t for v in ("112", "175", "140", "294*")), t)
    check(f"{layout}: change computed, 56.25 rounds half up", all(v in t for v in ("+56.3", "\u221220.0", "+110.0*")), t)

r, t = render("- 1월 | 112\n- 2월 | 175\n- 3월 | 140")
check("default: end label only, no change panel", r.returncode == 0 and "112" not in t and "140" in t and "+56" not in t, t)
d = dc.parse_extended_diagram("line", FULL)
check("~dashed parsed off the number", d["items"][-1]["values"] == [294.0] and d["items"][-1]["dashed"] is True, d["items"][-1])

for pct in ("100%", "50%"):
    r, _ = render(f"height: {pct}\n- 1월 | 1\n- 2월 | 2\n- 3월 | 3")
    check(f"height: {pct} renders", r.returncode == 0, r.stderr[-200:])

for name, block, needle in (
        ("height out of range", "height: 20%\n- 1 | 1\n- 2 | 2\n- 3 | 3", "40% to 100%"),
        ("two series + change", "series: A | B\nchange: x\n- 1 | 1 | 2\n- 2 | 2 | 3\n- 3 | 3 | 4", "one series"),
        ("two series + labels: all", "series: A | B\nlabels: all\n- 1 | 1 | 2\n- 2 | 2 | 3\n- 3 | 3 | 4", "one series"),
        ("change from zero", "change: x\n- 1 | 0\n- 2 | 2\n- 3 | 3", "positive"),
        ("~dashed in the middle", "- 1 | 1\n- 2 | 2 ~dashed\n- 3 | 3", "provisional"),
        ("unknown labels value", "labels: some\n- 1 | 1\n- 2 | 2\n- 3 | 3", "all or end")):
    r, _ = render(block)
    check(f"{name} -> clear error", r.returncode != 0 and needle in r.stderr, r.stderr[-200:])

print("\nall passed" if not fails else f"\n{len(fails)} failed")
sys.exit(1 if fails else 0)

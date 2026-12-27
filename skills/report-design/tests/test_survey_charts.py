#!/usr/bin/env python3
"""flow / dotgrid / share / upset and the evidence strip (v0.12.0). All content is made up.
Run `.venv/bin/python tests/test_survey_charts.py`."""
import subprocess
import sys
import tempfile
from pathlib import Path

from pypdf import PdfReader

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import diagram_components as dc  # noqa: E402
import survey_charts as sc  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def render(variant, block, layout="document"):
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text(f"# 제목\n\n```diagram {variant}\n{block}\n```\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(SK / "scripts/render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"),
                        "--layout", layout], capture_output=True, text=True)
    pages = PdfReader(str(d / "o.pdf")).pages if (d / "o.pdf").exists() else []
    links = [a.get_object()["/A"]["/URI"] for p in pages for a in (p.get("/Annots") or []) if "/A" in a.get_object()]
    return r, "\n".join(p.extract_text() for p in pages), links


FLOW = ("unit: 건\n- source | 가 | 700 | 400\n- source | 나 | 300 | 200\n- stage | 대상 | 600\n- drop | 다른 분야 | 400\n"
        "- stage | 집계 | 550 *\n- drop | 겹침 | 50")
UPSET = "sets: 가 | 나 | 다\n- 가 | 50\n- 나 | 30\n- 가 + 다 | 20"
GOOD = {"flow": (FLOW, ("550건", "다른 분야 400건", "겹침 50건")),
        "dotgrid": ("unit: 건\n- 신규 | 30 *\n- 나머지 | 90", ("25.0%", "점 하나 = 1건")),
        "share": ("- 신규 | 1\n- 나머지 | 2", ("33.3%", "66.7%")),
        "upset": (UPSET, ("70", "20"))}
EV = ("\nbasis: 글 120건\nasof: 2099년 1월\nsource: [가상 <보고서> & 표](https://example.org/r?a=1&b=2)\ncheck: reported\n"
      "note: 비교 불가")
for layout in ("document", "landscape", "slide", "academic"):
    for v, (block, needles) in GOOD.items():
        r, t, links = render(v, block + EV, layout)
        check(f"{layout}/{v}: renders values and evidence", r.returncode == 0 and all("".join(n.split()) in "".join(t.split()) for n in needles)
              and all(n in t for n in ("모수", "시점", "출처", "보도로 확인", "비교 불가", "<보고서> &")), r.stderr[-250:] or t)
        check(f"{layout}/{v}: source link", set(links) == {"https://example.org/r?a=1&b=2"}, links)

r, t, _ = render("flow", "- source | 가 | 60\n- source | 나 | 40\n- stage | 집계 | 90\n- drop | 겹침 | 10")
check("flow: sources without a split join in a total column", r.returncode == 0 and "전체" in t and "100" in t, r.stderr[-200:])
r, t, _ = render("flow", "- source | 가 | 100\n- stage | 집계 | 90\n- drop | 겹침 | 10")
check("flow: one source needs no total column", r.returncode == 0 and "전체" not in t, r.stderr[-200:])
r, t, _ = render("bar", "- 가 | 2\n- 나 | 1\nsource: 목록\ncheck: 직접 집계")
check("bar takes the evidence strip", r.returncode == 0 and "직접 집계" in t, r.stderr[-200:])
r, t, _ = render("bar", "- 가 | 2\n- 나 | 1")
check("no evidence keys, no strip", r.returncode == 0 and "출처" not in t)
r, t, _ = render("dotgrid", "per: 10\n- 가 | 204\n- 나 | 96")
check("dotgrid per: rounds and says so", r.returncode == 0 and "약 10개" in t, t)

for n in (10, 11, 97, 364, 2106, 3000):
    pts, p = sc.ring_points(n, 100.0)
    check(f"ring: exactly {n} points inside the circle", len(pts) == n and all(x * x + y * y <= 100.01 ** 2 for x, y in pts), len(pts))
data = dc.parse_extended_diagram("flow", FLOW)
check("flow parsed", [s["value"] for s in data["stages"]] == [600, 550] and data["stages"][1]["accent"], data)

for name, v, block, needle in (
        ("flow sum", "flow", FLOW.replace("겹침 | 50", "겹침 | 40"), "does not add up"),
        ("flow kept sum", "flow", FLOW.replace("300 | 200", "300 | 100"), "kept values add up to 500"),
        ("flow partial split", "flow", FLOW.replace("300 | 200", "300"), "every source or for none"),
        ("flow drop first", "flow", "- source | 가 | 5\n- drop | 나 | 1", "a drop follows"),
        ("flow unknown kind", "flow", "- 가 | 5 | 1", "source | "),
        ("dotgrid fraction", "dotgrid", "- 가 | 10.5\n- 나 | 9", "whole numbers"),
        ("dotgrid too many", "dotgrid", "- 가 | 9000\n- 나 | 9", "per: 10"),
        ("dotgrid part vanishes", "dotgrid", "per: 100\n- 가 | 9000\n- 나 | 9", "less than half a dot"),
        ("share zero part", "share", "- 가 | 0\n- 나 | 9", "above 0"),
        ("share negative", "share", "- 가 | -1\n- 나 | 9", "above 0"),
        ("upset unknown set", "upset", UPSET + "\n- 가 + 라 | 3", "'라' is not in sets"),
        ("upset repeated", "upset", UPSET + "\n- 다 + 가 | 3", "repeats"),
        ("upset totals", "upset", UPSET + "\ntotals: 71 | 30 | 20", "does not match"),
        ("check value", "share", "- 가 | 1\n- 나 | 9\nsource: x\ncheck: maybe", "not supported"),
        ("check without source", "share", "- 가 | 1\n- 나 | 9\ncheck: direct", "source:")):
    r, _, _ = render(v, block)
    check(f"{name} -> clear error", r.returncode != 0 and needle in r.stderr, r.stderr[-200:])

print("\nall passed" if not fails else f"\n{len(fails)} failed")
sys.exit(1 if fails else 0)

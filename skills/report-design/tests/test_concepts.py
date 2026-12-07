#!/usr/bin/env python3
"""Regression checks for visualization concepts (3-layer colour): run `python3 tests/test_concepts.py`.

Uses the skill venv python for rendering and the python3 with pyshacl for the SHACL checks (skipped when
pyshacl is missing). Exit 0 when every check passes.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
FIX = SK / "tests" / "fixtures"
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        fails.append(name)


def render(md_text, *extra, name="t.md", workdir=None):
    d = Path(workdir or tempfile.mkdtemp())
    md = d / name
    md.write_text(md_text, encoding="utf-8")
    out = d / "o.pdf"
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(md), "-o", str(out), *extra],
                       capture_output=True, text=True)
    return r.returncode, (r.stderr + r.stdout), out


BLOCK = '''---
title: t
{fm}---

## h

```diagram architecture
{kinds}- 문의 | 설명 | 1,1 ~{ref}
- 응답 | 설명 | 2,1
- 문의 > 응답 | 질문
```
'''


def doc(ref="Customer", fm="", kinds=""):
    return BLOCK.format(ref=ref, fm=fm, kinds=kinds)


def pdf_text(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


# 1. built-in concept works with no concept file
rc, err, pdf = render(doc("Customer"))
check("built-in ~Customer renders without a concept file", rc == 0 and "고객" in pdf_text(pdf), err[-200:])
# 2. undefined reference -> path error
rc, err, _ = render(doc("Nope"))
check("undefined ~Nope stops with a line path", rc != 0 and "diagram(architecture).line[" in err and "not defined" in err, err[-300:])
# 3. project TTL overrides built-in label/colour
d = Path(tempfile.mkdtemp())
(d / "ok.ttl").write_text((FIX / "ok-override-teal.ttl").read_text(encoding="utf-8"), encoding="utf-8")
rc, err, pdf = render(doc("Customer", fm="concepts: ./ok.ttl\n"), workdir=d)
check("project concept overrides the built-in one (label 의뢰인)", rc == 0 and "의뢰인" in pdf_text(pdf), err[-200:])
svg_teal = subprocess.run([PY, "-c", "import sys;sys.path.insert(0,'%s');" % (SK / "scripts") +
    "from svg_diagrams import build_svg_diagram as b;from ttl_loader import load_design_system as L,load_concepts as C;"
    "t,_=L('document','editorial');pal=dict(t['diagram_palette'],viz=t['viz_palette'],concepts=C(['%s']));" % (d / "ok.ttl") +
    "print(b('architecture','- a | x | 1,1 ~Customer\\n- b | y | 2,1',500,pal)[0])"], capture_output=True, text=True).stdout
check("override colour reaches the drawing (teal face)", "#D7F4EE" in svg_teal or "#D5F4F5" in svg_teal, svg_teal[:200])
# 4. kinds: line and project concept with the same name conflict
rc, err, _ = render(doc("Customer", fm="concepts: ./ok.ttl\n", kinds="kinds: Customer=고객 @blue\n"), workdir=d)
check("kinds: vs project concept with the same name is an error", rc != 0 and "remove one of them" in err, err[-300:])
# 5. kinds: line alone still works (old syntax)
rc, err, pdf = render(doc("a", kinds="kinds: a=고객 화행 @blue | b=AI 화행\n"))
check("kinds: line without concepts still works", rc == 0 and "고객 화행" in pdf_text(pdf), err[-200:])
# 6. bad concept files stop the render with file#Concept paths
for fx, needle in (("bad-color.ttl", "not a palette colour"), ("bad-nolabel.ttl", "no skos:prefLabel"),
                   ("bad-twocolors.ttl", "exactly one rd:semanticColor"), ("bad-cues.ttl", "rd:stripes"), ("bad-chip.ttl", "rd:chipLabel")):
    rc, err, _ = render(doc("Customer"), "--concepts", str(FIX / fx))
    check(f"{fx} stops the render ({needle})", rc != 0 and f"{fx}#Customer" in err and needle in err, err[-300:])
# 7. SHACL (Core) on fixtures
try:
    import pyshacl  # noqa: F401
    have = True
except ImportError:
    have = False
if have:
    sys.argv = ["x"]
    sys.path.insert(0, str(SK / "scripts"))
    import validate_concepts as vc
    for fx, want in ((SK / "assets/ontology/viz-concepts.ttl", 0), (SK / "examples/sample-concepts.ttl", 0),
                     (FIX / "ok-override-teal.ttl", 0), (FIX / "bad-color.ttl", 1), (FIX / "bad-nolabel.ttl", 1),
                     (FIX / "bad-twocolors.ttl", 1), (FIX / "bad-cues.ttl", 1), (FIX / "bad-chip.ttl", 1)):
        rcv = vc.main([str(fx)])
        check(f"SHACL {'accepts' if want == 0 else 'rejects'} {fx.name}", rcv == want, f"exit {rcv}")
else:
    print("SKIP SHACL checks (pyshacl not importable in this python; run with a python that has pyshacl)")
sys.exit(1 if fails else 0)

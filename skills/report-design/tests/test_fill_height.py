#!/usr/bin/env python3
"""fill=height (v0.9.11, 16:9): a figure fills the slide body / its cell height, text size kept.

Run: `.venv/bin/python tests/test_fill_height.py`.
- virtual fixtures (fixtures/fill_height/gen_fixture.py): one-row architectures (4, 5, 3 nodes), a two-row architecture,
  two figures tied with group=, schema, tree, process and matrix, at full width and in a 2-column cell
- fill=height on: every fill figure is at least 90% of its body / cell height
- the set of drawn font sizes on every page is the same as without the option (text pt unchanged)
- unknown fill values and fill on a variant without it are errors; A4 ignores it with a warning (same PDF text sizes)
- the layout default rd:diagramFillHeight is off in slide.ttl
"""
import contextlib
import io
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import pypdf  # noqa: E402
import render_md as rm  # noqa: E402
import ttl_loader  # noqa: E402
from reportlab.platypus import KeepTogether, PageBreak  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


RATIOS = []
_orig = rm._fill_slides


def _spy(story, cw, fh):
    _orig(story, cw, fh)
    slide, body, header = 0, [], None

    def flush():
        if header is None:
            return
        _, hh = header.wrap(cw, fh)
        avail = fh - hh - header.getSpaceAfter() - 2.0
        for f in body:
            for c in (f._content if isinstance(f, KeepTogether) else [f]):
                if getattr(c, "_rd_fill", None):
                    RATIOS.append((slide, "full", c.height / avail))
                elif isinstance(c, rm.DiagramFlowable) and c.fill:
                    RATIOS.append((slide, "full", c.wrap(cw, avail)[1] / avail))
                for row in getattr(c, "_rd_stacks", None) or []:
                    for st in row:
                        for ch in st.children:
                            if getattr(ch, "_rd_fill", None):
                                RATIOS.append((slide, "cell", ch.height / st.min_height))
                            elif isinstance(ch, rm.DiagramFlowable) and ch.fill:
                                RATIOS.append((slide, "cell", ch.wrap(st.width, st.min_height)[1] / st.min_height))
    for f in story:
        if isinstance(f, PageBreak):
            flush()
            slide, body, header = slide + 1, [], None
        elif isinstance(f, rm.SlideHeaderFlowable):
            header = f
        else:
            body.append(f)
    flush()


def font_sizes(pdf):
    out = []
    for p in pypdf.PdfReader(str(pdf)).pages:
        s = set()

        def v(text, cm, tm, fd, fs):
            if text.strip():
                c = tm[2] * cm[0] + tm[3] * cm[2]
                d = tm[2] * cm[1] + tm[3] * cm[3]
                s.add(round(fs * (c * c + d * d) ** 0.5, 1))
        p.extract_text(visitor_text=v)
        out.append(s)
    return out


def render(md, pdf, layout="slide"):
    RATIOS.clear()
    rm._fill_slides = _spy
    argv, err = sys.argv, io.StringIO()
    sys.argv = ["render_md.py", "-i", str(md), "-o", str(pdf), "--layout", layout, "--allow-blank-pages"]
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rm.main()
    finally:
        sys.argv = argv
        rm._fill_slides = _orig
    return list(RATIOS), font_sizes(pdf), err.getvalue()


with tempfile.TemporaryDirectory() as td:
    T = Path(td)
    subprocess.run([sys.executable, str(SK / "tests/fixtures/fill_height/gen_fixture.py"), td], check=True)

    ratios, f_fill, _ = render(T / "fill.md", T / "fill.pdf")
    _, f_off, _ = render(T / "off.md", T / "off.pdf")
    check("13 fixture slides carry a fill figure", len(ratios) == 13, ratios)
    low = [r for r in ratios if r[2] < 0.90]
    check("each fill figure is >= 90% of its body / cell height", not low, low)
    check("one-row architecture at full width reaches the body bottom", any(r[1] == "full" and r[0] == 1 and r[2] >= 0.95
                                                                          for r in ratios), ratios)
    check("fill=height keeps the same page count", len(f_fill) == len(f_off), (len(f_fill), len(f_off)))
    diff = [i + 1 for i, (a, b) in enumerate(zip(f_off, f_fill)) if a != b]
    check("drawn font-size set identical on every page (text pt unchanged)", not diff, diff)

    # A4: ignored with a warning (the first, full-width slides only: a schema in an A4 half cell is too narrow anyway)
    for name in ("fill", "off"):
        head = (T / f"{name}.md").read_text(encoding="utf-8").split("\n---\n\n## 1행 architecture 5노드")[0]
        (T / f"{name}-a4.md").write_text(head, encoding="utf-8")
    _, f_a4, err = render(T / "fill-a4.md", T / "fill-a4.pdf", "document")
    _, f_a4o, _ = render(T / "off-a4.md", T / "off-a4.pdf", "document")
    check("A4: fill=height warns and is ignored", "16:9 slides only" in err and f_a4 == f_a4o, err[:200])

    # errors
    for fence, want in (("```diagram architecture fill=width\n- a | 1,1\n```\n", "fill=width"),
                        ("```diagram steps fill=height\n- a | b\n- c | d\n```\n", "applies to")):
        md = T / "bad.md"
        md.write_text("---\ntitle: 가상\n---\n\n---\n\n## 오류\n\n" + fence, encoding="utf-8")
        try:
            render(md, T / "bad.pdf")
            check(f"error for {want}", False, "no error")
        except ValueError as e:
            check(f"error for {want}", want in str(e), e)

    # fill=off overrides; layout default off
    check("fill=off parses to False", rm._split_fill_option(" fill=off", "tree")[1] is False)
    check("no option -> layout default", rm._split_fill_option(" shadow", "tree")[1] is None)
    lay = ttl_loader.load_layout(ttl_loader.resolve_layout_path("slide"))
    check("slide.ttl rd:diagramFillHeight default is off", lay.get("fill_height") is False, lay.get("fill_height"))
    check("layout default on applies when the fence says nothing",
          rm._fill_height({"kind": "svgdiagram"}, {"fill_height": True}) is True
          and rm._fill_height({"kind": "svgdiagram", "fill": False}, {"fill_height": True}) is False)

print()
print("ALL PASS" if not fails else f"{len(fails)} FAIL")
sys.exit(1 if fails else 0)

"""svgchart (v0.10.0): common panel, theme roles, safe SVG loading, provenance, page flow, regressions."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "scripts"))
import svg_chart as sc  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402
from pypdf import PdfReader  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        fails.append(name)


tmp = Path(tempfile.mkdtemp())
(tmp / "figs").mkdir()
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 216 100" width="216" height="100">{}</svg>'
GOOD = SVG.format('<rect x="0" y="0" width="216" height="100" data-rd-role="accent-tint" fill="#FBF0EC"/>'
                  '<line x1="0" y1="50" x2="216" y2="50" data-rd-role="primary" stroke="#17365D"/>'
                  '<text x="10" y="20" font-size="8" data-rd-role="ink" fill="#000000">값 12.67%</text>')
(tmp / "figs/ok.svg").write_text(GOOD, encoding="utf-8")


def render(md, layout="academic", theme="editorial", pages=None, name="in.md"):
    src = tmp / name
    src.write_text(md, encoding="utf-8")
    out = tmp / (name + ".pdf")
    cmd = [sys.executable, str(SK / "scripts/render_md.py"), "--input", str(src), "--layout", layout, "--theme", theme,
           "--output", str(out)]
    if pages:
        cmd += ["--expect-pages", str(pages)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r, out


def chart(path="figs/ok.svg", extra="", head="svgchart label=88%", eyebrow="PLOT"):
    return f"```diagram {head}\neyebrow: {eyebrow}\npath: {path}\n{extra}caption: 설명\n```\n"


def doc(body):
    return "# 제목\n\n본문 하나.\n\n" + body + "\n본문 둘.\n"


# ── syntax / validation ───────────────────────────────────────────────────────────────────
r, pdf = render(doc(chart(extra="theme: inherit\ndata_kind: conceptual\n")), pages=1)
check("svgchart renders in academic", r.returncode == 0, r.stderr[-300:])
txt = "\n".join(p.extract_text() for p in PdfReader(str(pdf)).pages)
check("caption carries the data nature (conceptual)", "개념도 · 실측값 아님" in txt, txt[-300:])
check("text of the Plot is in the PDF", "12.67%" in txt)
raw = pdf.read_bytes()
check("vector embedding: no image XObject", b"/Subtype /Image" not in raw and b"/Subtype/Image" not in raw)

for label, md, needle in [
    ("theme must be inherit|preserve", chart(extra="theme: dark\n"), "not supported"),
    ("data_kind must be conceptual|synthetic|measured", chart(extra="data_kind: real\n"), "not supported"),
    ("measured needs source and locator", chart(extra="data_kind: measured\nsource: Guo 2017\n"), "source_locator"),
    ("path is required", "```diagram svgchart\neyebrow: X\n```\n", "path"),
    ("list items are rejected", "```diagram svgchart\neyebrow: X\npath: figs/ok.svg\n- a | b\n```\n", "list items"),
    ("unknown option on the fence", chart(head="svgchart zoom=2"), "unknown option"),
]:
    r, _ = render(doc(md))
    check(label, r.returncode != 0 and needle in r.stderr, r.stderr[-300:])
r, pdf = render(doc(chart(extra="data_kind: measured\nsource: Guo et al. (2017)\nsource_locator: Table 1, Figure 4\n")), pages=1)
txt = "\n".join(p.extract_text() for p in PdfReader(str(pdf)).pages)
check("measured: source and locator appear in the caption", r.returncode == 0 and "Guo et al. (2017)" in txt and "Table 1" in txt, r.stderr[-200:])

# ── path and SVG safety ───────────────────────────────────────────────────────────────────
for label, p in [("absolute path", "/etc/hosts.svg"), ("URL", "https://example.org/a.svg"), ("parent escape", "../x.svg"),
                 ("non-svg file", "figs/ok.png")]:
    r, _ = render(doc(chart(path=p)))
    check(f"path rejected: {label}", r.returncode != 0 and "diagram(svgchart)" in r.stderr, r.stderr[-200:])
r, _ = render(doc(chart(path="figs/none.svg")))
check("missing file is an error naming the path", r.returncode != 0 and "none.svg" in r.stderr, r.stderr[-200:])
bad = {
    "DOCTYPE/ENTITY": '<!DOCTYPE svg [<!ENTITY x "y">]>' + SVG.format('<text>&x;</text>'),
    "script": SVG.format('<script>alert(1)</script>'),
    "foreignObject": SVG.format('<foreignObject><div/></foreignObject>'),
    "raster image": SVG.format('<image href="data:image/png;base64,AAAA"/>'),
    "external href": SVG.format('<use href="http://example.org/a.svg#x"/>'),
    "event attribute": SVG.format('<rect width="1" height="1" onclick="x()"/>'),
    "external url()": SVG.format('<rect width="1" height="1" fill="url(http://example.org/g)"/>'),
    "css @import": SVG.format('<style>@import "http://example.org/a.css";</style>'),
    "malformed xml": '<svg xmlns="http://www.w3.org/2000/svg"><g></svg>',
    "not an svg root": '<html xmlns="http://www.w3.org/1999/xhtml"/>',
    "unknown role": SVG.format('<rect width="9" height="9" data-rd-role="neon" fill="#fff"/>'),
}
for k, body in bad.items():
    (tmp / "figs/bad.svg").write_text(body, encoding="utf-8")
    r, _ = render(doc(chart(path="figs/bad.svg", extra="theme: inherit\n")))
    check(f"unsafe/invalid SVG rejected: {k}", r.returncode != 0 and "svgchart" in r.stderr, r.stderr[-200:])
(tmp / "figs/big.svg").write_text(SVG.format("<!--" + "x" * (sc.MAX_BYTES + 10) + "-->"), encoding="utf-8")
r, _ = render(doc(chart(path="figs/big.svg")))
check("oversized SVG rejected", r.returncode != 0 and "larger than" in r.stderr, r.stderr[-200:])

# ── theme roles ───────────────────────────────────────────────────────────────────────────
tok_e, _ = load_design_system("academic", "editorial")
tok_c, _ = load_design_system("academic", "corporate")
roles_e, roles_c = sc.role_colors(tok_e), sc.role_colors(tok_c)
check("role colours come from the theme tokens (editorial primary / accent)",
      roles_e["primary"].upper() == tok_e["color"]["primary"].upper() and roles_e["accent"].upper() == tok_e["diagram_palette"]["accent"].upper())
check("another theme changes the role colours", roles_e["primary"] != roles_c["primary"] or roles_e["accent"] != roles_c["accent"])
check("every documented role resolves", all(k in roles_e for k in sc.ROLES))
inh = sc.prepare_svg(tmp / "figs/ok.svg", "inherit", tok_c)
check("inherit maps declared roles only and drops the role attributes",
      roles_c["accent-tint"].upper() in inh.upper() and roles_c["primary"].upper() in inh.upper()
      and "data-rd-role" not in inh and "#FBF0EC" not in inh.upper() if roles_c["accent-tint"].upper() != "#FBF0EC" else "data-rd-role" not in inh)
pre = sc.prepare_svg(tmp / "figs/ok.svg", "preserve", tok_c)
check("preserve keeps the file's own colours", "#17365D" in pre.upper() and "#FBF0EC" in pre.upper() and "data-rd-role" not in pre)
(tmp / "figs/plain.svg").write_text(SVG.format('<rect width="9" height="9" fill="#123456"/>'), encoding="utf-8")
check("an element without a role keeps its colour (no global string replacement)",
      "#123456" in sc.prepare_svg(tmp / "figs/plain.svg", "inherit", tok_c).lower())

# ── panel parity with a native chart, width, flow ─────────────────────────────────────────
import render_md as rm  # noqa: E402
from diagram_components import DiagramFlowable  # noqa: E402
rm.register_fonts(tok_e, Path.home() / "Library" / "Fonts")
data = rm.parse_diagram_block("svgchart", "eyebrow: S\npath: figs/ok.svg\ncaption: c", "document")
data = rm._prepare_svgchart(data, tok_e, tmp)
fl = DiagramFlowable(data, tok_e)
w, h = fl.wrap(240.45, 700)
lo = fl._layout
bar = rm.parse_diagram_block("bar", "eyebrow: N\n- a | 1\n- b | 2\ncaption: c", "document")
nat = DiagramFlowable(bar, tok_e)
nat.wrap(240.45, 700)
nl = nat._layout
check("panel geometry equals a native bar's (pad, eyebrow gap, caption gap, width)",
      all(lo[k] == nl[k] for k in ("pad_x", "pad_top", "pad_bot", "eyebrow_gap", "cap_gap", "width", "inner_w")), (lo, nl))
check("Plot is measured at the real inner width (width - 2 x 12), scale = inner / drawing width",
      abs(lo["inner_w"] - (240.45 - 24)) < 1e-6 and abs(lo["detail"]["scale"] - lo["inner_w"] / data["_drawing"].width) < 1e-9)
check("height = panel + caption (aspect ratio kept)", abs(h - (lo["box_h"] + lo["cap_gap"] + lo["cap_h"])) < 0.01)
WIDE = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 432 100" width="432" height="100">'
        '<rect width="432" height="100" fill="#eee"/>{}</svg>')
(tmp / "figs/wide.svg").write_text(WIDE.format(""), encoding="utf-8")
r, pdf = render(doc(chart(path="figs/wide.svg")), pages=1)
check("a wider-than-column SVG without text is scaled to the column, not clipped or promoted", r.returncode == 0, r.stderr[-200:])
(tmp / "figs/wide-text.svg").write_text(WIDE.format('<text x="5" y="20" font-size="7">작은 글자</text>'), encoding="utf-8")
r, _ = render(doc(chart(path="figs/wide-text.svg")))
check("readability floor: 7-unit text drawn at ~3.5pt is an error that says what to change",
      r.returncode != 0 and "floor" in r.stderr and "viewBox" in r.stderr, r.stderr[-300:])
TALL = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 216 900" width="216" height="900"><rect width="216" height="900" fill="#eee"/></svg>'
(tmp / "figs/tall.svg").write_text(TALL, encoding="utf-8")
for lay in ("academic", "document"):
    r, _ = render(doc(chart(path="figs/tall.svg")), layout=lay)
    check(f"a Plot taller than the page is a clear error ({lay})", r.returncode != 0 and "make the Plot shorter" in r.stderr, r.stderr[-300:])
r, _ = render("# 슬라이드\n\n" + chart(), layout="slide")
check("slide smoke: svgchart renders on a 16:9 slide", r.returncode == 0, r.stderr[-300:])
r, _ = render(doc("````columns 2\n" + chart() + "|||\n오른쪽 칸 본문\n````\n"), layout="document")
check("svgchart inside a `columns 2` cell renders", r.returncode == 0, r.stderr[-300:])

body = "".join(chart(eyebrow=f"C{i}") + "\n문단 하나. " * 3 + "\n" for i in range(8))
r, pdf = render(doc(body))
check("many panels flow through columns/pages without error", r.returncode == 0, r.stderr[-300:])
if r.returncode == 0:
    pages = PdfReader(str(pdf)).pages
    caps = [sum(p.extract_text().count("설명") for p in pages[:k]) for k in range(len(pages) + 1)]
    check("every panel keeps its caption (8 panels, 8 captions)", caps[-1] == 8, caps)
    check("no blank page", all(len(p.extract_text().strip()) > 40 for p in pages))

# ── other layouts and regressions ─────────────────────────────────────────────────────────
r, _ = render(doc(chart()), layout="document", pages=1)
check("svgchart renders on the one-column document layout", r.returncode == 0, r.stderr[-200:])
r, _ = render(doc(chart()), theme="corporate", pages=1)
check("svgchart renders with another theme", r.returncode == 0, r.stderr[-200:])
src = SK / "examples/sample-chart-panel.md"
out = tmp / "sample.pdf"
r = subprocess.run([sys.executable, str(SK / "scripts/render_md.py"), "--input", str(src), "--layout", "academic",
                    "--theme", "editorial", "--output", str(out), "--expect-pages", "2"], capture_output=True, text=True)
check("sample-chart-panel.md renders in 2 pages", r.returncode == 0, r.stderr[-300:])
txt = "\n".join(p.extract_text() for p in PdfReader(str(out)).pages)
check("measured ECE values and unit are preserved (12.67, 2.46, 4.16, 0.96, %)",
      all(v in txt for v in ("12.67%", "2.46%", "4.16%", "0.96%")), txt[-400:])
check("the three plots show their labels", all(t in txt for t in ("과잉 신뢰", "보정 단서", "과잉 확신")))
r, _ = render("# 제목\n\n![그림](figs/ok.svg)\n\n캡션 아래 본문.\n", layout="document", pages=1)
check("a plain Markdown image of an SVG is unchanged (no panel)", r.returncode == 0, r.stderr[-200:])

print(f"\n{len(fails)} failed" if fails else "\nall passed")
sys.exit(1 if fails else 0)

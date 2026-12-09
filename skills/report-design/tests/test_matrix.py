#!/usr/bin/env python3
"""`diagram matrix` (rows x state columns, value chips per cell): `python3 tests/test_matrix.py`."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
sys.path.insert(0, str(SK / "scripts"))
import svg_diagrams as sd  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


OK = """eyebrow: 가상 대응표
caption: 가상 데이터
cols: 입금 확인 | 포장 | 출고
values: OK=바로 처리 @green | CHK=조건 확인 후 처리 @amber | AGT=담당자 연결 @violet | TBD=[검토 중]
row: R1 | 주문 취소 | shop.purchase.void_ask
row: R2 | 배송지 변경 | shop.shipto.addr_update
row: R3 | 쿠폰 재발급 | club.voucher.resend
- R1 | 1 | OK | A-1-1
- R1 | 2 | CHK, AGT | A-1-2
- R2 | 3 | AGT, TBD
- R3 | 1 | OK
"""


def render(block, layout="document"):
    d = Path(tempfile.mkdtemp())
    head = "## h\n\n" if layout == "slide" else "---\ntitle: t\n---\n\n---\n\n## h\n\n"
    (d / "t.md").write_text(head + "```diagram matrix\n" + block + "```\n", encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout],
                       capture_output=True, text=True)
    return r.returncode, r.stderr


def expect_ok(name, block, layout="document"):
    rc, err = render(block, layout)
    check(name, rc == 0, err[-200:])


def expect_err(name, block, needle, layout="document"):
    rc, err = render(block, layout)
    check(name, rc != 0 and "diagram(matrix)" in err and needle in err, err[-250:])


# ---- renders in every layout ----
expect_ok("valid block, A4", OK)
expect_ok("valid block, A4 landscape", OK, "landscape")
expect_ok("valid block, 16:9", OK, "slide")

# ---- grammar errors (render stops with the line path) ----
expect_err("unknown row", OK.replace("- R3 | 1 | OK", "- R9 | 1 | OK"), "unknown row 'R9'")
expect_err("column out of range", OK.replace("- R3 | 1 | OK", "- R3 | 4 | OK"), "column 4 is outside 1-3")
expect_err("unknown value code", OK.replace("- R3 | 1 | OK", "- R3 | 1 | NOPE"), "value code 'NOPE' is not declared")
expect_err("more than 3 chips in a cell", OK.replace("- R3 | 1 | OK", "- R3 | 1 | OK, CHK, AGT, TBD"), "at most 3")
expect_err("a value repeated in one cell", OK.replace("- R3 | 1 | OK", "- R3 | 1 | OK, OK"), "repeated in one cell")
expect_err("the same cell twice", OK + "- R3 | 1 | CHK\n", "cell R3,1 is given twice")
expect_err("cell line without a value", OK.replace("- R3 | 1 | OK", "- R3 | 1 | "), "at least one value")
expect_err("row code declared twice", OK.replace("row: R3 |", "row: R1 |"), "declared twice")
expect_err("identifier with spaces", OK.replace("club.voucher.resend", "member coupon"), "may use letters, digits")
expect_err("value without '='", OK.replace("TBD=[검토 중]", "TBD"), "must be '코드=라벨 @색'")
expect_err("unknown colour name", OK.replace("@violet", "@purple"), "unknown colour '@purple'")
expect_err("hex fill too dark for the label", OK.replace("@violet", "@#334455"), "too dark")
expect_err("missing cols", OK.replace("cols: 입금 확인 | 포장 | 출고\n", ""), "'cols:")
expect_err("missing values", OK.replace(OK.splitlines()[3] + "\n", ""), "'values:")
seven = " | ".join(f"V{i}=값{i}" for i in range(7))
expect_err("more than 6 values", OK.replace(OK.splitlines()[3], "values: " + seven + " | OK=a | CHK=b | AGT=c | TBD=d"), "at most 6")

# ---- limits per layout ----
def rows_block(n):
    out = "cols: 가 | 나 | 다\nvalues: OK=바로 처리 @green\n"
    out += "".join(f"row: R{i + 1} | 항목 {i + 1} | item.n{i + 1}\n" for i in range(n))
    return out + "- R1 | 1 | OK\n"


expect_ok("16 rows, A4", rows_block(16))
expect_err("17 rows over A4 limit", rows_block(17), "17 rows; A4 allows 2-16")
expect_ok("12 rows, A4 landscape", rows_block(12), "landscape")
expect_err("13 rows over A4 landscape limit", rows_block(13), "13 rows; A4 landscape allows 2-12", "landscape")
expect_ok("8 rows, 16:9 (old limit)", rows_block(8), "slide")
expect_ok("10 rows, 16:9 (v0.9.2 limit)", rows_block(10), "slide")
expect_err("11 rows over 16:9 limit", rows_block(11), "11 rows; 16:9 allows 2-10", "slide")
SIX = "cols: 가 | 나 | 다 | 라 | 마 | 바"
expect_ok("10 rows x 6 columns, 16:9", rows_block(10).replace("cols: 가 | 나 | 다", SIX), "slide")
expect_err("7 cols over 16:9 limit", rows_block(4).replace("cols: 가 | 나 | 다", SIX + " | 사"), "7 columns; 16:9 allows 2-6", "slide")
expect_err("5 cols over A4 limit", OK.replace("cols: 입금 확인 | 포장 | 출고", "cols: 가 | 나 | 다 | 라 | 마"), "5 columns; A4 allows 2-4")
expect_err("7 cols over A4 landscape limit", OK.replace("cols: 입금 확인 | 포장 | 출고", "cols: 가 | 나 | 다 | 라 | 마 | 바 | 사"),
           "7 columns; A4 landscape allows 2-6", "landscape")
expect_err("1 column under the limit", OK.replace("cols: 입금 확인 | 포장 | 출고", "cols: 가").replace("- R1 | 2 | CHK, AGT | A-1-2\n", "").replace("- R2 | 3 | AGT, TBD\n", ""),
           "1 columns; A4 allows 2-4")

# ---- direct SVG checks ----
tk, _ = load_design_system("landscape", "editorial")
pal = dict(tk["diagram_palette"], viz=tk["viz_palette"], concepts=None)
W = 745.5


def build(block, width=W, presentation=False, orientation="landscape"):
    return sd.build_svg_diagram("matrix", block, width, pal, presentation, orientation)[0]


def texts(svg):
    return [(float(x), float(y), float(fs), t) for x, y, fs, t in
            re.findall(r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)"[^>]*>([^<]*)</text>', svg)]


def chip_rects(svg):
    return [tuple(float(v) for v in m) for m in
            re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="2" fill="#[0-9A-Fa-f]{6}" stroke="#[0-9A-Fa-f]{6}" stroke-width="0.5"', svg)]


svg = build(OK)
n_vals = sum(len(c.split(",")) for c in re.findall(r"^- \S+ \| \d+ \| ([^|\n]+)", OK, re.M))
legend_items = 3 + 1  # values used: OK, CHK, AGT, TBD
check("one chip per listed value (empty cells stay empty) + one legend swatch per used value",
      len(chip_rects(svg)) == n_vals + legend_items, (len(chip_rects(svg)), n_vals, legend_items))
unused = OK.replace("TBD=[검토 중]", "TBD=[검토 중] | NEW=쓰지 않은 값 @teal")
t_unused = " ".join(t for *_, t in texts(build(unused)))
check("legend lists only the values used", "쓰지 않은 값" not in t_unused and "바로 처리 (2)" in t_unused, t_unused[-200:])
tt = [t for *_, t in texts(svg)]
check("legend counts cells per value", "담당자 연결 (2)" in tt, tt)
check("reference note shown when refs are used", any("참조 표기" in t for t in tt))
check("no reference note without refs", not any("참조 표기" in t for *_, t in texts(build(OK.replace(" | A-1-1", "").replace(" | A-1-2", "")))))

# a reference never overlaps a chip of its own cell
ref = next((x, y, fs) for x, y, fs, t in texts(svg) if t == "A-1-2")
row_chips = [r for r in chip_rects(svg) if r[1] <= ref[1] <= r[1] + r[3] + 4]
check("reference sits right of the chips in its cell", all(ref[0] >= r[0] + r[2] for r in row_chips if r[0] < ref[0] + 40), (ref, row_chips))

# long dotted identifiers break only after '.', never inside a part
LONG_ID = "shop.shipto.addr_update.detail.version_two.extra_note.more"
svg_l = build(OK.replace("shop.shipto.addr_update", LONG_ID), width=499.0, orientation="portrait")
id_lines = [t for x, y, fs, t in texts(svg_l) if t and t in LONG_ID and t[0].isalpha() and t.isascii()]
check("long identifier wraps at '.' (2 lines that rejoin to the identifier)", len(id_lines) == 2 and "".join(id_lines) == LONG_ID, id_lines)
check("every wrapped identifier line but the last ends after a '.'", all(l.endswith(".") for l in id_lines[:-1]), id_lines)
try:
    build(OK.replace("shop.shipto.addr_update", "shop." + "x" * 60), width=499.0, orientation="portrait")
    check("an identifier part wider than the header is an error", False)
except sd.SvgDiagramError as e:
    check("an identifier part wider than the header is an error", "wider than the row header" in str(e), str(e))

# long chip labels wrap to 2 lines inside the cell; 3 lines is an error
LONG_VAL = "처리 경로 변경: 다른 메뉴 안내 후 재접수"
svg_w = build(OK.replace("담당자 연결", LONG_VAL), width=499.0, orientation="portrait")
lab_lines = [t for *_, t in texts(svg_w) if t and t in LONG_VAL]
check("a long value label wraps to 2 lines in a narrow cell", len(lab_lines) >= 2 and " ".join(lab_lines[:2]) == LONG_VAL, lab_lines)
try:
    build(OK.replace("담당자 연결", "아주 긴 값 라벨 " * 6), width=499.0, orientation="portrait")
    check("a value label over 2 lines is an error", False)
except sd.SvgDiagramError as e:
    check("a value label over 2 lines is an error", "more than 2 lines" in str(e), str(e))

# chips stay inside their cell
cells_x = sorted(set(float(x) for x in re.findall(r'<line x1="([\d.]+)" y1="[\d.]+" x2="\1"', svg)))
inside = all(any(a <= r[0] and r[0] + r[2] <= b for a, b in zip(cells_x, cells_x[1:])) for r in chip_rects(svg)[:n_vals])
check("every chip stays inside its column", inside, cells_x)

# colour contrast: label (line colour) on the chip fill keeps 4.5:1, also for hex fills
for code, (face, line) in sd._matrix_colors(sd.parse_matrix(OK.replace("@violet", "@#E8DDF7"))["values"], pal).items():
    check(f"value {code} label contrast >= 4.5:1", sd._contrast(face, line) >= 4.5, (face, line))
bad_pal = dict(pal, viz=dict(pal["viz"], green={"face": "#DDEEDD", "line": "#99AA99", "band": "#88AA88"}))
try:
    sd._matrix_colors(sd.parse_matrix(OK)["values"], bad_pal)
    check("a low-contrast palette colour is an error", False)
except sd.SvgDiagramError as e:
    check("a low-contrast palette colour is an error", "need 4.5:1" in str(e), str(e))

# too tall to print at full size -> clear error, not a silent shrink
VAL = "values: A=처리 경로 변경: 다른 메뉴 안내 @rose | B=조건 확인 후 처리 @amber | C=담당자 연결 @violet\n"
tall = "cols: 가 | 나 | 다 | 라\n" + VAL + "".join(f"row: R{i + 1} | 항목 {i + 1} | item.n{i + 1}\n" for i in range(16))
tall += "".join(f"- R{i + 1} | {j + 1} | A, B, C\n" for i in range(16) for j in range(4))
try:
    build(tall, width=499.0, orientation="portrait")
    check("a matrix taller than the page is an error (A4, 16 x 4, 3 long chips per cell)", False)
except sd.SvgDiagramError as e:
    check("a matrix taller than the page is an error (A4, 16 x 4, 3 long chips per cell)", "pt tall" in str(e) and "fits 640pt" in str(e), str(e))
wide = "cols: 가 | 나 | 다 | 라 | 마 | 바\n" + VAL + "".join(f"row: R{i + 1} | 항목 {i + 1} | item.n{i + 1}\n" for i in range(12))
wide += "".join(f"- R{i + 1} | {j + 1} | A, B, C\n" for i in range(12) for j in range(6))
h3 = float(re.search(r'height="([\d.]+)"', build(wide)).group(1))
check("12 rows x 6 columns, 3 chips in every cell still fits A4 landscape (short row names)", h3 <= sd.MATRIX_LIMITS["landscape"]["max_h"], h3)
dense = wide.replace(", B, C", "")
h = float(re.search(r'height="([\d.]+)"', build(dense)).group(1))
check("12 rows x 6 columns, one long chip per cell fits A4 landscape at full size", h <= sd.MATRIX_LIMITS["landscape"]["max_h"], h)

# the example renders on one landscape page with its heading
d = Path(tempfile.mkdtemp())
r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(SK / "examples" / "sample-landscape-matrix.md"), "-o", str(d / "m.pdf"),
                    "--layout", "landscape"], capture_output=True, text=True)
pages = subprocess.run(["pdfinfo", str(d / "m.pdf")], capture_output=True, text=True).stdout if r.returncode == 0 else ""
check("sample-landscape-matrix renders on 1 landscape page", "Pages:           1" in pages, r.stderr[-200:] + pages)


# ---- reference mark vs chips (v0.9.4): the small reference text in a cell's lower right keeps clear of the chips ----------
import render_md as rm  # noqa: E402

rm.register_fonts(load_design_system("slide", "editorial")[0], Path.home() / "Library/Fonts")  # real glyph widths, as when rendering
_pal = None


def _palette():
    global _pal
    if _pal is None:
        tk, _ = load_design_system("slide", "editorial")
        _pal = dict(tk["diagram_palette"], viz=tk.get("viz_palette", {}), concepts=tk.get("concepts"))
    return _pal


def ref_matrix(ncols, labels, chips, ref):
    b = "cols: " + " | ".join(f"열{k}" for k in range(1, ncols + 1)) + "\nvalues: A=" + labels[0] + " @green | B=" + labels[1] + \
        " @amber | C=" + labels[2] + " @violet\nrow: R1 | 항목 1 | a.b\nrow: R2 | 항목 2 | c.d\n"
    for r in (1, 2):
        for j in range(1, ncols + 1):
            b += f"- R{r} | {j} | {chips[(j - 1) % len(chips)]} | {ref}\n"
    return b


def ref_clearances(svg, ref):
    """(horizontal clearance to the nearest chip on the ref's line, overlap?) for every ref text in the svg."""
    rects = [tuple(map(float, m)) for m in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="2"', svg)]
    out = []
    for m in re.finditer(r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)"[^>]*>' + re.escape(ref) + "</text>", svg):
        x, y, fs = float(m[1]), float(m[2]), float(m[3])
        tw = sd._measure(ref, fs)
        gap = 1e9
        for rx, ry, rw, rh in rects:
            if rw > 20 and y - fs * 0.8 < ry + rh and y + fs * 0.2 > ry:  # same band as the text
                if rx < x + tw and rx + rw > x:
                    gap = -1.0  # overlap
                elif rx + rw <= x:
                    gap = min(gap, x - (rx + rw))
        out.append((gap, fs))
    return out


CONTEXTS = (("A4 portrait", 480.0, False, "portrait", (3, 4)), ("A4 landscape", 760.0, False, "landscape", (4, 6)),
            ("slide", 860.0, True, "portrait", (4, 6)), ("slide 4/6 cell", 560.0, True, "portrait", (4, 6)))
LABELS = (("바로", "확인", "연결"), ("바로 처리", "조건 확인", "담당자 연결"), ("바로 처리 완료", "조건 확인 후 처리", "담당자 연결 안내"))
for name, width, pres, ori, ncs in CONTEXTS:
    worst, built = 1e9, 0
    for nc in ncs:
        for labels in LABELS:
            for chips in (("A",), ("A, B",), ("A, B, C",), ("A", "A, B", "A, B, C")):
                for ref in ("6-7-1", "6-7-12", "6-7-123-4"):
                    try:
                        svg, _ = sd.build_svg_diagram("matrix", ref_matrix(nc, labels, chips, ref), width, _palette(), pres, ori)
                    except sd.SvgDiagramError:
                        continue
                    built += 1
                    for gap, fs in ref_clearances(svg, ref):
                        worst = min(worst, gap / fs)
    check(f"{name}: reference text never overlaps a chip and keeps >= 1.2 em clear (worst {worst:.2f} em, {built} cases)",
          built > 0 and worst >= 1.2, f"worst clearance {worst:.2f} em")

sys.exit(1 if fails else 0)

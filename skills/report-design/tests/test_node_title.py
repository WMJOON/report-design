#!/usr/bin/env python3
"""Architecture node titles share one baseline per row; identifiers are never cut mid-token (v0.9.11).

Run: `.venv/bin/python tests/test_node_title.py`. Virtual fixtures only.
- a row that mixes nodes with and without a subtitle puts every title on one baseline right under the chip
  (box top + 7pt [+ chip + 2.6pt] + title size), A4 and 16:9, chip mode, fill=height
- a row whose nodes all lack a subtitle keeps the v0.9.7 optical centre (same baseline across the row)
- a subtitle identifier (no CJK, no spaces) wider than its box is not cut by characters: the figure overflows
  (SvgOverflow) and the v0.9.10 ratio fit lays it out with smaller text; the token stays in one <text>
- a long Hangul word without spaces still breaks by characters (CJK line breaking unchanged)
- end to end: render_md renders the narrow-cell fixture on A4 and 16:9 and reports the fit on stderr
- below the 4pt floor (A4 5 columns) the identifier breaks after : _ - . / instead of failing; no separator -> error
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import render_md as rm  # noqa: E402
import svg_diagrams as sd  # noqa: E402
from ratio_fit import RatioFit  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


tokens, _ = load_design_system("slide", "editorial")
rm.register_fonts(tokens, Path.home() / "Library" / "Fonts")
PAL = dict(tokens["diagram_palette"], viz=tokens.get("viz_palette", {}), concepts=None)
LADDER = {False: None, True: {"title": 10.5, "zone": 10.5, "body": 9.0, "caption": 8.0}}
TITLE = {False: sd.DOC_SIZES["title"], True: 10.5}
CASES = [("A4", False, 480.0), ("16:9", True, 860.0)]

MIXED = """eyebrow: 가상 혼합 행
- 고객 | 1,1
- 상담 서버 | 배정과 응답 | 2,1
- 이력 | 3,1
- 알림 | 1,2
- 보관소 | 2,2
- 고객 > 상담 서버 | 문의
- 상담 서버 > 이력 | 기록
"""
CHIP = """eyebrow: 가상 칩 모드
kind-style: chip
kinds: svc=서비스 @teal :SVC | ext=외부 @amber :EXT
- 고객 | 1,1 ~ext
- 상담 서버 | 배정과 응답 | 2,1 ~svc
- 이력 | 3,1 ~svc
- 고객 > 상담 서버 | 문의
"""
IDENT5 = """eyebrow: 가상 식별자
- 수집 | ingest | 1,1
- 판정 | act:repeated_message_guard | 2,1
- 차단 | 3,1
- 기록 | 4,1
- 알림 | 5,1
- 수집 > 판정
"""
IDENT4 = IDENT5.replace("- 알림 | 5,1\n", "")
IDENT = {False: IDENT4, True: IDENT5}  # A4 4 columns (fits at ~82%), 16:9 5 columns (~96%)
HANGUL = """eyebrow: 가상 한글 긴 낱말
- 수집 | 1,1
- 판정 | 반복메시지차단규칙적용여부판정 | 2,1
- 차단 | 3,1
- 기록 | 4,1
- 알림 | 5,1
"""


def titles(svg_text, size):
    """{title: (box_top, baseline)} for every bold text of the title size inside a node rect."""
    rects = [tuple(float(v) for v in m.groups()) for m in re.finditer(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"[^>]*rx="3"', svg_text)]
    out = {}
    for m in re.finditer(r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)"[^>]*font-weight="bold"[^>]*>([^<]+)</text>',
                         svg_text):
        x, y, fs, t = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
        if abs(fs - size) > 0.011:
            continue
        box = [r for r in rects if r[0] <= x <= r[0] + r[2] and r[1] <= y <= r[1] + r[3]]
        if box:
            out[t] = (min(box, key=lambda r: r[2] * r[3])[1], y)
    return out


def fitted(body, width, pres):
    """Build like render_md's fit loop: SvgOverflow -> text x available / needed, at most FIT_PASSES re-layouts."""
    fitter = RatioFit()
    while True:
        try:
            return sd.build_svg_diagram("architecture", body, width, PAL, presentation=pres, ladder=LADDER[pres],
                                        fit_scale=fitter.scale)[0], fitter
        except sd.SvgOverflow as exc:
            if not fitter.overflow(exc.avail / exc.need, (str(exc).split(":")[0], exc.need, exc.avail)):
                raise


for lay, pres, width in CASES:
    size = TITLE[pres]
    for name, body, chip in (("mixed", MIXED, False), ("chip", CHIP, True)):
        svg = sd.build_svg_diagram("architecture", body, width, PAL, presentation=pres, ladder=LADDER[pres])[0]
        f = titles(svg, size)
        row1 = [f[t] for t in ("고객", "상담 서버", "이력")]
        check(f"{lay} {name}: row with a subtitle -> one title baseline", max(y for _, y in row1) - min(y for _, y in row1) < 0.011,
              row1)
        top_off = row1[1][1] - row1[1][0]
        check(f"{lay} {name}: subtitled node keeps its baseline (7pt + chip + title size)",
              (abs(top_off - (7.0 + size)) < 0.011) if not chip else top_off > 7.0 + size + 2.6, top_off)
        if name == "mixed":
            row2 = [f[t] for t in ("알림", "보관소")]
            check(f"{lay} mixed: subtitle-less row shares one baseline", abs(row2[0][1] - row2[1][1]) < 0.011, row2)
            check(f"{lay} mixed: subtitle-less row stays centred (below the top baseline)",
                  row2[0][1] - row2[0][0] > top_off + 1.0, (row2[0][1] - row2[0][0], top_off))
    # fill=height: taller nodes, the mixed row still on one baseline
    svg = sd.build_svg_diagram("architecture", MIXED, width, PAL, presentation=pres, ladder=LADDER[pres], fill_h=420.0)[0]
    f = titles(svg, size)
    row1 = [f[t][1] for t in ("고객", "상담 서버", "이력")]
    check(f"{lay} fill=height: mixed row on one baseline", max(row1) - min(row1) < 0.011, row1)

    # identifier subtitle in a narrow column
    raised = False
    try:
        sd.build_svg_diagram("architecture", IDENT[pres], width, PAL, presentation=pres, ladder=LADDER[pres])
    except sd.SvgOverflow as exc:
        raised = exc.need > exc.avail
    check(f"{lay} ident: too-wide identifier overflows at layout size (no character cut)", raised)
    svg, fitter = fitted(IDENT[pres], width, pres)
    check(f"{lay} ident: ratio fit lays it out below 100% ({fitter.scale:.0%})", fitter.scale < 1.0)
    check(f"{lay} ident: 'act:repeated_message_guard' drawn whole in one text",
          re.search(r">act:repeated_message_guard</text>", svg) is not None,
          re.findall(r">([^<]*(?:act|guard)[^<]*)</text>", svg))
    # Hangul word: still wraps by characters at layout size
    svg = sd.build_svg_diagram("architecture", HANGUL, width, PAL, presentation=pres, ladder=LADDER[pres])[0]
    parts = re.findall(r'<text[^>]*>([^<]*)</text>', svg)
    i = next((k for k, t in enumerate(parts) if t.startswith("반복")), None)
    check(f"{lay} hangul: long Hangul word still breaks by characters at 100%",
          i is not None and parts[i] != "반복메시지차단규칙적용여부판정"
          and (parts[i] + parts[i + 1]) == "반복메시지차단규칙적용여부판정", parts)

# unit: identifiers only (no CJK) are kept whole; CJK-bearing tokens keep the old character cut
try:
    sd._wrap("x act:repeated_message_guard", 6.8, 40.0, 3, "t")
    check("_wrap: identifier overflow raised", False, "no exception")
except sd.SvgOverflow as exc:
    check("_wrap: identifier overflow reports need = token width", abs(exc.need - sd._measure("act:repeated_message_guard", 6.8)) < 0.01,
          (exc.need, exc.avail))
check("_wrap: hangul token still cut", len(sd._wrap("반복메시지차단규칙적용여부판정", 6.8, 30.0, 9, "t")) >= 2)
check("_wrap: short text unchanged", sd._wrap("act:guard 차단", 6.8, 200.0, 3, "t") == ["act:guard 차단"])

# end to end (A4, 16:9): narrow cells, fit reported, no error
def render(body, lay, d):
    src = Path(d) / "ident.md"
    src.write_text("# 가상 식별자\n\n```diagram architecture\n" + body + "```\n", encoding="utf-8")
    return subprocess.run([sys.executable, str(SK / "scripts" / "render_md.py"), "-i", str(src), "-o", str(Path(d) / f"{lay}.pdf"),
                           "--layout", lay], capture_output=True, text=True)


with tempfile.TemporaryDirectory() as d:
    for lay, body in (("document", IDENT4), ("slide", IDENT5)):
        r = render(body, lay, d)
        check(f"render_md {lay}: identifier fixture renders", r.returncode == 0, r.stderr[-400:])
        check(f"render_md {lay}: text fit reported", "text fitted to" in r.stderr, r.stderr[-400:])
    # A4 5 columns: the identifier would need text below the 4pt floor -> fallback: it breaks after : _ - . / (no error)
    r = render(IDENT5, "document", d)
    check("render_md document 5 columns: below the floor -> renders (separator fallback)", r.returncode == 0, r.stderr[-500:])
    check("render_md document 5 columns: stderr names the separator fallback", "breaks after : _ - . /" in r.stderr,
          r.stderr[-500:])
    # an identifier without separators that does not fit even at the floor is still an error
    r = render(IDENT5.replace("act:repeated_message_guard", "actrepeatedmessageguardlongname"), "document", d)
    check("render_md document 5 columns: no separator -> error naming the word", r.returncode != 0
          and "actrepeatedmessageguardlongname" in r.stderr, r.stderr[-500:])

# word_break=True (the renderer's fallback): breaks only after a separator, the pieces rebuild the token in order
try:
    sd.build_svg_diagram("architecture", IDENT5, 480.0, PAL)
    check("A4 5 columns: identifier overflows without word_break", False, "no exception")
except sd.SvgWordOverflow:
    check("A4 5 columns: identifier overflows without word_break (SvgWordOverflow)", True)
svg = sd.build_svg_diagram("architecture", IDENT5, 480.0, PAL, word_break=True)[0]
texts = re.findall(r"<text[^>]*>([^<]*)</text>", svg)
i = next((k for k, t in enumerate(texts) if t.startswith("act")), None)
pieces = []
if i is not None:
    while i < len(texts) and "".join(pieces) != "act:repeated_message_guard":
        pieces.append(texts[i])
        i += 1
check("word_break: pieces rebuild 'act:repeated_message_guard'", "".join(pieces) == "act:repeated_message_guard" and len(pieces) >= 2,
      pieces)
check("word_break: every break is right after a separator", all(p[-1] in ":_-./" for p in pieces[:-1]), pieces)
check("word_break: flag reset after the call", sd._WORD_BREAK["on"] is False)
# a wide cell: word_break changes nothing (the token fits whole)
a = sd.build_svg_diagram("architecture", IDENT4.replace("- 기록 | 4,1\n", ""), 480.0, PAL)[0]
b = sd.build_svg_diagram("architecture", IDENT4.replace("- 기록 | 4,1\n", ""), 480.0, PAL, word_break=True)[0]
check("word_break: a token that fits is unchanged (same SVG)", a == b and ">act:repeated_message_guard<" in a)

sys.exit(1 if fails else 0)

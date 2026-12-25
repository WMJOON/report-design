#!/usr/bin/env python3
"""Display-math blocks (`$$` ... `$$`) for report-design (v0.10.0).

Pipeline: MathText (matplotlib, fontset cm, svg.fonttype path) -> SVG text -> svglib drawing -> vector paths in the PDF.
No external LaTeX, shell or network. matplotlib is imported only when a document actually has a math block.

This module has no ReportLab Flowable dependency except `MathFlowable`; parsing helpers work without matplotlib.
"""
import io
import logging
import re

from reportlab.platypus import Flowable

MATH_FONT_RANGE = (8.0, 72.0)
MATH_SPACE_RANGE = (0.0, 72.0)
MATH_MIN_EFFECTIVE_PT = MATH_FONT_RANGE[0]  # a formula is never shrunk below this rendered font size

INSTALL_HINT = "수식에는 matplotlib가 필요합니다: bash scripts/setup_venv.sh (또는 pip install 'matplotlib>=3.10.8,<4')"


# Page numbers that drew a formula. A page holding only a vector formula has no text and no XObject, which the
# renderer's orphan-page check would otherwise take for a blank page.
PAGES_WITH_MATH = set()


class MathBlockError(ValueError):
    """A math block that cannot be parsed or drawn. `line` is the 1-based start line in the source file."""

    def __init__(self, message, line=None):
        super().__init__(message)
        self.message = message
        self.line = line

    def with_source(self, path):
        where = f"{path}:{self.line}" if self.line else str(path)
        return MathBlockError(f"{where}: {self.message}", self.line)


def collect_math_block(lines, i, line_offset=0):
    """`lines[i]` is a stand-alone `$$`. Returns (joined formula, index after the closing `$$`, 1-based start line).

    Lines between the delimiters are stripped and joined with one space; backslashes and every other character are kept.
    """
    start = line_offset + i + 1
    j = i + 1
    parts = []
    while j < len(lines):
        raw = lines[j].strip()
        if raw == "$$":
            if not parts:
                raise MathBlockError("빈 수식 블록입니다: `$$` 사이에 수식을 쓰세요.", start)
            return " ".join(parts), j + 1, start
        if not raw:
            raise MathBlockError(f"수식 블록 안에 빈 줄이 있습니다(줄 {line_offset + j + 1}). 닫는 `$$`가 빠졌는지 확인하세요.", start)
        if "$$" in raw:
            raise MathBlockError(f"`$$`는 독립 줄에만 쓸 수 있습니다(줄 {line_offset + j + 1}: '{raw[:40]}').", start)
        parts.append(raw)
        j += 1
    raise MathBlockError("닫는 `$$`가 없습니다. 수식 블록은 `$$` 줄로 열고 `$$` 줄로 닫습니다.", start)


def reject_inline_dollars(stripped, line_no):
    """A line that starts with `$$` but is not a stand-alone `$$` (one-line `$$x$$`, text after the opener)."""
    raise MathBlockError(
        f"`$$`는 단독 줄로 열고 닫는 디스플레이 수식만 지원합니다(한 줄 `$$...$$`·인라인 `$...$`은 미지원): '{stripped[:40]}'", line_no)


_UNSUPPORTED = (
    (re.compile(r"\\\\"), "줄바꿈 `\\\\`"),
    (re.compile(r"&"), "정렬 `&`"),
    (re.compile(r"\\(begin|end)\b"), "`\\begin`/`\\end` 환경(align 등)"),
    (re.compile(r"\\(tag|label|eqref|ref)\b"), "수식 번호·참조"),
    (re.compile(r"\$"), "`$`"),
)


_TEXT_GROUP = re.compile(r"\\(?:text|mathrm)\s*\{[^{}]*\}")


def has_hangul_text(text):
    """True when a `\\text{...}` / `\\mathrm{...}` group holds non-ASCII text (drawn with the report font, v0.11.0)."""
    return any(ord(ch) > 127 for m in _TEXT_GROUP.finditer(text) for ch in m.group(0))


def validate_math_text(text):
    """Cheap checks before drawing: characters and constructs MathText would draw wrong or silently.

    Non-ASCII is allowed inside `\\text{...}` and `\\mathrm{...}` only (v0.11.0); a glyph the report font lacks still
    stops the render through the MathText warning."""
    for ch in _TEXT_GROUP.sub("", text):
        if ord(ch) > 127:
            raise MathBlockError(
                f"수식 안에 ASCII가 아닌 문자 '{ch}'(U+{ord(ch):04X})가 있습니다. 한글은 \\text{{...}} 안에 쓰고"
                "(예: \\text{하루 매출}), 기호는 LaTeX 명령(\\times, \\geq 등)으로 쓰세요.")
    for pattern, label in _UNSUPPORTED:
        if pattern.search(text):
            raise MathBlockError(f"{label}은(는) 지원하지 않습니다(미지원 문법). 수식을 한 줄 수식으로 나눠 별도 `$$` 블록으로 쓰세요.")


class _WarningCapture(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.records = []

    def emit(self, record):
        self.records.append(record.getMessage())


def _math_rc(text, text_font):
    """rcParams for one formula. ASCII-only formulas keep the cm font set, so their output does not change. With Hangul
    in `\\text{}` upright text uses the report font file, variables a serif italic, missing symbols fall back to cm."""
    rc = {"mathtext.fontset": "cm", "svg.fonttype": "path", "svg.hashsalt": "report-design"}
    if not has_hangul_text(text):
        return rc
    if text_font is None:
        raise MathBlockError("\\text{} 안의 한글을 그릴 글꼴 파일이 지정되지 않았습니다(text_font).")
    from matplotlib import font_manager
    font_manager.fontManager.addfont(str(text_font))
    family = font_manager.FontProperties(fname=str(text_font)).get_name()
    rc.update({"mathtext.fontset": "custom", "mathtext.fallback": "cm", "mathtext.rm": family,
               "mathtext.it": "STIXGeneral:italic", "mathtext.bf": "STIXGeneral:bold",
               "mathtext.bfit": "STIXGeneral:italic:bold", "mathtext.sf": family, "mathtext.tt": family,
               "mathtext.cal": family, "font.family": family})
    return rc


def math_to_svg(text, font_size, color_hex, text_font=None):
    """MathText -> SVG text. Raises MathBlockError (no line yet) on parse errors, missing glyphs or any matplotlib warning."""
    validate_math_text(text)
    try:
        import matplotlib as mpl
        from matplotlib.backends.backend_svg import FigureCanvasSVG
        from matplotlib.figure import Figure
    except ImportError as exc:
        raise RuntimeError(INSTALL_HINT) from exc
    cap = _WarningCapture()
    mpl_log = logging.getLogger("matplotlib")
    mpl_log.addHandler(cap)
    try:
        # rc_context keeps the global rcParams untouched; Figure (no pyplot) needs no GUI backend.
        with mpl.rc_context(_math_rc(text, text_font)):
            fig = Figure()
            FigureCanvasSVG(fig)
            fig.text(0, 0, f"${text}$", fontsize=font_size, color=color_hex)
            buf = io.BytesIO()
            fig.savefig(buf, format="svg", bbox_inches="tight", pad_inches=0.02, transparent=True)
    except ValueError as exc:
        detail = " / ".join(s.strip() for s in str(exc).splitlines() if s.strip())
        raise MathBlockError(f"MathText 파싱 실패: {detail[:300]}") from exc
    finally:
        mpl_log.removeHandler(cap)
    if cap.records:
        raise MathBlockError(f"MathText 경고로 수식을 그리지 않았습니다: {cap.records[0][:200]}")
    return buf.getvalue().decode("utf-8")


def svg_to_drawing(svg_text):
    try:
        from svglib.svglib import svg2rlg
    except ImportError as exc:
        raise RuntimeError("수식에는 svglib가 필요합니다: bash scripts/setup_venv.sh (또는 pip install svglib)") from exc
    drawing = svg2rlg(io.BytesIO(svg_text.encode("utf-8")))
    if drawing is None or not drawing.width or not drawing.height:
        raise MathBlockError("MathText SVG를 읽지 못했습니다.")
    return drawing


class MathFlowable(Flowable):
    """A centred vector formula. Spacing above and below is Flowable spaceBefore/spaceAfter, so the frame collapses it
    with the neighbours' spacing (no doubled margin) and drops spaceBefore at the top of a page."""

    def __init__(self, drawing, scale, space_before, space_after, source_line=None):
        super().__init__()
        self.drawing = drawing
        self.scale = scale
        self.spaceBefore = space_before
        self.spaceAfter = space_after
        self.source_line = source_line
        self._rd_fig = True  # keeps the heading + lead-in paragraph with the formula, like a figure

    @property
    def draw_w(self):
        return self.drawing.width * self.scale

    @property
    def draw_h(self):
        return self.drawing.height * self.scale

    def wrap(self, avail_width, avail_height):
        self._avail_w = avail_width
        return avail_width, self.draw_h

    def draw(self):
        from reportlab.graphics import renderPDF
        PAGES_WITH_MATH.add(self.canv.getPageNumber())
        x = max(0.0, (self._avail_w - self.draw_w) / 2.0)
        self.canv.saveState()
        self.canv.translate(x, 0)
        self.canv.scale(self.scale, self.scale)
        renderPDF.draw(self.drawing, self.canv, 0, 0)
        self.canv.restoreState()


def build_math_flowable(blk, math_tokens, color_hex, content_width, frame_height, text_font=None):
    """Draw one parsed `math` block. Shrinks only when wider than the frame; refuses to go below MATH_MIN_EFFECTIVE_PT."""
    line = blk.get("source_line")
    size = math_tokens["font_size"]
    # Full-size fractions: MathText shrinks a \\frac to 70%, about 6pt at the body size (v0.11.0).
    text = re.sub(r"\\frac(?![A-Za-z])", r"\\dfrac", blk["text"])
    try:
        svg = math_to_svg(text, size, color_hex, text_font)
        drawing = svg_to_drawing(svg)
    except MathBlockError as exc:
        raise MathBlockError(exc.message, line) from exc
    scale = min(1.0, content_width / drawing.width, (frame_height * 0.9) / drawing.height)
    effective = size * scale
    if effective < MATH_MIN_EFFECTIVE_PT:
        raise MathBlockError(
            f"수식이 가용 폭 {content_width:.0f}pt보다 넓어(원래 {drawing.width:.0f}pt) 글자 {effective:.1f}pt까지 줄어듭니다"
            f"(최소 {MATH_MIN_EFFECTIVE_PT:.0f}pt). 수식을 정의·전개 등 두 개 이상의 `$$` 블록으로 나눠 쓰세요.", line)
    return MathFlowable(drawing, scale, math_tokens["space_before"], math_tokens["space_after"], line), scale

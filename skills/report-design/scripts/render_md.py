#!/usr/bin/env python3
"""Render Markdown (.md) — including DDS-annotated Markdown and Obsidian notes —
directly to A4 editorial documents or 16:9 presentation slides using orthogonal
{layout, theme}.ttl files and diagram-design style native vector diagrams."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))

from diagram_components import (
    DIAGRAM_VARIANTS,
    EXTENDED_DIAGRAM_VARIANTS,
    LABEL_MIN_PT,
    LabelFloorError,
    LABEL_SCALE_RANGE,
    diagram_text_factor,
    slide_ladder,
    DiagramFlowable,
    parse_extended_diagram,
    validate_diagram,
)
from PIL import Image as PILImage
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab import rl_config
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.graphics import renderPDF
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus.flowables import PageBreakIfNotEmpty, KeepInFrame as _KeepInFrame
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    HRFlowable,
    Image as RLImage,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from ttl_loader import load_concepts, load_design_system
import flow_columns as fc
import footnotes as fn
from math_block import PAGES_WITH_MATH, MathBlockError, build_math_flowable, collect_math_block, reject_inline_dollars
from ratio_fit import FIT_PASSES, RatioFit
from svg_diagrams import SvgOverflow, SvgWordOverflow, PROCESS_MIN_LANE_PAD, SVG_DIAGRAM_VARIANTS, build_svg_diagram


WIDESCREEN = (13.333 * 72, 7.5 * 72)

DDS_DECISION_SEMANTICS = {"Decision"}
DDS_HYPOTHESIS_SEMANTICS = {"Assumption", "Claim", "Hypothesis", "DecisionQuestion"}
DDS_CALLOUT_SEMANTICS = {"Policy", "Constraint", "Risk", "Rationale", "Critique", "UnresolvedIssue", "Requirement", "Problem"}
# Korean box labels for promoted DDS semantics (unknown names fall back to the semantic name).
DDS_SEMANTIC_LABELS = {
    "Assumption": "가정", "Claim": "주장", "Hypothesis": "가설", "DecisionQuestion": "결정 질문",
    "Policy": "정책", "Constraint": "제약", "Risk": "리스크", "Rationale": "근거", "Critique": "비평",
    "UnresolvedIssue": "미결", "Requirement": "요구사항", "Problem": "문제",
}


def parse_args():
    p = argparse.ArgumentParser(description="Render Markdown (.md) with {layout, theme}.ttl to A4 PDF or 16:9 slides.")
    p.add_argument("--input", "-i", required=True, type=Path, help="Input Markdown file (.md)")
    p.add_argument("--output", "-o", required=True, type=Path, help="Output PDF path")
    p.add_argument("--layout", default="document", help="Layout name ('document'|'landscape'|'slide') or path to layout .ttl")
    p.add_argument("--theme", default="editorial", help="Theme name ('editorial'|'corporate') or path to theme .ttl")
    p.add_argument("--font-dir", default=Path.home() / "Library/Fonts", type=Path)
    p.add_argument("--expect-pages", type=int)
    p.add_argument("--allow-blank-pages", action="store_true", help="빈(고아) 페이지 검사를 끈다")
    p.add_argument("--table-align", choices=["section", "off"], default="off",
                   help="section: tables with the same header labels in one H1/H2 section share column widths; off: size each table alone")
    p.add_argument("--table-grid", type=int, default=0,
                   help="Snap table column lines to N equal grid cells across the text width (0 = off)")
    p.add_argument("--table-merge", choices=["auto", "off"], default="off",
                   help="auto: merge leading blank table cells into the cell above (row span); off: keep every cell")
    p.add_argument("--section-break", choices=["off", "fit", "h2", "h3"], default=None,
                   help="Document layouts. fit: a # / ## section that would overflow the current page starts on a new page "
                        "(sections that fit share a page); h2: every # / ## section after the first starts a new page; "
                        "h3: also at ###. Overrides frontmatter 'section_break'. Default off")
    p.add_argument("--concepts", action="append", default=[], metavar="TTL",
                   help="Visualization concepts TTL (skos:Concept + rd:semanticColor) for '~Name' references; repeatable, "
                        "first file wins, then frontmatter 'concepts:', then the built-in concepts")
    p.add_argument("--export-png-dir", type=Path, help="Optional directory for per-page PNG export")
    p.add_argument("--png-dpi", type=int, default=144, help="PNG DPI (144 = exact 1920x1080 for 16:9 slides)")
    return p.parse_args()


def _hex(v):
    return colors.HexColor(v)


def register_fonts(tokens, font_dir):
    files = tokens["font_files"]
    wanted = {"DS-Regular": files["regular"], "DS-Semibold": files["semibold"], "DS-Bold": files["bold"]}
    missing = [str(font_dir / fn) for fn in wanted.values() if not (font_dir / fn).exists()]
    if missing:
        raise FileNotFoundError("Missing Korean fonts: " + ", ".join(missing))
    for name, fn in wanted.items():
        pdfmetrics.registerFont(TTFont(name, str(font_dir / fn)))
    # Tie the faces into families so inline **bold** (<b>) switches to DS-Bold. Without this ReportLab
    # keeps the base face and Markdown bold renders as regular text. No italic face: italic stays upright.
    for base in ("DS-Regular", "DS-Semibold", "DS-Bold"):
        registerFontFamily(base, normal=base, bold="DS-Bold", italic=base, boldItalic="DS-Bold")


def build_styles(tokens, mode):
    typo = tokens["typography"]
    c = tokens["color"]

    def st(name, font, key, color, align=TA_LEFT, **kw):
        spec = typo[key]
        kw.setdefault("spaceBefore", spec["space_before"])
        kw.setdefault("spaceAfter", spec["space_after"])
        return ParagraphStyle(
            name,
            fontName=font,
            fontSize=spec["size"],
            leading=spec["leading"],
            textColor=_hex(color),
            wordWrap="CJK",
            alignment=align,
            **kw,
        )

    sub_role = "subhead" if mode == "slide" else "h3"
    base = {
        "eyebrow": st("md_eyebrow", "DS-Semibold", "small", c["accent"], spaceBefore=1, spaceAfter=1),
        "subtitle": st("md_subtitle", "DS-Regular", "body", c["muted"], spaceBefore=0, spaceAfter=4),
        "body": st("md_body", "DS-Regular", "body", c["text"]),
        "callout_label": st("md_callout_label", "DS-Bold", sub_role, c["primary"], spaceBefore=0, spaceAfter=2),
        "small": st("md_small", "DS-Regular", "small", c["text"]),
        "small_bold": st("md_small_bold", "DS-Semibold", "small", c["text"]),
        "table_header": st("md_table_head", "DS-Semibold", "small", c["white"]),
        "metric": st("md_metric", "DS-Bold", "metric", c["accent"], TA_CENTER, spaceBefore=2, spaceAfter=2),
        "metric_label": st("md_metric_label", "DS-Semibold", "small", c["muted"], TA_CENTER, spaceBefore=0, spaceAfter=1),
        "metric_caption": st("md_metric_cap", "DS-Regular", "small", c["muted"], TA_CENTER, spaceBefore=0, spaceAfter=0),
        "badge_label": st("md_badge", "DS-Bold", sub_role, c["white"], TA_LEFT, spaceBefore=0, spaceAfter=0),
        "hypo_label": st("md_hypo", "DS-Semibold", sub_role, c["text"], TA_LEFT, spaceBefore=0, spaceAfter=0),
        "body_cell": st("md_body_cell", "DS-Regular", "body", c["text"], spaceBefore=0, spaceAfter=0),
    }

    if mode == "document":
        base.update({
            "h1": st("md_h1", "DS-Bold", "h1", c["primary"]),
            "h2": st("md_h2", "DS-Bold", "h2", c["primary"]),
            "h3": st("md_h3", "DS-Semibold", "h3", c["text"]),
            "h4": st("md_h4", "DS-Semibold", "h4", c["muted"]),
        })
    else:
        base.update({
            "cover": st("md_cover", "DS-Bold", "cover", c["primary"]),
            "headline": st("md_headline", "DS-Bold", "headline", c["primary"]),
            "subhead": st("md_subhead", "DS-Semibold", "subhead", c["text"]),
            # Optional role: layouts without `lead` fall back to body size.
            "lead": st("md_lead", "DS-Regular", "lead" if "lead" in typo else "body", c["muted"]),
        })
    return base


_CELL_BR = re.compile(r"<br\s*/?>", re.I)


def table_cell_md(text, accent_hex=None):
    """Table-cell inline Markdown: <br>, <br/>, <br /> (any case) become line breaks inside the cell."""
    marked = _CELL_BR.sub("\x01BR\x01", text)
    return inline_md(marked, accent_hex).replace("\x01BR\x01", "<br/>")


def inline_md(text, accent_hex=None):
    """Convert inline Markdown (bold, italic, code, links, Obsidian wikilinks) to ReportLab XML."""
    text = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[(?!\^)([^\]]+)\]\(([^)]+)\)", r"\1", text)  # `[^1](...)` is a footnote marker, not a link

    code_spans = []

    def _stash_code(m):
        code_spans.append(escape(m.group(1)))
        return f"\x00CODE{len(code_spans) - 1}\x00"

    text = re.sub(r"`([^`]+)`", _stash_code, text)
    # Template placeholders such as `<!-- 단계명 -->` are authoring notes, not content.
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()
    marks = []

    def _keep_mark(xml):
        marks.append(xml)
        return f"\x00FN{len(marks) - 1}\x00"

    text = fn.stash(text, _keep_mark)
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text)

    for idx, xml in enumerate(marks):
        text = text.replace(f"\x00FN{idx}\x00", xml)
    for idx, code in enumerate(code_spans):
        color_attr = f' color="{accent_hex}"' if accent_hex else ""
        text = text.replace(f"\x00CODE{idx}\x00", f'<font name="DS-Semibold"{color_attr}>{code}</font>')
    return text.replace("\\n", "<br/>").replace("\n", "<br/>")


# A list item ending in `{page=12}` is a leader line: name, dotted leader, right-aligned page.
_PAGE_MARK = re.compile(r"\s*\{page=\s*([^{}\s][^{}]{0,15}?)\s*\}\s*$")


class LeaderLine(Flowable):
    """Table-of-contents line: `name ······ 12`.

    The name wraps inside (width - page number - minimum leader); the dotted leader and the
    page number sit on the name's last line, the number flush with the right edge. Dots are
    placed on a grid counted from the right edge so stacked lines line up.
    """

    def __init__(self, text_xml, page, style, indent=0.0, dot_color=None):
        super().__init__()
        self.para = Paragraph(text_xml, style)
        self.page = page
        self.style = style
        self.indent = indent
        self.dot_color = dot_color or style.textColor

    def wrap(self, avail_width, avail_height):
        fs = self.style.fontSize
        self.num_w = pdfmetrics.stringWidth(self.page, self.style.fontName, fs)
        self.gap = fs * 0.5
        self.min_lead = fs * 2.0
        self.text_w = max(fs * 4.0, avail_width - self.indent - self.num_w - 2 * self.gap - self.min_lead)
        _, h = self.para.wrap(self.text_w, avail_height)
        self.width, self.height = avail_width, h
        return avail_width, h

    def getSpaceBefore(self):
        return self.style.spaceBefore

    def getSpaceAfter(self):
        return self.style.spaceAfter

    def _last_line(self):
        """(x where the last line's text ends, baseline y of the last line) in flowable coordinates."""
        bl = self.para.blPara
        lines = bl.lines
        last = lines[-1]
        extra = last[0] if bl.kind == 0 else last.extraSpace
        first = bl if bl.kind == 0 else lines[0]
        off = first.fontSize if rl_config.paraFontSizeHeightOffset else getattr(first, "ascent", first.fontSize)
        base = self.para.height - off - (len(lines) - 1) * self.style.leading
        return self.indent + self.text_w - extra, base

    def draw(self):
        c = self.canv
        self.para.drawOn(c, self.indent, 0)
        end_x, base = self._last_line()
        fs = self.style.fontSize
        c.saveState()
        c.setFont(self.style.fontName, fs)
        c.setFillColor(self.style.textColor)
        c.drawRightString(self.width, base, self.page)
        c.setFillColor(self.dot_color)
        pitch = fs * 0.5
        dot_w = pdfmetrics.stringWidth(".", self.style.fontName, fs)
        x = self.width - self.num_w - self.gap - dot_w
        self.dots = 0
        while x >= end_x + self.gap:
            c.drawString(x, base, ".")
            self.dots += 1
            x -= pitch
        c.restoreState()


class AccentBlock(Flowable):
    """Left-accent vertical bar container for callouts and metric cards."""

    def __init__(self, children, tokens, accent_color=None):
        super().__init__()
        self.children = children
        self.tokens = tokens
        self.accent_color = accent_color or tokens["color"]["accent"]
        self.width = self.height = 0

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        inset = self.tokens["spacing"]["accent_inset"]
        inner = avail_width - inset
        h = 0.0
        for child in self.children:
            h += child.getSpaceBefore()
            _, ch = child.wrap(inner, avail_height)
            h += ch + child.getSpaceAfter()
        self.height = h
        return avail_width, h

    def draw(self):
        c = self.canv
        inset = self.tokens["spacing"]["accent_inset"]
        c.saveState()
        c.setStrokeColor(_hex(self.accent_color))
        c.setLineWidth(2.0)
        c.line(0, 0, 0, self.height)
        cursor = self.height
        for child in self.children:
            cursor -= child.getSpaceBefore()
            _, ch = child.wrap(self.width - inset, self.height)
            cursor -= ch
            child.drawOn(c, inset, cursor)
            cursor -= child.getSpaceAfter()
        c.restoreState()


class SlideHeaderFlowable(Flowable):
    """Fixed-slot slide header so every slide's headline sits on the exact same reading line."""

    EYEBROW_SLOT_H = 14.0
    BOTTOM_GAP = 18.0

    def __init__(self, eyebrow, headline, style):
        super().__init__()
        self.eyebrow_p = Paragraph(inline_md(eyebrow), style["eyebrow"]) if eyebrow else None
        self.headline_p = Paragraph(inline_md(headline), style["headline"])
        self.width = self.height = 0
        self._eyebrow_h = 0.0
        self._headline_h = 0.0

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        if self.eyebrow_p is not None:
            _, self._eyebrow_h = self.eyebrow_p.wrap(avail_width, avail_height)
        _, self._headline_h = self.headline_p.wrap(avail_width, avail_height)
        self.height = self.EYEBROW_SLOT_H + self._headline_h + self.BOTTOM_GAP
        return avail_width, self.height

    def draw(self):
        c = self.canv
        c.saveState()
        if self.eyebrow_p is not None:
            self.eyebrow_p.drawOn(c, 0, self.height - self._eyebrow_h)
        headline_y = self.height - self.EYEBROW_SLOT_H - self._headline_h
        self.headline_p.drawOn(c, 0, headline_y)
        c.restoreState()


class FlowableStack(Flowable):
    """Container for a vertical stack of flowables inside multi-column or 2x2 grid cells."""

    def __init__(self, children, tokens, boxed=False, pad=12.0, min_height=None, top_rule_color=None, pin_last=False):
        super().__init__()
        self.children = children
        self.tokens = tokens
        self.boxed = boxed
        self.pad = pad if boxed else 0.0
        self.min_height = min_height
        self.top_rule_color = top_rule_color
        # When stretched, the last child sits on the bottom edge (e.g. a closing callout).
        self.pin_last = pin_last
        self.width = self.height = 0
        self._child_h = []

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        pad = self.pad
        inner = avail_width - 2 * pad
        self._child_h = [child.wrap(inner, avail_height)[1] for child in self.children]
        h = 2 * pad + sum(
            child.getSpaceBefore() + ch + child.getSpaceAfter() for child, ch in zip(self.children, self._child_h)
        )
        self.height = max(h, self.min_height or 0.0)
        return avail_width, self.height

    def draw(self):
        c = self.canv
        pad = self.pad
        c.saveState()
        if self.boxed:
            c.setFillColor(_hex(self.tokens["color"]["surface"]))
            c.setStrokeColor(_hex(self.tokens["color"]["border"]))
            c.setLineWidth(0.6)
            c.rect(0, 0, self.width, self.height, stroke=1, fill=1)
            if self.top_rule_color:
                c.setFillColor(_hex(self.top_rule_color))
                c.rect(0, self.height - 2.2, self.width, 2.2, stroke=0, fill=1)
        cursor = self.height - pad
        last = len(self.children) - 1
        for idx, (child, ch) in enumerate(zip(self.children, self._child_h)):
            if self.pin_last and idx == last:
                child.drawOn(c, pad, pad)
                break
            cursor -= child.getSpaceBefore() + ch
            cx = pad
            if getattr(child, "_rd_center", False) and getattr(child, "width", 0) and child.width < self.width - 2 * pad:
                cx = pad + (self.width - 2 * pad - child.width) / 2.0
            child.drawOn(c, cx, cursor)
            cursor -= child.getSpaceAfter()
        c.restoreState()


class CoverSlideFlowable(Flowable):
    """Dedicated 16:9 editorial cover slide with vertical centering and accent rule."""

    def __init__(self, meta, tokens, style, frame_height):
        super().__init__()
        self.meta = meta
        self.tokens = tokens
        self.style = style
        self.frame_height = frame_height
        self.width = self.height = 0
        self._items = []
        self._total_h = 0.0

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        self.height = min(avail_height, self.frame_height)
        items = []
        if self.meta.get("eyebrow"):
            items.append((Paragraph(inline_md(self.meta["eyebrow"]), self.style["eyebrow"]), 8.0))
        items.append((Paragraph(inline_md(self.meta["title"]), self.style["cover"]), 10.0))
        if self.meta.get("subtitle"):
            items.append((Paragraph(inline_md(self.meta["subtitle"]), self.style["subtitle"]), 0.0))

        measured = []
        total = 0.0
        for idx, (p, gap) in enumerate(items):
            _, ph = p.wrap(avail_width - 18.0, avail_height)
            measured.append((p, ph, gap if idx < len(items) - 1 else 0.0))
            total += ph + (gap if idx < len(items) - 1 else 0.0)
        self._items = measured
        self._total_h = total
        return avail_width, self.height

    def draw(self):
        c = self.canv
        c.saveState()
        top_y = (self.height + self._total_h) * 0.52
        bot_y = top_y - self._total_h
        c.setStrokeColor(_hex(self.tokens["color"]["accent"]))
        c.setLineWidth(3.0)
        c.line(0, bot_y - 4.0, 0, top_y + 4.0)

        cursor = top_y
        for p, ph, gap in self._items:
            cursor -= ph
            p.drawOn(c, 16.0, cursor)
            cursor -= gap
        c.restoreState()


# ── Markdown + Diagram Block Parsing ─────────────────────────────────────────

def _limits_name(mode):
    """Diagram limit set for the layout being rendered: presentation, landscape (A4 wide) or document."""
    if mode == "slide":
        return "presentation"
    return "landscape" if ORIENTATION == "landscape" else "document"


def _parse_frontmatter(text):
    meta = {}
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return meta, text
    lines = text.splitlines()
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return meta, text
    for line in lines[1:end]:
        m = re.match(r"^\s*([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not m:
            continue
        k = m.group(1).strip()
        v = m.group(2).strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in {"'", '"'}:
            v = v[1:-1]
        meta[k] = v
    return meta, "\n".join(lines[end + 1 :])


def _strip_accent_flag(text):
    s = text.strip()
    if s.endswith(" *") or s == "*":
        return s[:-1].strip(), True
    return s, False


def _strip_tone_flag(text):
    s = text.strip()
    tone = None
    for flag, val in (("~muted", "muted"), ("~paper_2", "paper_2"), ("~white", "white"), ("~divided", "divided")):
        if flag in s:
            s = s.replace(flag, "").strip()
            tone = val
    return s, tone


def _parse_diagram_options(rest, variant):
    """Options after ```diagram <variant>: shadow=on|off (default off, flat cards) and label=NN% (text scale, default 100%).

    Returns (shadow, label_scale)."""
    shadow, label = False, 1.0
    lo, hi = LABEL_SCALE_RANGE
    for tok in rest.split():
        m = re.match(r"^shadow=(on|off)$", tok, re.I)
        if m:
            shadow = m.group(1).lower() == "on"
            continue
        m = re.match(r"^label=(.*)$", tok, re.I)
        if m:
            pm = re.match(r"^(\d{1,3})%$", m.group(1))
            if not pm:
                raise ValueError(f"diagram {variant}: '{tok}' must be a whole percentage such as label=85%")
            pct = int(pm.group(1))
            if not lo <= pct <= hi:
                raise ValueError(f"diagram {variant}: label={pct}% is outside {lo}%..{hi}% (the label scale only shrinks "
                                 f"text; limits are tuned at 100%)")
            label = pct / 100.0
            continue
        raise ValueError(f"diagram {variant}: unknown option '{tok}' (supported: shadow=on|off, label=NN%, wrap=on|off for tree, "
                         f"group=<key> or scale=fixed for architecture/schema)")
    if shadow and variant in SVG_DIAGRAM_VARIANTS:
        raise ValueError(f"diagram {variant}: shadow=on applies to native diagrams only, not {variant}")
    return shadow, label


def _split_wrap_option(rest, variant):
    """Take wrap=on|off (v0.9.8, tree only) out of the fence options; returns (other options, wrap)."""
    wrap, keep = False, []
    for tok in rest.split():
        m = re.match(r"^wrap=(on|off)$", tok, re.I)
        if m:
            if variant != "tree":
                raise ValueError(f"diagram {variant}: wrap=on applies to tree only (second-level nodes in two rows)")
            wrap = m.group(1).lower() == "on"
        else:
            keep.append(tok)
    return " " + " ".join(keep), wrap


# v0.9.8 (issue #3): one scale for a set of diagrams. group=<key> draws every diagram with that key at the smallest
# height-fit scale any of them needs; scale=fixed is one unnamed group for the whole deck. SVG maps only (see below).
SCALE_GROUP_VARIANTS = ("architecture", "schema")
SCALE_DECK_KEY = "scale=fixed"


FILL_VARIANTS = ("architecture", "schema", "process", "matrix", "tree")  # v0.9.11 fill=height


def _split_fill_option(rest, variant):
    """Take fill=height|off (v0.9.11) out of the fence options; returns (other options, True / False / None = layout default)."""
    fill, keep = None, []
    for tok in rest.split():
        m = re.match(r"^fill=(.*)$", tok, re.I)
        if not m:
            keep.append(tok)
            continue
        val = m.group(1).lower()
        if val not in ("height", "off"):
            raise ValueError(f"diagram {variant}: '{tok}' is not supported; use fill=height (fill the slide body / cell height "
                             f"with the text size kept) or fill=off")
        if variant not in FILL_VARIANTS:
            raise ValueError(f"diagram {variant}: {tok} applies to {', '.join(FILL_VARIANTS)} (other native diagrams already "
                             f"grow their cards to the slide height)")
        fill = val == "height"
    return " " + " ".join(keep), fill


def _split_scale_option(rest, variant):
    """Take group=<key> / scale=fixed (v0.9.8) out of the fence options; returns (other options, group key or None)."""
    key, keep = None, []
    for tok in rest.split():
        m = re.match(r"^(group|scale)=(.*)$", tok, re.I)
        if not m:
            keep.append(tok)
            continue
        name, val = m.group(1).lower(), m.group(2)
        if name == "scale" and val.lower() != "fixed":
            raise ValueError(f"diagram {variant}: '{tok}' is not supported; use scale=fixed (one scale for the whole deck) "
                             f"or group=<key> (one scale per key); for a smaller text use label=NN%")
        if name == "group" and not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", val):
            raise ValueError(f"diagram {variant}: '{tok}' needs a key of 1-32 letters, digits, '-' or '_' (group=arch-flow)")
        if key is not None:
            raise ValueError(f"diagram {variant}: use one of scale=fixed or group=<key>, once")
        if variant not in SCALE_GROUP_VARIANTS:
            why = ("its lane grid fits by lane padding (85% floor)" if variant == "process" else
                   "it keeps document-size text and its own height limit" if variant == "matrix" else
                   "native diagrams are never scaled to a cell height")
            raise ValueError(f"diagram {variant}: {tok} applies to architecture and schema only ({why})")
        key = SCALE_DECK_KEY if name == "scale" else val
    return " " + " ".join(keep), key


def parse_diagram_block(variant, body_text, mode, label=1.0, wrap=False):
    """Parse lightweight Markdown-native diagram DSL into validated diagram dict."""
    if variant in EXTENDED_DIAGRAM_VARIANTS:
        data = parse_extended_diagram(variant, body_text)
        data.setdefault("eyebrow", variant.upper())
        if wrap:
            data["wrap"] = True
        validate_diagram(data, _limits_name(mode), f"diagram({variant})", label)
        return data
    lines = [ln.rstrip() for ln in body_text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    data = {"type": "diagram", "variant": variant}
    kv_keys = {"eyebrow", "title", "caption", "direction", "center", "center_label", "connect", "foundation"}

    def _consume_kv(ln):
        m = re.match(r"^([a-z_]+)\s*:\s*(.+)$", ln.strip())
        if not m or m.group(1) not in kv_keys:
            return False
        k, v = m.group(1), m.group(2).strip()
        if k == "center":
            data["center_label"] = v
        elif k == "connect":
            data["connect"] = v.lower() not in {"false", "no", "0"}
        elif k == "foundation":
            parts = [p.strip() for p in v.split("|")]
            fnd = {"title": parts[0]}
            if len(parts) > 1 and parts[1]:
                fnd["body"] = parts[1]
            data["foundation"] = fnd
        else:
            data[k] = v
        return True

    if variant == "steps":
        nodes = []
        for ln in lines:
            if _consume_kv(ln):
                continue
            s = re.sub(r"^\s*[-*]\s+", "", ln)
            s, is_accent = _strip_accent_flag(s)
            s, tone = _strip_tone_flag(s)
            parts = [p.strip() for p in s.split("|")]
            node = {}
            if is_accent:
                node["accent"] = True
            if tone == "muted":
                node["tone"] = "muted"
            cleaned = []
            for p in parts:
                if p.lower().startswith("items:"):
                    node["items"] = [it.strip() for it in p[6:].split(";") if it.strip()]
                else:
                    cleaned.append(p)
            if len(cleaned) == 1:
                node["title"] = cleaned[0]
            elif len(cleaned) == 2:
                node["title"], node["body"] = cleaned[0], cleaned[1].replace("\\n", "\n")
            elif len(cleaned) == 3:
                node["eyebrow"], node["title"], node["body"] = cleaned[0], cleaned[1], cleaned[2].replace("\\n", "\n")
            elif len(cleaned) >= 4:
                node["eyebrow"], node["title"], node["footer"], node["caption"] = cleaned[:4]
            nodes.append(node)
        data["nodes"] = nodes

    elif variant == "boundary":
        zones = []
        current = None
        for ln in lines:
            if _consume_kv(ln):
                continue
            zm = re.match(r"^\[(.+)\]$", ln.strip())
            if zm:
                header = zm.group(1).strip()
                header, is_accent = _strip_accent_flag(header)
                header, flag = _strip_tone_flag(header)
                current = {"title": header, "items": []}
                if is_accent:
                    current["accent"] = True
                if flag == "divided":
                    current["style"] = "divided"
                    current["tone"] = "white"
                elif flag in {"muted", "paper_2"}:
                    current["tone"] = "paper_2"
                elif flag == "white":
                    current["tone"] = "white"
                zones.append(current)
                continue
            if current is not None:
                s = re.sub(r"^\s*[-*]\s+", "", ln)
                parts = [p.strip() for p in s.split("|")]
                item = {"title": parts[0]}
                if len(parts) > 1 and parts[1]:
                    item["body"] = parts[1].replace("\\n", "\n")
                current["items"].append(item)
        data["zones"] = zones

    elif variant == "pipeline":
        stages = []
        for ln in lines:
            if _consume_kv(ln):
                continue
            s = re.sub(r"^\s*[-*]\s+", "", ln)
            s, is_accent = _strip_accent_flag(s)
            parts = [p.strip() for p in s.split("|")]
            stg = {}
            if is_accent:
                stg["accent"] = True
            if len(parts) == 2:
                stg["title"], stg["slot_value"] = parts[0], parts[1]
            elif len(parts) == 3:
                stg["eyebrow"], stg["title"], stg["slot_value"] = parts[0], parts[1], parts[2]
            elif len(parts) >= 4:
                stg["eyebrow"], stg["title"], stg["slot_label"], stg["slot_value"] = parts[:4]
            stages.append(stg)
        data["stages"] = stages

    elif variant == "layers":
        layers = []
        for ln in lines:
            if _consume_kv(ln):
                continue
            s = re.sub(r"^\s*[-*]\s+", "", ln)
            s, is_accent = _strip_accent_flag(s)
            s, tone = _strip_tone_flag(s)
            parts = [p.strip() for p in s.split("|")]
            layer = {}
            if is_accent:
                layer["accent"] = True
            if tone == "muted":
                layer["tone"] = "muted"
            cleaned = []
            for p in parts:
                if p.lower().startswith("items:"):
                    layer["items"] = [it.strip() for it in p[6:].split(";") if it.strip()]
                else:
                    cleaned.append(p)
            if len(cleaned) == 1:
                layer["title"] = cleaned[0]
            elif len(cleaned) == 2:
                if "items" in layer:
                    layer["label"], layer["title"] = cleaned[0], cleaned[1]
                else:
                    layer["title"], layer["body"] = cleaned[0], cleaned[1]
            elif len(cleaned) >= 3:
                layer["label"], layer["title"], layer["body"] = cleaned[0], cleaned[1], cleaned[2]
            layers.append(layer)
        data["layers"] = layers

    elif variant == "cycle":
        nodes = []
        for ln in lines:
            if _consume_kv(ln):
                continue
            s = re.sub(r"^\s*[-*]\s+", "", ln)
            s, is_accent = _strip_accent_flag(s)
            parts = [p.strip() for p in s.split("|")]
            node = {}
            if is_accent:
                node["accent"] = True
            if len(parts) == 1:
                node["title"] = parts[0]
            elif len(parts) == 2:
                node["title"], node["body"] = parts[0], parts[1]
            elif len(parts) >= 3:
                node["eyebrow"], node["title"], node["body"] = parts[0], parts[1], parts[2]
            nodes.append(node)
        data["nodes"] = nodes

    data.setdefault("eyebrow", variant.upper())
    validate_diagram(data, _limits_name(mode), f"diagram({variant})", label)
    return data


def _parse_metrics_block(body_text):
    items = []
    for ln in body_text.splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        s = re.sub(r"^[-*]\s+", "", s)
        parts = [p.strip() for p in s.split("|")]
        if len(parts) >= 3:
            items.append({"label": parts[0], "value": parts[1], "caption": parts[2]})
        elif len(parts) == 2:
            items.append({"label": parts[0], "value": parts[1], "caption": ""})
    return items


def _parse_dds_comment(line):
    m = re.match(r"^\s*<!--\s*dds\s+(\{.*\})\s*-->\s*$", line)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return {}


def parse_markdown(md_text, mode):
    """Parse Markdown (+ Obsidian callouts + DDS comments + diagram/metrics fences) into blocks."""
    meta, body = _parse_frontmatter(md_text)
    lines = body.splitlines()
    line_offset = len(md_text.splitlines()) - len(lines)  # frontmatter lines, so math errors name the line in the file
    blocks = []
    i = 0
    pending_dds = None
    pending_eyebrow = None

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        dds_meta = _parse_dds_comment(line)
        if dds_meta is not None:
            pending_dds = dds_meta
            i += 1
            continue

        em = re.match(r"^\s*<!--\s*eyebrow\s*:\s*(.+?)\s*-->\s*$", line, re.I)
        if em:
            pending_eyebrow = em.group(1).strip()
            i += 1
            continue

        if re.match(r"^\s*<!--\s*pagebreak\s*-->\s*$", line, re.I):
            blocks.append({"kind": "pagebreak"})
            pending_dds = None
            i += 1
            continue

        flow_mode = fc.parse_flow_marker(line, line_offset + i + 1)  # v0.10.0, before comments are dropped
        if flow_mode:
            blocks.append({"kind": "flow", "mode": flow_mode, "source_line": line_offset + i + 1})
            i += 1
            continue

        if re.match(r"^\s*<!--.*-->\s*$", line):
            i += 1
            continue

        if re.match(r"^\s*<!--", line) and "-->" not in line:
            # Multi-line HTML comment: skip through the closing marker.
            while i < len(lines) and "-->" not in lines[i]:
                i += 1
            i += 1
            continue

        if re.fullmatch(r"---+", stripped):
            # Slides: `---` separates slides. Documents: a thematic break (rule);
            # use `<!-- pagebreak -->` for an explicit page break.
            blocks.append({"kind": "pagebreak" if mode == "slide" else "rule"})
            pending_dds = None
            i += 1
            continue

        fm = re.match(r"^(`{3,})\s*(.*)$", stripped)
        if fm:
            fence_ticks = len(fm.group(1))
            info = fm.group(2).strip()
            fence_lines = []
            i += 1
            while i < len(lines) and not re.match(rf"^`{{{fence_ticks},}}\s*$", lines[i].strip()):
                fence_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            content = "\n".join(fence_lines)
            dm = re.match(rf"^diagram\s+({'|'.join(sorted(DIAGRAM_VARIANTS | SVG_DIAGRAM_VARIANTS))})\b", info, re.I)
            cm = re.match(r"^columns\s+(\d+)\b(.*)$", info, re.I)
            gm = re.match(r"^grid\s+2x2\b", info, re.I)
            wrap = False
            if dm:  # v0.9.8 wrap=on|off: a tree whose second-level nodes overflow the row goes to two rows
                opts, wrap = _split_wrap_option(info[dm.end():], dm.group(1).lower())
                opts, scale_group = _split_scale_option(opts, dm.group(1).lower())
                opts, fill = _split_fill_option(opts, dm.group(1).lower())
            shadow, label = _parse_diagram_options(opts, dm.group(1).lower()) if dm else (False, 1.0)
            if dm and dm.group(1).lower() in SVG_DIAGRAM_VARIANTS:
                sblk = {"kind": "svgdiagram", "variant": dm.group(1).lower(), "content": content}
                if label != 1.0:
                    sblk["label_scale"] = label
                if scale_group:
                    sblk["scale_group"] = scale_group
                if fill is not None:
                    sblk["fill"] = fill
                blocks.append(sblk)
            elif dm:
                ddata = parse_diagram_block(dm.group(1).lower(), content, mode, label, wrap)
                if shadow:
                    ddata["shadow"] = True
                if label != 1.0:
                    ddata["label_scale"] = label
                if fill is not None:
                    ddata["fill"] = fill
                blocks.append({"kind": "diagram", "data": ddata})
            elif cm:
                ncols = int(cm.group(1))
                if not COLUMNS_MIN <= ncols <= COLUMNS_MAX:  # v0.9.11: 2-4 (was 2-3; any other count was printed as code)
                    raise ValueError(f"columns {ncols}: use {COLUMNS_MIN}-{COLUMNS_MAX} cells")
                cols = [c.strip() for c in re.split(r"^\s*\|\|\|\s*$", content, flags=re.M) if c.strip()]
                if len(cols) != ncols:  # v0.9.11: extra cells were dropped silently, missing ones left the row short
                    raise ValueError(f"columns {ncols}: found {len(cols)} cells separated by '|||'; write {ncols} cells or "
                                     f"use columns {min(max(len(cols), COLUMNS_MIN), COLUMNS_MAX)}")
                ratio, bare, frame_none = _parse_column_options(cm.group(2), ncols)
                blocks.append({"kind": "columns", "ncols": int(cm.group(1)), "ratio": ratio, "bare": bare,
                               "frame_none": frame_none, "cells": cols})
            elif gm:
                cells = [c.strip() for c in re.split(r"^\s*\|\|\|\s*$", content, flags=re.M) if c.strip()]
                blocks.append({"kind": "grid2x2", "cells": cells[:4]})
            elif info.lower() == "metrics":
                metrics = _parse_metrics_block(content)
                if metrics:
                    blocks.append({"kind": "metrics", "items": metrics})
            else:
                blocks.append({"kind": "code", "text": content})
            pending_dds = None
            continue

        # Display math: a stand-alone `$$` line opens, the next stand-alone `$$` closes (v0.10.0).
        if stripped.startswith("$$"):
            if stripped != "$$":
                reject_inline_dollars(stripped, line_offset + i + 1)
            if mode == "slide":
                raise MathBlockError("슬라이드(--layout slide)는 아직 수식 블록을 검증하지 않아 지원하지 않습니다. "
                                     "A4 document 레이아웃에서 사용하세요.", line_offset + i + 1)
            text, i, start = collect_math_block(lines, i, line_offset)
            blocks.append({"kind": "math", "text": text, "source_line": start})
            pending_dds = None
            continue

        if fn.DEF_RE.match(line):
            items, i = fn.parse_definitions(lines, i)
            blocks.append({"kind": "footnotes", "items": items})
            pending_dds = None
            continue

        # Standalone Markdown image: ![caption](path)
        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", stripped)
        if im:
            blocks.append({"kind": "image", "caption": im.group(1).strip(), "path": im.group(2).strip()})
            pending_dds = None
            i += 1
            continue

        # Headings (# through ####)
        # ##### and ###### render as H4 (the deepest level the layout defines).
        hm = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if hm:
            level = min(len(hm.group(1)), 4)
            raw_title = hm.group(2).strip()
            eyebrow = pending_eyebrow
            pending_eyebrow = None
            if "::" in raw_title and not eyebrow:
                eb, rest = raw_title.split("::", 1)
                eyebrow, raw_title = eb.strip(), rest.strip()
            blocks.append({"kind": "heading", "level": level, "text": raw_title, "eyebrow": eyebrow})
            pending_dds = None
            i += 1
            continue

        # Blockquote / Obsidian Callout
        if stripped.startswith(">"):
            q_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            first = q_lines[0].strip() if q_lines else ""
            cm = re.match(r"^\[!([A-Za-z0-9_-]+)\]\s*(.*)$", first)
            if cm:
                ctype = cm.group(1).lower()
                label = cm.group(2).strip() or ctype.upper()
                q_body = "\n".join(q_lines[1:]).strip()
                if ctype == "decision":
                    blocks.append({"kind": "decision", "label": label, "body": q_body})
                elif ctype == "hypothesis":
                    blocks.append({"kind": "hypothesis", "label": label, "body": q_body})
                else:
                    blocks.append({"kind": "callout", "label": label, "body": q_body})
            else:
                if len(q_lines) >= 2 and q_lines[0].startswith("**") and q_lines[0].endswith("**"):
                    label = q_lines[0].strip("* ").strip()
                    q_body = "\n".join(q_lines[1:]).strip()
                else:
                    label = ""
                    q_body = "\n".join(q_lines).strip()
                blocks.append({"kind": "callout", "label": label, "body": q_body})
            pending_dds = None
            continue

        # Pipe Table
        if "|" in stripped and i + 1 < len(lines) and re.match(r"^\s*\|?[\s:-]+\|[\s|:-]*$", lines[i + 1].strip()):
            def _split_row(r):
                r = r.strip()
                if r.startswith("|"):
                    r = r[1:]
                if r.endswith("|"):
                    r = r[:-1]
                return [c.strip() for c in r.split("|")]

            header = _split_row(lines[i])
            seps = _split_row(lines[i + 1])
            aligns = []
            for sp in seps[: len(header)]:
                sp = sp.replace(" ", "")
                aligns.append("center" if sp.startswith(":") and sp.endswith(":") and len(sp) > 1
                              else "right" if sp.endswith(":") else "left")
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip() and "|" in lines[i] and not fn.DEF_RE.match(lines[i]):
                row = _split_row(lines[i])
                if len(row) < len(header):
                    row += [""] * (len(header) - len(row))
                rows.append(row[: len(header)])
                i += 1
            tblk = {"kind": "table", "columns": header, "rows": rows}
            if any(a != "left" for a in aligns):
                tblk["align"] = aligns + ["left"] * (len(header) - len(aligns))
            blocks.append(tblk)
            pending_dds = None
            continue

        # Checklist or Bullet List
        if re.match(r"^[-*]\s+\[[ xX]\]\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+\[[ xX]\]\s+", lines[i]):
                checked = bool(re.match(r"^\s*[-*]\s+\[[xX]\]", lines[i]))
                txt = re.sub(r"^\s*[-*]\s+\[[ xX]\]\s+", "", lines[i]).strip()
                items.append((checked, txt))
                i += 1
            blocks.append({"kind": "checklist", "items": items})
            pending_dds = None
            continue

        if re.match(r"^([-*]|\d+\.)\s+", stripped):
            items = []
            ordered = bool(re.match(r"^\d+\.\s+", stripped))
            leader = []  # (page or None, indent level) per item; kept only if some item has {page=..}
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                raw = lines[i].replace("\t", "    ")
                txt = re.sub(r"^\s*([-*]|\d+\.)\s+", "", raw).strip()
                pm = _PAGE_MARK.search(txt)
                if pm:
                    txt = txt[:pm.start()].rstrip()
                leader.append((pm.group(1).strip() if pm else None, min(3, (len(raw) - len(raw.lstrip(" "))) // 2)))
                items.append(txt)
                i += 1
            blk_l = {"kind": "list", "ordered": ordered, "items": items, "levels": [lv for _, lv in leader]}
            if any(pg for pg, _ in leader):
                blk_l["leader"] = leader
            blocks.append(blk_l)
            pending_dds = None
            continue

        # Normal paragraph (with optional DDS semantic promotion)
        p_lines = []
        while i < len(lines):
            cur = lines[i].strip()
            if (
                not cur
                or cur.startswith("#")
                or cur.startswith(">")
                or cur.startswith("```")
                or cur.startswith("$$")
                or re.fullmatch(r"---+", cur)
                or re.match(r"^([-*]|\d+\.)\s+", cur)
                or re.match(r"^<!--", cur)
                or fn.DEF_RE.match(lines[i])
                or ("|" in cur and i + 1 < len(lines) and re.match(r"^\s*\|?[\s:-]+\|[\s|:-]*$", lines[i + 1].strip()))
            ):
                # Stop only after at least one line is taken; a first line that no earlier branch
                # consumed (e.g. '#해시태그') becomes paragraph text so the loop always advances.
                if p_lines:
                    break
            p_lines.append(cur)
            i += 1
        para_text = " ".join(p_lines)

        if pending_dds:
            # DDS render.py writes the compact keys "sem" / "p"; older notes use "semantic" / "presentation".
            sems = set(pending_dds.get("semantic", pending_dds.get("sem", [])) or [])
            pres = str(pending_dds.get("presentation", pending_dds.get("p", "")) or "").lower()
            if sems & DDS_DECISION_SEMANTICS or pres == "decision":
                blocks.append({"kind": "decision", "label": "결정", "body": para_text})
            elif sems & DDS_HYPOTHESIS_SEMANTICS:
                lbl = next(iter(sems & DDS_HYPOTHESIS_SEMANTICS))
                blocks.append({"kind": "hypothesis", "label": DDS_SEMANTIC_LABELS.get(lbl, lbl), "body": para_text})
            elif sems & DDS_CALLOUT_SEMANTICS or pres == "callout":
                lbl = next(iter(sems & DDS_CALLOUT_SEMANTICS), "참고")
                blocks.append({"kind": "callout", "label": DDS_SEMANTIC_LABELS.get(lbl, lbl), "body": para_text})
            else:
                blocks.append({"kind": "paragraph", "text": para_text})
            pending_dds = None
        else:
            blocks.append({"kind": "paragraph", "text": para_text})

    return meta, blocks


# ── Heading & Headline Contracts ─────────────────────────────────────────────

def validate_structure(meta, blocks, mode):
    """Enforce mode-specific heading rules:
    - document: hierarchical headings (H1 <= 1 at top, no level skips such as H1 -> H3 or H2 -> H4)
    - slide: every slide must have exactly one top headline (# or ##, or frontmatter title on slide 1)
    """
    if mode == "document":
        has_h1 = bool(meta.get("title"))
        current_level = 1 if has_h1 else 0
        for blk in blocks:
            if blk["kind"] != "heading":
                continue
            lvl = blk["level"]
            if lvl == 1:
                if has_h1:
                    raise ValueError(
                        f"Document mode allows at most one H1 title (duplicate H1: '{blk['text']}'); use ## for sections"
                    )
                has_h1 = True
                current_level = 1
                continue
            if current_level == 0 and lvl > 2:
                raise ValueError(
                    f"Document heading hierarchy violated: H{lvl} ('{blk['text']}') cannot appear before H1/H2"
                )
            if current_level > 0 and lvl > current_level + 1:
                raise ValueError(
                    f"Document heading hierarchy violated: jumped from H{current_level} to H{lvl} ('{blk['text']}')"
                )
            current_level = lvl
    else:
        # Split blocks into slides by pagebreak
        slides = [[]]
        for blk in blocks:
            if blk["kind"] == "pagebreak":
                slides.append([])
            else:
                slides[-1].append(blk)

        for idx, sblocks in enumerate(slides, start=1):
            headlines = [b for b in sblocks if b["kind"] == "heading" and b["level"] in {1, 2}]
            has_cover = idx == 1 and bool(meta.get("title"))
            total_headlines = len(headlines) + (1 if has_cover else 0)
            if total_headlines == 0:
                raise ValueError(
                    f"Slide {idx} is missing a headline: every slide in slide layout requires a top # or ## headline"
                )
            if total_headlines > 1:
                raise ValueError(
                    f"Slide {idx} has {total_headlines} headlines; use at most one # or ## headline per slide (use ### for subheads)"
                )


TABLE_MERGE = False
ORIENTATION = "portrait"  # set from the layout before parsing; "landscape" selects the landscape diagram limits
CONCEPT_PATHS = []  # --concepts files, highest priority first
SECTION_BREAK = None  # None = take frontmatter 'section_break' (default off); "off" | "fit" | "h2" | "h3"


def mark_sections(blocks, level=2):
    """section_break: fit — put a section_mark block before each heading of level <= `level`."""
    out = []
    for blk in blocks:
        if blk["kind"] == "heading" and blk["level"] <= level:
            out.append({"kind": "section_mark"})
        out.append(blk)
    return out


class _SectionMark(Flowable):
    """Zero-size marker; _keep_sections() groups the flowables that follow it."""

    def wrap(self, aw, ah):
        return 0, 0

    def draw(self):
        pass


class SectionKeep(KeepTogether):
    """Keep a whole section on one page when it fits; if it would overflow from mid-page, start a new page.

    Unlike plain KeepTogether, a section taller than a page that already starts at the top of a page
    is split in place (no empty page in front of it).
    """

    def __init__(self, flowables, page_h):
        super().__init__(flowables)
        self._page_h = page_h

    def _measure(self, aW, aH):
        # KeepTogether.wrap reports 0xffffff to force a split, so nested containers (heading groups)
        # are measured by their real content height (_H) instead.
        total, prev_after = 0.0, 0.0
        for idx, f in enumerate(self._content):
            _, h = f.wrapOn(self.canv, aW, aH)
            if isinstance(f, KeepTogether):
                h = f._H
            before = f.getSpaceBefore() if idx else 0.0
            total += h + max(before, prev_after)
            prev_after = f.getSpaceAfter()
        return total

    def split(self, aW, aH):
        content = self._content[:]
        # The first piece of a split is added without further splitting, so lead with an action
        # flowable (as KeepTogether does) rather than a nested container.
        if aH >= self._page_h - 1.0 or self._measure(aW, aH) <= aH:
            return [self.NullActionFlowable()] + content
        return [PageBreak()] + content


def _keep_sections(story, page_h):
    out, group = [], None
    for f in story:
        if isinstance(f, _SectionMark):
            if group:
                out.append(SectionKeep(group, page_h))
            group = []
            continue
        if isinstance(f, PageBreak) and group is not None:
            if group:
                out.append(SectionKeep(group, page_h))
            group = None
            out.append(f)
            continue
        (group if group is not None else out).append(f)
    if group:
        out.append(SectionKeep(group, page_h))
    return out


def apply_section_breaks(blocks, level):
    """Insert a pagebreak block before each heading of level <= `level`, except the first one.

    A thematic rule (`---`) right before such a heading is dropped (the new page already separates),
    and an explicit `<!-- pagebreak -->` already there is not doubled.
    """
    out, seen = [], False
    for blk in blocks:
        if blk["kind"] == "heading" and blk["level"] <= level:
            if seen:
                while out and out[-1]["kind"] == "rule":
                    out.pop()
                if not out or out[-1]["kind"] != "pagebreak":
                    out.append({"kind": "pagebreak"})
            seen = True
        out.append(blk)
    return out
SPAN_MAX_ROWS = 6  # a merged block never spans more rows than this


def _leading_blank_spans(rows):
    """Vertical SPAN commands for leading blank cells (row index offset +1 for header).

    A blank cell merges into the cell above only when every cell to its left in the
    same row is blank too, so only hierarchical leading columns merge; a blank value
    in a later column (meaning "no value") stays as its own cell.
    """
    cmds = []
    ncol = max((len(r) for r in rows), default=0)
    for j in range(ncol):
        start = None
        for i, r in enumerate(rows + [None]):
            cont = (
                r is not None and i > 0
                and all(not str(r[k]).strip() for k in range(min(j + 1, len(r))))
            )
            if cont:
                if start is None:
                    start = i - 1
            elif start is not None:
                # chunk long runs so a spanned block can still break across pages
                # split into equal chunks (never a lone 1-row remainder left unmerged)
                n = i - start
                parts = -(-n // SPAN_MAX_ROWS)
                a = start
                for k in range(parts):
                    size = n // parts + (1 if k < n % parts else 0)
                    if size > 1:
                        cmds.append(("SPAN", (j, a + 1), (j, a + size)))
                    a += size
                start = None
    return cmds


TABLE_ALIGN = False
ALLOW_BLANK_PAGES = False
ALIGN_TOLERANCE = 0.12  # max per-column width-share gap for tables to count as alike


def _parse_column_options(rest, ncols):
    """Options after `columns N`, in any order:
      4/6              grid columns per cell (layout grid, default 10 columns); 2:3 or 35:65 = ratio snapped to the nearest grid columns
      bare             cells holding a diagram or image lose their card/panel (text cells keep theirs)
      bare=all         every cell loses its card/panel
      bare=1 / bare=1,2   only the listed cells (1-based) lose it
      frame=none       figures also lose their own frame (grey rounded panel, border, top label); default frame=keep
    `bare` only removes the column card around a cell; a diagram keeps its own frame as in A4 unless frame=none.
    Other words are ignored as before v0.9.2. Returns (spec or None, bare, frame_none) where spec is ("spans"|"ratio", numbers) and
    bare is None, "figures", "all" or a set of cell numbers."""
    ratio, bare, frame_none = None, None, False
    for tok in rest.split():
        low = tok.lower()
        if low == "bare":
            bare = "figures"
        elif low.startswith("bare="):
            val = low[5:]
            if val == "all":
                bare = "all"
            elif re.fullmatch(r"\d(?:,\d)*", val) and all(1 <= int(n) <= ncols for n in val.split(",")):
                bare = {int(n) for n in val.split(",")}
            else:
                raise ValueError(f"columns {ncols} {tok}: use bare, bare=all, or bare=<cell numbers 1-{ncols}> like bare=1,2")
        elif low.startswith("frame="):
            if low[6:] not in ("none", "keep"):
                raise ValueError(f"columns {ncols} {tok}: use frame=none (figures without their frame) or frame=keep (default)")
            frame_none = low[6:] == "none"
        elif re.fullmatch(r"[\d:./]+", tok):
            ratio = _parse_column_ratio(tok, ncols)
    return ratio, bare, frame_none


def _parse_column_ratio(token, ncols):
    """`4/6` -> ("spans", [4, 6]) (grid columns used per cell); `2:3` or `35:65` -> ("ratio", [2.0, 3.0]) (snapped to the nearest
    grid columns later, see _resolve_column_spans). Only the form is checked here: the grid size comes from the layout."""
    if "/" in token and ":" in token:
        raise ValueError(f"columns {ncols} {token}: use 'a/b' (grid columns) or 'a:b' (ratio), not both")
    if "/" in token:
        try:
            spans = [int(p) for p in token.split("/")]
        except ValueError:
            raise ValueError(f"columns {ncols} {token}: grid columns must be whole numbers joined by '/' (example: 4/6)") from None
        kind, nums = "spans", spans
    else:
        try:
            nums = [float(p) for p in token.split(":")]
        except ValueError:
            raise ValueError(f"columns {ncols} {token}: ratio must be numbers joined by ':' (example: 2:3)") from None
        kind = "ratio"
    if len(nums) != ncols:
        raise ValueError(f"columns {ncols} {token}: needs {ncols} numbers (found {len(nums)}), example: "
                         + COLUMN_EXAMPLES[ncols][kind != "spans"])
    return kind, nums


def _resolve_column_spans(spec, n_grid):
    """(kind, numbers) -> grid columns per cell. `a/b` is taken as written (each >= 1, total <= n_grid, so 4/6 on a 10-column grid
    uses all of it and 3/4 leaves the right 3 columns empty). `a:b` is scaled to the whole grid and snapped to whole columns
    (largest remainder, ties to the earlier cell), so 2:3 -> 4/6 and 35:65 -> 4/6 on 10 columns; a cell that would get 0 columns is an error."""
    kind, nums = spec
    label = "/".join(f"{n:g}" for n in nums) if kind == "spans" else ":".join(f"{n:g}" for n in nums)
    if any(n <= 0 for n in nums):
        raise ValueError(f"columns {label}: every cell needs more than 0 {'grid columns' if kind == 'spans' else 'share'}")
    if kind == "spans":
        if sum(nums) > n_grid:
            raise ValueError(f"columns {label}: uses {sum(nums)} grid columns but the layout grid has {n_grid}")
        return list(nums)
    total = float(sum(nums))
    exact = [n / total * n_grid for n in nums]
    spans = [int(e) for e in exact]
    for i in sorted(range(len(nums)), key=lambda i: (-(exact[i] - spans[i]), i))[: n_grid - sum(spans)]:
        spans[i] += 1
    if min(spans) < 1:
        raise ValueError(f"columns {label}: a cell would get 0 of the {n_grid} grid columns; use a less lopsided ratio")
    return spans


def _grid_widths(spans, grid, content_width):
    """(cell widths, gap) in pt. The grid spans the content width: column = column_px * s, gap = gap_px * s, s = content_width / grid width."""
    grid_w_px = grid["reference_width_px"] - 2 * grid["margin_px"]
    k = content_width / grid_w_px
    col, gap = grid["column_px"] * k, grid["gap_px"] * k
    return [n * col + (n - 1) * gap for n in spans], gap


def _header_key(columns):
    """Normalized header labels: drop parenthesized codes, spaces and case."""
    return tuple(re.sub(r"\s+|\(.*?\)", "", str(c)).lower() for c in columns)


def _align_section_tables(blocks, total_w):
    """Give similar tables inside one section (H1/H2) the same column widths.

    Tables are alike when they have the same column count and either the same header
    labels or a similar content-length profile (each column's natural width share
    differs by at most ALIGN_TOLERANCE of the table width). Alike tables are sized
    once from all their rows, so their column lines match.
    """
    sections, cur = [], []
    for blk in blocks:
        if blk["kind"] == "heading" and blk["level"] <= 2:
            sections.append(cur)
            cur = []
        elif blk["kind"] == "table":
            cur.append(blk)
    sections.append(cur)
    for tables in sections:
        clusters = []  # [ncols, header_key, shares, members]
        for t in tables:
            n = len(t["columns"])
            shares = [w / total_w for w in _smart_col_widths(t["columns"], t["rows"], total_w)]
            key = _header_key(t["columns"])
            for cl in clusters:
                if cl[0] == n and (cl[1] == key or max(abs(a - b) for a, b in zip(cl[2], shares)) <= ALIGN_TOLERANCE):
                    cl[3].append(t)
                    break
            else:
                clusters.append([n, key, shares, [t]])
        for _, _, _, members in clusters:
            if len(members) < 2:
                continue
            rows = [r for t in members for r in t["rows"]]
            widths = _smart_col_widths(members[0]["columns"], rows, total_w)
            for t in members:
                t["col_widths"] = widths


TABLE_GRID = 0  # column lines snap to this many equal grid cells across the text width (0 = off)


def _snap_to_grid(widths, total_w, cells):
    """Move each column boundary to the nearest grid line so tables share vertical lines.

    Every column keeps at least one grid cell; tables with more columns than cells
    are left as they are.
    """
    n = len(widths)
    if not cells or n > cells or n < 2:
        return widths
    unit = total_w / cells
    acc, bounds = 0.0, []
    for w in widths[:-1]:
        acc += w
        bounds.append(round(acc / unit))
    # keep boundaries strictly increasing with room for the remaining columns
    for k in range(n - 1):
        lo = (bounds[k - 1] if k else 0) + 1
        hi = cells - (n - 1 - k)
        bounds[k] = min(max(bounds[k], lo), hi)
    edges = [0] + bounds + [cells]
    return [(edges[k + 1] - edges[k]) * unit for k in range(n)]


def _metric_col_widths(columns, rows, total_w, cell_font, head_font, size, pad_x):
    """Academic tables (v0.10.0): column widths from measured text. Every column gets at least its widest unbreakable word
    (long URLs/identifiers count by their first 12 characters, they may break); spare width goes to the columns whose full
    one-line text is longest, so numeric/short columns stay tight and descriptive columns wrap."""
    n = len(columns)
    columns, rows = [fn.plain(v) for v in columns], [[fn.plain(v) for v in r] for r in rows]
    mn, pref = [], []
    for c in range(n):
        cells = [(columns[c], head_font)] + [(re.sub(r"[*`_]|\[([^\]]*)\]\([^)]*\)", r"\1", r[c]), cell_font) for r in rows]
        lo = hi = 0.0
        for text, font in cells:
            whole = pdfmetrics.stringWidth(text, font, size)
            atoms = [a for a in re.split(r"\s+", text) if a] or [""]
            widest = max(pdfmetrics.stringWidth(a[:12] if len(a) > 18 else a, font, size) for a in atoms)
            lo, hi = max(lo, widest), max(hi, whole)
        mn.append(lo + 2 * pad_x + 1.0)
        pref.append(max(hi, lo) + 2 * pad_x + 1.0)
    if sum(mn) >= total_w:  # cannot honour every minimum: share the width by the minima
        return [total_w * m / sum(mn) for m in mn]
    if sum(pref) <= total_w:  # everything fits on one line: spare width follows the preferred widths
        extra = total_w - sum(pref)
        return [p + extra * p / sum(pref) for p in pref]
    widths = list(mn)  # water-filling: short columns reach their one-line width first, the rest share what is left
    room = total_w - sum(mn)
    open_cols = sorted((c for c in range(n) if pref[c] > widths[c] + 1e-9), key=lambda c: pref[c] - widths[c])
    while open_cols and room > 1e-9:
        share = room / len(open_cols)
        c = open_cols[0]
        need = pref[c] - widths[c]
        if need <= share:
            widths[c] += need
            room -= need
            open_cols.pop(0)
        else:
            for c in open_cols:
                widths[c] += share
            room = 0.0
    return widths


def _smart_col_widths(columns, rows, total_w):
    def _visual_len(s):
        return sum(1.7 if ord(ch) > 127 else 1.0 for ch in s)

    n = len(columns)
    columns, rows = [fn.plain(v) for v in columns], [[fn.plain(v) for v in r] for r in rows]
    scores = []
    for c_idx in range(n):
        col_lens = [_visual_len(columns[c_idx]) * 1.1] + [_visual_len(r[c_idx]) for r in rows]
        scores.append(max(8.0, min(65.0, (max(col_lens) + sum(col_lens) / len(col_lens)) * 0.5)))
    total_s = sum(scores)
    raw = [total_w * (s / total_s) for s in scores]
    min_w = total_w * max(0.11, 0.45 / n)
    clamped = [max(min_w, w) for w in raw]
    scale = total_w / sum(clamped)
    return [w * scale for w in clamped]


def _keep_with_next(flowable):
    """Mark a heading (and its trailing spacer) so it never ends a page without the following block."""
    flowable._rd_heading = True
    return flowable


COLUMNS_MIN, COLUMNS_MAX = 2, 4  # `columns N` cells (v0.9.11: 4 added, same layout rules as 2 and 3)
COLUMN_EXAMPLES = {2: ("4/6", "2:3"), 3: ("3/4/3", "3:4:3"), 4: ("2/2/3/3", "1:1:1:2")}  # (grid spans, ratio) shown in errors
GLUE_FILL_LIMIT = 0.88  # a heading+paragraph+figure group taller than this share of a page is not glued
GLUE_TABLES = False  # tables split across pages by nature, so they are never glued to the heading and paragraph above


def _flow_height(flowables, width, avail_h):
    """Stacked height of flowables (heights plus inter-flowable spacing), measured without a canvas."""
    total, prev_after = 0.0, 0.0
    for idx, f in enumerate(flowables):
        _, h = f.wrap(width, avail_h)
        if isinstance(f, KeepTogether):
            h = f._H
        before = f.getSpaceBefore() if idx else 0.0
        total += h + max(before, prev_after)
        prev_after = f.getSpaceAfter()
    return total


def _shrink_to_glue(group, extra, width, page_h, target=None):
    """v0.9.9: an A4 SVG figure drawn at the layout ladder (title = body) can be a little taller than the v0.9.8 one, so a
    heading + description + figure group that used to fit a page no longer does and the figure would leave its heading
    behind. Scale the figure down by the ratio that fits (centred, v0.9.10), but no text below 4.0pt (_rd_min_scale);
    otherwise the group is not glued (the figure starts the next page, as before v0.9.9)."""
    target = page_h * GLUE_FILL_LIMIT if target is None else target
    natives = [f for f in extra if isinstance(f, DiagramFlowable)]
    if len(natives) == 1:
        # v0.9.11: a native diagram is drawn at the ratio that fits (laid out wider, DiagramFlowable.wrap), its smallest
        # text not below 4.0pt; when even that does not fit, it is not glued
        d = natives[0]
        d.wrap(width, page_h)
        keep = d.fit_h
        over = _flow_height(group + extra, width, page_h) - target
        if over <= 0:
            return False
        d.fit_h = d.nat_h - over - 0.5
        if _flow_height(group + extra, width, page_h) > target:
            d.fit_h = keep
            d.wrap(width, page_h)
            return False
        d.fit_why = " to stay with its heading"
        return True
    svgs = [f for f in extra if isinstance(f, SvgFlowable) and getattr(f, "_rd_min_scale", 1.0) < 1.0]
    if len(svgs) != 1:
        return False
    svg = svgs[0]
    over = _flow_height(group + extra, width, page_h) - target
    s = (svg.height - over - 0.5) / svg.height
    if s >= 1.0:
        return False
    if s >= svg._rd_min_scale:
        svg.width, svg.height = svg.width * s, svg.height * s
        svg.hAlign = "CENTER"
        print(f"diagram: scaled to {s:.0%} to stay with its heading (v0.9.10)", file=sys.stderr)
        return True
    return False


def _glue_headings(story, glue_figures=False, width=None, page_h=None):
    """Merge each run of heading flowables with the next block into one KeepTogether.

    ReportLab's keepWithNext cannot chain KeepTogether containers (_ktAllow rejects them),
    so a heading followed by a diagram would otherwise be stranded at the bottom of a page.
    With glue_figures, a single explanatory paragraph between the heading and a figure (diagram, chart,
    image or table) joins the group too: when the figure moves to the next page, its heading and
    description go with it instead of being left alone at the bottom of the previous page.
    """
    out = []
    i, n = 0, len(story)
    while i < n:
        f = story[i]
        if not getattr(f, "_rd_heading", False):
            out.append(f)
            i += 1
            continue
        group = []
        while i < n and getattr(story[i], "_rd_heading", False):
            group.extend(story[i]._content if isinstance(story[i], KeepTogether) else [story[i]])
            i += 1
        if i < n and not isinstance(story[i], PageBreak):
            nxt = story[i]
            group.extend(nxt._content if isinstance(nxt, KeepTogether) else [nxt])
            i += 1
            if glue_figures and getattr(nxt, "_rd_para", False):
                j = i
                spacer = None
                if j < n and getattr(story[j], "_rd_para", False):  # the paragraph's trailing spacer
                    spacer, j = story[j], j + 1
                if j < n and getattr(story[j], "_rd_fig", False):
                    fig = story[j]
                    extra = ([spacer] if spacer is not None else []) + (fig._content if isinstance(fig, KeepTogether) else [fig])
                    # Only glue when the whole group leaves clear room on a page; a group that fills (or
                    # overflows) the page would leave a mostly empty page or an orphan one (v0.8.0 behaviour).
                    # v0.9.9: while everything before still fits page 1 (no page break yet), the group lands under it and
                    # has only the rest of page 1; try shrinking (or the v0.9.8 drawing) for that space first.
                    first = (width is not None and page_h is not None
                             and not any(isinstance(o, (PageBreak, KeepTogether)) for o in out))  # the first group only
                    room = page_h - _flow_height(out, width, page_h) if first else 0.0
                    first = first and 0.0 < room < page_h - 4.0  # v0.9.10: also when page 1 has more room than the 88% limit
                    # the spacer after the figure must fit too, or it alone opens a blank page 2
                    tail = story[j + 1].height if (j + 1 < n and isinstance(story[j + 1], Spacer)) else 0.0
                    if first and _flow_height(out + group + extra, width, page_h) > page_h - 4.0 - tail \
                            and _shrink_to_glue(out + group, extra, width, page_h, page_h - 4.0 - tail):
                        group.extend(extra)
                        i = j + 1
                    elif width is None or page_h is None or _flow_height(group + extra, width, page_h) <= page_h * GLUE_FILL_LIMIT:
                        group.extend(extra)
                        i = j + 1
                    elif _shrink_to_glue(group, extra, width, page_h):
                        group.extend(extra)
                        i = j + 1
        out.append(KeepTogether(group))
    return out


_DATA_KIND_NOTE = {"conceptual": "개념도 · 실측값 아님", "synthetic": "가상 데이터"}


def _svgchart_caption(data):
    """Caption + data nature (v0.10.0): conceptual / synthetic / measured with its source, so a figure never reads as data it is not."""
    kind = data.get("data_kind")
    if not kind:
        return data.get("caption")
    if kind == "measured":
        note = f"실측 · {data['source']} ({data['source_locator']})"
    else:
        note = _DATA_KIND_NOTE[kind]
        if data.get("source"):
            note += f" · {data['source']}"
    cap = data.get("caption")
    return f"{cap} [{note}]" if cap else f"[{note}]"


def _prepare_svgchart(ddata, tokens, base_dir):
    """Load the Plot of a ```diagram svgchart``` block: safe read, role mapping per `theme:`, vector drawing, glyph check."""
    import svg_chart
    src = svg_chart.resolve_asset(ddata["path"], base_dir)
    text = svg_chart.prepare_svg(src, ddata.get("theme", "inherit"), tokens)
    drawing = _svg_text_drawing(text)
    from reportlab.graphics import shapes
    chars = set()

    def walk(node):
        for ch in getattr(node, "contents", None) or []:
            if isinstance(ch, shapes.String):
                chars.update(ch.text)
            walk(ch)
    walk(drawing)
    miss = fc.missing_glyphs("".join(sorted(chars)))
    for font, lost in miss.items():
        print(f"diagram(svgchart): {src.name}: font {font} has no glyph for {len(lost)} character(s): {''.join(lost)[:20]}",
              file=sys.stderr)
    sizes = []

    def sizes_of(node):
        for ch in getattr(node, "contents", None) or []:
            if isinstance(ch, shapes.String) and ch.text.strip():
                sizes.append(ch.fontSize)
            sizes_of(ch)
    sizes_of(drawing)
    vb = re.search(r'viewBox\s*=\s*"\s*[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)', text)
    wm = re.search(r'<svg[^>]*\swidth\s*=\s*"([\d.]+)(?:px)?"', text)
    units = float(vb.group(1)) if vb else (float(wm.group(1)) if wm else None)
    out = dict(ddata, _drawing=drawing, _min_font=min(sizes) if sizes else None, _units_w=units)
    cap = _svgchart_caption(ddata)
    if cap:
        out["caption"] = cap
    return out


def _load_svg_drawing(path):
    """Read an SVG as a ReportLab Drawing (vector) with svglib."""
    try:
        from svglib.svglib import svg2rlg
    except ImportError as exc:
        raise RuntimeError(
            "SVG 그림에는 svglib가 필요합니다. scripts/setup_venv.sh를 다시 실행하거나 pip install svglib 하세요."
        ) from exc
    drawing = svg2rlg(str(path))
    if drawing is None or not drawing.width or not drawing.height:
        raise ValueError(f"SVG를 읽지 못했습니다: {path}")
    _add_svg_arrowheads(drawing, path)
    _apply_svg_text_weights(drawing, path)
    _theme_svg_fonts(drawing)
    return drawing


def _svg_local(tag):
    return tag.rsplit("}", 1)[-1]


def _svg_prop(elem, name):
    """Presentation property from the attribute or from the inline style attribute."""
    for part in (elem.get("style") or "").split(";"):
        if ":" in part:
            key, value = part.split(":", 1)
            if key.strip() == name:
                return value.strip()
    return elem.get(name)


def _svg_numbers(text):
    return [float(v) for v in re.findall(r"-?\d*\.?\d+(?:[eE][-+]?\d+)?", text or "")]


def _svg_marker_outline(marker):
    """(points, fill) of a marker's first polygon or straight-line path; None when it has curves or relative commands."""
    for child in marker.iter():
        tag = _svg_local(child.tag)
        if tag == "polygon":
            nums = _svg_numbers(child.get("points"))
            return list(zip(nums[0::2], nums[1::2])), _svg_prop(child, "fill") or _svg_prop(marker, "fill")
        if tag == "path":
            tokens = re.findall(r"[A-Za-z]|-?\d*\.?\d+(?:[eE][-+]?\d+)?", child.get("d", ""))
            pts, cmd, cur, i = [], None, (0.0, 0.0), 0
            while i < len(tokens):
                tok = tokens[i]
                if tok.isalpha():
                    cmd = tok
                    i += 1
                    if cmd in "Zz":
                        continue
                    if cmd not in "MLHV":
                        return None
                    continue
                if cmd == "M" or cmd == "L":
                    cur = (float(tokens[i]), float(tokens[i + 1]))
                    i += 2
                elif cmd == "H":
                    cur = (float(tokens[i]), cur[1])
                    i += 1
                elif cmd == "V":
                    cur = (cur[0], float(tokens[i]))
                    i += 1
                else:
                    return None
                pts.append(cur)
            return pts, _svg_prop(child, "fill") or _svg_prop(marker, "fill")
    return None


def _svg_end_points(elem, tag):
    """Coordinates of a line/polyline/path element as (x, y) pairs in its own user space (first and last points used)."""
    if tag == "line":
        return [(float(elem.get("x1", 0)), float(elem.get("y1", 0))), (float(elem.get("x2", 0)), float(elem.get("y2", 0)))]
    if tag == "polyline":
        nums = _svg_numbers(elem.get("points"))
        return list(zip(nums[0::2], nums[1::2]))
    return None


def _add_svg_arrowheads(drawing, svg_path):
    """svglib drops SVG markers (marker-start / marker-end). Draw those arrowheads as filled polygons
    next to their line so they keep the SVG's position and direction. Unsupported cases are skipped with a warning."""
    import math
    import xml.etree.ElementTree as ET
    from reportlab.graphics import shapes

    root = ET.parse(str(svg_path)).getroot()
    markers = {m.get("id"): m for m in root.iter() if _svg_local(m.tag) == "marker" and m.get("id")}
    targets = []  # (svg element, tag, marker ids for start/end, stroke color, stroke width)
    for elem in root.iter():
        tag = _svg_local(elem.tag)
        if tag not in ("line", "polyline", "path"):
            continue
        refs = {}
        for name in ("marker-start", "marker-end"):
            value = _svg_prop(elem, name) or ""
            m = re.search(r"url\(\s*['\"]?#([^'\")\s]+)", value)
            if m:
                refs[name] = m.group(1)
        if refs:
            targets.append((elem, tag, refs))
    if not targets:
        return

    shape_list = []  # (parent group, shape) in document order
    def collect(node):
        for child in getattr(node, "contents", None) or []:
            if isinstance(child, (shapes.Line, shapes.PolyLine, shapes.Path)):
                shape_list.append((node, child))
            collect(child)
    collect(drawing)
    if len(shape_list) < len(targets):
        print(f"경고: SVG 화살표 {len(targets)}개 중 일부를 대응하는 선에 맞출 수 없어 건너뜁니다.", file=sys.stderr)
        return

    for (elem, tag, refs), (parent, shape) in zip(targets, shape_list):
        pts = ([(shape.x1, shape.y1), (shape.x2, shape.y2)] if isinstance(shape, shapes.Line)
               else list(zip(shape.points[0::2], shape.points[1::2])))
        svg_pts = _svg_end_points(elem, tag)
        if svg_pts is not None and (abs(svg_pts[0][0] - pts[0][0]) > 0.01 or abs(svg_pts[0][1] - pts[0][1]) > 0.01):
            print(f"경고: SVG 화살표 대응 실패({tag}), 건너뜁니다.", file=sys.stderr)
            continue
        if len(pts) < 2:
            continue
        stroke = _svg_prop(elem, "stroke") or "#000000"
        width = float(_svg_prop(elem, "stroke-width") or 1.0)
        for name, at_start in (("marker-start", True), ("marker-end", False)):
            if name not in refs:
                continue
            marker = markers.get(refs[name])
            outline = _svg_marker_outline(marker) if marker is not None else None
            if outline is None:
                print(f"경고: 화살표 머리 {refs[name]}을(를) 그릴 수 없어 건너뜁니다(곡선 또는 지원하지 않는 모양).", file=sys.stderr)
                continue
            poly, fill = outline
            ref_x = float(marker.get("refX", 0))
            ref_y = float(marker.get("refY", 0))
            scale = width if marker.get("markerUnits", "strokeWidth") == "strokeWidth" else 1.0
            orient = marker.get("orient", "auto")
            if at_start:
                tip, nxt = pts[0], pts[1]
            else:
                tip, nxt = pts[-1], pts[-2]
            # Direction of travel: forward along the path at the end, forward (start -> next) at the start.
            dx, dy = (nxt[0] - tip[0], nxt[1] - tip[1]) if at_start else (tip[0] - nxt[0], tip[1] - nxt[1])
            norm = (dx * dx + dy * dy) ** 0.5
            if norm == 0:
                continue
            ux, uy = dx / norm, dy / norm
            if at_start and orient == "auto-start-reverse":
                ux, uy = -ux, -uy
            if orient not in ("auto", "auto-start-reverse"):
                try:
                    ang = float(orient) * 3.141592653589793 / 180.0
                    ux, uy = math.cos(ang), math.sin(ang)
                except ValueError:
                    pass
            nx, ny = -uy, ux
            flat = []
            for qx, qy in poly:
                lx, ly = (qx - ref_x) * scale, (qy - ref_y) * scale
                flat += [tip[0] + lx * ux + ly * nx, tip[1] + lx * uy + ly * ny]
            color = fill if fill and fill not in ("none", "context-stroke") else stroke
            try:
                fill_color = colors.HexColor(color)
            except Exception:
                fill_color = colors.black
            arrow = shapes.Polygon(flat, fillColor=fill_color, strokeColor=None, strokeWidth=0)
            index = next(i for i, c in enumerate(parent.contents) if c is shape)
            parent.contents.insert(index + 1, arrow)


def _svg_css_rules(root):
    """(selector, declarations) pairs from every <style> element, comments and @import removed."""
    css = "".join(_svg_local(e.tag) == "style" and (e.text or "") or "" for e in root.iter())
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"@import[^;]*;", "", css)
    rules = []
    for sels, body in re.findall(r"([^{}]+)\{([^}]*)\}", css):
        decls = {}
        for part in body.split(";"):
            if ":" in part:
                key, value = part.split(":", 1)
                decls[key.strip()] = value.strip()
        for sel in sels.split(","):
            if sel.strip():
                rules.append((sel.strip(), decls))
    return rules


def _svg_compound_matches(comp, elem):
    tag = re.match(r"[A-Za-z][\w-]*", comp)
    if tag and _svg_local(elem.tag) != tag.group(0):
        return False
    if any(elem.get("id") != i for i in re.findall(r"#([\w-]+)", comp)):
        return False
    classes = (elem.get("class") or "").split()
    return all(c in classes for c in re.findall(r"\.([\w-]+)", comp))


def _svg_selector_matches(selector, elem, parents):
    """Simple selectors only: compound parts joined by descendant combinators."""
    parts = selector.split()
    if not parts or not _svg_compound_matches(parts[-1], elem):
        return False
    idx, node = len(parts) - 2, parents.get(elem)
    while idx >= 0 and node is not None:
        if _svg_compound_matches(parts[idx], node):
            idx -= 1
        node = parents.get(node)
    return idx < 0


def _svg_own_weight(elem, rules, parents):
    """font-weight declared on this element: presentation attribute < matching CSS rules (by specificity) < style attribute."""
    value = elem.get("font-weight")
    matched = []
    for order, (sel, decls) in enumerate(rules):
        if "font-weight" in decls and _svg_selector_matches(sel, elem, parents):
            spec = sum(100 for _ in re.findall(r"#", sel)) + sum(10 for _ in re.findall(r"\.", sel))
            matched.append((spec, order, decls["font-weight"]))
    if matched:
        value = sorted(matched)[-1][2]
    for part in (elem.get("style") or "").split(";"):
        if ":" in part:
            key, val = part.split(":", 1)
            if key.strip() == "font-weight":
                value = val.strip()
    return value


def _svg_weight_value(value):
    if value is None:
        return None
    v = str(value).strip().lower()
    if v == "bold":
        return 700
    if v == "normal":
        return 400
    try:
        return int(float(v))
    except ValueError:
        return None


def _apply_svg_text_weights(drawing, svg_path):
    """svglib ignores font weights given by CSS classes and does not always carry numeric weights into the
    font name. Resolve each <text>'s weight from attribute, <style> rules, and inline style (closest ancestor wins),
    then map it: 600 and up to 699 -> DS-Semibold, 700 and up -> DS-Bold, otherwise DS-Regular."""
    import xml.etree.ElementTree as ET
    from reportlab.graphics import shapes

    root = ET.parse(str(svg_path)).getroot()
    parents = {child: parent for parent in root.iter() for child in parent}
    rules = _svg_css_rules(root)
    texts = []
    for elem in root.iter():
        if _svg_local(elem.tag) != "text":
            continue
        weight = None
        node = elem
        while node is not None and weight is None:
            weight = _svg_weight_value(_svg_own_weight(node, rules, parents))
            node = parents.get(node)
        texts.append((" ".join("".join(elem.itertext()).split()), weight))

    strings = []
    def collect(node):
        for child in getattr(node, "contents", None) or []:
            if isinstance(child, shapes.String):
                strings.append(child)
            collect(child)
    collect(drawing)
    if len(strings) != len(texts) or any(" ".join((s.text or "").split()) != t for s, (t, _) in zip(strings, texts)):
        print("경고: SVG 글자와 굵기를 대응시키지 못해 글꼴 이름 기준으로만 맞춥니다.", file=sys.stderr)
        return
    for s, (_, weight) in zip(strings, texts):
        if weight is None:
            continue
        s.fontName = "DS-Bold" if weight >= 700 else "DS-Semibold" if weight >= 600 else "DS-Regular"


def _theme_svg_fonts(node):
    """Give SVG text the theme fonts: names not registered here (Inter, Pretendard, sans-serif,
    Times New Roman, ...) and the built-in Helvetica/Times/Courier become DS-Regular, or DS-Bold/DS-Semibold
    when the name asks for bold/semibold. Names already starting with DS- are kept."""
    from reportlab.graphics import shapes

    for child in getattr(node, "contents", None) or []:
        if isinstance(child, shapes.String) and not (child.fontName or "").startswith("DS-"):
            lowered = (child.fontName or "").lower()
            if "semibold" in lowered:
                child.fontName = "DS-Semibold"
            elif "bold" in lowered:
                child.fontName = "DS-Bold"
            else:
                child.fontName = "DS-Regular"
        _theme_svg_fonts(child)


def _svg_text_drawing(text):
    """SVG text -> svglib drawing with arrowheads and weights (via a temp file, as _load_svg_drawing reads a path)."""
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as tf:
        tf.write(text)
        path = Path(tf.name)
    try:
        return _load_svg_drawing(path)
    finally:
        path.unlink(missing_ok=True)


def _fill_height(blk, tokens):
    """v0.9.11: fill=height for this diagram: its fence option, else the layout default (rd:diagramFillHeight)."""
    opt = blk.get("fill") if "fill" in blk else (blk.get("data") or {}).get("fill")
    return bool(tokens.get("fill_height", False)) if opt is None else opt


class SvgFlowable(Flowable):
    """Draws a parsed SVG drawing as vector content, uniformly scaled to the given width and height."""

    def __init__(self, drawing, width, height):
        super().__init__()
        self.drawing = drawing
        self.width = width
        self.height = height

    def wrap(self, avail_width, avail_height):
        return self.width, self.height

    def draw(self):
        s = self.width / self.drawing.width
        self.canv.saveState()
        self.canv.scale(s, s)
        renderPDF.draw(self.drawing, self.canv, 0, 0)
        self.canv.restoreState()


def _list_paragraphs(blk, body, link_color):
    """Bullet / numbered list items with a hanging indent (v0.9.7): every wrapped line starts where the item's first
    character starts. The marker stays inline (`• ` / `10. `) and the first line is pulled left by the marker's own width
    (a negative first-line indent), so a single-line bullet item draws exactly as before. Within one list the text of a
    level starts at one x: numbers are right-aligned to it (`9.` sits under the `0` of `10.`). Nested items step in by
    1.5 em (as in leader lists) and ordered items count per level (a deeper level restarts at 1).
    ReportLab's own bulletText is not used: it forces 0.6 em after the bullet, which moved the first line off the others."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    items = blk["items"]
    levels = blk.get("levels") or [0] * len(items)
    ordered = bool(blk.get("ordered"))
    counters, markers = [], []
    for lvl in levels:
        del counters[lvl + 1:]
        while len(counters) <= lvl:
            counters.append(0)
        counters[lvl] += 1
        markers.append(f"{counters[lvl]}. " if ordered else "\u2022 ")
    step = body.fontSize * 1.5
    own = [stringWidth(mk, body.fontName, body.fontSize) for mk in markers]
    hang = {}
    for lvl, w in zip(levels, own):
        hang[lvl] = max(hang.get(lvl, 0.0), w)
    out = []
    for item, lvl, mk, w in zip(items, levels, markers, own):
        left = body.leftIndent + lvl * step + hang[lvl]
        st = ParagraphStyle(f"md_list_{left:.2f}_{w:.2f}", parent=body, leftIndent=left, firstLineIndent=-w)
        out.append(Paragraph(mk + inline_md(item, link_color), st))
    return out


def _footnote_paragraphs(blk, small, link_color):
    """Footnote definitions as a small list in place: `label. text`, wrapped lines hanging under that item's text."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    out = []
    for label, text in blk["items"]:
        mk = f"{label}. "
        # a long named label must not push the wrapped lines off a narrow cell: the hang is capped
        w = min(stringWidth(mk, small.fontName, small.fontSize), small.fontSize * 3)
        st = ParagraphStyle(f"md_footnote_{w:.2f}", parent=small, leftIndent=w, firstLineIndent=-w, spaceBefore=0,
                            spaceAfter=1)
        out.append(Paragraph(escape(mk) + inline_md(text, link_color), st))
    return out


def _footnote_labels(blocks, mode):
    """Every definition label of the document, `columns` / `grid` cells included (they are parsed again when built)."""
    labels = []
    for blk in blocks:
        if blk["kind"] == "footnotes":
            labels += [label for label, _ in blk["items"]]
        for cell in blk.get("cells", []):
            if "[^" in cell:
                labels += _footnote_labels(parse_markdown(cell, mode)[1], mode)
    return labels


# v0.9.10: an SVG diagram that overflows at the layout text size is drawn at the scale that fits, computed as a ratio
# (available / needed) from the measure that broke, then measured again; at most this many re-layouts (no search).
# v0.9.11: the same ratio fit (ratio_fit.RatioFit) serves native diagrams.
SVG_FIT_PASSES = FIT_PASSES
PROCESS_MIN_FIT = 0.85  # v0.9.7: a slide process may be scaled down to 85% after its lane padding is used up; below that it is an error


def _scale_group_label(key):
    return "scale=fixed" if key == SCALE_DECK_KEY else f"group={key}"


def _apply_scale_group(key, sgroups, blk, drawing, caption, scale, content_width, max_h, load, last_svg):
    """v0.9.8 (issue #3): the measure pass records each member's height-fit scale (after the wider re-layout); the apply pass
    draws every member at the smallest scale of its group: laid out at cell width / f, scaled by f, so the text and the node
    widths match across the group. A member shorter than its cell keeps its row gaps (no stretch) and leaves space below.
    Returns (drawing, caption, scale)."""
    eyebrow = (re.search(r"^\s*eyebrow\s*:\s*(.+)$", blk["content"], re.M) or [None, blk["variant"]])[1].strip()
    if sgroups["phase"] == "measure":
        # natural text factor = drawn width / laid-out width (pt); the laid-out width is recorded by load() in last_svg
        natural = drawing.width * scale / last_svg["width"]
        sgroups["fits"].setdefault(key, []).append((natural, eyebrow))
        return drawing, caption, scale
    f, who = min(sgroups["fits"][key])
    lay_w = content_width if f > 0.9995 else content_width / f
    drawing, caption = load(lay_w)
    scale = content_width / drawing.width
    drawn_h = drawing.height * scale
    if drawn_h > max_h + 0.5:
        raise ValueError(f"diagram({blk['variant']}) {_scale_group_label(key)}: '{eyebrow}' at the group scale {f:.0%} is "
                         f"{drawn_h:.0f}pt tall, more than its {max_h:.0f}pt cell; give it a taller cell or fewer rows")
    sizes = [float(v) for v in re.findall(r'font-size="([\d.]+)"', last_svg["text"])]
    smallest = min(sizes) * f if sizes else LABEL_MIN_PT
    if smallest < LABEL_MIN_PT - 1e-6:
        raise ValueError(f"diagram({blk['variant']}) {_scale_group_label(key)}: the group scale {f:.0%} (set by '{who}') makes "
                         f"the smallest text of '{eyebrow}' {smallest:.2f}pt, below the {LABEL_MIN_PT:.1f}pt floor; give the "
                         f"tallest member a taller cell or fewer rows, or split the group")
    return drawing, caption, scale


def blocks_to_flowables(meta, blocks, tokens, style, content_width, frame_height, mode, base_dir=None,
                        bare_diagrams=False, fig_max_h=None, frame_none=False):
    """bare_diagrams / fig_max_h / frame_none are set only for `columns` cells that asked for a ratio, `bare` or `frame=none`:
    bare_diagrams = the cell has no card, so its figure is centred; frame_none = diagrams also drop their own frame (v0.9.3, default keeps it);
    figures may grow up to fig_max_h (the slide body height, frame included) instead of 0.78 of the frame."""
    c = tokens["color"]
    presentation = mode == "slide"
    gap = tokens["spacing"]["row_gap"]
    col_gap = tokens["spacing"]["column_gap"]
    story = []

    is_dedicated_cover = presentation and bool(meta.get("title")) and bool(blocks) and blocks[0]["kind"] == "pagebreak"
    if is_dedicated_cover:
        story.append(CoverSlideFlowable(meta, tokens, style, frame_height))
    elif meta.get("title"):
        if meta.get("eyebrow"):
            story.append(Paragraph(inline_md(meta["eyebrow"]), style["eyebrow"]))
        title_style = style["cover"] if presentation else style["h1"]
        story.append(Paragraph(inline_md(meta["title"]), title_style))
        if meta.get("subtitle"):
            story.append(Paragraph(inline_md(meta["subtitle"]), style["subtitle"]))
        story.append(Spacer(1, gap * 0.6))

    def _build_cell(cell_md, cell_w, boxed=False, pad=12.0, top_rule=None, bare=False, fig_h=None, frame_none=False):
        _, cblocks = parse_markdown(cell_md, mode)
        if any(b["kind"] == "math" for b in cblocks):  # v0.10.0: only top-level blocks carry file line numbers and full width
            raise MathBlockError("`columns`/`grid` 셀 안의 수식 블록은 지원하지 않습니다(미검증). 셀 밖 독립 `$$` 블록으로 쓰세요.")
        inner_w = cell_w - (2 * pad if boxed else 0.0)
        raw_flows = blocks_to_flowables({}, cblocks, tokens, style, inner_w, frame_height, mode, base_dir=base_dir,
                                        bare_diagrams=bare, fig_max_h=fig_h, frame_none=frame_none)
        flat = []
        for f in raw_flows:
            if isinstance(f, KeepTogether):
                flat.extend(f._content)
            else:
                flat.append(f)
        while flat and isinstance(flat[-1], Spacer):
            flat.pop()
        # A card that closes with a callout keeps it on the bottom edge when stretched
        # ("statement on top, key principle at the base").
        pin_last = boxed and len(flat) > 1 and isinstance(flat[-1], AccentBlock)
        return FlowableStack(flat, tokens, boxed=boxed, pad=pad, top_rule_color=top_rule, pin_last=pin_last)

    if TABLE_ALIGN:
        _align_section_tables(blocks, content_width)
    slide_index = 1
    prev = None
    slide_header_h = 0.0
    for blk in blocks:
        kind = blk["kind"]
        if kind == "flow":  # layout hint, consumed by the academic band planner
            continue
        # Lead: the paragraph directly under a slide headline.
        is_lead = presentation and kind == "paragraph" and prev is not None and prev["kind"] == "heading" and prev["level"] in {1, 2}
        prev = blk

        if kind == "section_mark":
            story.append(_SectionMark())
            continue

        if kind == "pagebreak":
            # 이미 새 페이지 맨 위라면 넘기지 않는다(꽉 찬 페이지 뒤의 빈 페이지 방지).
            while story and isinstance(story[-1], Spacer):  # a spacer that spills onto the next page would leave it blank
                story.pop()
            story.append(PageBreakIfNotEmpty())
            slide_index += 1
            continue

        if kind == "heading":
            if presentation:
                if blk["level"] in {1, 2}:
                    hdr = SlideHeaderFlowable(blk.get("eyebrow"), blk["text"], style)
                    story.append(hdr)
                    slide_header_h = hdr.wrap(content_width, frame_height)[1]
                else:
                    h_flow = []
                    if blk.get("eyebrow"):
                        h_flow.append(Paragraph(inline_md(blk["eyebrow"]), style["eyebrow"]))
                    h_flow.append(Paragraph(inline_md(blk["text"]), style["subhead"]))
                    story.append(_keep_with_next(KeepTogether(h_flow)))
                    story.append(_keep_with_next(Spacer(1, gap * 0.35)))
            else:
                h_flow = []
                if blk.get("eyebrow"):
                    h_flow.append(Paragraph(inline_md(blk["eyebrow"]), style["eyebrow"]))
                st_key = {1: "h1", 2: "h2", 3: "h3", 4: "h4"}.get(blk["level"], "h4")
                h_flow.append(Paragraph(inline_md(blk["text"]), style[st_key]))
                story.append(_keep_with_next(KeepTogether(h_flow)))
                story.append(_keep_with_next(Spacer(1, gap * 0.3)))
            continue

        if kind == "footnotes":
            story.extend(_footnote_paragraphs(blk, style["small"], c["primary"]))
            story.append(Spacer(1, gap * 0.7))
            continue

        if kind == "rule":
            story.append(HRFlowable(width="100%", thickness=0.6, color=_hex(c["border"]), spaceBefore=gap * 0.4, spaceAfter=gap * 0.9))
            continue

        if kind == "paragraph":
            para = Paragraph(inline_md(blk["text"], c["primary"]), style["lead" if is_lead else "body"])
            story.append(para)
            if not is_lead:  # the lead's trailing space comes from its TTL spaceAfter
                para._rd_para = True  # may be glued to a following figure (see _glue_headings)
                spacer = Spacer(1, gap * 0.7)
                spacer._rd_para = True
                story.append(spacer)
            continue

        if kind == "callout":
            children = []
            if blk.get("label"):
                children.append(Paragraph(inline_md(blk["label"]), style["callout_label"]))
            if blk.get("body"):
                children.append(Paragraph(inline_md(blk["body"], c["primary"]), style["body"]))
            story.append(AccentBlock(children, tokens, c["accent"]))
            story.append(Spacer(1, gap))
            continue

        if kind == "decision":
            tbl = Table(
                [[Paragraph(inline_md(blk["label"]), style["badge_label"]), Paragraph(inline_md(blk["body"], c["primary"]), style["body_cell"])]],
                colWidths=[content_width * 0.17, content_width * 0.83],
            )
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, 0), _hex(c["primary"])),
                ("BACKGROUND", (1, 0), (1, 0), _hex(c["white"])),
                ("BOX", (0, 0), (-1, -1), tokens["border_width"], _hex(c["primary"])),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(tbl)
            story.append(Spacer(1, gap))
            continue

        if kind == "hypothesis":
            tbl = Table(
                [[Paragraph(inline_md(blk["label"]), style["hypo_label"]), Paragraph(inline_md(blk["body"], c["primary"]), style["body_cell"])]],
                colWidths=[content_width * 0.24, content_width * 0.76],
            )
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), _hex(c["surface_accent"])),
                ("BOX", (0, 0), (-1, -1), tokens["border_width"], _hex(c["accent"])),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(tbl)
            story.append(Spacer(1, gap))
            continue

        if kind == "metrics":
            items = blk["items"][:3]
            n = len(items)
            usable = content_width - col_gap * (n - 1)
            cw = usable / n
            cards = []
            for item in items:
                parts = [
                    Paragraph(inline_md(item["label"]), style["metric_label"]),
                    Paragraph(inline_md(item["value"]), style["metric"]),
                ]
                if item.get("caption"):
                    parts.append(Paragraph(inline_md(item["caption"]), style["metric_caption"]))
                cards.append(AccentBlock(parts, tokens, c["primary"]))
            grid = Table([cards], colWidths=[cw] * n, hAlign="LEFT")
            grid.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("COLSPACING", (0, 0), (-1, -1), col_gap),
            ]))
            # 앞 문단과 붙어 보이지 않게 위에도 여백을 둔다(아래 gap 보다 약간 작게).
            story.append(Spacer(1, gap * 0.7))
            story.append(grid)
            story.append(Spacer(1, gap))
            continue

        if kind == "table":
            aligns = blk.get("align")
            if aligns:
                # |---:| right, |:---:| centre: per-column copies of the cell styles.
                _al = {"left": TA_LEFT, "center": TA_CENTER, "right": TA_RIGHT}

                def _cs(base, j):
                    return ParagraphStyle(f"{base.name}_{aligns[j]}", parent=base, alignment=_al[aligns[j]])
                header = [Paragraph(table_cell_md(v), _cs(style["table_header"], j)) for j, v in enumerate(blk["columns"])]
                rows = [[Paragraph(table_cell_md(v, c["primary"]), _cs(style["small"], j)) for j, v in enumerate(r)]
                        for r in blk["rows"]]
            else:
                header = [Paragraph(table_cell_md(v), style["table_header"]) for v in blk["columns"]]
                rows = [[Paragraph(table_cell_md(v, c["primary"]), style["small"]) for v in r] for r in blk["rows"]]
            if blk.get("col_widths"):
                col_ws = blk["col_widths"]
            elif tokens.get("body", {}).get("table_pad_x") is not None:  # Academic compact table: widths from measured text
                col_ws = _metric_col_widths(blk["columns"], blk["rows"], content_width, "DS-Regular", "DS-Bold",
                                            style["small"].fontSize, tokens["body"]["table_pad_x"])
            else:
                col_ws = _smart_col_widths(blk["columns"], blk["rows"], content_width)
            col_ws = _snap_to_grid(col_ws, content_width, TABLE_GRID)
            tbl = Table([header] + rows, colWidths=col_ws, repeatRows=1)
            bt = tokens.get("body", {})  # rd:tableCellPaddingX/Y (Academic compact table); None keeps the 6/5pt cells
            pad_x = bt.get("table_pad_x") if bt.get("table_pad_x") is not None else 6
            pad_y = bt.get("table_pad_y") if bt.get("table_pad_y") is not None else 5
            spans = _leading_blank_spans(blk["rows"]) if TABLE_MERGE else []
            tbl.setStyle(TableStyle(spans + [
                ("BACKGROUND", (0, 0), (-1, 0), _hex(c["primary"])),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [_hex(c["white"]), _hex(c["surface"])]),
                ("GRID", (0, 0), (-1, -1), tokens["border_width"], _hex(c["border"])),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), pad_x),
                ("RIGHTPADDING", (0, 0), (-1, -1), pad_x),
                ("TOPPADDING", (0, 0), (-1, -1), pad_y),
                ("BOTTOMPADDING", (0, 0), (-1, -1), pad_y),
            ]))
            tbl._rd_nosplit = len(rows) + 1 <= 5  # a short table stays whole when it fits a column (flow_columns.fill)
            if spans:
                # paint each merged cell with its first row's stripe so zebra bands don't cut through it
                stripes = [_hex(c["white"]), _hex(c["surface"])]
                tbl.setStyle(TableStyle([
                    ("BACKGROUND", a, b, stripes[(a[1] - 1) % 2]) for _, a, b in spans
                ]))
            tbl._rd_fig = GLUE_TABLES
            story.append(tbl)
            story.append(Spacer(1, gap))
            continue

        if kind == "list" and blk.get("leader"):
            # Leader list (table of contents, list of figures): no bullets, nested items indented.
            n_top = 0
            for item, (page, lvl) in zip(blk["items"], blk["leader"]):
                prefix = ""
                if blk.get("ordered") and lvl == 0:
                    n_top += 1
                    prefix = f"{n_top}. "
                xml = prefix + inline_md(item, c["primary"])
                indent = lvl * style["body"].fontSize * 1.5
                if page:
                    story.append(LeaderLine(xml, page, style["body"], indent=indent, dot_color=_hex(c["muted"])))
                else:
                    story.append(Paragraph(xml, ParagraphStyle("md_leader_plain", parent=style["body"], leftIndent=indent)))
            story.append(Spacer(1, gap * 0.7))
            continue

        if kind == "list":
            story.extend(_list_paragraphs(blk, style["body"], c["primary"]))
            story.append(Spacer(1, gap * 0.7))
            continue

        if kind == "checklist":
            items = blk["items"]
            ncol = 1 if len(items) == 1 else 2
            rows = []
            for r_idx in range(0, len(items), ncol):
                pair = []
                for sub in items[r_idx : r_idx + ncol]:
                    mark = f'<font name="DS-Bold" color="{c["accent"]}">&#10003;</font> ' if sub[0] else "&#9633; "
                    pair.append(Paragraph(mark + inline_md(sub[1], c["primary"]), style["small"]))
                if len(pair) < ncol:
                    pair.append(Paragraph("", style["small"]))
                rows.append(pair)
            tbl = Table(rows, colWidths=[content_width / ncol] * ncol)
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), _hex(c["surface"])),
                ("GRID", (0, 0), (-1, -1), tokens["border_width"], _hex(c["border"])),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(tbl)
            story.append(Spacer(1, gap))
            continue

        if kind in ("diagram", "svgdiagram") and not presentation and (blk.get("fill") or (blk.get("data") or {}).get("fill")):
            # v0.9.11: fill=height is a 16:9 option (a slide body / cell has a fixed height; an A4 page flows). Ignored with a
            # warning, not an error, so a deck written for 16:9 still renders on A4.
            v = blk.get("variant") or blk["data"].get("variant")
            print(f"diagram({v}): fill=height applies to 16:9 slides only; ignored on this layout (v0.9.11)", file=sys.stderr)

        if kind == "diagram":
            ddata = blk["data"]
            cls = tokens.get("body", {}).get("chart_label_scale")  # rd:chartLabelScale: default label=NN% of bar/dot charts
            if cls and ddata.get("variant") in ("bar", "dot", "svgchart") and "label_scale" not in ddata:
                ddata = dict(ddata, label_scale=cls)
            if ddata.get("variant") == "svgchart":
                ddata = _prepare_svgchart(ddata, tokens, base_dir)
            items = []
            if ddata.get("title"):
                sub_key = "subhead" if presentation else "h3"
                items.append(Paragraph(inline_md(ddata["title"]), style[sub_key]))
            dfl = DiagramFlowable(ddata, tokens, presentation=presentation, bare=frame_none)
            dfl.fill = presentation and _fill_height(blk, tokens)  # v0.9.11: a tree spreads the slide fill over its gaps
            if not presentation:
                # v0.9.11: on A4 a diagram taller than the page (it used to stop with a LayoutError) is drawn at the ratio
                # that fits the page under its title; a slide is fitted by _fit_slides instead
                title_h = sum(p.wrap(content_width, frame_height)[1] + p.getSpaceAfter() for p in items)
                dfl.fit_h = frame_height - title_h - 6.0
            items.append(dfl)
            fig = KeepTogether(items)
            fig._rd_fig = True
            story.append(fig)
            story.append(Spacer(1, gap))
            continue

        if kind == "svgdiagram":
            # architecture / schema: drawn as SVG in points at the content width, then embedded as vector.
            import tempfile
            pal = dict(tokens["diagram_palette"], viz=tokens.get("viz_palette", {}), concepts=tokens.get("concepts"))
            orient = tokens.get("orientation", "portrait")
            last_svg = {}
            sgroup = blk.get("scale_group")  # v0.9.8 group=<key> / scale=fixed: one scale for the whole group (issue #3)
            sgroups = tokens.get("_scale_groups")

            fitter = RatioFit(SVG_FIT_PASSES)  # v0.9.10: text scale that makes an overflowing figure fit (1.0 = layout size)
            word_break = {"on": False, "exc": None}  # v0.9.11: identifiers break after : _ - . / only when the fit fails at the floor

            def _load(width_pt):
                kw = dict(variant=blk["variant"], body=blk["content"], width=width_pt, palette=pal, presentation=presentation,
                          orientation=orient, bare=frame_none, fit_h=(max_h - 34.0) if fig_max_h else None,
                          label_scale=blk.get("label_scale", 1.0), text_factor=diagram_text_factor(tokens),
                          ladder=slide_ladder(tokens), fit_scale=fitter.scale,
                          stretch_h=stretch_h * width_pt / content_width if stretch_h else None,
                          proc_fit=(proc_fit[0] * width_pt / content_width, proc_fit[1]) if proc_fit else None)
                if word_break["on"]:
                    kw["word_break"] = True
                text, cap = _call_svg_builder(kw)
                last_svg["text"], last_svg["width"], last_svg["kw"] = text, width_pt, kw
                return _svg_text_drawing(text), cap

            # v0.9.10: text comes from the layout ladder (title = body). When the figure overflows at that size (a height limit,
            # a description over its line count, a text wider than its box, a slide process below 85%), the measure that broke
            # gives the ratio available / needed; the figure is laid out again at text x that ratio and measured again. Wrapping
            # makes size non-linear in the text scale, so up to SVG_FIT_PASSES ratio steps; no search. The floor is 4.0pt text.
            while True:
                ratio, why, meas = None, "", None
                word_break["exc"] = None
                try:
                    max_h = (frame_height * 0.78) if presentation else (frame_height * 0.9)
                    if fig_max_h:
                        max_h = fig_max_h
                    elif presentation and blk["variant"] == "matrix" and slide_header_h:
                        # v0.9.3: a slide matrix may be up to 340pt tall (svg_diagrams.MATRIX_LIMITS); give it the whole body under the
                        # headline so a tall one is scaled down to ~92% at most instead of the 0.78-of-frame box (~84%).
                        max_h = max(max_h, frame_height - slide_header_h - 16.0)
                    proc_fit = None
                    stretch_h = None
                    drawing, caption = _load(content_width)
                    if presentation and caption and blk["variant"] in ("process", "matrix"):
                        max_h -= 34.0  # a lane x step grid is tall: leave room for the caption line under it
                    if presentation and blk["variant"] == "process":
                        # v0.9.7: fit the lane grid to the available height by its lane padding (text keeps its size); stretch only in
                        # a height-fit cell. svglib reads SVG units as px, so the drawn height at the text width is height * width ratio.
                        h_pt = drawing.height * (content_width / drawing.width)
                        # a full-width slide also holds the headline and lead, so keep 6pt in hand there (the slide fit would shrink it)
                        target = max_h if fig_max_h else max_h - 6.0
                        if h_pt > target + 0.5 or (fig_max_h and h_pt < target - 0.5):
                            proc_fit = (target, bool(fig_max_h))
                            drawing, caption = _load(content_width)
                    if presentation and fig_max_h and blk["variant"] in ("architecture", "schema") and not sgroup:
                        # v0.9.7 (16:9 only): fill a taller height-fit cell by widening the row gaps (text keeps its size; see build_svg_diagram)
                        if drawing.height * (content_width / drawing.width) < max_h - 0.5:
                            stretch_h = max_h
                            drawing, caption = _load(content_width)
                    # v0.9.7: no height-fit upscaling. Until v0.9.6 a figure in a height-fit cell was laid out narrower and scaled up
                    # (up to 1.5x), so its text grew and differed from slide to slide. Now text keeps its layout size; the figure is laid
                    # out at the cell width and only scaled down when it is taller than the cell (same as before).
                    # svglib reads unitless SVG sizes as px (x0.75); scale back so 1 SVG unit = 1pt at the text width.
                    scale = min(content_width / drawing.width, max_h / drawing.height)
                    fit = scale / (content_width / drawing.width)  # 1.0 = drawn at layout size; < 1 = scaled down to the height
                    if presentation and fit < 0.995:
                        # v0.9.7: a figure scaled down to the height used to come out narrower than its cell. Lay it out wider
                        # (cell width / fit) so the scaled-down figure spans the full width; wider rows wrap less, so repeat a few times.
                        lay_w = content_width
                        for _ in range(3):
                            lay_w = lay_w / fit
                            d2, c2 = _load(lay_w)
                            f2 = min(1.0, max_h / (d2.height * (content_width / d2.width)))
                            drawing, caption = d2, c2
                            if f2 > 0.995:
                                break
                            fit = f2
                        scale = min(content_width / drawing.width, max_h / drawing.height)
                        fit = content_width / lay_w * min(1.0, max_h / (drawing.height * (content_width / drawing.width)))
                    if sgroup and sgroups is not None:
                        drawing, caption, scale = _apply_scale_group(sgroup, sgroups, blk, drawing, caption, scale, content_width, max_h,
                                                                     _load, last_svg)
                    # Height: a figure that keeps its limits but not the space is scaled as a drawing, as before (padding and
                    # legends shrink with it, so its text stays larger than a smaller-text re-layout would give). A slide
                    # process may be drawn down to 85%; below that its text is laid out again smaller by the height ratio.
                    if presentation and blk["variant"] == "process" and fit < PROCESS_MIN_FIT:
                        ratio, meas = fit, ("height", max_h / fit, max_h)  # pt: the height the figure needs vs the space
                        why = f"the figure is {1 / fit:.2f}x the available height"
                except SvgOverflow as exc:
                    ratio, why, meas = exc.avail / exc.need, str(exc), (str(exc).split(":")[0], exc.need, exc.avail)
                    word_break["exc"] = exc
                except LabelFloorError as exc:
                    if not fitter.floor(exc):
                        raise  # the user's label=NN% alone is below the floor, or the floor scale was already tried
                    continue
                if ratio is None:
                    break
                text_fit = fitter.scale
                if not fitter.overflow(ratio, meas):
                    if isinstance(word_break["exc"], SvgWordOverflow) and not word_break["on"]:
                        # v0.9.11: an identifier does not fit even at the 4.0pt floor (a character cut before v0.9.11):
                        # lay the figure out again from the layout size, now breaking it after : _ - . /
                        print(f"diagram({blk['variant']}): {word_break['exc']}; it does not fit at {LABEL_MIN_PT:.1f}pt "
                              f"either, so it breaks after : _ - . / (v0.9.11)", file=sys.stderr)
                        word_break["on"] = True
                        fitter = RatioFit(SVG_FIT_PASSES)
                        continue
                    raise ValueError(
                        f"diagram({blk['variant']}): does not fit its {content_width:.0f}pt x {max_h:.0f}pt space even at "
                        f"{text_fit:.0%} text ({why}); it needs about {text_fit * ratio:.0%}, and no text may go below "
                        f"{LABEL_MIN_PT:.1f}pt{' (reached)' if fitter.at_floor else ''}. Use a wider cell, fewer rows / lanes / "
                        f"steps or shorter text")
            note = fitter.note(f"diagram({blk['variant']})", "v0.9.10")
            if note:
                print(note, file=sys.stderr)
            svg_fl = SvgFlowable(drawing, drawing.width * scale, drawing.height * scale)
            svg_fl._rd_center = bare_diagrams  # a cell without a card: centre the figure when it is narrower than the cell
            svg_fl._rd_scale_group = sgroup
            if presentation and _fill_height(blk, tokens):
                svg_fl._rd_fill = dict(last_svg["kw"], fill_h=None)  # v0.9.11 fill=height: re-drawn taller by _fill_slides
            svg_fl._rd_svg_text = last_svg.get("text", "")
            if not presentation and not sgroup:
                # v0.9.10: a page-glue fit may scale it down until its smallest text reaches 4.0pt (see _shrink_to_glue)
                sizes_used = [float(v) for v in re.findall(r'font-size="([\d.]+)"', last_svg.get("text", ""))]
                if sizes_used:
                    drawn_min = min(sizes_used) * svg_fl.width / last_svg["width"]
                    svg_fl._rd_min_scale = min(1.0, LABEL_MIN_PT / drawn_min)
            items = [svg_fl]
            if caption:
                items.append(Spacer(1, 4))
                items.append(Paragraph(inline_md(caption), style["metric_caption"]))
            fig = KeepTogether(items)
            fig._rd_fig = True
            story.append(fig)
            story.append(Spacer(1, gap))
            continue

        if kind == "columns":
            ncols = max(COLUMNS_MIN, min(COLUMNS_MAX, blk["ncols"]))
            cells = blk["cells"][:ncols]
            eff_gap = max(col_gap, 30.0) if presentation else max(col_gap, 16.0)
            usable = content_width - eff_gap * (len(cells) - 1)
            ratio = blk.get("ratio")
            if ratio is not None:
                if len(cells) != len(ratio[1]):
                    raise ValueError(f"columns {blk['ncols']}: found {len(cells)} cells separated by '|||' but the ratio has {len(ratio[1])} numbers")
                spans = _resolve_column_spans(ratio, tokens["grid"]["columns"])
                cws, eff_gap = _grid_widths(spans, tokens["grid"], content_width)
            else:
                cws = [usable / len(cells)] * len(cells)
            pad = 16.0 if presentation else 10.0
            stacks = []
            bare = blk.get("bare")
            frame_none = bool(blk.get("frame_none"))
            new_opts = ratio is not None or bare is not None or frame_none
            fig_h = max(frame_height - slide_header_h - 16.0, 0.0) if (new_opts and presentation and slide_header_h) else None
            for cw_i, cell_md in zip(cws, cells):
                has_diag = "```diagram" in cell_md or "````diagram" in cell_md
                has_fig = has_diag or bool(re.search(r"!\[[^\]]*\]\(", cell_md))
                # `bare`: figure cells drop their card; `bare=all` / `bare=1,2` choose cells explicitly (text cells too)
                cell_no = len(stacks) + 1
                unboxed = (bare == "all") or (isinstance(bare, set) and cell_no in bare) or (bare == "figures" and has_fig)
                if unboxed:
                    stacks.append(_build_cell(cell_md, cw_i, boxed=False, pad=0.0, top_rule=None, bare=has_fig, fig_h=fig_h if has_fig else None,
                                              frame_none=frame_none and has_fig))
                else:
                    stacks.append(_build_cell(cell_md, cw_i, boxed=not has_diag, pad=pad, top_rule=c["primary"] if not has_diag else None,
                                              bare=False, fig_h=fig_h if has_fig else None, frame_none=frame_none and has_fig))
            # Equalize card heights across columns (v0.9.11: again after a native diagram is fitted, see _fit_slides)
            def _equalize(stacks=stacks, cws=cws):
                for st in stacks:
                    st.min_height = None
                    for child in st.children:
                        if isinstance(child, DiagramFlowable):
                            child.target_height = None
                max_h = max(st.wrap(cw_i, frame_height)[1] for st, cw_i in zip(stacks, cws))
                for st in stacks:
                    st.min_height = max_h
                    for child in st.children:
                        if isinstance(child, DiagramFlowable):
                            child.target_height = max_h
            _equalize()
            row_cells = []
            row_widths = []
            for s_idx, st in enumerate(stacks):
                if s_idx > 0:
                    row_cells.append("")
                    row_widths.append(eff_gap)
                row_cells.append(st)
                row_widths.append(cws[s_idx])
            grid = Table([row_cells], colWidths=row_widths, hAlign="LEFT")
            grid._rd_stacks = [stacks]
            grid._rd_equalize = _equalize
            grid.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(grid)
            story.append(Spacer(1, gap))
            continue

        if kind == "grid2x2":
            cells = blk["cells"]
            eff_gap = max(col_gap, 30.0) if presentation else max(col_gap, 16.0)
            cw = (content_width - eff_gap) / 2.0
            pad = 18.0 if presentation else 12.0
            stacks = [_build_cell(cell_md, cw, boxed=True, pad=pad, top_rule=c["primary"]) for cell_md in cells]
            while len(stacks) < 4:
                stacks.append(FlowableStack([], tokens, boxed=False))
            def _equalize2(stacks=stacks, cw=cw):
                for st in stacks:
                    st.min_height = None
                max_h = max(st.wrap(cw, frame_height)[1] for st in stacks)
                for st in stacks:
                    if st.boxed:
                        st.min_height = max_h
            _equalize2()
            rows = [
                [stacks[0], "", stacks[1]],
                [stacks[2], "", stacks[3]],
            ]
            grid = Table(rows, colWidths=[cw, eff_gap, cw], hAlign="LEFT")
            grid._rd_stacks = [[stacks[0], stacks[1]], [stacks[2], stacks[3]]]
            grid._rd_equalize = _equalize2
            grid.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, 0), eff_gap),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 0),
            ]))
            story.append(grid)
            story.append(Spacer(1, gap))
            continue

        if kind == "image":
            img_path = Path(blk["path"])
            if not img_path.is_absolute() and base_dir is not None:
                img_path = (base_dir / img_path).resolve()
            if not img_path.exists():
                raise FileNotFoundError(f"Markdown image not found: {img_path}")
            max_w = content_width
            max_h = (frame_height * 0.72) if presentation else (frame_height * 0.65)
            if fig_max_h:
                max_h = fig_max_h
            if img_path.suffix.lower() == ".svg":
                # SVG stays vector: svglib reads it, and it is scaled uniformly to the same max box as PNG.
                drawing = _load_svg_drawing(img_path)
                scale = min(max_w / drawing.width, max_h / drawing.height)
                svg_flow = SvgFlowable(drawing, drawing.width * scale, drawing.height * scale)
                rl_img = Table([[svg_flow]], colWidths=[content_width], hAlign="CENTER")
                rl_img.setStyle(TableStyle([
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]))
            else:
                with PILImage.open(img_path) as im:
                    iw, ih = im.size
                scale = min(max_w / iw, max_h / ih)
                rl_img = RLImage(str(img_path), width=iw * scale, height=ih * scale)
                rl_img.hAlign = "CENTER"
            items = [rl_img]
            if blk.get("caption"):
                items.append(Spacer(1, 4))
                items.append(Paragraph(inline_md(blk["caption"]), style["metric_caption"]))
            fig = KeepTogether(items)
            fig._rd_fig = True
            story.append(fig)
            story.append(Spacer(1, gap))
            continue

        if kind == "math":
            # The formula owns its margins (rd:mathSpaceBefore/After as Flowable spacing, collapsed by the frame with the
            # neighbours'), so the gap spacer the previous block left behind is dropped instead of doubling the margin.
            while story and isinstance(story[-1], Spacer) and not getattr(story[-1], "_rd_heading", False):
                story.pop()
            if story and getattr(story[-1], "_rd_para", False) and isinstance(story[-1], Paragraph):
                story[-1].keepWithNext = True  # the lead-in sentence never ends a page without its formula
            flow, shrink = build_math_flowable(blk, tokens["math"], c["text"], content_width, frame_height,
                                               text_font=tokens.get("math_text_font"))
            if shrink < 1.0:
                print(f"math: line {blk.get('source_line')} scaled to {shrink:.0%} to fit the width (v0.10.0)", file=sys.stderr)
            story.append(flow)
            continue

        if kind == "code":
            tbl = Table([[Paragraph(escape(blk["text"]).replace("\n", "<br/>"), style["small"])]], colWidths=[content_width])
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), _hex(c["surface"])),
                ("BOX", (0, 0), (-1, -1), tokens["border_width"], _hex(c["border"])),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(tbl)
            story.append(Spacer(1, gap))
            continue

    return story


def _call_svg_builder(kw):
    """build_svg_diagram with variant, body, width and palette positional (as wrappers of it expect)."""
    rest = {k: v for k, v in kw.items() if k not in ("variant", "body", "width", "palette")}
    return build_svg_diagram(kw["variant"], kw["body"], kw["width"], kw["palette"], **rest)


def _refill_svg(fl, target_h):
    """v0.9.11 fill=height: draw an SVG figure again `target_h` tall at the same scale (text pt unchanged)."""
    kw = fl._rd_fill
    if target_h <= fl.height + 0.5:
        return
    units = target_h * kw["width"] / fl.width  # SVG units per drawn pt: the figure keeps its laid-out width and scale
    text, _ = _call_svg_builder(dict(kw, fill_h=units))
    d = _svg_text_drawing(text)
    s = fl.width / fl.drawing.width
    fl.drawing, fl.height, fl._rd_svg_text = d, d.height * s, text


def _fill_slides(story, content_width, frame_height):
    """v0.9.11 fill=height (16:9): the height a slide body leaves free (the same measure as _fit_slides: frame - headline -
    body) goes to its fill figures, so their frames reach the bottom of the body or of their cell. A full-width figure
    takes the free height (shared by height when there are several); a figure in a columns / 2x2 cell grows its row by
    the free height and then fills its cell. Text keeps its size (and a group= member its group scale)."""
    slides, cur = [], []
    for f in story:
        if isinstance(f, PageBreak):
            slides.append(cur)
            cur = []
        else:
            cur.append(f)
    slides.append(cur)
    for flows in slides:
        if not flows or not isinstance(flows[0], SlideHeaderFlowable):
            continue
        header, body = flows[0], list(flows[1:])
        while body and isinstance(body[-1], Spacer):
            body.pop()
        top, grids = [], []
        for f in body:
            for c in (f._content if isinstance(f, KeepTogether) else [f]):
                if getattr(c, "_rd_fill", None):
                    top.append(c)
                rows = getattr(c, "_rd_stacks", None) or []
                if any(getattr(ch, "_rd_fill", None) or getattr(ch, "fill", False)
                       for row in rows for st in row for ch in st.children):
                    grids.append(c)
        if not top and not grids:
            continue
        _, hh = header.wrap(content_width, frame_height)
        avail = frame_height - hh - header.getSpaceAfter() - 2.0
        extra = avail - _body_need(body, content_width, frame_height) - 2.0
        if extra > 0.5 and top:
            tot = sum(c.height for c in top)
            for c in top:
                _refill_svg(c, c.height + extra * c.height / tot)
            extra = 0.0
        for g in grids:
            widths = [w for w in g._colWidths]
            for r, row in enumerate(g._rd_stacks):
                fill_row = any(getattr(ch, "_rd_fill", None) or getattr(ch, "fill", False) for st in row for ch in st.children)
                if not fill_row:
                    continue
                cw = [widths[2 * i] for i in range(len(row))]
                row_h = max(st.wrap(w, frame_height)[1] for st, w in zip(row, cw)) + max(extra, 0.0)
                extra = 0.0  # the free height goes to the first filled row
                for st, w in zip(row, cw):
                    if st.boxed or st.children:
                        st.min_height = row_h
                    for ch in st.children:
                        if getattr(ch, "_rd_fill", None):
                            keep = st.min_height
                            st.min_height = None
                            nat = st.wrap(w, frame_height)[1]
                            st.min_height = keep
                            _refill_svg(ch, ch.height + row_h - nat)
                        elif isinstance(ch, DiagramFlowable):
                            ch.target_height = row_h


def _expand_slides_to_fill(story, content_width, frame_height, text_card_max_growth):
    """Expand primary diagram or multi-column/2x2 grid on each content slide to fill available height."""
    slides = [[]]
    for f in story:
        if isinstance(f, PageBreak):
            slides.append([])
        else:
            slides[-1].append(f)

    for sflows in slides:
        if not sflows or not isinstance(sflows[0], SlideHeaderFlowable):
            continue
        header = sflows[0]
        _, header_h = header.wrap(content_width, frame_height)
        body = sflows[1:]
        while body and isinstance(body[-1], Spacer):
            body.pop()
        if not body:
            continue

        body_h = 0.0
        diagrams = []
        grids = []
        for f in body:
            _, fh = f.wrap(content_width, frame_height) if not isinstance(f, KeepTogether) else (
                content_width,
                sum(c.getSpaceBefore() + c.wrap(content_width, frame_height)[1] + c.getSpaceAfter() for c in f._content),
            )
            body_h += f.getSpaceBefore() + fh + f.getSpaceAfter()
            if isinstance(f, DiagramFlowable):
                diagrams.append((f, fh))
            elif isinstance(f, KeepTogether):
                for c in f._content:
                    if isinstance(c, DiagramFlowable):
                        diagrams.append((c, c.wrap(content_width, frame_height)[1]))
            elif isinstance(f, Table) and getattr(f, "_rd_stacks", None):
                # ReportLab rewrites cell values into lists on wrap(); use the refs kept at build time.
                grids.append((f, fh))

        avail_body_h = frame_height - header_h - 16.0
        extra = avail_body_h - body_h
        if extra <= 8.0:
            continue

        if diagrams:
            diag, dh = diagrams[0]
            diag.target_height = dh + extra
        elif grids:
            tbl, _ = grids[0]
            nrows = len(tbl._rd_stacks)
            per_row = extra / nrows
            for row in tbl._rd_stacks:
                stacks = [c for c in row if isinstance(c, FlowableStack) and (c.boxed or c.children)]
                if not stacks:
                    continue
                natural_h = max(st.height for st in stacks)
                row_h = natural_h + per_row
                has_diagram = any(isinstance(ch, DiagramFlowable) for st in stacks for ch in st.children)
                if not has_diagram:
                    # Text-only cards: cap growth so sparse cards do not look hollow.
                    row_h = min(row_h, natural_h * text_card_max_growth)
                for st in stacks:
                    st.min_height = row_h
                    for child in st.children:
                        if isinstance(child, DiagramFlowable):
                            child.target_height = row_h


def _has_scale_groups(blocks, mode):
    """True when any diagram, also inside columns/grid cells, carries group=<key> or scale=fixed (v0.9.8)."""
    for b in blocks:
        if b.get("scale_group"):
            return True
        for cell in b.get("cells") or []:
            if isinstance(cell, str) and _has_scale_groups(parse_markdown(cell, mode)[1], mode):
                return True
    return False


def _scale_group_keys(flowable):
    """Group keys of the SVG figures inside a slide flowable (nested stacks and keep-togethers included)."""
    keys = set()
    key = getattr(flowable, "_rd_scale_group", None)
    if key:
        keys.add(key)
    for attr in ("_content", "children", "_flowables"):
        for child in getattr(flowable, attr, None) or []:
            keys |= _scale_group_keys(child)
    for row in getattr(flowable, "_cellvalues", None) or []:  # columns / grid tables
        for cell in row:
            for child in (cell if isinstance(cell, (list, tuple)) else [cell]):
                if hasattr(child, "wrap"):
                    keys |= _scale_group_keys(child)
    return keys


def _body_need(body, content_width, frame_height):
    need = 0.0
    for f in body:
        for c in (f._content if isinstance(f, KeepTogether) else [f]):
            _, fh = c.wrap(content_width, frame_height)
            need += c.getSpaceBefore() + fh + c.getSpaceAfter()
    return need


def _native_diagrams(body):
    """(diagram, grid) for every native diagram of a slide body, also inside columns / 2x2 cells (grid = its Table)."""
    out = []
    for f in body:
        for c in (f._content if isinstance(f, KeepTogether) else [f]):
            if isinstance(c, DiagramFlowable):
                out.append((c, None))
            for row in getattr(c, "_rd_stacks", []):
                for st in row:
                    out.extend((ch, c) for ch in st.children if isinstance(ch, DiagramFlowable))
    return out


def _fit_native(n, body, need, avail, content_width, frame_height):
    """v0.9.11: a slide body taller than its frame because of a native diagram fits the diagram, not the whole slide: each
    diagram gets the height it may take (fit_h) and is drawn at available / needed (laid out wider, so it keeps the cell
    width; DiagramFlowable.wrap). A diagram in a cell is re-equalized with its row. Re-measured up to FIT_PASSES times; whatever still overflows (the floor
    reached, or another cell is the tallest) is left to the slide shrink. Returns the new body height."""
    natives = _native_diagrams(body)
    if not natives:
        return need
    for _ in range(FIT_PASSES):
        over = need - avail
        if over <= 0.5:
            break
        top = [d for d, g in natives if g is None]
        top_h = sum(d.nat_h for d in top) or 1.0
        for d, g in natives:
            # a cell diagram must lose the whole overflow (the row is its tallest cell); full-width ones share it by height
            d.fit_h = max(d.nat_h - (over if g is not None else over * d.nat_h / top_h), 1.0)
        for g in {id(g): g for d, g in natives if g is not None}.values():
            if hasattr(g, "_rd_equalize"):
                g._rd_equalize()
        new = _body_need(body, content_width, frame_height)
        if new > need - 0.5:
            need = new
            break  # no progress: the diagram is not what makes the slide tall, or it reached the floor
        need = new
    for d, g in natives:
        d.fit_why = f" (slide {n})"
    if need > avail + 0.5 and any(d.at_floor for d, g in natives):
        d = next(d for d, g in natives if d.at_floor)
        raise ValueError(
            f"slide {n}: diagram({d.data.get('variant')}) does not fit its {d.width:.0f}pt wide space even drawn at its "
            f"4.0pt text floor ({d.fit_note}); it needs about {d.draw_scale * d.fit_h / max(d.nat_h, 1.0):.0%} of that. "
            f"Use a wider cell, fewer nodes or shorter text, or move the text beside it to its own slide")
    return need


def _fit_slides(story, content_width, frame_height):
    """Keep every slide on one page: a body taller than the frame is scaled down (shrink) instead of spilling."""
    slides, cur = [], []
    for f in story:
        if isinstance(f, PageBreak):
            slides.append((cur, f))
            cur = []
        else:
            cur.append(f)
    slides.append((cur, None))
    out = []
    for n, (flows, brk) in enumerate(slides, 1):
        if flows and isinstance(flows[0], SlideHeaderFlowable):
            header, body = flows[0], flows[1:]
            while body and isinstance(body[-1], Spacer):
                body.pop()
            _, hh = header.wrap(content_width, frame_height)
            avail = frame_height - hh - header.getSpaceAfter() - 2.0
            need = _body_need(body, content_width, frame_height)
            if body and need > avail:
                need = _fit_native(n, body, need, avail, content_width, frame_height)
            if body and need > avail:
                print(f"[report-design] slide {n}: body {need:.0f}pt > {avail:.0f}pt, scaled to {avail / need:.0%}",
                      file=sys.stderr)
                groups = set().union(*(_scale_group_keys(f) for f in body))
                if groups:
                    print(f"[report-design] slide {n}: warning: the slide fit also scales its "
                          f"{', '.join(sorted(_scale_group_label(k) for k in groups))} diagram, so it no longer matches its group",
                          file=sys.stderr)
                flat = [c for f in body for c in (f._content if isinstance(f, KeepTogether) else [f])]
                flows = [header, _KeepInFrame(content_width, avail, flat, mode="shrink")]
            else:
                flows = [header] + body
        out.extend(flows)
        if brk is not None:
            out.append(brk)
    return out


def _academic_story(meta, blocks, tokens, style, content_width, col_width, frame_height, base_dir, page_bottom, left, chrome, page_size):
    """v0.10.0: title + overview at full width, the whole body in one continuous two-column flow (source order, natural page
    flow). Flowables are built at their real width; the planner measures, fills, balances the last page and emits frames."""
    body = tokens["body"]
    fc.SPLIT_FIX["on"] = True  # keep the spaces of a CJK paragraph split across columns (see flow_columns)
    overview, body_blocks = ([], [b for b in blocks if b["kind"] != "flow"])
    if body["overview_full_width"]:
        overview, body_blocks = fc.split_overview(blocks)
    bands, ignored = fc.body_bands(body_blocks, body["honor_page_breaks"])
    if ignored:
        print(f"academic: {ignored} `<!-- pagebreak -->` ignored (natural column flow; rd:honorExplicitPageBreaks is false)", file=sys.stderr)
    planner = fc.PagePlanner(content_width, col_width, body["column_gap"], body["overview_gap"], frame_height, body["balance_last"])
    header = blocks_to_flowables(meta, overview, tokens, style, content_width, frame_height, "document", base_dir=base_dir)
    header = _glue_headings(header, glue_figures=True, width=content_width, page_h=frame_height)
    planner.add_wide(fc.wide_band(header))
    last_cols = max((i for i, (k, _) in enumerate(bands) if k == "cols"), default=None)
    for i, (kind, bl) in enumerate(bands):
        if kind == "break":
            planner.page_break()
            continue
        flows = blocks_to_flowables({}, bl, tokens, style, col_width, frame_height, "document", base_dir=base_dir)
        planner.add_cols(fc.column_flows(flows), final=(i == last_cols))
    ACADEMIC_REPORT.clear()
    ACADEMIC_REPORT.update(planner.report())
    r = ACADEMIC_REPORT
    last = f"; last page columns {r['last_columns'][0]:.1f}/{r['last_columns'][1]:.1f}pt (diff {r['last_diff']:.1f}pt, {r['balance']})" if r["last_columns"] else ""
    print(f"academic: {r['page_count']} page(s) planned{last}", file=sys.stderr)
    return planner.emit(left, page_bottom, chrome, page_size)


ACADEMIC_REPORT = {}  # last Academic layout diagnostics (pages, per-column used heights, balance result)


def render_markdown_pdf(md_path, layout_spec, theme_spec, output_path, font_dir, expect_pages=None, export_png_dir=None, png_dpi=144):
    try:
        return _render_markdown_pdf(md_path, layout_spec, theme_spec, output_path, font_dir, expect_pages, export_png_dir, png_dpi)
    except MathBlockError as exc:  # v0.10.0: name the input file and the block's start line
        raise exc.with_source(md_path) from None
    finally:
        fn.begin()  # footnote state belongs to one render


def _render_markdown_pdf(md_path, layout_spec, theme_spec, output_path, font_dir, expect_pages=None, export_png_dir=None, png_dpi=144):
    PAGES_WITH_MATH.clear()
    tokens, layout = load_design_system(layout_spec, theme_spec)
    mode = layout["mode"]
    presentation = mode == "slide"
    global ORIENTATION
    ORIENTATION = layout["canvas"].get("orientation", "portrait") if mode != "slide" else "landscape"
    tokens["orientation"] = ORIENTATION
    register_fonts(tokens, font_dir)
    tokens["math_text_font"] = font_dir / tokens["font_files"]["regular"]  # Hangul inside \\text{} (v0.11.0)
    style = build_styles(tokens, mode)

    md_text = md_path.read_text(encoding="utf-8")
    meta, blocks = parse_markdown(md_text, mode)
    validate_structure(meta, blocks, mode)
    fn.begin(_footnote_labels(blocks, mode))
    concept_paths = [Path(c) for c in CONCEPT_PATHS]  # --concepts (cwd-relative) first, then frontmatter (md-relative)
    for item in str(meta.get("concepts", "")).split(","):
        if item.strip():
            concept_paths.append(md_path.parent / item.strip())
    tokens["concepts"] = load_concepts(concept_paths)
    section_break = SECTION_BREAK or str(meta.get("section_break", "off")).strip().lower()
    if section_break not in {"off", "fit", "h2", "h3"}:
        raise ValueError(f"frontmatter section_break: expected off, fit, h2 or h3 (got '{section_break}')")
    if section_break in {"h2", "h3"} and not presentation:  # slides already break at every `---`
        blocks = apply_section_breaks(blocks, int(section_break[1]))
    elif section_break == "fit" and not presentation:
        blocks = mark_sections(blocks)

    doc_title = meta.get("title")
    if not doc_title:
        for b in blocks:
            if b["kind"] == "heading" and b["level"] in {1, 2}:
                doc_title = b["text"]
                break
    doc_title = fn.strip(doc_title or md_path.stem).replace("\\n", " ").replace("\n", " ")

    page_size = WIDESCREEN if layout["canvas"]["kind"] == "widescreen" else (
        landscape(A4) if layout["canvas"]["orientation"] == "landscape" else A4
    )
    width, height = page_size
    m = layout["margins_mm"]
    left, right, top, bottom = [m[k] * mm for k in ("left", "right", "top", "bottom")]
    reg = layout["regions_mm"]
    content_width = width - left - right
    header_h = reg["header"] if presentation else 0
    frame_height = height - top - bottom - (header_h + reg["footer"]) * mm
    frame = Frame(
        left,
        bottom + reg["footer"] * mm,
        content_width,
        frame_height,
        id="body",  # BalancedColumns switches frames by id and must restore this one
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )

    footer_left = meta.get("footer_left") or meta.get("footer_title") or doc_title
    footer_right = meta.get("footer_right") if "footer_right" in meta else (meta.get("date") or tokens["footer"].get("confidentiality", ""))

    def chrome(canvas, doc):
        canvas.saveState()
        c = tokens["color"]
        if presentation and doc.page > 1:
            canvas.setFont("DS-Semibold", 7.4)
            canvas.setFillColor(_hex(c["muted"]))
            canvas.drawString(left, height - top + 3.5 * mm, doc_title)
        y = bottom - 2.5 * mm
        canvas.setFont("DS-Regular", 6.8)
        canvas.setFillColor(_hex(c["muted"]))
        canvas.drawString(left, y, footer_left)
        right_txt = f"{footer_right}  |  {doc.page}" if footer_right else str(doc.page)
        canvas.drawRightString(width - right, y, right_txt)
        canvas.restoreState()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(
        str(output_path),
        pagesize=page_size,
        leftMargin=left,
        rightMargin=right,
        topMargin=top,
        bottomMargin=bottom,
        title=doc_title,
    )
    doc.addPageTemplates(PageTemplate(id=mode, frames=[frame], onPage=chrome))
    if _has_scale_groups(blocks, mode):
        # v0.9.8 (issue #3): two passes. The first records each group member's height-fit scale (its story is dropped), the
        # second draws every member at its group's smallest scale. Without group=/scale=fixed there is one pass, as before.
        tokens["_scale_groups"] = {"phase": "measure", "fits": {}}
        blocks_to_flowables(meta, blocks, tokens, style, content_width, frame_height, mode, base_dir=md_path.parent)
        tokens["_scale_groups"]["phase"] = "apply"
    body_cols = tokens["body"]["columns"] if not presentation else 1
    col_width = (content_width - tokens["body"]["column_gap"]) / 2.0
    if body_cols == 2 and col_width < tokens["body"]["column_min_width"]:
        print(f"academic: column width {col_width:.0f}pt < rd:bodyColumnMinWidth {tokens['body']['column_min_width']:.0f}pt; "
              "rendering one column", file=sys.stderr)
        body_cols = 1
    flow_marks = [b["source_line"] for b in blocks if b["kind"] == "flow"]
    fc.warn_flow_markers(flow_marks)  # v0.10.0: no mid-body full-width band in any layout; the marker is only diagnosed
    if body_cols == 2:
        gaps = fc.missing_glyphs(re.sub(r"\$\$.*?\$\$", "", md_text, flags=re.S))  # formulas are drawn by MathText, not by these fonts
        for fname, chars in gaps.items():
            print(f"academic: font {fname} has no glyph for {len(chars)} character(s): {''.join(chars[:30])}", file=sys.stderr)
        if section_break == "fit":
            print("academic: --section-break fit is not applied between columns (h2/h3 page breaks still are)", file=sys.stderr)
        story, academic_templates = _academic_story(meta, blocks, tokens, style, content_width, col_width, frame_height, md_path.parent,
                                                    bottom + reg["footer"] * mm, left, chrome, page_size)
        doc.pageTemplates[:] = academic_templates  # one template per planned page (frames = bands)
    else:
        story = blocks_to_flowables(meta, blocks, tokens, style, content_width, frame_height, mode, base_dir=md_path.parent)
    if presentation:
        _expand_slides_to_fill(story, content_width, frame_height, tokens["growth"]["text_card"])
        _fill_slides(story, content_width, frame_height)
        story = _fit_slides(story, content_width, frame_height)
    elif body_cols == 2:
        while story and isinstance(story[-1], Spacer):
            story.pop()
    else:
        story = _keep_sections(_glue_headings(story, glue_figures=not presentation, width=content_width, page_h=frame.height - frame.topPadding - frame.bottomPadding), frame.height - frame.topPadding - frame.bottomPadding)
        while story and isinstance(story[-1], Spacer):  # v0.9.11: a trailing gap that misses the last page opened a blank one
            story.pop()
    doc.build(story)
    fn.report()

    reader = PdfReader(str(output_path))
    count = len(reader.pages)
    chrome_txt = {doc_title, footer_left, str(footer_right or "")}
    orphans = []
    for i, pg in enumerate(reader.pages, 1):
        txt = pg.extract_text() or ""
        for t in chrome_txt:
            if t:
                txt = txt.replace(t, "")
        txt = re.sub(r"[|\s\d]", "", txt)
        if not txt and i not in PAGES_WITH_MATH and not pg.get("/Resources", {}).get("/XObject"):
            orphans.append(i)
    if orphans and not ALLOW_BLANK_PAGES:
        output_path.unlink(missing_ok=True)
        raise RuntimeError(f"Blank (orphan) pages {orphans}: content overflowed or a page break landed on a full page. "
                           "Shorten the preceding slide/section or pass --allow-blank-pages.")
    if expect_pages is not None and count != expect_pages:
        output_path.unlink(missing_ok=True)
        raise RuntimeError(f"Expected {expect_pages} pages, got {count}.")
    print(output_path.resolve())

    if export_png_dir is not None:
        export_png_dir.mkdir(parents=True, exist_ok=True)
        prefix = export_png_dir / output_path.stem
        subprocess.run(["pdftoppm", "-png", "-r", str(png_dpi), str(output_path), str(prefix)], check=True)
        for png in sorted(export_png_dir.glob(f"{output_path.stem}-*.png")):
            print(png.resolve())


def main():
    a = parse_args()
    global TABLE_MERGE
    TABLE_MERGE = a.table_merge == "auto"
    global TABLE_GRID
    if a.table_grid != 0 and not 2 <= a.table_grid <= 24:
        raise SystemExit("--table-grid must be 0 (off) or 2..24")
    TABLE_GRID = a.table_grid
    global TABLE_ALIGN, ALLOW_BLANK_PAGES
    TABLE_ALIGN = a.table_align == "section"
    ALLOW_BLANK_PAGES = a.allow_blank_pages
    global SECTION_BREAK
    SECTION_BREAK = a.section_break
    global CONCEPT_PATHS
    CONCEPT_PATHS = list(a.concepts)
    render_markdown_pdf(
        a.input,
        a.layout,
        a.theme,
        a.output,
        a.font_dir,
        a.expect_pages,
        a.export_png_dir,
        a.png_dpi,
    )


if __name__ == "__main__":
    main()

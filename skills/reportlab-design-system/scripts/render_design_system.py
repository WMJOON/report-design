#!/usr/bin/env python3
"""Render font-and-palette-driven flat layouts to A4 or 16:9 Korean PDFs."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from diagram_components import DIAGRAM_PALETTE_KEYS, DiagramFlowable, default_diagram_palette, validate_diagram
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Flowable, Frame, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle


WIDESCREEN = (13.333 * 72, 7.5 * 72)
FONT_PROFILES = {
    "Noto Sans KR": {
        "regular": "NotoSansKR-Regular.ttf",
        "semibold": "NotoSansKR-SemiBold.ttf",
        "bold": "NotoSansKR-Bold.ttf",
    },
}
SYSTEM_RULES = {
    "border_width": 0.5,
    "footer": {"confidentiality": "Internal Use Only"},
}
REQUIRED_PALETTE_KEYS = {"primary", "accent", "text", "muted", "surface", "surface_accent", "border", "white"}
TYPOGRAPHY_MEDIA = {"document", "presentation"}
TYPOGRAPHY_ROLES = {"title", "section", "subsection", "body", "small", "metric"}
TYPOGRAPHY_FIELDS = {"size", "leading", "space_before", "space_after"}
SPACING_FIELDS = {"accent_inset", "column_gap", "document_row_gap", "presentation_row_gap", "paragraph_gap"}
COMPONENT_FIELDS = {
    "title": ({"title"}, {"eyebrow", "subtitle"}),
    "heading": ({"text", "level"}, {"eyebrow"}),
    "text": ({"title", "body"}, {"level"}),
    "callout": ({"label", "body"}, set()),
    "metric": ({"label", "value", "caption"}, set()),
    "table": ({"title", "columns", "rows"}, {"level"}),
    "list": ({"title", "items"}, {"level"}),
    "timeline": ({"title", "items"}, {"level"}),
    "comparison": ({"title", "left_label", "left_body", "right_label", "right_body"}, {"level"}),
    "question_grid": ({"title", "items"}, {"level"}),
    "numbered_items": ({"title", "items"}, {"level"}),
    "hypothesis": ({"label", "body"}, set()),
    "decision": ({"label", "body"}, set()),
    "checklist": ({"title", "items"}, {"level"}),
    "diagram": ({"variant", "eyebrow"}, {"title", "level", "caption", "nodes", "zones", "stages", "layers", "foundation", "connect", "direction", "center_label"}),
}
FULL_WIDTH_COMPONENTS = {"heading", "table", "question_grid", "numbered_items", "hypothesis", "decision", "checklist", "diagram"}
LAYOUT_LIMITS = {
    "document": {"rows": 10, "title": 70, "subtitle": 140, "body": 800, "item": 120, "table_rows": 8, "cell": 100},
    "presentation": {"rows": 4, "title": 48, "subtitle": 100, "body": 260, "item": 80, "table_rows": 6, "cell": 60},
}


def args():
    parser = argparse.ArgumentParser(description="Render a token-driven ReportLab document design system.")
    parser.add_argument("--tokens", required=True, type=Path)
    parser.add_argument("--layout", required=True, type=Path)
    parser.add_argument("--content", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--font-dir", default=Path.home() / "Library/Fonts", type=Path)
    parser.add_argument("--expect-pages", type=int)
    parser.add_argument("--export-png-dir", type=Path, help="Optional directory to also export per-page PNG images (at --png-dpi).")
    parser.add_argument("--png-dpi", type=int, default=144, help="DPI for --export-png-dir (144 produces exact 1920x1080 for 16:9 presentation).")
    return parser.parse_args()


def yaml_file(path):
    """Use macOS Ruby's standard YAML parser so the ReportLab runtime needs no PyYAML."""
    ruby = "require 'yaml'; require 'json'; puts JSON.generate(YAML.load_file(ARGV[0]))"
    result = subprocess.run(["/usr/bin/ruby", "-e", ruby, str(path)], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def hex_color(value):
    return colors.HexColor(value)


def relative_luminance(value):
    rgb = [int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(first, second):
    light, dark = sorted((relative_luminance(first), relative_luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def numeric_token(value, path, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{path}: must be a number")
    if not minimum <= value <= maximum:
        raise ValueError(f"{path}: must be between {minimum} and {maximum}")
    return value


def resolve_tokens(raw):
    required_root = {"font_family", "color_palette", "typography", "spacing"}
    allowed = required_root | {"diagram_palette"}
    missing_root = required_root - set(raw)
    if missing_root:
        raise ValueError("design-tokens.yaml is missing: " + ", ".join(sorted(missing_root)))
    unexpected = set(raw) - allowed
    if unexpected:
        raise ValueError("design-tokens.yaml has unsupported keys: " + ", ".join(sorted(unexpected)))
    family = raw.get("font_family")
    if family not in FONT_PROFILES:
        raise ValueError("Unsupported font_family. Supported values: " + ", ".join(FONT_PROFILES))
    palette = raw.get("color_palette", {})
    missing = REQUIRED_PALETTE_KEYS - set(palette)
    if missing:
        raise ValueError("color_palette is missing: " + ", ".join(sorted(missing)))
    unexpected_palette = set(palette) - REQUIRED_PALETTE_KEYS
    if unexpected_palette:
        raise ValueError("color_palette has unsupported keys: " + ", ".join(sorted(unexpected_palette)))
    invalid = [key for key, value in palette.items() if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value)]
    if invalid:
        raise ValueError("color_palette values must use #RRGGBB hex: " + ", ".join(sorted(invalid)))
    for foreground, background, minimum in (("primary", "white", 4.5), ("accent", "white", 4.5), ("text", "white", 7.0)):
        ratio = contrast_ratio(palette[foreground], palette[background])
        if ratio < minimum:
            raise ValueError(f"color_palette.{foreground} contrast against {background} is {ratio:.2f}:1; requires {minimum:.1f}:1")

    if "diagram_palette" in raw:
        dp = raw["diagram_palette"]
        if not isinstance(dp, dict):
            raise ValueError("diagram_palette: must be an object")
        missing_dp = DIAGRAM_PALETTE_KEYS - set(dp)
        if missing_dp:
            raise ValueError("diagram_palette is missing: " + ", ".join(sorted(missing_dp)))
        unexpected_dp = set(dp) - DIAGRAM_PALETTE_KEYS
        if unexpected_dp:
            raise ValueError("diagram_palette has unsupported keys: " + ", ".join(sorted(unexpected_dp)))
        invalid_dp = [key for key, value in dp.items() if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value)]
        if invalid_dp:
            raise ValueError("diagram_palette values must use #RRGGBB hex: " + ", ".join(sorted(invalid_dp)))
        for fg, bg, minimum in (("ink", "paper", 7.0), ("accent", "paper", 4.5), ("muted", "paper", 4.5), ("soft", "paper", 4.5)):
            ratio = contrast_ratio(dp[fg], dp[bg])
            if ratio < minimum:
                raise ValueError(f"diagram_palette.{fg} contrast against {bg} is {ratio:.2f}:1; requires {minimum:.1f}:1")
    else:
        dp = default_diagram_palette(palette)

    typography = raw["typography"]
    if not isinstance(typography, dict) or set(typography) != TYPOGRAPHY_MEDIA:
        raise ValueError("typography: requires exactly document and presentation")
    for media in sorted(TYPOGRAPHY_MEDIA):
        roles = typography[media]
        if not isinstance(roles, dict) or set(roles) != TYPOGRAPHY_ROLES:
            raise ValueError(f"typography.{media}: requires exactly " + ", ".join(sorted(TYPOGRAPHY_ROLES)))
        for role in sorted(TYPOGRAPHY_ROLES):
            spec = roles[role]
            path = f"typography.{media}.{role}"
            if not isinstance(spec, dict) or set(spec) != TYPOGRAPHY_FIELDS:
                raise ValueError(f"{path}: requires exactly size, leading, space_before, and space_after")
            size = numeric_token(spec["size"], f"{path}.size", 5, 72)
            leading = numeric_token(spec["leading"], f"{path}.leading", 5, 144)
            if leading < size:
                raise ValueError(f"{path}.leading: must be greater than or equal to size")
            numeric_token(spec["space_before"], f"{path}.space_before", 0, 72)
            numeric_token(spec["space_after"], f"{path}.space_after", 0, 72)
        ordered = [roles[key]["size"] for key in ("title", "section", "subsection", "body", "small")]
        if not all(first > second for first, second in zip(ordered, ordered[1:])):
            raise ValueError(f"typography.{media}: size hierarchy must be title > section > subsection > body > small")

    spacing = raw["spacing"]
    if not isinstance(spacing, dict) or set(spacing) != SPACING_FIELDS:
        raise ValueError("spacing: requires exactly " + ", ".join(sorted(SPACING_FIELDS)))
    for key, value in spacing.items():
        numeric_token(value, f"spacing.{key}", 0, 72)

    return {"font_files": FONT_PROFILES[family], "color": palette, "diagram_palette": dp, "typography": typography, "spacing": spacing, **SYSTEM_RULES}


def require_text(data, key, limit, path):
    if key not in data:
        raise ValueError(f"{path}: missing required field '{key}'")
    value = data[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{path}.{key}: must be a non-empty string")
    if len(value) > limit:
        raise ValueError(f"{path}.{key}: {len(value)} characters exceeds limit {limit}")


def require_string_items(items, path, minimum, maximum, character_limit):
    if not isinstance(items, list) or not minimum <= len(items) <= maximum:
        raise ValueError(f"{path}: requires {minimum} to {maximum} items")
    for index, item in enumerate(items):
        if not isinstance(item, str) or not item.strip() or len(item) > character_limit:
            raise ValueError(f"{path}[{index}]: must be 1 to {character_limit} characters")


def validate_component(data, layout_name, path, column_count):
    if not isinstance(data, dict):
        raise ValueError(f"{path}: component must be an object")
    ctype = data.get("type")
    if ctype not in COMPONENT_FIELDS:
        raise ValueError(f"{path}.type: unsupported component '{ctype}'")
    required, optional = COMPONENT_FIELDS[ctype]
    allowed = {"type", "width"} | required | optional
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(f"{path}: unsupported fields for {ctype}: {', '.join(sorted(unknown))}")
    missing = required - set(data)
    if missing:
        raise ValueError(f"{path}: missing fields for {ctype}: {', '.join(sorted(missing))}")
    width = data.get("width", 1)
    if not isinstance(width, (int, float)) or width <= 0:
        raise ValueError(f"{path}.width: must be a positive number")
    if "level" in data and data["level"] not in {2, 3}:
        raise ValueError(f"{path}.level: must be 2 or 3")
    if ctype in FULL_WIDTH_COMPONENTS and column_count != 1:
        raise ValueError(f"{path}: {ctype} must occupy a full-width row")

    limits = LAYOUT_LIMITS[layout_name]
    if ctype == "title":
        require_text(data, "title", limits["title"], path)
        if "eyebrow" in data:
            require_text(data, "eyebrow", 72, path)
        if "subtitle" in data:
            require_text(data, "subtitle", limits["subtitle"], path)
    elif ctype == "heading":
        require_text(data, "text", limits["title"], path)
        if "eyebrow" in data:
            require_text(data, "eyebrow", 72, path)
    elif ctype in {"text", "callout"}:
        require_text(data, "title" if ctype == "text" else "label", 50, path)
        require_text(data, "body", limits["body"], path)
    elif ctype == "metric":
        require_text(data, "label", 30, path)
        require_text(data, "value", 16, path)
        require_text(data, "caption", 60, path)
    elif ctype == "table":
        require_text(data, "title", 50, path)
        columns, rows = data["columns"], data["rows"]
        if not isinstance(columns, list) or not 2 <= len(columns) <= 4:
            raise ValueError(f"{path}.columns: table requires 2 to 4 columns")
        if not isinstance(rows, list) or not 1 <= len(rows) <= limits["table_rows"]:
            raise ValueError(f"{path}.rows: table requires 1 to {limits['table_rows']} rows")
        for col_index, value in enumerate(columns):
            if not isinstance(value, str) or not value.strip() or len(value) > 30:
                raise ValueError(f"{path}.columns[{col_index}]: must be 1 to 30 characters")
        for row_index, row in enumerate(rows):
            if not isinstance(row, list) or len(row) != len(columns):
                raise ValueError(f"{path}.rows[{row_index}]: cell count must match {len(columns)} columns")
            for cell_index, value in enumerate(row):
                if not isinstance(value, str) or not value.strip() or len(value) > limits["cell"]:
                    raise ValueError(f"{path}.rows[{row_index}][{cell_index}]: must be 1 to {limits['cell']} characters")
    elif ctype in {"list", "timeline"}:
        require_text(data, "title", 50, path)
        items = data["items"]
        max_items = 6 if layout_name == "document" else 5
        if ctype == "timeline":
            max_items -= 1
        if not isinstance(items, list) or not 1 <= len(items) <= max_items:
            raise ValueError(f"{path}.items: {ctype} requires 1 to {max_items} items")
        for item_index, item in enumerate(items):
            item_path = f"{path}.items[{item_index}]"
            if ctype == "list":
                if not isinstance(item, str) or not item.strip() or len(item) > limits["item"]:
                    raise ValueError(f"{item_path}: must be 1 to {limits['item']} characters")
            else:
                if not isinstance(item, dict) or set(item) != {"label", "body"}:
                    raise ValueError(f"{item_path}: timeline item requires only label and body")
                require_text(item, "label", 20, item_path)
                require_text(item, "body", limits["item"], item_path)
    elif ctype == "comparison":
        require_text(data, "title", 50, path)
        for key in ("left_label", "right_label"):
            require_text(data, key, 30, path)
        for key in ("left_body", "right_body"):
            require_text(data, key, limits["item"], path)
    elif ctype == "question_grid":
        require_text(data, "title", 50, path)
        maximum = 8 if layout_name == "document" else 4
        require_string_items(data["items"], f"{path}.items", 2, maximum, limits["item"])
    elif ctype == "numbered_items":
        require_text(data, "title", 50, path)
        maximum = 5 if layout_name == "document" else 4
        items = data["items"]
        if not isinstance(items, list) or not 2 <= len(items) <= maximum:
            raise ValueError(f"{path}.items: requires 2 to {maximum} items")
        for item_index, item in enumerate(items):
            item_path = f"{path}.items[{item_index}]"
            if not isinstance(item, dict) or set(item) != {"label", "body"}:
                raise ValueError(f"{item_path}: numbered item requires only label and body")
            require_text(item, "label", 24, item_path)
            require_text(item, "body", limits["item"], item_path)
    elif ctype in {"hypothesis", "decision"}:
        require_text(data, "label", 36, path)
        require_text(data, "body", limits["body"], path)
    elif ctype == "checklist":
        require_text(data, "title", 50, path)
        maximum = 6 if layout_name == "document" else 4
        require_string_items(data["items"], f"{path}.items", 2, maximum, limits["item"])
    elif ctype == "diagram":
        validate_diagram(data, layout_name, path)


def validate_content(content, layout_name):
    if layout_name not in LAYOUT_LIMITS:
        raise ValueError(f"layout.name: unsupported layout '{layout_name}'")
    if not isinstance(content, dict) or not isinstance(content.get("document"), dict):
        raise ValueError("content.document: required object")
    unknown_document_fields = set(content["document"]) - {"title", "subtitle", "date", "footer_title", "footer_right"}
    if unknown_document_fields:
        raise ValueError("content.document: unsupported fields: " + ", ".join(sorted(unknown_document_fields)))
    require_text(content["document"], "title", 120, "content.document")
    for key, limit in (("subtitle", 180), ("date", 30), ("footer_title", 120)):
        if key in content["document"]:
            require_text(content["document"], key, limit, "content.document")
    if "footer_right" in content["document"]:
        val = content["document"]["footer_right"]
        if not isinstance(val, str) or len(val) > 40:
            raise ValueError("content.document.footer_right: must be a string up to 40 characters")
    pages = content.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError("content.pages: requires at least one page")
    for page_index, page in enumerate(pages):
        page_path = f"content.pages[{page_index}]"
        rows = page.get("rows") if isinstance(page, dict) else None
        if not isinstance(rows, list) or not 1 <= len(rows) <= LAYOUT_LIMITS[layout_name]["rows"]:
            raise ValueError(f"{page_path}.rows: requires 1 to {LAYOUT_LIMITS[layout_name]['rows']} rows")
        title_count = 0
        table_count = 0
        for row_index, row in enumerate(rows):
            row_path = f"{page_path}.rows[{row_index}]"
            columns = row.get("columns") if isinstance(row, dict) else None
            if not isinstance(columns, list) or not 1 <= len(columns) <= 3:
                raise ValueError(f"{row_path}.columns: requires 1 to 3 components")
            row_types = [column.get("type") if isinstance(column, dict) else None for column in columns]
            if "title" in row_types and (row_index != 0 or len(columns) != 1):
                raise ValueError(f"{row_path}: title must be the first, full-width row")
            for column_index, column in enumerate(columns):
                path = f"{row_path}.columns[{column_index}]"
                validate_component(column, layout_name, path, len(columns))
                title_count += column.get("type") == "title"
                table_count += column.get("type") == "table"
            if len(columns) > 1 and len(set(row_types)) != 1:
                found = ", ".join(str(row_type) for row_type in row_types)
                raise ValueError(
                    f"{row_path}.columns: all components in a multi-column row must use the same type; found {found}"
                )
        if title_count > 1:
            raise ValueError(f"{page_path}: allows at most one title component")
        if title_count and page_index != 0:
            raise ValueError(f"{page_path}: title is only allowed on the first page")
        if table_count > 1:
            raise ValueError(f"{page_path}: allows at most one table component")


def validate_layout(layout):
    if not isinstance(layout, dict):
        raise ValueError("layout: required object")
    if set(layout) != {"name", "canvas", "margins_mm", "regions_mm"}:
        raise ValueError("layout: requires only name, canvas, margins_mm, and regions_mm")
    expected_canvas = {
        "document": {"kind": "A4", "orientation": "portrait"},
        "presentation": {"kind": "widescreen", "orientation": "landscape"},
    }
    name = layout.get("name")
    if name not in expected_canvas:
        raise ValueError("layout.name: supported values are document and presentation")
    if layout.get("canvas") != expected_canvas[name]:
        raise ValueError(f"layout.canvas: {name} requires {expected_canvas[name]}")
    for field, keys in (("margins_mm", {"top", "right", "bottom", "left"}), ("regions_mm", {"header", "footer"})):
        values = layout.get(field)
        if not isinstance(values, dict) or set(values) != keys:
            raise ValueError(f"layout.{field}: requires exactly {', '.join(sorted(keys))}")
        minimum = 0 if field == "regions_mm" else 0.01
        if any(not isinstance(value, (int, float)) or value < minimum for value in values.values()):
            qualifier = "non-negative" if field == "regions_mm" else "positive"
            raise ValueError(f"layout.{field}: values must be {qualifier} numbers")


def register_fonts(tokens, font_dir):
    files = tokens["font_files"]
    wanted = {"DS-Regular": files["regular"], "DS-Semibold": files["semibold"], "DS-Bold": files["bold"]}
    missing = [str(font_dir / filename) for filename in wanted.values() if not (font_dir / filename).exists()]
    if missing:
        raise FileNotFoundError("Missing Korean fonts: " + ", ".join(missing))
    for name, filename in wanted.items():
        pdfmetrics.registerFont(TTFont(name, str(font_dir / filename)))


def styles(tokens, presentation):
    typo = tokens["typography"]["presentation" if presentation else "document"]
    c = tokens["color"]
    def style(name, font, key, color, alignment=TA_LEFT, **kwargs):
        spec = typo[key]
        kwargs.setdefault("spaceBefore", spec["space_before"])
        kwargs.setdefault("spaceAfter", spec["space_after"])
        return ParagraphStyle(name, fontName=font, fontSize=spec["size"], leading=spec["leading"], textColor=hex_color(color), wordWrap="CJK", alignment=alignment, **kwargs)
    return {
        "h1": style("h1", "DS-Bold", "title", c["primary"]),
        "h2": style("h2", "DS-Bold", "section", c["primary"]),
        "h3": style("h3", "DS-Semibold", "subsection", c["text"]),
        "callout_label": style("calloutlabel", "DS-Bold", "subsection", c["primary"]),
        "eyebrow": style("eyebrow", "DS-Semibold", "small", c["accent"]),
        "subtitle": style("subtitle", "DS-Regular", "body", c["muted"]),
        "body": style("body", "DS-Regular", "body", c["text"]),
        "small": style("small", "DS-Regular", "small", c["text"]),
        "small_bold": style("smallbold", "DS-Semibold", "small", c["text"]),
        "small_bold_inverse": style("smallboldinverse", "DS-Semibold", "small", c["white"]),
        "table_header": style("tablehead", "DS-Semibold", "small", c["white"]),
        "metric": style("metric", "DS-Bold", "metric", c["accent"], TA_CENTER),
        "metric_label": style("metriclabel", "DS-Semibold", "small", c["muted"], TA_CENTER),
        "section_number": style("sectionnumber", "DS-Bold", "section", c["accent"], TA_CENTER, spaceBefore=0, spaceAfter=0),
        "small_number": style("smallnumber", "DS-Bold", "small", c["accent"], TA_CENTER, spaceBefore=0, spaceAfter=0),
        "subsection_cell": style("subsectioncell", "DS-Semibold", "subsection", c["text"], spaceBefore=0, spaceAfter=0),
        "subsection_inverse_cell": style("subsectioninversecell", "DS-Bold", "subsection", c["white"], spaceBefore=0, spaceAfter=0),
        "body_cell": style("bodycell", "DS-Regular", "body", c["text"], spaceBefore=0, spaceAfter=0),
        "body_bold_cell": style("bodyboldcell", "DS-Semibold", "body", c["text"], spaceBefore=0, spaceAfter=0),
    }


class Component(Flowable):
    """Flat content component. Columns, tables, and accent rules provide hierarchy."""
    def __init__(self, children, tokens, tone="surface"):
        super().__init__()
        self.children = children
        self.tokens = tokens
        self.tone = tone
        self.width = self.height = 0

    def padding(self):
        if self.tone == "accent":
            return self.tokens["spacing"]["accent_inset"], 0
        return 0, 0

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        pad_x, pad_y = self.padding()
        inner = avail_width - 2 * pad_x
        height = 2 * pad_y
        for child in self.children:
            height += child.getSpaceBefore()
            _, h = child.wrap(inner, avail_height)
            height += h + child.getSpaceAfter()
        self.height = height
        return avail_width, height

    def draw(self):
        c = self.canv
        token = self.tokens
        c.saveState()
        pad_x, pad_y = self.padding()
        if self.tone == "accent":
            c.setStrokeColor(hex_color(token["color"]["accent"]))
            c.setLineWidth(2)
            c.line(0, 0, 0, self.height)
        cursor = self.height - pad_y
        for child in self.children:
            cursor -= child.getSpaceBefore()
            w, h = child.wrap(self.width - 2 * pad_x, self.height)
            cursor -= h
            child.drawOn(c, pad_x, cursor)
            cursor -= child.getSpaceAfter()
        c.restoreState()


def paragraph(value, style):
    return Paragraph(str(value), style)


def body_paragraphs(value, style, gap):
    parts = [part.strip() for part in re.split(r"\n\s*\n", str(value).strip()) if part.strip()]
    output = []
    for index, part in enumerate(parts):
        if index:
            output.append(Spacer(1, gap))
        output.append(paragraph(part, style))
    return output


def heading_style(data, style):
    return style["h3" if data.get("level", 2) == 3 else "h2"]


def component(data, token, style, presentation=False):
    ctype = data["type"]
    if ctype == "title":
        items = []
        if data.get("eyebrow"):
            items.append(paragraph(data["eyebrow"], style["eyebrow"]))
        items.append(paragraph(data["title"], style["h1"]))
        if data.get("subtitle"):
            items += [paragraph(data["subtitle"], style["subtitle"])]
        return Component(items, token)
    if ctype == "heading":
        items = []
        if data.get("eyebrow"):
            items.append(paragraph(data["eyebrow"], style["eyebrow"]))
        items.append(paragraph(data["text"], heading_style(data, style)))
        return Component(items, token)
    if ctype == "text":
        items = [paragraph(data["title"], heading_style(data, style))]
        items += body_paragraphs(data["body"], style["body"], token["spacing"]["paragraph_gap"])
        return Component(items, token)
    if ctype == "callout":
        items = [paragraph(data["label"], style["callout_label"])]
        items += body_paragraphs(data["body"], style["body"], token["spacing"]["paragraph_gap"])
        return Component(items, token, "accent")
    if ctype == "metric":
        return Component([paragraph(data["label"], style["metric_label"]), paragraph(data["value"], style["metric"]), paragraph(data["caption"], style["metric_label"])], token, "accent")
    if ctype == "list":
        items = [paragraph(data["title"], heading_style(data, style))]
        items += [paragraph("• " + item, style["body"]) for item in data["items"]]
        return Component(items, token)
    if ctype == "table":
        header = [paragraph(value, style["table_header"]) for value in data["columns"]]
        values = [header] + [[paragraph(value, style["small"]) for value in row] for row in data["rows"]]
        table = Table(values, colWidths=None, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), hex_color(token["color"]["primary"])),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [hex_color(token["color"]["white"]), hex_color(token["color"]["surface"])]),
            ("GRID", (0, 0), (-1, -1), token["border_width"], hex_color(token["color"]["border"])),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return Component([paragraph(data["title"], heading_style(data, style)), table], token)
    if ctype == "timeline":
        items = [paragraph(data["title"], heading_style(data, style))]
        for item in data["items"]:
            items.append(paragraph(f"<b>{item['label']}</b>　{item['body']}", style["body"]))
        return Component(items, token, "accent")
    if ctype == "comparison":
        inner = Table([[paragraph(data["left_label"], style["small_bold"]), paragraph(data["right_label"], style["small_bold_inverse"])], [paragraph(data["left_body"], style["small"]), paragraph(data["right_body"], style["small"])]], colWidths=None)
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), hex_color(token["color"]["surface_accent"])),
            ("BACKGROUND", (1, 0), (1, 0), hex_color(token["color"]["primary"])),
            ("TEXTCOLOR", (1, 0), (1, 0), hex_color(token["color"]["white"])),
            ("GRID", (0, 0), (-1, -1), token["border_width"], hex_color(token["color"]["border"])),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        return Component([paragraph(data["title"], heading_style(data, style)), inner], token)
    if ctype == "question_grid":
        rows = []
        for index in range(0, len(data["items"]), 2):
            row = []
            for item_index in range(index, min(index + 2, len(data["items"]))):
                row += [paragraph(item_index + 1, style["section_number"]), paragraph(data["items"][item_index], style["body_cell"])]
            if len(row) == 2:
                row += [paragraph("", style["section_number"]), paragraph("", style["body_cell"])]
            rows.append(row)
        inner = Table(rows, colWidths=["6%", "44%", "6%", "44%"])
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), hex_color(token["color"]["surface"])),
            ("GRID", (0, 0), (-1, -1), token["border_width"], hex_color(token["color"]["border"])),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (0, -1), "CENTER"), ("ALIGN", (2, 0), (2, -1), "CENTER"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        return Component([paragraph(data["title"], heading_style(data, style)), inner], token)
    if ctype == "numbered_items":
        rows = [[paragraph(index + 1, style["small_number"]), paragraph(item["label"], style["small_bold"]), paragraph(item["body"], style["small"])] for index, item in enumerate(data["items"])]
        inner = Table(rows, colWidths=["6%", "18%", "76%"])
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (1, -1), hex_color(token["color"]["surface_accent"])),
            ("BACKGROUND", (2, 0), (2, -1), hex_color(token["color"]["white"])),
            ("GRID", (0, 0), (-1, -1), token["border_width"], hex_color(token["color"]["border"])),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        return Component([paragraph(data["title"], heading_style(data, style)), inner], token)
    if ctype == "hypothesis":
        inner = Table([[paragraph(data["label"], style["subsection_cell"]), paragraph(data["body"], style["body_cell"])]], colWidths=["28%", "72%"])
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), hex_color(token["color"]["surface_accent"])),
            ("BOX", (0, 0), (-1, -1), token["border_width"], hex_color(token["color"]["accent"])),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        return Component([inner], token)
    if ctype == "decision":
        inner = Table([[paragraph(data["label"], style["subsection_inverse_cell"]), paragraph(data["body"], style["body_cell"])]], colWidths=["16%", "84%"])
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), hex_color(token["color"]["primary"])),
            ("BACKGROUND", (1, 0), (1, 0), hex_color(token["color"]["white"])),
            ("BOX", (0, 0), (-1, -1), token["border_width"], hex_color(token["color"]["primary"])),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        return Component([inner], token)
    if ctype == "checklist":
        rows = []
        for index in range(0, len(data["items"]), 2):
            row = [paragraph("&#9633; " + data["items"][index], style["body_cell"])]
            row.append(paragraph("&#9633; " + data["items"][index + 1], style["body_cell"]) if index + 1 < len(data["items"]) else paragraph("", style["body_cell"]))
            rows.append(row)
        inner = Table(rows, colWidths=["50%", "50%"])
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), hex_color(token["color"]["surface"])),
            ("GRID", (0, 0), (-1, -1), token["border_width"], hex_color(token["color"]["border"])),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        return Component([paragraph(data["title"], heading_style(data, style)), inner], token)
    if ctype == "diagram":
        items = []
        if data.get("title"):
            items.append(paragraph(data["title"], heading_style(data, style)))
        items.append(DiagramFlowable(data, token, presentation=presentation))
        return Component(items, token)
    raise ValueError(f"Unsupported component type: {ctype}")


def page_rows(page, token, style, content_width, presentation):
    output = []
    gap = token["spacing"]["column_gap"]
    row_gap = token["spacing"]["presentation_row_gap" if presentation else "document_row_gap"]
    for row in page["rows"]:
        columns = row["columns"]
        weights = [column.get("width", 1) for column in columns]
        usable = content_width - gap * (len(columns) - 1)
        widths = [usable * weight / sum(weights) for weight in weights]
        components = [component(column, token, style, presentation=presentation) for column in columns]
        grid = Table([components], colWidths=widths, hAlign="LEFT")
        grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0), ("COLSPACING", (0, 0), (-1, -1), gap)]))
        output += [grid, Spacer(1, row_gap)]
    return output


def render(token, layout, content, output, font_dir, expected_pages=None, export_png_dir=None, png_dpi=144):
    validate_layout(layout)
    presentation = layout["name"] == "presentation"
    validate_content(content, layout["name"])
    register_fonts(token, font_dir)
    style = styles(token, presentation)
    page_size = landscape(A4) if layout["canvas"]["kind"] == "A4" and layout["canvas"]["orientation"] == "landscape" else A4
    if layout["canvas"]["kind"] == "widescreen":
        page_size = WIDESCREEN
    width, height = page_size
    m = layout["margins_mm"]
    left, right, top, bottom = [m[key] * mm for key in ("left", "right", "top", "bottom")]
    region = layout["regions_mm"]
    content_width = width - left - right
    header_height = region["header"] if presentation else 0
    frame = Frame(left, bottom + region["footer"] * mm, content_width, height - top - bottom - (header_height + region["footer"]) * mm, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    document = content["document"]

    def chrome(canvas, doc):
        canvas.saveState()
        c = token["color"]
        if presentation:
            canvas.setFont("DS-Semibold", 7.2)
            canvas.setFillColor(hex_color(c["muted"]))
            canvas.drawString(left, height - top + 4 * mm, document["title"])
        y = bottom - 3 * mm
        canvas.setFont("DS-Regular", 6.7)
        canvas.setFillColor(hex_color(c["muted"]))
        footer_left = document.get("footer_title", document.get("date", document["title"])) if presentation else document.get("footer_title", document["title"])
        canvas.drawString(left, y, footer_left)
        right_label = document["footer_right"] if "footer_right" in document else token["footer"].get("confidentiality", "")
        label = f"{right_label}  |  {doc.page}" if right_label else str(doc.page)
        canvas.drawRightString(width - right, y, label)
        canvas.restoreState()

    output.parent.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(str(output), pagesize=page_size, leftMargin=left, rightMargin=right, topMargin=top, bottomMargin=bottom, title=document["title"])
    doc.addPageTemplates(PageTemplate(id=layout["name"], frames=[frame], onPage=chrome))
    story = []
    for index, page in enumerate(content["pages"]):
        story.extend(page_rows(page, token, style, content_width, presentation))
        if index < len(content["pages"]) - 1:
            story.append(PageBreak())
    doc.build(story)
    count = len(PdfReader(str(output)).pages)
    if expected_pages is not None and count != expected_pages:
        output.unlink(missing_ok=True)
        raise RuntimeError(f"Expected {expected_pages} pages, got {count}.")
    print(output.resolve())
    if export_png_dir is not None:
        export_png_dir.mkdir(parents=True, exist_ok=True)
        prefix = export_png_dir / output.stem
        subprocess.run(["pdftoppm", "-png", "-r", str(png_dpi), str(output), str(prefix)], check=True)
        for png in sorted(export_png_dir.glob(f"{output.stem}-*.png")):
            print(png.resolve())


def main():
    a = args()
    render(
        resolve_tokens(yaml_file(a.tokens)),
        yaml_file(a.layout),
        yaml_file(a.content),
        a.output,
        a.font_dir,
        a.expect_pages,
        a.export_png_dir,
        a.png_dpi,
    )


if __name__ == "__main__":
    main()

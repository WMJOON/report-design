#!/usr/bin/env python3
"""Load and validate orthogonal {layout, theme}.ttl files for report-design.

- assets/layout/{document,slide}.ttl : fixed canvas, margins, spacing, and typography roles
- assets/theme/{editorial,corporate}.ttl : font-family and WCAG-validated color palettes only
"""
import re
from pathlib import Path
from rdflib import Graph, Namespace, RDF

RD = Namespace("https://example.org/ontology/report-design#")

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

FONT_PROFILES = {
    "Noto Sans KR": {
        "regular": "NotoSansKR-Regular.ttf",
        "semibold": "NotoSansKR-SemiBold.ttf",
        "bold": "NotoSansKR-Bold.ttf",
    },
}

COLOR_MAP = {
    "primary": RD.primaryColor,
    "accent": RD.accentColor,
    "text": RD.textColor,
    "muted": RD.mutedColor,
    "surface": RD.surfaceColor,
    "surface_accent": RD.surfaceAccentColor,
    "border": RD.borderColor,
    "white": RD.whiteColor,
}

DIAGRAM_COLOR_MAP = {
    "paper": RD.diagramPaper,
    "paper_2": RD.diagramPaper2,
    "ink": RD.diagramInk,
    "muted": RD.diagramMuted,
    "soft": RD.diagramSoft,
    "rule": RD.diagramRule,
    "accent": RD.diagramAccent,
    "accent_tint": RD.diagramAccentTint,
}

SPACING_MAP = {
    "accent_inset": RD.accentInset,
    "column_gap": RD.columnGap,
    "row_gap": RD.rowGap,
    "paragraph_gap": RD.paragraphGap,
}

DOCUMENT_TYPO_ROLES = ("h1", "h2", "h3", "h4", "body", "small", "metric")
DOCUMENT_HIERARCHY = ("h1", "h2", "h3", "h4", "body", "small")

SLIDE_TYPO_ROLES = ("cover", "headline", "subhead", "body", "small", "metric")
SLIDE_HIERARCHY = ("cover", "headline", "subhead", "body", "small")


def _luminance(hex_str):
    rgb = [int(hex_str[i : i + 2], 16) / 255.0 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(c1, c2):
    l1, l2 = sorted((_luminance(c1), _luminance(c2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def _one_str(g, subj, pred, name):
    val = g.value(subj, pred)
    if val is None:
        raise ValueError(f"TTL missing required property '{name}'")
    return str(val)


def _one_float(g, subj, pred, name, lo=0.0, hi=200.0):
    val = g.value(subj, pred)
    if val is None:
        raise ValueError(f"TTL missing required numeric property '{name}'")
    num = float(val)
    if not lo <= num <= hi:
        raise ValueError(f"TTL property '{name}'={num} out of range [{lo}, {hi}]")
    return num


def _opt_float(g, subj, pred, name, default, lo=0.0, hi=200.0):
    """Optional numeric property: default when absent, range-checked when present."""
    return default if g.value(subj, pred) is None else _one_float(g, subj, pred, name, lo, hi)


def _check_hex(val, name):
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", val):
        raise ValueError(f"Theme '{name}' must be #RRGGBB hex, got '{val}'")
    return val


def resolve_layout_path(spec):
    """Resolve shorthand ('document', 'slide', 'slides') or explicit .ttl path."""
    s = str(spec)
    if s in {"document", "doc"}:
        return ASSETS_DIR / "layout" / "document.ttl"
    if s in {"document-landscape", "doc-landscape", "landscape"}:
        return ASSETS_DIR / "layout" / "document-landscape.ttl"
    if s in {"slide", "slides", "presentation"}:
        return ASSETS_DIR / "layout" / "slide.ttl"
    p = Path(s)
    if p.exists():
        return p
    candidate = ASSETS_DIR / "layout" / f"{s}.ttl"
    if candidate.exists():
        return candidate
    raise FileNotFoundError(f"Layout TTL not found: {spec}")


def resolve_theme_path(spec):
    """Resolve shorthand ('editorial', 'corporate') or explicit .ttl path."""
    s = str(spec)
    p = Path(s)
    if p.exists():
        return p
    candidate = ASSETS_DIR / "theme" / f"{s}.ttl"
    if candidate.exists():
        return candidate
    raise FileNotFoundError(f"Theme TTL not found: {spec}")


def load_layout(layout_spec):
    """Load fixed layout geometry, spacing, and typography from a layout .ttl file."""
    path = resolve_layout_path(layout_spec)
    g = Graph()
    g.parse(str(path), format="turtle")

    nodes = list(g.subjects(RDF.type, RD.Layout))
    if len(nodes) != 1:
        raise ValueError(f"{path}: expected exactly one rd:Layout instance (found {len(nodes)})")
    lo = nodes[0]

    mode = _one_str(g, lo, RD.layoutMode, "rd:layoutMode")
    if mode not in {"document", "slide"}:
        raise ValueError(f"{path}: rd:layoutMode must be 'document' or 'slide' (got '{mode}')")

    spacing = {k: _one_float(g, lo, p, k, 0.0, 72.0) for k, p in SPACING_MAP.items()}
    # How far stretched slide cards may grow beyond their natural height (ratio).
    growth = {
        "diagram_card": _opt_float(g, lo, RD.diagramCardMaxGrowth, "diagramCardMaxGrowth", 1.6, 1.0, 4.0),
        "text_card": _opt_float(g, lo, RD.textCardMaxGrowth, "textCardMaxGrowth", 1.35, 1.0, 4.0),
    }

    typography = {}
    for tnode in g.objects(lo, RD.hasTypography):
        role = _one_str(g, tnode, RD.role, "rd:role")
        size = _one_float(g, tnode, RD.fontSize, f"{role}.fontSize", 5.0, 72.0)
        leading = _one_float(g, tnode, RD.leading, f"{role}.leading", size, 144.0)
        typography[role] = {
            "size": size,
            "leading": leading,
            "space_before": _one_float(g, tnode, RD.spaceBefore, f"{role}.spaceBefore", 0.0, 72.0),
            "space_after": _one_float(g, tnode, RD.spaceAfter, f"{role}.spaceAfter", 0.0, 72.0),
        }

    expected_roles = set(DOCUMENT_TYPO_ROLES if mode == "document" else SLIDE_TYPO_ROLES)
    missing = expected_roles - set(typography)
    if missing:
        raise ValueError(f"{path}: missing typography roles for {mode}: {', '.join(sorted(missing))}")

    hierarchy = DOCUMENT_HIERARCHY if mode == "document" else SLIDE_HIERARCHY
    sizes = [typography[r]["size"] for r in hierarchy]
    if not all(a > b for a, b in zip(sizes, sizes[1:])):
        raise ValueError(f"{path}: typography hierarchy violated; expected {' > '.join(hierarchy)}")

    return {
        "mode": mode,
        "canvas": {
            "kind": _one_str(g, lo, RD.canvasKind, "rd:canvasKind"),
            "orientation": _one_str(g, lo, RD.orientation, "rd:orientation"),
        },
        "margins_mm": {
            "top": _one_float(g, lo, RD.marginTopMm, "marginTopMm", 1.0, 60.0),
            "right": _one_float(g, lo, RD.marginRightMm, "marginRightMm", 1.0, 60.0),
            "bottom": _one_float(g, lo, RD.marginBottomMm, "marginBottomMm", 1.0, 60.0),
            "left": _one_float(g, lo, RD.marginLeftMm, "marginLeftMm", 1.0, 60.0),
        },
        "regions_mm": {
            "header": _one_float(g, lo, RD.headerMm, "headerMm", 0.0, 40.0),
            "footer": _one_float(g, lo, RD.footerMm, "footerMm", 0.0, 40.0),
        },
        "spacing": spacing,
        "growth": growth,
        "typography": typography,
    }


def load_theme(theme_spec):
    """Load font-family and WCAG-validated colors from a theme .ttl file."""
    path = resolve_theme_path(theme_spec)
    g = Graph()
    g.parse(str(path), format="turtle")

    nodes = list(g.subjects(RDF.type, RD.Theme))
    if len(nodes) != 1:
        raise ValueError(f"{path}: expected exactly one rd:Theme instance (found {len(nodes)})")
    theme = nodes[0]

    # Enforce strict separation: themes must NOT declare typography or layout overrides
    if list(g.objects(theme, RD.hasTypography)) or list(g.subjects(RDF.type, RD.TypographyRole)):
        raise ValueError(f"{path}: theme TTL must not define typography; typography is fixed in layout/*.ttl")

    family = _one_str(g, theme, RD.fontFamily, "rd:fontFamily")
    if family not in FONT_PROFILES:
        raise ValueError(f"Unsupported rd:fontFamily '{family}'")

    color = {k: _check_hex(_one_str(g, theme, p, k), k) for k, p in COLOR_MAP.items()}
    for fg, bg, minimum in (("primary", "white", 4.5), ("accent", "white", 4.5), ("text", "white", 7.0)):
        ratio = contrast_ratio(color[fg], color[bg])
        if ratio < minimum:
            raise ValueError(f"Theme contrast {fg}/{bg} is {ratio:.2f}:1 (requires >= {minimum:.1f}:1)")

    dp = {k: _check_hex(_one_str(g, theme, p, k), k) for k, p in DIAGRAM_COLOR_MAP.items()}
    for fg, bg, minimum in (("ink", "paper", 7.0), ("accent", "paper", 4.5), ("muted", "paper", 4.5), ("soft", "paper", 4.5)):
        ratio = contrast_ratio(dp[fg], dp[bg])
        if ratio < minimum:
            raise ValueError(f"Diagram contrast {fg}/{bg} is {ratio:.2f}:1 (requires >= {minimum:.1f}:1)")

    footer_default = g.value(theme, RD.defaultFooterRight)
    return {
        "font_files": FONT_PROFILES[family],
        "color": color,
        "diagram_palette": dp,
        "footer": {"confidentiality": str(footer_default) if footer_default is not None else ""},
    }


def load_design_system(layout_spec="document", theme_spec="editorial"):
    """Combine a fixed layout .ttl and a color/font theme .ttl into renderer tokens."""
    layout = load_layout(layout_spec)
    theme = load_theme(theme_spec)
    tokens = {
        "font_files": theme["font_files"],
        "color": theme["color"],
        "diagram_palette": theme["diagram_palette"],
        "typography": layout["typography"],
        "spacing": layout["spacing"],
        "growth": layout["growth"],
        "border_width": 0.5,
        "footer": theme["footer"],
    }
    return tokens, layout

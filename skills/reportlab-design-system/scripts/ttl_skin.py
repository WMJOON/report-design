#!/usr/bin/env python3
"""Load and validate RDF Turtle (.ttl) skins for report-design."""
import re
from rdflib import Graph, Namespace, RDF

RD = Namespace("https://example.org/ontology/report-design#")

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
    "document_row_gap": RD.documentRowGap,
    "presentation_row_gap": RD.presentationRowGap,
    "paragraph_gap": RD.paragraphGap,
}

REQUIRED_ROLES = {"title", "section", "subsection", "body", "small", "metric"}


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
        raise ValueError(f"TTL skin missing required property '{name}'")
    return str(val)


def _one_float(g, subj, pred, name, lo=0.0, hi=200.0):
    val = g.value(subj, pred)
    if val is None:
        raise ValueError(f"TTL skin missing required numeric property '{name}'")
    num = float(val)
    if not lo <= num <= hi:
        raise ValueError(f"TTL skin property '{name}'={num} out of range [{lo}, {hi}]")
    return num


def _check_hex(val, name):
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", val):
        raise ValueError(f"TTL skin '{name}' must be #RRGGBB hex, got '{val}'")
    return val


def load_ttl_skin(ttl_path, layout_name="document"):
    """Parse a Turtle (.ttl) skin file into normalized tokens + selected layout."""
    g = Graph()
    g.parse(str(ttl_path), format="turtle")

    skins = list(g.subjects(RDF.type, RD.Skin))
    if len(skins) != 1:
        raise ValueError(f"{ttl_path}: expected exactly one rd:Skin instance (found {len(skins)})")
    skin = skins[0]

    family = _one_str(g, skin, RD.fontFamily, "rd:fontFamily")
    if family not in FONT_PROFILES:
        raise ValueError(f"Unsupported rd:fontFamily '{family}'")

    color = {k: _check_hex(_one_str(g, skin, p, f"rd:{p.split('#')[-1]}"), k) for k, p in COLOR_MAP.items()}
    for fg, bg, minimum in (("primary", "white", 4.5), ("accent", "white", 4.5), ("text", "white", 7.0)):
        ratio = contrast_ratio(color[fg], color[bg])
        if ratio < minimum:
            raise ValueError(f"Skin contrast {fg}/{bg} is {ratio:.2f}:1 (requires >= {minimum:.1f}:1)")

    dp = {k: _check_hex(_one_str(g, skin, p, f"rd:{p.split('#')[-1]}"), k) for k, p in DIAGRAM_COLOR_MAP.items()}
    for fg, bg, minimum in (("ink", "paper", 7.0), ("accent", "paper", 4.5), ("muted", "paper", 4.5), ("soft", "paper", 4.5)):
        ratio = contrast_ratio(dp[fg], dp[bg])
        if ratio < minimum:
            raise ValueError(f"Diagram contrast {fg}/{bg} is {ratio:.2f}:1 (requires >= {minimum:.1f}:1)")

    spacing = {k: _one_float(g, skin, p, k, 0.0, 72.0) for k, p in SPACING_MAP.items()}

    footer_default = g.value(skin, RD.defaultFooterRight)
    footer_right = str(footer_default) if footer_default is not None else ""

    # Layouts
    layouts = {}
    for lo_node in g.objects(skin, RD.hasLayout):
        lname = _one_str(g, lo_node, RD.layoutName, "rd:layoutName")
        layouts[lname] = {
            "name": "presentation" if lname in {"slides", "presentation"} else "document",
            "canvas": {
                "kind": _one_str(g, lo_node, RD.canvasKind, "rd:canvasKind"),
                "orientation": _one_str(g, lo_node, RD.orientation, "rd:orientation"),
            },
            "margins_mm": {
                "top": _one_float(g, lo_node, RD.marginTopMm, "marginTopMm", 1.0, 60.0),
                "right": _one_float(g, lo_node, RD.marginRightMm, "marginRightMm", 1.0, 60.0),
                "bottom": _one_float(g, lo_node, RD.marginBottomMm, "marginBottomMm", 1.0, 60.0),
                "left": _one_float(g, lo_node, RD.marginLeftMm, "marginLeftMm", 1.0, 60.0),
            },
            "regions_mm": {
                "header": _one_float(g, lo_node, RD.headerMm, "headerMm", 0.0, 40.0),
                "footer": _one_float(g, lo_node, RD.footerMm, "footerMm", 0.0, 40.0),
            },
        }
    key = "slides" if layout_name in {"slides", "presentation"} else "document"
    if key not in layouts:
        raise ValueError(f"{ttl_path}: missing rd:Layout with rd:layoutName '{key}'")

    # Typography
    typography = {"document": {}, "presentation": {}}
    for tnode in g.objects(skin, RD.hasTypography):
        media_raw = _one_str(g, tnode, RD.media, "rd:media")
        media = "presentation" if media_raw in {"slides", "presentation"} else "document"
        role = _one_str(g, tnode, RD.role, "rd:role")
        size = _one_float(g, tnode, RD.fontSize, f"{media}.{role}.fontSize", 5.0, 72.0)
        leading = _one_float(g, tnode, RD.leading, f"{media}.{role}.leading", size, 144.0)
        typography[media][role] = {
            "size": size,
            "leading": leading,
            "space_before": _one_float(g, tnode, RD.spaceBefore, f"{media}.{role}.spaceBefore", 0.0, 72.0),
            "space_after": _one_float(g, tnode, RD.spaceAfter, f"{media}.{role}.spaceAfter", 0.0, 72.0),
        }

    for media in ("document", "presentation"):
        missing = REQUIRED_ROLES - set(typography[media])
        if missing:
            raise ValueError(f"{ttl_path}: typography.{media} missing roles: {', '.join(sorted(missing))}")
        order = [typography[media][r]["size"] for r in ("title", "section", "subsection", "body", "small")]
        if not all(a > b for a, b in zip(order, order[1:])):
            raise ValueError(f"{ttl_path}: typography.{media} must maintain title > section > subsection > body > small")

    tokens = {
        "font_files": FONT_PROFILES[family],
        "color": color,
        "diagram_palette": dp,
        "typography": typography,
        "spacing": spacing,
        "border_width": 0.5,
        "footer": {"confidentiality": footer_right},
    }
    return tokens, layouts[key]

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

VIZ_NAMES = ("rose", "orange", "amber", "green", "teal", "blue", "violet", "magenta")
VIZ_TIERS = ("face", "line", "band")

SPACING_MAP = {
    "accent_inset": RD.accentInset,
    "column_gap": RD.columnGap,
    "row_gap": RD.rowGap,
    "paragraph_gap": RD.paragraphGap,
}

# Editorial layout grid (slides): px on a reference canvas, optional in a layout TTL (these defaults apply when absent).
GRID_DEFAULTS = {"reference_width_px": 1920.0, "margin_px": 96.0, "columns": 10, "gap_px": 32.0}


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


def _opt_bool(g, subj, pred, name, default):
    """Optional boolean property ("true"/"false" or xsd:boolean); default when absent."""
    vals = list(g.objects(subj, pred))
    if not vals:
        return default
    if len(vals) != 1 or str(vals[0]).lower() not in ("true", "false", "1", "0"):
        raise ValueError(f"Layout '{name}' must be one boolean (true or false), got {[str(v) for v in vals]}")
    return str(vals[0]).lower() in ("true", "1")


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
    if s in {"academic", "paper"}:
        return ASSETS_DIR / "layout" / "academic.ttl"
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

    grid = {
        "reference_width_px": _opt_float(g, lo, RD.gridReferenceWidthPx, "gridReferenceWidthPx", GRID_DEFAULTS["reference_width_px"], 320.0, 8000.0),
        "margin_px": _opt_float(g, lo, RD.gridMarginPx, "gridMarginPx", GRID_DEFAULTS["margin_px"], 0.0, 1000.0),
        "columns": int(_opt_float(g, lo, RD.gridColumns, "gridColumns", GRID_DEFAULTS["columns"], 2.0, 24.0)),
        "gap_px": _opt_float(g, lo, RD.gridGapPx, "gridGapPx", GRID_DEFAULTS["gap_px"], 0.0, 200.0),
    }
    grid_w = grid["reference_width_px"] - 2 * grid["margin_px"]
    if grid_w <= 0 or grid_w - (grid["columns"] - 1) * grid["gap_px"] <= 0:
        raise ValueError(f"{path}: grid leaves no room for columns (width {grid['reference_width_px']}px, margin {grid['margin_px']}px, "
                         f"{grid['columns']} columns, gap {grid['gap_px']}px)")
    grid["column_px"] = (grid_w - (grid["columns"] - 1) * grid["gap_px"]) / grid["columns"]

    # v0.10.0 continuous body columns (document mode). Absent = one column, so layouts written before this load unchanged.
    # Separate from rd:columnGap / rd:gridColumns, which belong to `columns N` fences and the slide grid.
    ncols = _opt_float(g, lo, RD.bodyColumns, "bodyColumns", 1.0, 1.0, 2.0)
    if ncols != int(ncols):
        raise ValueError(f"{path}: rd:bodyColumns must be 1 or 2 (got {ncols})")
    min_w = _opt_float(g, lo, RD.bodyColumnMinWidth, "bodyColumnMinWidth", 180.0, 0.0, 600.0)
    if min_w <= 0:
        raise ValueError(f"{path}: rd:bodyColumnMinWidth must be positive (got {min_w})")
    body = {
        "columns": int(ncols),
        "column_gap": _opt_float(g, lo, RD.bodyColumnGap, "bodyColumnGap", 18.0, 0.0, 72.0),
        "column_min_width": min_w,
        "overview_full_width": _opt_bool(g, lo, RD.overviewFullWidth, "overviewFullWidth", True),
        "overview_gap": _opt_float(g, lo, RD.overviewBodyGap, "overviewBodyGap", 7.0, 0.0, 72.0),
        "balance_last": _opt_bool(g, lo, RD.balanceLastColumns, "balanceLastColumns", True),
        "honor_page_breaks": _opt_bool(g, lo, RD.honorExplicitPageBreaks, "honorExplicitPageBreaks", False),
    }
    # v0.10.0 compact tables / chart label scale: None = keep the renderer's own values (layouts written before load unchanged).
    for key, pred, name, lo_, hi_ in (("table_pad_x", RD.tableCellPaddingX, "tableCellPaddingX", 0.0, 24.0),
                                      ("table_pad_y", RD.tableCellPaddingY, "tableCellPaddingY", 0.0, 24.0),
                                      ("chart_label_scale", RD.chartLabelScale, "chartLabelScale", 0.5, 1.0)):
        body[key] = _opt_float(g, lo, pred, name, 0.0, lo_, hi_) if (lo, pred, None) in g else None
    if body["chart_label_scale"] is not None and body["chart_label_scale"] <= 0:
        raise ValueError(f"{path}: rd:chartLabelScale must be a positive scale (got {body['chart_label_scale']})")

    # v0.10.0 display-math block tokens (pt). Optional, so layouts written before math support load unchanged.
    math = {
        "font_size": _opt_float(g, lo, RD.mathFontSize, "mathFontSize", None, 8.0, 72.0),  # None = body size, set below
        "space_before": _opt_float(g, lo, RD.mathSpaceBefore, "mathSpaceBefore", 10.0, 0.0, 72.0),
        "space_after": _opt_float(g, lo, RD.mathSpaceAfter, "mathSpaceAfter", 10.0, 0.0, 72.0),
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
    if math["font_size"] is None:   # formulas read at the size of the prose around them (v0.11.0)
        math["font_size"] = max(8.0, typography.get("body", {}).get("size", 8.0))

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
        "fill_height": _opt_bool(g, lo, RD.diagramFillHeight, "diagramFillHeight", False),
        "grid": grid,
        "math": math,
        "body": body,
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

    viz = {}
    for n in VIZ_NAMES:
        got = [g.value(theme, RD[f"viz{n.capitalize()}{t.capitalize()}"]) for t in VIZ_TIERS]
        if all(v is None for v in got):
            continue
        if any(v is None for v in got):
            raise ValueError(f"{path}: visualization colour '{n}' needs face, line and band")
        face, line, band = (_check_hex(str(v), f"viz {n}") for v in got)
        if contrast_ratio(face, dp["muted"]) < 4.5 or contrast_ratio(line, face) < 4.5:
            raise ValueError(f"{path}: visualization colour '{n}' fails text contrast (face/muted or line/face < 4.5:1)")
        viz[n] = {"face": face, "line": line, "band": band}

    footer_default = g.value(theme, RD.defaultFooterRight)
    return {
        "viz_palette": viz,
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
        "viz_palette": theme["viz_palette"],
        "typography": layout["typography"],
        "spacing": layout["spacing"],
        "growth": layout["growth"],
        "fill_height": layout.get("fill_height", False),  # v0.9.11 fill=height default (rd:diagramFillHeight)
        "grid": layout["grid"],
        "body": layout["body"],  # v0.10.0 rd:bodyColumns / bodyColumnGap / bodyColumnMinWidth / overviewBodyGap / balanceLastColumns / honorExplicitPageBreaks / table padding / chartLabelScale
        "math": layout["math"],  # v0.10.0 rd:mathFontSize / rd:mathSpaceBefore / rd:mathSpaceAfter
        "border_width": 0.5,
        "footer": theme["footer"],
    }
    return tokens, layout


# ---------------------------------------------------------------------------------------------
# Visualization concepts: skos:Concept --rd:semanticColor--> palette name (shared by every
# native diagram/chart that colours things by meaning; looks come from the theme palette).
# ---------------------------------------------------------------------------------------------
BUILTIN_CONCEPTS = Path(__file__).resolve().parent.parent / "assets" / "ontology" / "viz-concepts.ttl"


def _local_name(uri):
    text = str(uri)
    return re.split(r"[#/]", text.rstrip("/#"))[-1]


def _pick_label(labels):
    """prefLabel by language: ko, then en, then any."""
    by_lang = {}
    for lit in labels:
        by_lang.setdefault((lit.language or "").lower(), str(lit))
    for lang in ("ko", "en"):
        if lang in by_lang:
            return by_lang[lang]
    return next(iter(by_lang.values()))


def read_concept_file(path):
    """Parse one concept TTL into {local name: {label, label_en, color, dash, stripes, source}}.

    Rules (SHACL twin: assets/ontology/viz-shapes.ttl): every skos:Concept has a prefLabel and exactly one
    rd:semanticColor that is a palette colour; rd:stripes 1-4 and rd:dashPattern are optional.
    """
    from rdflib.namespace import SKOS
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"concepts file not found: {path}")
    g = Graph()
    try:
        g.parse(str(path), format="turtle")
    except Exception as exc:  # rdflib raises several parser error types
        raise ValueError(f"{path}: cannot parse concepts TTL ({exc})") from exc
    out = {}
    for subj in sorted(g.subjects(RDF.type, SKOS.Concept), key=str):
        name = _local_name(subj)
        where = f"{path.name}#{name}"
        labels = list(g.objects(subj, SKOS.prefLabel))
        if not labels:
            raise ValueError(f"{where}: concept has no skos:prefLabel (add a label such as \"고객\"@ko)")
        colors = list(g.objects(subj, RD.semanticColor))
        if len(colors) != 1:
            raise ValueError(f"{where}: needs exactly one rd:semanticColor (found {len(colors)}); "
                             f"palette colours: {', '.join(VIZ_NAMES)}")
        cname = _local_name(colors[0])
        cname = cname[3:].lower() if cname.startswith("viz") else cname.lower()
        if cname not in VIZ_NAMES:
            raise ValueError(f"{where}: rd:semanticColor '{_local_name(colors[0])}' is not a palette colour "
                             f"({', '.join(VIZ_NAMES)})")
        stripes = g.value(subj, RD.stripes)
        if stripes is not None:
            try:
                stripes = int(stripes)
            except (TypeError, ValueError):
                raise ValueError(f"{where}: rd:stripes must be an integer 1-4") from None
            if not 1 <= stripes <= 4:
                raise ValueError(f"{where}: rd:stripes must be 1-4 (got {stripes})")
        dash = g.value(subj, RD.dashPattern)
        if dash is not None:
            dash = str(dash).strip()
            if not re.match(r"^[0-9.]+(,[0-9.]+)*$", dash):
                raise ValueError(f"{where}: rd:dashPattern must be comma-separated numbers such as 3,2 (got '{dash}')")
        chip = g.value(subj, RD.chipLabel)
        if chip is not None:
            chip = str(chip).strip()
            if not 1 <= len(chip) <= 4 or re.search(r"\s", chip):
                raise ValueError(f"{where}: rd:chipLabel must be 1-4 characters without spaces (got '{chip}')")
        en = [l for l in labels if (l.language or "").lower() == "en"]
        out[name] = {"label": _pick_label(labels), "label_en": str(en[0]) if en else "",
                     "color": cname, "dash": dash, "stripes": stripes, "chip": chip, "source": where}
    return out


def load_concepts(project_paths=()):
    """Concept lookup tables: project files (first file wins on a repeated name) and the built-in set.

    A name is resolved project first, then built in; a project concept overrides a built-in one silently.
    """
    project = {}
    for path in project_paths:
        for name, concept in read_concept_file(path).items():
            project.setdefault(name, concept)
    return {"project": project, "builtin": read_concept_file(BUILTIN_CONCEPTS)}

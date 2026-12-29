#!/usr/bin/env python3
"""Vector editorial diagram components styled after cathrynlavery/diagram-design."""
import math
import re
import unicodedata
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.textsplit import ALL_CANNOT_START
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import Flowable, Paragraph
from reportlab.platypus.paragraph import ParaLines, cjkU, makeCJKParaLine
from reportlab.rl_config import _FUZZ


DIAGRAM_PALETTE_KEYS = {
    "paper",
    "paper_2",
    "ink",
    "muted",
    "soft",
    "rule",
    "accent",
    "accent_tint",
}

DIAGRAM_VARIANTS = {"steps", "boundary", "pipeline", "layers", "cycle"}

DIAGRAM_LIMITS = {
    "document": {
        "eyebrow": 96,
        "caption": 160,
        "title": 56,
        "steps_min": 2,
        "steps_max": 5,
        "zones_min": 2,
        "zones_max": 4,
        "zone_items_max": 4,
        "stages_min": 3,
        "stages_max": 6,
        "layers_min": 2,
        "layers_max": 5,
        "layer_items_max": 4,
        "node_title": 40,
        "node_eyebrow": 36,
        "node_body": 110,
        "node_footer": 56,
        "node_caption": 64,
        "pill_item": 42,
        "foundation_title": 56,
        "foundation_body": 140,
    },
    "presentation": {
        "eyebrow": 72,
        "caption": 120,
        "title": 48,
        "steps_min": 2,
        "steps_max": 4,
        "zones_min": 2,
        "zones_max": 3,
        "zone_items_max": 3,
        "stages_min": 3,
        "stages_max": 5,
        "layers_min": 2,
        "layers_max": 4,
        "layer_items_max": 4,
        "node_title": 32,
        "node_eyebrow": 28,
        "node_body": 72,
        "node_footer": 42,
        "node_caption": 48,
        "pill_item": 32,
        "foundation_title": 44,
        "foundation_body": 100,
    },
}


def default_diagram_palette(color_palette):
    """Derive a diagram-design editorial palette when diagram_palette is omitted."""
    return {
        "paper": "#F5F5F5",
        "paper_2": "#ECECEC",
        "ink": color_palette.get("text", "#2D3142"),
        "muted": color_palette.get("muted", "#4F5D75"),
        "soft": "#5A6580",
        "rule": "#BFC0C0",
        "accent": color_palette.get("accent", "#BF4520"),
        "accent_tint": color_palette.get("surface_accent", "#FBF0EC"),
    }


def _hex(value):
    return colors.HexColor(value)


def _safe_text(value):
    return escape(str(value)).replace("\n", "<br/>")


def _require_str(obj, key, limit, path, required=True):
    if key not in obj:
        if required:
            raise ValueError(f"{path}: missing required field '{key}'")
        return
    val = obj[key]
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{path}.{key}: must be a non-empty string")
    if len(val) > limit:
        raise ValueError(f"{path}.{key}: {len(val)} characters exceeds limit {limit}")


def _check_accent_budget(items, path, max_accents=2):
    count = 0
    for idx, item in enumerate(items):
        accent = item.get("accent", False)
        if not isinstance(accent, bool):
            raise ValueError(f"{path}[{idx}].accent: must be a boolean")
        if accent:
            count += 1
    if count > max_accents:
        raise ValueError(
            f"{path}: at most {max_accents} focal accent nodes allowed per diagram (found {count}); "
            "per diagram-design editorial rules, reserve accent for 1-2 focal points"
        )


def scaled_limits(limits, label=1.0):
    """label=NN% (v0.9.7): text-length limits (characters) grow as 1/label, rounded down, because the same width
    holds that many more characters at the smaller size. Counts (*_min / *_max: steps, levels, children) stay:
    they are density and height budgets, not text fit. `title` stays: it is drawn outside the diagram at full size."""
    if label == 1.0:
        return limits
    return {k: (int(v / label + 1e-9) if isinstance(v, int) and not isinstance(v, bool)
                and not k.endswith(("_min", "_max")) and k != "title" else v) for k, v in limits.items()}


def validate_diagram(data, layout_name, path, label=1.0):
    """Validate diagram component schema, editorial density, and accent budget."""
    limits = scaled_limits(DIAGRAM_LIMITS[layout_name], label)
    variant = data.get("variant")
    if variant not in DIAGRAM_VARIANTS:
        raise ValueError(
            f"{path}.variant: unsupported variant '{variant}'; expected one of {', '.join(sorted(DIAGRAM_VARIANTS))}"
        )

    _require_str(data, "eyebrow", limits["eyebrow"], path, required=True)
    _require_str(data, "title", limits["title"], path, required=False)
    _require_str(data, "caption", limits["caption"], path, required=False)

    if variant in EXTENDED_DIAGRAM_VARIANTS:
        _validate_extended(data, limits, path)
        return

    variant_fields = {
        "steps": ({"nodes"}, {"foundation", "connect"}),
        "boundary": ({"zones"}, {"connect"}),
        "pipeline": ({"stages"}, set()),
        "layers": ({"layers"}, {"direction"}),
        "cycle": ({"nodes"}, {"center_label"}),
    }
    req_v, opt_v = variant_fields[variant]
    allowed = {"type", "width", "variant", "eyebrow", "title", "level", "caption"} | req_v | opt_v
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(f"{path}: unsupported fields for diagram/{variant}: {', '.join(sorted(unknown))}")
    missing = req_v - set(data)
    if missing:
        raise ValueError(f"{path}: missing required fields for diagram/{variant}: {', '.join(sorted(missing))}")

    if "connect" in data and not isinstance(data["connect"], bool):
        raise ValueError(f"{path}.connect: must be a boolean")

    if variant == "steps":
        nodes = data["nodes"]
        if not isinstance(nodes, list) or not limits["steps_min"] <= len(nodes) <= limits["steps_max"]:
            raise ValueError(
                f"{path}.nodes: requires {limits['steps_min']} to {limits['steps_max']} nodes"
            )
        _check_accent_budget(nodes, f"{path}.nodes")
        node_allowed = {"eyebrow", "title", "body", "footer", "caption", "items", "accent", "tone"}
        for idx, node in enumerate(nodes):
            npath = f"{path}.nodes[{idx}]"
            if not isinstance(node, dict):
                raise ValueError(f"{npath}: must be an object")
            bad = set(node) - node_allowed
            if bad:
                raise ValueError(f"{npath}: unsupported fields: {', '.join(sorted(bad))}")
            _require_str(node, "title", limits["node_title"], npath, required=True)
            _require_str(node, "eyebrow", limits["node_eyebrow"], npath, required=False)
            _require_str(node, "body", limits["node_body"], npath, required=False)
            _require_str(node, "footer", limits["node_footer"], npath, required=False)
            _require_str(node, "caption", limits["node_caption"], npath, required=False)
            if "tone" in node and node["tone"] not in {"default", "muted"}:
                raise ValueError(f"{npath}.tone: must be 'default' or 'muted'")
            if "items" in node:
                items = node["items"]
                if not isinstance(items, list) or not 2 <= len(items) <= 5:
                    raise ValueError(f"{npath}.items: requires 2 to 5 strings")
                for i_idx, item in enumerate(items):
                    if not isinstance(item, str) or not item.strip() or len(item) > limits["pill_item"]:
                        raise ValueError(
                            f"{npath}.items[{i_idx}]: must be 1 to {limits['pill_item']} characters"
                        )
        if "foundation" in data:
            fnd = data["foundation"]
            if not isinstance(fnd, dict) or set(fnd) - {"title", "body"} or "title" not in fnd:
                raise ValueError(f"{path}.foundation: requires 'title' and optional 'body'")
            _require_str(fnd, "title", limits["foundation_title"], f"{path}.foundation", required=True)
            _require_str(fnd, "body", limits["foundation_body"], f"{path}.foundation", required=False)

    elif variant == "boundary":
        zones = data["zones"]
        if not isinstance(zones, list) or not limits["zones_min"] <= len(zones) <= limits["zones_max"]:
            raise ValueError(
                f"{path}.zones: requires {limits['zones_min']} to {limits['zones_max']} zones"
            )
        _check_accent_budget(zones, f"{path}.zones")
        zone_allowed = {"title", "accent", "tone", "style", "width", "items"}
        for idx, zone in enumerate(zones):
            zpath = f"{path}.zones[{idx}]"
            if not isinstance(zone, dict):
                raise ValueError(f"{zpath}: must be an object")
            bad = set(zone) - zone_allowed
            if bad:
                raise ValueError(f"{zpath}: unsupported fields: {', '.join(sorted(bad))}")
            _require_str(zone, "title", limits["node_title"], zpath, required=True)
            if "tone" in zone and zone["tone"] not in {"white", "paper_2"}:
                raise ValueError(f"{zpath}.tone: must be 'white' or 'paper_2'")
            if "style" in zone and zone["style"] not in {"cards", "divided"}:
                raise ValueError(f"{zpath}.style: must be 'cards' or 'divided'")
            if "width" in zone and (isinstance(zone["width"], bool) or not isinstance(zone["width"], (int, float)) or zone["width"] <= 0):
                raise ValueError(f"{zpath}.width: must be a positive number")
            items = zone.get("items")
            if not isinstance(items, list) or not 1 <= len(items) <= limits["zone_items_max"]:
                raise ValueError(f"{zpath}.items: requires 1 to {limits['zone_items_max']} items")
            for i_idx, item in enumerate(items):
                ipath = f"{zpath}.items[{i_idx}]"
                if not isinstance(item, dict) or set(item) - {"title", "body"} or "title" not in item:
                    raise ValueError(f"{ipath}: requires 'title' and optional 'body'")
                _require_str(item, "title", limits["node_title"], ipath, required=True)
                _require_str(item, "body", limits["node_body"], ipath, required=False)

    elif variant == "pipeline":
        stages = data["stages"]
        if not isinstance(stages, list) or not limits["stages_min"] <= len(stages) <= limits["stages_max"]:
            raise ValueError(
                f"{path}.stages: requires {limits['stages_min']} to {limits['stages_max']} stages"
            )
        _check_accent_budget(stages, f"{path}.stages")
        stage_allowed = {"eyebrow", "title", "slot_label", "slot_value", "accent"}
        for idx, stage in enumerate(stages):
            spath = f"{path}.stages[{idx}]"
            if not isinstance(stage, dict):
                raise ValueError(f"{spath}: must be an object")
            bad = set(stage) - stage_allowed
            if bad:
                raise ValueError(f"{spath}: unsupported fields: {', '.join(sorted(bad))}")
            _require_str(stage, "title", 28, spath, required=True)
            _require_str(stage, "eyebrow", 24, spath, required=False)
            _require_str(stage, "slot_label", 16, spath, required=False)
            _require_str(stage, "slot_value", 28, spath, required=True)

    elif variant == "layers":
        if "direction" in data and data["direction"] not in {"none", "down", "up"}:
            raise ValueError(f"{path}.direction: must be 'none', 'down', or 'up'")
        layers = data["layers"]
        if not isinstance(layers, list) or not limits["layers_min"] <= len(layers) <= limits["layers_max"]:
            raise ValueError(
                f"{path}.layers: requires {limits['layers_min']} to {limits['layers_max']} layers"
            )
        _check_accent_budget(layers, f"{path}.layers")
        layer_allowed = {"label", "title", "body", "items", "accent", "tone"}
        for idx, layer in enumerate(layers):
            lpath = f"{path}.layers[{idx}]"
            if not isinstance(layer, dict):
                raise ValueError(f"{lpath}: must be an object")
            bad = set(layer) - layer_allowed
            if bad:
                raise ValueError(f"{lpath}: unsupported fields: {', '.join(sorted(bad))}")
            _require_str(layer, "title", limits["node_title"], lpath, required=True)
            _require_str(layer, "label", limits["node_eyebrow"], lpath, required=False)
            _require_str(layer, "body", limits["node_body"], lpath, required=False)
            if "tone" in layer and layer["tone"] not in {"default", "muted"}:
                raise ValueError(f"{lpath}.tone: must be 'default' or 'muted'")
            if "items" in layer:
                items = layer["items"]
                if not isinstance(items, list) or not 2 <= len(items) <= limits["layer_items_max"]:
                    raise ValueError(f"{lpath}.items: requires 2 to {limits['layer_items_max']} strings")
                for i_idx, item in enumerate(items):
                    if not isinstance(item, str) or not item.strip() or len(item) > 28:
                        raise ValueError(f"{lpath}.items[{i_idx}]: must be 1 to 28 characters")

    elif variant == "cycle":
        _require_str(data, "center_label", 24, path, required=False)
        nodes = data["nodes"]
        if not isinstance(nodes, list) or len(nodes) not in {3, 4}:
            raise ValueError(f"{path}.nodes: cycle variant requires exactly 3 or 4 nodes")
        _check_accent_budget(nodes, f"{path}.nodes")
        node_allowed = {"eyebrow", "title", "body", "accent"}
        for idx, node in enumerate(nodes):
            npath = f"{path}.nodes[{idx}]"
            if not isinstance(node, dict):
                raise ValueError(f"{npath}: must be an object")
            bad = set(node) - node_allowed
            if bad:
                raise ValueError(f"{npath}: unsupported fields: {', '.join(sorted(bad))}")
            _require_str(node, "title", limits["node_title"], npath, required=True)
            _require_str(node, "eyebrow", limits["node_eyebrow"], npath, required=False)
            _require_str(node, "body", limits["node_body"], npath, required=False)


# Label scale (```diagram <variant> label=85%, v0.9.7): every text role is multiplied by it; boxes are
# measured from the scaled text, so fewer wrapped lines give shorter boxes. Shrink only (70..100%), and
# no text may come out smaller than LABEL_MIN_PT. The floor sits one ~15% step below the smallest text the
# limits already print (a slide matrix chip of 5.2pt drawn at ~90%, ~4.7pt).
LABEL_SCALE_RANGE = (70, 100)
from ratio_fit import FIT_PASSES, LABEL_MIN_PT, FitOverflow, RatioFit  # noqa: E402,F401  (v0.9.11: shared with SVG)


class LabelFloorError(ValueError):
    """Text below LABEL_MIN_PT (v0.9.10: carries min_pt and scale so a fit can stop at the floor)."""

    def __init__(self, msg, min_pt, scale):
        super().__init__(msg)
        self.min_pt, self.scale = min_pt, scale


def check_label_floor(min_pt, scale, what):
    """min_pt: the smallest text size at the requested scale. Raise when it is below LABEL_MIN_PT."""
    if min_pt < LABEL_MIN_PT - 1e-6:
        base = min_pt / scale
        need = math.ceil(LABEL_MIN_PT / base * 100 - 1e-9)
        raise LabelFloorError(f"{what}: label={round(scale * 100)}% makes the smallest text {min_pt:.2f}pt, below the "
                         f"{LABEL_MIN_PT:.1f}pt floor (its 100% size is {base:.2f}pt); use label={need}% or more", min_pt, scale)


DIAGRAM_REF_BODY = 8.9  # A4 body size (pt) the diagram text ladder is tuned at


def diagram_text_factor(tokens):
    """Layout body / 8.9 (A4 and A4 landscape 1.0, 16:9 1.18). Until v0.9.8 it sized 16:9 `process` text; since v0.9.9 every
    layout uses layout_ladder and this is only the fallback for callers without a ladder."""
    try:
        return float(tokens["typography"]["body"]["size"]) / DIAGRAM_REF_BODY
    except (KeyError, TypeError, ValueError):
        return 1.0


def layout_ladder(tokens):
    """Diagram text targets (pt) from the layout's typography, on every layout (v0.9.9; 16:9 only in v0.9.7-v0.9.8):
    node titles = body, group / zone labels = body, node subtitles and edge labels = small, captions = small x 8/9
    (16:9 10.5 / 10.5 / 9 / 8, A4 and A4 landscape 8.9 / 8.9 / 7.6 / 6.76). These are the largest sizes: a figure that
    does not fit its page or cell is scaled down, never up. None when the layout has no body/small sizes (the old fixed
    A4 ladder is then used)."""
    try:
        b = float(tokens["typography"]["body"]["size"])
        sm = float(tokens["typography"]["small"]["size"])
    except (KeyError, TypeError, ValueError):
        return None
    return {"title": b, "zone": b, "body": sm, "caption": sm * 8.0 / 9.0}


slide_ladder = layout_ladder  # v0.9.7 name


# role -> (ladder step, anchor role), v0.9.11: every diagram text is one of three steps (layout_ladder): title = layout
# body, sub = layout small (subtitles, values, edge labels), meta = small x 8/9 (eyebrows, chips, legends, captions, axis
# ticks, dates). Each role is its own anchor, so it gets its step size exactly; the tuned A4 sizes no longer set ratios.
def _steps(title=(), sub=(), meta=()):
    return {**{k: ("title", k) for k in title}, **{k: ("body", k) for k in sub}, **{k: ("caption", k) for k in meta}}


NATIVE_LADDER = _steps(
    title=("node_title", "node_title_accent", "node_title_sm", "subcard_title", "pipe_title", "center", "zone_title",
           "zone_title_accent"),
    sub=("node_body", "node_body_ink", "node_footer", "node_footer_accent", "subcard_body", "pipe_slot_value",
         "pipe_slot_value_accent", "layer_item", "pill"),
    meta=("eyebrow", "node_eyebrow", "node_eyebrow_accent", "pipe_eyebrow", "pipe_eyebrow_accent", "pipe_slot_label",
          "node_caption", "caption"))
EXT_LADDER = _steps(
    title=("title", "title_acc", "title_sm", "title_sm_acc", "c_title", "c_title_acc"),
    sub=("body", "body_sm", "c_value", "c_center", "cell", "crit"),
    meta=("date", "date_acc", "chip", "chip_acc", "axis", "axis_r", "col_head"))


def _laddered(a4, groups, ladder, label=1.0):
    """Laddered styles from the tuned A4 ones: each role scaled so its group's anchor hits the ladder size (x label scale)."""
    out = {}
    for k, st in a4.items():
        g, anchor = groups[k]
        f = ladder[g] / a4[anchor].fontSize * label
        out[k] = ParagraphStyle(st.name + "_16", parent=st, fontSize=st.fontSize * f, leading=st.leading * f)
    return out


def diagram_styles_for(dp, presentation, label=1.0, tokens=None):
    """Native diagram styles from the layout's body/small ladder (v0.9.9: A4 too; v0.9.7 16:9 only). Without tokens the old
    fixed ladder is used."""
    ladder = layout_ladder(tokens) if tokens is not None else None
    if ladder is None:
        return _diagram_styles(dp, presentation, label)
    return _laddered(_diagram_styles(dp, False), NATIVE_LADDER, ladder, label)


def ext_styles_for(dp, presentation, label=1.0, tokens=None):
    ladder = layout_ladder(tokens) if tokens is not None else None
    if ladder is None:
        return _ext_styles(dp, presentation, label)
    return _laddered(_ext_styles(dp, False), EXT_LADDER, ladder, label)


def _diagram_styles(dp, presentation, label=1.0, text=None):
    scale = (text if text is not None else (1.35 if presentation else 1.0)) * label

    def ps(name, font, size, leading, color, align=TA_LEFT):
        return ParagraphStyle(
            name,
            fontName=font,
            fontSize=size * scale * 1.08,
            leading=leading * scale * 1.1,
            textColor=_hex(color),
            wordWrap="CJK",
            alignment=align,
            spaceBefore=0,
            spaceAfter=0,
        )

    return {
        "eyebrow": ps("dg_eyebrow", "DS-Semibold", 7.0, 9.5, dp["soft"]),
        "node_eyebrow": ps("dg_neyebrow", "DS-Semibold", 6.8, 9.2, dp["soft"]),
        "node_eyebrow_accent": ps("dg_neyebrow_acc", "DS-Semibold", 6.8, 9.2, dp["accent"]),
        "node_title": ps("dg_ntitle", "DS-Bold", 8.8, 11.8, dp["ink"]),
        "node_title_accent": ps("dg_ntitle_acc", "DS-Bold", 8.8, 11.8, dp["accent"]),
        "node_title_sm": ps("dg_ntitle_sm", "DS-Bold", 7.6, 10.2, dp["ink"]),
        "node_body": ps("dg_nbody", "DS-Regular", 7.3, 10.4, dp["muted"]),
        "node_body_ink": ps("dg_nbody_ink", "DS-Regular", 7.3, 10.4, dp["ink"]),
        "node_footer": ps("dg_nfooter", "DS-Semibold", 7.6, 10.4, dp["ink"]),
        "node_footer_accent": ps("dg_nfooter_acc", "DS-Semibold", 7.6, 10.4, dp["accent"]),
        "node_caption": ps("dg_ncaption", "DS-Regular", 6.7, 9.4, dp["muted"]),
        "pill": ps("dg_pill", "DS-Semibold", 7.1, 9.6, dp["ink"]),
        "zone_title": ps("dg_ztitle", "DS-Semibold", 8.2, 11.0, dp["muted"]),  # v0.9.11: node titles are Bold ink
        "zone_title_accent": ps("dg_ztitle_acc", "DS-Semibold", 8.2, 11.0, dp["accent"]),
        "subcard_title": ps("dg_stitle", "DS-Bold", 7.8, 10.4, dp["ink"]),
        "subcard_body": ps("dg_sbody", "DS-Regular", 7.0, 9.8, dp["muted"]),
        "pipe_eyebrow": ps("dg_peyebrow", "DS-Semibold", 6.3, 8.6, dp["soft"]),
        "pipe_eyebrow_accent": ps("dg_peyebrow_acc", "DS-Semibold", 6.3, 8.6, dp["accent"]),
        "pipe_title": ps("dg_ptitle", "DS-Bold", 7.3, 9.8, dp["ink"]),
        "pipe_slot_label": ps("dg_pslabel", "DS-Regular", 6.4, 8.8, dp["muted"]),
        "pipe_slot_value": ps("dg_psval", "DS-Semibold", 7.0, 9.4, dp["ink"]),
        "pipe_slot_value_accent": ps("dg_psval_acc", "DS-Semibold", 7.0, 9.4, dp["accent"]),
        "layer_item": ps("dg_litem", "DS-Semibold", 7.3, 9.8, dp["ink"], TA_CENTER),
        "center": ps("dg_center", "DS-Semibold", 7.4, 9.8, dp["soft"], TA_CENTER),
        "caption": ps("dg_caption", "DS-Regular", 7.2, 10.2, dp["muted"]),
    }


# Chunks a diagram line must not be cut inside: a number (sign/currency, separators) with its attached unit (%, letters or
# up to 3 Hangul syllables), and a Latin word. ReportLab's CJK wrapping otherwise breaks them between any two characters.
_ATOM_RE = re.compile(r"[$₩€£¥+\-±~]?\d+(?:[.,:/]\d+)*(?:%p?|[A-Za-z]+|[가-힣]{1,3})?"
                      r"|[A-Za-z0-9]+(?:['’\-_.][A-Za-z0-9]+)*")
# The number part alone: when number+unit is wider than the line, the break goes between the two (12,000 / 건).
_NUM_RE = re.compile(r"[$₩€£¥+\-±~]?\d+(?:[.,:/]\d+)*(?:%p?)?")
_EOJEOL_RE = re.compile(r"[^\s·/→]+")  # a Korean word with its particle; opt-in (steps titles)
_CANNOT_END = "([{‘“「『（《〈【"
SHRINK_MIN_PT = 7.0  # A4: smallest size a card text is shrunk to so that a chunk stays whole. Slides are read projected,
# so their floor is the diagram's own smallest (meta) size. A text already smaller than the floor is not shrunk.
# Steps cards that are too narrow for a chunk give up space before text size: side padding, then the arrow gap.
STEPS_PAD_MIN = 4.5  # pt, card side padding (slides x1.5)
STEPS_GAP_MIN = 14.0  # pt, gap with an arrow: a ~6pt head and a visible shaft (slides 18pt, its head is larger)
STEPS_GAP_MIN_PLAIN = 4.0  # pt, gap without arrows (slides x1.5)


class _DiagramPara(Paragraph):
    """CJK-wrapped diagram text that moves a number+unit or Latin word to the next line instead of cutting it. A chunk
    wider than the line is still cut between characters (number and unit are parted first). With `eojeol`, a Korean word
    is kept too. Lines the stock algorithm leaves whole are returned unchanged."""

    levels = (_ATOM_RE, _NUM_RE)  # tried in this order: the first chunk that fits the line is kept

    def _glyphs(self):
        U = []
        for f in self.frags:
            text = getattr(f, "text", None)
            if text is None:
                text = "".join(getattr(f, "words", []))
            U.extend(cjkU(t, f, "utf8") for t in text) if text else U.append(cjkU(text, f, "utf8"))
        return U

    def _atoms(self, U):
        """[(start, end, width)] glyph ranges of the protected chunks, level by level (empty <br/> glyphs are 0 wide)."""
        chars, index = [], []
        for i, u in enumerate(U):
            chars.extend(u or "\n")
            index.append(i)
        return [(index[m.start()], index[m.end() - 1] + 1, sum(U[i].width for i in range(index[m.start()], index[m.end() - 1] + 1)))
                for level in self.levels for m in level.finditer("".join(chars))]

    def widest_atom(self):
        return max((w for _, _, w in self._atoms(self._glyphs())), default=0.0)

    def breakLinesCJK(self, maxWidths):
        widths = list(maxWidths) if isinstance(maxWidths, (list, tuple)) else [maxWidths]
        stock = super().breakLinesCJK(widths)
        if getattr(self, "_splitpara", 0) or not stock.lines:
            return stock
        U = self._glyphs()
        atoms = self._atoms(U)
        text = "".join(u or "\n" for u in U)
        if stock.kind == 0:
            lines = ["".join(words) for _, words in stock.lines]
        else:
            lines = ["".join(getattr(w, "text", "") for w in line.words) for line in stock.lines]
        pos = 0
        for n, line in enumerate(lines[:-1]):
            at = text.find(line, pos)
            if at < 0:
                return stock
            pos = at + len(line)
            width = widths[min(n, len(widths) - 1)]
            if any(a < pos < b and w <= width + _FUZZ for a, b, w in atoms):
                return self._break_keeping_atoms(U, atoms, widths, stock)
        return stock

    def _break_keeping_atoms(self, U, atoms, widths, stock):
        """The stock CJK greedy loop (cjkFragSplit) plus one rule: a break inside a chunk that fits moves before it."""
        spans, start, n = [], 0, len(U)
        while start < n:
            width = widths[min(len(spans), len(widths) - 1)]
            end, used, forced = start, 0.0, False
            while end < n:
                used += U[end].width
                end += 1
                forced = hasattr(U[end - 1].frag, "lineBreak")
                if forced or (used > width + _FUZZ and used > 0):
                    break
            else:
                spans.append((start, n, width, False))
                break
            if not forced:
                over, moved = end - 1, False
                if ord(U[over] or " ") < 0x3000:  # back up to a space or a CJK character in the second half of the line
                    for j in range(over, (start + end) >> 1, -1):
                        if (U[j] and unicodedata.category(U[j]) == "Zs") or ord(U[j] or " ") >= 0x3000:
                            if j + 1 < end:
                                end, moved = j + 1, True
                                break
                if not moved and U[over] not in ALL_CANNOT_START and end > start + 1:
                    end -= 1
                for a, b, w in atoms:
                    if a < end < b and a > start and w <= width + _FUZZ:
                        end = a
                        while end - 1 > start and U[end - 1] in _CANNOT_END:
                            end -= 1
                        break
            spans.append((start, end, width, forced))
            start = end
        used = [sum(u.width for u in U[a:b]) for a, b, _, _ in spans]
        if stock.kind == 0:
            return stock.clone(lines=[(width - w, ["".join(U[a:b])]) for (a, b, width, _), w in zip(spans, used)])
        calc = getattr(self, "autoLeading", getattr(self.style, "autoLeading", "")) not in ("", "off")
        return ParaLines(kind=1, lines=[makeCJKParaLine(U[a:b], width, w, width - w, forced, calc)
                                        for (a, b, width, forced), w in zip(spans, used)])


def _para(text, style, eojeol=False):
    p = _DiagramPara(_safe_text(text), style)
    if eojeol:
        p.levels = (_EOJEOL_RE,) + _DiagramPara.levels
    return p


def _shrunk_styles(items, floor_pt):
    """items: [(role, text, style, avail_width)] -> {role: style} for the roles where a chunk is wider than its line. A
    role and its `_accent` colour variant are one role: every text of it gets the same smaller size (leading too), never below floor_pt; past that it is cut."""
    need, styles = {}, {}
    for role, text, style, avail in items:
        styles[role] = style
        widest = _para(text, style, role == "node_title").widest_atom()
        if avail > 0 and widest > avail + _FUZZ:
            key = role.removesuffix("_accent")
            need[key] = min(need.get(key, 1.0), avail / widest * 0.999)
    out = {}
    for role, style in styles.items():
        ratio = need.get(role.removesuffix("_accent"))
        if ratio is None:
            continue
        ratio = max(ratio, min(1.0, floor_pt / style.fontSize))
        out[role] = ParagraphStyle(f"{style.name}_fit", parent=style, fontSize=style.fontSize * ratio,
                                   leading=style.leading * ratio)
    return out


def _draw_arrow(canvas, x1, y1, x2, y2, color_hex, head_len=4.6, head_w=2.6, line_width=0.9):
    """Draw a crisp orthogonal vector arrow with a solid triangular head."""
    k = _LOOK["arrow_scale"]
    head_len, head_w, line_width = head_len * 1.3 * k, head_w * 1.35 * k, line_width * 1.45 * k
    canvas.saveState()
    canvas.setLineCap(1)
    col = _hex(color_hex)
    canvas.setStrokeColor(col)
    canvas.setFillColor(col)
    canvas.setLineWidth(line_width)

    dx = x2 - x1
    dy = y2 - y1
    dist = (dx * dx + dy * dy) ** 0.5
    if dist < 1e-3:
        canvas.restoreState()
        return
    ux, uy = dx / dist, dy / dist
    shaft_x2 = x2 - ux * (head_len * 0.85)
    shaft_y2 = y2 - uy * (head_len * 0.85)
    canvas.line(x1, y1, shaft_x2, shaft_y2)

    bx = x2 - ux * head_len
    by = y2 - uy * head_len
    px, py = -uy * head_w, ux * head_w
    path = canvas.beginPath()
    path.moveTo(x2, y2)
    path.lineTo(bx + px, by + py)
    path.lineTo(bx - px, by - py)
    path.close()
    canvas.drawPath(path, stroke=0, fill=1)
    canvas.restoreState()


# Per-draw look, set by DiagramFlowable.draw(): ink outlines are softened to a
# blended border and corners are rounded. Cards are flat (no drop shadow) by
# default; ```diagram <variant> shadow=on sets "shadow" to restore it.
_LOOK = {"radius": 0.0, "stroke_map": {}, "fill_map": {}, "shadow": None, "white": "#FFFFFF",
         "accent": None, "accent_tint": None, "arrow_scale": 1.0}


def _blend(hex_a, hex_b, t):
    """Mix two #RRGGBB colors: t=0 gives a, t=1 gives b."""
    a = [int(hex_a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(hex_b.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def _draw_box(canvas, x, y, w, h, fill_hex, stroke_hex, stroke_width=0.75, radius=None):
    r = _LOOK["radius"] if radius is None else radius
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    stroke_hex = _LOOK["stroke_map"].get(str(stroke_hex).upper(), stroke_hex)
    is_focal = (_LOOK["accent"] and str(stroke_hex).upper() == _LOOK["accent"].upper()
                and str(fill_hex).upper() == str(_LOOK["accent_tint"]).upper())
    fill_hex = _LOOK["fill_map"].get(str(fill_hex).upper(), fill_hex)
    canvas.saveState()
    shadow = _LOOK["shadow"]
    if shadow and str(fill_hex).upper() == _LOOK["white"].upper() and h > 14:
        canvas.setFillColor(_hex(shadow))
        canvas.setFillAlpha(0.55)
        if r:
            canvas.roundRect(x + 0.6, y - 1.4, w, h, r, stroke=0, fill=1)
        else:
            canvas.rect(x + 0.6, y - 1.4, w, h, stroke=0, fill=1)
        canvas.setFillAlpha(1)
    canvas.setFillColor(_hex(fill_hex))
    canvas.setStrokeColor(_hex(stroke_hex))
    canvas.setLineWidth(stroke_width)
    if r:
        canvas.roundRect(x, y, w, h, r, stroke=1, fill=1)
    else:
        canvas.rect(x, y, w, h, stroke=1, fill=1)
    if is_focal and h > 18 and w > 18:
        # Focal card: a solid accent band along the top edge, clipped to the corners.
        band = min(3.2, h * 0.08)
        clip = canvas.beginPath()
        if r:
            clip.roundRect(x, y, w, h, r)
        else:
            clip.rect(x, y, w, h)
        canvas.clipPath(clip, stroke=0, fill=0)
        canvas.setFillColor(_hex(stroke_hex))
        canvas.rect(x, y + h - band, w, band, stroke=0, fill=1)
    canvas.restoreState()


def _wrap_stack(paragraphs, width, gap):
    measured = []
    total = 0.0
    for idx, p in enumerate(paragraphs):
        _, h = p.wrap(width, 10000)
        measured.append((p, h))
        total += h
        if idx:
            total += gap
    return measured, total


def _draw_stack(canvas, measured, x, top_y, gap):
    cursor = top_y
    for p, h in measured:
        cursor -= h
        p.drawOn(canvas, x, cursor)
        cursor -= gap
    return cursor


from survey_charts import (EVIDENCE_KEYS, SURVEY_FIELDS, SURVEY_KV, SURVEY_LIMITS, SURVEY_VARIANTS,  # noqa: E402  (v0.12.0)
                           SurveyChartMixin, parse_survey, validate_evidence, validate_survey)


# ══ Extended native variants ═════════════════════════════════════════════════
# timeline, gantt, quadrant, compare, tree, funnel, pyramid, venn.
# Same contract as the five base variants: validated dict → DiagramFlowable,
# 8-key theme palette only, accent budget of 2, A4 and 16:9 limits.

EXTENDED_DIAGRAM_VARIANTS = {"timeline", "gantt", "quadrant", "compare", "tree", "funnel", "pyramid", "venn",
                             "bar", "dot", "line", "svgchart"} | SURVEY_VARIANTS
DIAGRAM_VARIANTS = DIAGRAM_VARIANTS | EXTENDED_DIAGRAM_VARIANTS

DIAGRAM_LIMITS["document"].update({
    "milestones_min": 3, "milestones_max": 6, "tl_date": 20, "tl_title": 28, "tl_body": 80,
    "gantt_cols_min": 2, "gantt_cols_max": 12, "gantt_col": 8, "tasks_min": 2, "tasks_max": 8, "gantt_label": 28,
    "quad_items_max": 4, "quad_item": 24, "quad_axis": 16, "quad_ylabel": 10, "quad_title": 20,
    "options_min": 2, "options_max": 4, "criteria_min": 2, "criteria_max": 6,
    "cmp_title": 24, "cmp_criterion": 16, "cmp_value": 48,
    "tree_l1_min": 2, "tree_l1_max": 5, "tree_l1_cap": 8, "tree_l2_max": 3, "tree_l2_wrap_max": 3, "tree_title": 24, "tree_body": 40,
    "tree_l2_body": True,
    "bands_min": 3, "funnel_max": 6, "pyramid_max": 6, "band_title": 12, "band_value": 8, "band_body": 72,
    "venn_title": 10, "venn_body": 72, "venn_center": 10,
    "chart_rows_min": 2, "chart_rows_max": 12, "chart_label": 24, "chart_series_max": 3, "dot_series_max": 4,
    "chart_series_name": 12, "chart_unit": 6,
    "line_points_min": 3, "line_points_max": 16, "line_x_label": 10, "line_series_max": 4,
})
DIAGRAM_LIMITS["presentation"].update({
    "milestones_min": 3, "milestones_max": 5, "tl_date": 16, "tl_title": 24, "tl_body": 56,
    "gantt_cols_min": 2, "gantt_cols_max": 10, "gantt_col": 6, "tasks_min": 2, "tasks_max": 5, "gantt_label": 20,
    "quad_items_max": 2, "quad_item": 16, "quad_axis": 14, "quad_ylabel": 8, "quad_title": 14,
    "options_min": 2, "options_max": 4, "criteria_min": 2, "criteria_max": 4,
    "cmp_title": 20, "cmp_criterion": 14, "cmp_value": 28,
    "tree_l1_min": 2, "tree_l1_max": 5, "tree_l1_cap": 8, "tree_l2_max": 3, "tree_l2_wrap_max": 2, "tree_title": 16, "tree_body": 24,
    "tree_l2_body": False,
    "bands_min": 3, "funnel_max": 4, "pyramid_max": 6, "band_title": 10, "band_value": 8, "band_body": 40,
    "venn_title": 8, "venn_body": 48, "venn_center": 8,
    "chart_rows_min": 2, "chart_rows_max": 7, "chart_label": 16, "chart_series_max": 3, "dot_series_max": 4,
    "chart_series_name": 10, "chart_unit": 6,
    "line_points_min": 3, "line_points_max": 10, "line_x_label": 8, "line_series_max": 3,
})

for _mode, _lim in SURVEY_LIMITS.items():
    DIAGRAM_LIMITS[_mode].update(_lim)

# Landscape A4 (--layout landscape): about 1.5x the text width of portrait A4 but a shorter page. Only counts
# that run along the width are relaxed (items per row at the same per-item width); counts that stack
# vertically (tasks, rows, levels, tree children, lanes) and all text lengths stay as in portrait.
DIAGRAM_LIMITS["landscape"] = dict(DIAGRAM_LIMITS["document"])
DIAGRAM_LIMITS["landscape"].update({
    "steps_max": 7, "stages_max": 8, "milestones_max": 8, "gantt_cols_max": 16,
    "line_points_max": 24,
})

_EXT_KV = {
    "gantt": {"columns"},
    "quadrant": {"x", "y", "quadrants"},
    "compare": {"criteria"},
    "venn": {"center", "center_label"},
    "bar": {"series", "unit", "decimals", "total"},
    "dot": {"series", "unit", "decimals"},
    "line": {"series", "unit", "decimals", "labels", "value_title", "change", "height"},
    "svgchart": {"path", "theme", "data_kind", "source", "source_locator"},
    **SURVEY_KV,
}


def _chart_number(text, path):
    """Parse '1,234.5', '−4.56', '+0.3' into (float, decimals written)."""
    t = text.strip().replace("\u2212", "-").replace(",", "")
    if t.startswith("+"):
        t = t[1:]
    if not re.match(r"^-?\d+(\.\d+)?$", t):
        raise ValueError(f"{path}: '{text}' is not a number (write 1.41, -4.56 or 1,234)")
    return float(t), len(t.split(".")[1]) if "." in t else 0


def _split_bar(value):
    return [p.strip() for p in value.split("|")]


def _ext_accent(text):
    s = text.strip()
    if s.endswith(" *") or s == "*":
        return s[:-1].strip(), True
    return s, False


def parse_extended_diagram(variant, body_text):
    """Parse the Markdown DSL of an extended variant (key: value lines + '- a | b' items)."""
    path = f"diagram({variant})"
    data = {"type": "diagram", "variant": variant}
    keys = {"eyebrow", "title", "caption"} | _EXT_KV.get(variant, set())
    if variant != "svgchart":  # svgchart has its own source / source_locator
        keys |= set(EVIDENCE_KEYS)
    items = []
    for raw in body_text.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        m = re.match(r"^([a-z_]+)\s*:\s*(.+)$", raw.strip())
        if m and m.group(1) in keys and not raw[:1].isspace():
            k, v = m.group(1), m.group(2).strip()
            if k in {"columns", "criteria", "quadrants", "series", "sets"}:
                data[k] = _split_bar(v)
            elif k in {"x", "y"}:
                parts = _split_bar(v)
                if len(parts) != 2 or not all(parts):
                    raise ValueError(f"{path}.{k}: expected '낮은 쪽 라벨 | 높은 쪽 라벨'")
                data[f"{k}_axis"] = {"low": parts[0], "high": parts[1]}
            elif k in {"center", "center_label"}:
                data["center_label"] = v
            else:
                data[k] = v
            continue
        expanded = raw.rstrip().replace("\t", "  ")
        indent = len(expanded) - len(expanded.lstrip(" "))
        s = re.sub(r"^\s*[-*]\s+", "", expanded).strip()
        s, acc = _ext_accent(s)
        items.append((indent, _split_bar(s), acc))

    def base(acc):
        return {"accent": True} if acc else {}

    if variant == "svgchart":
        if items:
            raise ValueError(f"{path}: svgchart takes key: value lines only (eyebrow, path, theme, data_kind, source, "
                             f"source_locator, caption), not list items")
        return data

    if variant in SURVEY_VARIANTS:
        parse_survey(variant, data, items, path)
        return data

    if variant == "timeline":
        ms = []
        for _, parts, acc in items:
            node = base(acc)
            if len(parts) >= 2:
                node["date"], node["title"] = parts[0], parts[1]
                if len(parts) >= 3 and parts[2]:
                    node["body"] = parts[2]
            else:
                node["title"] = parts[0]
            ms.append(node)
        data["milestones"] = ms
    elif variant == "gantt":
        tasks = []
        for idx, (_, parts, acc) in enumerate(items):
            node = base(acc)
            node["label"] = parts[0]
            span = parts[1] if len(parts) > 1 else ""
            sm = re.match(r"^(\d+)\s*(?:[-–~]\s*(\d+))?$", span)
            if not sm:
                raise ValueError(f"{path}.tasks[{idx}].span: expected column range like '2-4' or '3', got '{span}'")
            node["start"] = int(sm.group(1))
            node["end"] = int(sm.group(2) or sm.group(1))
            tasks.append(node)
        data["tasks"] = tasks
    elif variant == "quadrant":
        q_items = []
        for _, parts, acc in items:
            node = base(acc)
            node["label"] = parts[0]
            if len(parts) > 1:
                node["pos"] = parts[1].lower()
            q_items.append(node)
        data["items"] = q_items
    elif variant == "compare":
        opts = []
        for _, parts, acc in items:
            node = base(acc)
            node["title"] = parts[0]
            node["values"] = parts[1:]
            opts.append(node)
        data["options"] = opts
    elif variant == "tree":
        root = None
        stack = []
        for idx, (indent, parts, acc) in enumerate(items):
            ipath = f"{path}.line[{idx + 1}]"
            if indent % 2:
                raise ValueError(f"{ipath}: indent must be a multiple of 2 spaces")
            level = indent // 2
            node = base(acc)
            node["title"] = parts[0]
            if len(parts) > 1 and parts[1]:
                node["body"] = parts[1]
            if level == 0:
                if root is not None:
                    raise ValueError(f"{ipath}: tree requires exactly one root (unindented) line")
                root = node
                stack = [node]
                continue
            if root is None:
                raise ValueError(f"{ipath}: first tree line must be the unindented root")
            if level > 2:
                raise ValueError(f"{ipath}: tree supports at most 3 levels (indent 0, 2, 4 spaces)")
            if level > len(stack):
                raise ValueError(f"{ipath}: indent jumps more than one level")
            parent = stack[level - 1]
            parent.setdefault("children", []).append(node)
            stack = stack[:level] + [node]
        if root is not None:
            data["root"] = root
    elif variant in {"funnel", "pyramid"}:
        levels = []
        for _, parts, acc in items:
            node = base(acc)
            node["title"] = parts[0]
            if len(parts) == 2 and parts[1]:
                node["body"] = parts[1]
            elif len(parts) >= 3:
                if parts[1]:
                    node["value"] = parts[1]
                if parts[2]:
                    node["body"] = parts[2]
            levels.append(node)
        data["levels"] = levels
    elif variant in {"bar", "dot", "line"}:
        rows, dec = [], 0
        for idx, (_, parts, acc) in enumerate(items):
            node = base(acc)
            node["label"] = parts[0]
            if variant == "line" and parts[-1].endswith(" ~dashed"):   # provisional point (v0.11.0)
                parts = parts[:-1] + [parts[-1][:-len(" ~dashed")].strip()]
                node["dashed"] = True
            vals = []
            for j, raw_v in enumerate(parts[1:]):
                v, d = _chart_number(raw_v, f"{path}.items[{idx}].values[{j}]")
                vals.append(v)
                dec = max(dec, d)
            node["values"] = vals
            rows.append(node)
        data["items"] = rows
        if "decimals" in data:
            if not re.match(r"^\d$", str(data["decimals"])):
                raise ValueError(f"{path}.decimals: expected one digit 0-9")
            data["decimals"] = int(data["decimals"])
        else:
            data["decimals"] = min(dec, 3)
    elif variant == "venn":
        sets = []
        for _, parts, acc in items:
            node = base(acc)
            node["title"] = parts[0]
            if len(parts) > 1 and parts[1]:
                node["body"] = parts[1]
            sets.append(node)
        data["sets"] = sets
    return data


def _ext_objects(seq, path, allowed, required):
    for idx, obj in enumerate(seq):
        opath = f"{path}[{idx}]"
        if not isinstance(obj, dict):
            raise ValueError(f"{opath}: must be an object")
        bad = set(obj) - allowed
        if bad:
            raise ValueError(f"{opath}: unsupported fields: {', '.join(sorted(bad))}")
        for key in required:
            if key not in obj:
                raise ValueError(f"{opath}: missing required field '{key}'")


def _ext_count(seq, lo, hi, path, noun):
    if not isinstance(seq, list) or not lo <= len(seq) <= hi:
        n = len(seq) if isinstance(seq, list) else "?"
        raise ValueError(f"{path}: requires {lo} to {hi} {noun} (found {n})")


def _ext_strlist(seq, limit, path):
    for idx, val in enumerate(seq):
        if not isinstance(val, str) or not val.strip() or len(val) > limit:
            raise ValueError(f"{path}[{idx}]: must be 1 to {limit} characters")


def _validate_extended(data, limits, path):
    variant = data["variant"]
    variant_fields = {
        "timeline": ({"milestones"}, set()),
        "gantt": ({"columns", "tasks"}, set()),
        "quadrant": ({"x_axis", "y_axis", "items"}, {"quadrants"}),
        "compare": ({"criteria", "options"}, set()),
        "tree": ({"root"}, {"wrap"}),
        "funnel": ({"levels"}, set()),
        "pyramid": ({"levels"}, set()),
        "venn": ({"sets"}, {"center_label"}),
        "bar": ({"items", "decimals"}, {"series", "unit", "total"}),
        "dot": ({"items", "decimals", "series"}, {"unit"}),
        "line": ({"items", "decimals"}, {"series", "unit", "labels", "value_title", "change", "height"}),
        "svgchart": ({"path"}, {"theme", "data_kind", "source", "source_locator"}),
        **SURVEY_FIELDS,
    }
    req_v, opt_v = variant_fields[variant]
    allowed = {"type", "width", "variant", "eyebrow", "title", "level", "caption"} | req_v | opt_v
    if variant != "svgchart":
        allowed |= set(EVIDENCE_KEYS)
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(f"{path}: unsupported fields for diagram/{variant}: {', '.join(sorted(unknown))}")
    missing = req_v - set(data)
    if missing:
        raise ValueError(f"{path}: missing required fields for diagram/{variant}: {', '.join(sorted(missing))}")
    L = limits
    if variant != "svgchart":
        validate_evidence(data, path)
    if variant in SURVEY_VARIANTS:
        validate_survey(data, L, path)
        return

    if variant == "svgchart":
        from svg_chart import THEMES, DATA_KINDS
        _require_str(data, "path", 200, path)
        for key, allowed_vals in (("theme", THEMES), ("data_kind", DATA_KINDS)):
            if key in data and data[key] not in allowed_vals:
                raise ValueError(f"{path}.{key}: '{data[key]}' is not supported; use one of {', '.join(allowed_vals)}")
        _require_str(data, "source", 160, path, required=False)
        _require_str(data, "source_locator", 200, path, required=False)
        if data.get("data_kind") == "measured" and not (data.get("source") and data.get("source_locator")):
            raise ValueError(f"{path}: data_kind: measured needs source and source_locator (a checkable table / figure / DOI / URL); "
                             f"use conceptual or synthetic when there is no measured source")
        return

    if variant == "timeline":
        ms = data["milestones"]
        _ext_count(ms, L["milestones_min"], L["milestones_max"], f"{path}.milestones", "milestones")
        _ext_objects(ms, f"{path}.milestones", {"date", "title", "body", "accent"}, ("date", "title"))
        _check_accent_budget(ms, f"{path}.milestones")
        for idx, node in enumerate(ms):
            npath = f"{path}.milestones[{idx}]"
            _require_str(node, "date", L["tl_date"], npath)
            _require_str(node, "title", L["tl_title"], npath)
            _require_str(node, "body", L["tl_body"], npath, required=False)

    elif variant == "gantt":
        cols = data["columns"]
        _ext_count(cols, L["gantt_cols_min"], L["gantt_cols_max"], f"{path}.columns", "columns")
        _ext_strlist(cols, L["gantt_col"], f"{path}.columns")
        tasks = data["tasks"]
        _ext_count(tasks, L["tasks_min"], L["tasks_max"], f"{path}.tasks", "tasks")
        _ext_objects(tasks, f"{path}.tasks", {"label", "start", "end", "accent"}, ("label", "start", "end"))
        _check_accent_budget(tasks, f"{path}.tasks")
        for idx, t in enumerate(tasks):
            tpath = f"{path}.tasks[{idx}]"
            _require_str(t, "label", L["gantt_label"], tpath)
            s, e = t["start"], t["end"]
            if not all(isinstance(v, int) and not isinstance(v, bool) for v in (s, e)) or not 1 <= s <= e <= len(cols):
                raise ValueError(f"{tpath}: span {s}-{e} must satisfy 1 <= start <= end <= {len(cols)} (column count)")

    elif variant == "quadrant":
        for key in ("x_axis", "y_axis"):
            ax = data[key]
            if not isinstance(ax, dict) or set(ax) != {"low", "high"}:
                raise ValueError(f"{path}.{key}: requires 'low' and 'high' labels")
            lim = L["quad_ylabel"] if key == "y_axis" else L["quad_axis"]
            _require_str(ax, "low", lim, f"{path}.{key}")
            _require_str(ax, "high", lim, f"{path}.{key}")
        if "quadrants" in data:
            q = data["quadrants"]
            if not isinstance(q, list) or len(q) != 4:
                raise ValueError(f"{path}.quadrants: requires exactly 4 labels (좌상 | 우상 | 좌하 | 우하)")
            _ext_strlist(q, L["quad_title"], f"{path}.quadrants")
        items = data["items"]
        _ext_count(items, 1, 4 * L["quad_items_max"], f"{path}.items", "items")
        _ext_objects(items, f"{path}.items", {"label", "pos", "accent"}, ("label", "pos"))
        _check_accent_budget(items, f"{path}.items")
        per = {}
        for idx, it in enumerate(items):
            ipath = f"{path}.items[{idx}]"
            _require_str(it, "label", L["quad_item"], ipath)
            if it["pos"] not in {"tl", "tr", "bl", "br"}:
                raise ValueError(f"{ipath}.pos: must be one of tl, tr, bl, br")
            per[it["pos"]] = per.get(it["pos"], 0) + 1
            if per[it["pos"]] > L["quad_items_max"]:
                raise ValueError(f"{path}.items: at most {L['quad_items_max']} items per quadrant ({it['pos']})")

    elif variant == "compare":
        crit = data["criteria"]
        _ext_count(crit, L["criteria_min"], L["criteria_max"], f"{path}.criteria", "criteria")
        _ext_strlist(crit, L["cmp_criterion"], f"{path}.criteria")
        opts = data["options"]
        _ext_count(opts, L["options_min"], L["options_max"], f"{path}.options", "options")
        _ext_objects(opts, f"{path}.options", {"title", "values", "accent"}, ("title", "values"))
        _check_accent_budget(opts, f"{path}.options")
        for idx, o in enumerate(opts):
            opath = f"{path}.options[{idx}]"
            _require_str(o, "title", L["cmp_title"], opath)
            if not isinstance(o["values"], list) or len(o["values"]) != len(crit):
                n = len(o["values"]) if isinstance(o["values"], list) else "?"
                raise ValueError(f"{opath}.values: needs {len(crit)} values (one per criterion), found {n}")
            _ext_strlist(o["values"], L["cmp_value"], f"{opath}.values")

    elif variant == "tree":
        root = data["root"]
        all_nodes = []

        def walk(node, npath, depth):
            if not isinstance(node, dict):
                raise ValueError(f"{npath}: must be an object")
            bad = set(node) - {"title", "body", "accent", "children"}
            if bad:
                raise ValueError(f"{npath}: unsupported fields: {', '.join(sorted(bad))}")
            _require_str(node, "title", L["tree_title"], npath)
            _require_str(node, "body", L["tree_body"], npath, required=False)
            if depth == 2 and "body" in node and not L["tree_l2_body"]:
                raise ValueError(f"{npath}.body: third-level nodes take a title only on 16:9 slides (height budget)")
            all_nodes.append(node)
            kids = node.get("children", [])
            if kids and depth >= 2:
                raise ValueError(f"{npath}.children: tree supports at most 3 levels")
            if depth == 0:
                # v0.9.8: the count is checked against the cell width when the tree is measured (tree_l1_limit); here
                # only the absolute cap (8 in one row, 16 with wrap=on) applies.
                cap = L["tree_l1_cap"] * (2 if data.get("wrap") else 1)
                _ext_count(kids, L["tree_l1_min"], cap, f"{npath}.children", "second-level nodes")
            elif depth == 1 and kids:
                _ext_count(kids, 1, L["tree_l2_max"], f"{npath}.children", "third-level nodes")
            for c_idx, child in enumerate(kids):
                walk(child, f"{npath}.children[{c_idx}]", depth + 1)

        walk(root, f"{path}.root", 0)
        _check_accent_budget(all_nodes, f"{path}.nodes")

    elif variant in {"funnel", "pyramid"}:
        levels = data["levels"]
        hi = L["funnel_max"] if variant == "funnel" else L["pyramid_max"]
        _ext_count(levels, L["bands_min"], hi, f"{path}.levels", "levels")
        _ext_objects(levels, f"{path}.levels", {"title", "value", "body", "accent"}, ("title",))
        _check_accent_budget(levels, f"{path}.levels")
        for idx, lv in enumerate(levels):
            lpath = f"{path}.levels[{idx}]"
            _require_str(lv, "title", L["band_title"], lpath)
            _require_str(lv, "value", L["band_value"], lpath, required=False)
            _require_str(lv, "body", L["band_body"], lpath, required=False)

    elif variant in {"bar", "dot"}:
        rows = data["items"]
        _ext_count(rows, L["chart_rows_min"], L["chart_rows_max"], f"{path}.items", "rows")
        _ext_objects(rows, f"{path}.items", {"label", "values", "accent"}, ("label", "values"))
        _check_accent_budget(rows, f"{path}.items")
        series = data.get("series")
        if variant == "dot":
            _ext_count(series, 2, L["dot_series_max"], f"{path}.series", "series (years or states)")
        elif series is not None:
            _ext_count(series, 2, L["chart_series_max"], f"{path}.series", "series")
        if series is not None:
            _ext_strlist(series, L["chart_series_name"], f"{path}.series")
        n_vals = len(series) if series else 1
        for idx, r in enumerate(rows):
            rpath = f"{path}.items[{idx}]"
            _require_str(r, "label", L["chart_label"], rpath)
            vals = r["values"]
            if (not isinstance(vals, list) or len(vals) != n_vals
                    or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals)):
                raise ValueError(f"{rpath}.values: expected {n_vals} number(s) after the label (one per series)")
        if not any(v for r in rows for v in r["values"]):
            raise ValueError(f"{path}.items: all values are zero; nothing to plot")
        _require_str(data, "unit", L["chart_unit"], path, required=False)
        _require_str(data, "total", L["chart_series_name"], path, required=False)
        if data.get("total") and not series:
            raise ValueError(f"{path}.total: a net-total marker needs 'series:' (stacked bars)")
        if not isinstance(data["decimals"], int) or not 0 <= data["decimals"] <= 9:
            raise ValueError(f"{path}.decimals: expected an integer 0-9")

    elif variant == "line":
        rows = data["items"]
        _ext_count(rows, L["line_points_min"], L["line_points_max"], f"{path}.items", "points (x values)")
        _ext_objects(rows, f"{path}.items", {"label", "values", "accent", "dashed"}, ("label", "values"))
        _check_accent_budget(rows, f"{path}.items", max_accents=1)
        series = data.get("series")
        if series is not None:
            _ext_count(series, 1, L["line_series_max"], f"{path}.series", "series")
            _ext_strlist(series, L["chart_series_name"], f"{path}.series")
        n_vals = len(series) if series else 1
        for idx, r in enumerate(rows):
            rpath = f"{path}.items[{idx}]"
            _require_str(r, "label", L["line_x_label"], rpath)
            vals = r["values"]
            if (not isinstance(vals, list) or len(vals) != n_vals
                    or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals)):
                raise ValueError(f"{rpath}.values: expected {n_vals} number(s) after the x label (one per series)"
                                 + ("" if series else "; add 'series: A | B' for more than one line"))
        if "height" in data:
            m = re.fullmatch(r"(\d{2,3})%", str(data["height"]))
            if not m or not 40 <= int(m.group(1)) <= 100:
                raise ValueError(f"{path}.height: '{data['height']}' is not supported; use 40% to 100%")
        if "labels" in data and data["labels"] not in {"all", "end"}:
            raise ValueError(f"{path}.labels: '{data['labels']}' is not supported; use all or end")
        _require_str(data, "value_title", L["chart_label"], path, required=False)
        _require_str(data, "change", L["chart_label"], path, required=False)
        dashed = [i for i, r in enumerate(rows) if r.get("dashed")]
        for key, on in (("labels: all", data.get("labels") == "all"), ("change", "change" in data), ("~dashed", bool(dashed))):
            if on and n_vals > 1:
                raise ValueError(f"{path}: '{key}' works with one series only (found {n_vals})")
        if dashed and (dashed[0] == 0 or dashed != list(range(dashed[0], len(rows)))):
            raise ValueError(f"{path}.items[{dashed[0]}]: '~dashed' marks provisional points at the end of the line, after at "
                             "least one confirmed point")
        if "change" in data:
            for idx, r in enumerate(rows[:-1]):
                if r["values"][0] <= 0:
                    raise ValueError(f"{path}.items[{idx}]: 'change' needs positive values (a change rate from "
                                     f"{r['values'][0]:g} has no meaning)")
        if len({v for r in rows for v in r["values"]}) < 2:
            raise ValueError(f"{path}.items: every value is the same; nothing to plot")
        _require_str(data, "unit", L["chart_unit"], path, required=False)
        if not isinstance(data["decimals"], int) or not 0 <= data["decimals"] <= 9:
            raise ValueError(f"{path}.decimals: expected an integer 0-9")

    elif variant == "venn":
        sets = data["sets"]
        _ext_count(sets, 2, 3, f"{path}.sets", "sets")
        _ext_objects(sets, f"{path}.sets", {"title", "body", "accent"}, ("title",))
        _check_accent_budget(sets, f"{path}.sets")
        for idx, st in enumerate(sets):
            spath = f"{path}.sets[{idx}]"
            _require_str(st, "title", L["venn_title"], spath)
            _require_str(st, "body", L["venn_body"], spath, required=False)
        _require_str(data, "center_label", L["venn_center"], path, required=False)


def _ext_styles(dp, presentation, label=1.0, text=None):
    scale = (text if text is not None else (1.35 if presentation else 1.0)) * label

    def ps(name, font, size, leading, color, align=TA_LEFT):
        return ParagraphStyle(
            name, fontName=font, fontSize=size * scale * 1.08, leading=leading * scale * 1.1,
            textColor=_hex(color), wordWrap="CJK", alignment=align, spaceBefore=0, spaceAfter=0,
        )

    return {
        "date": ps("dx_date", "DS-Semibold", 7.0, 9.4, dp["soft"]),
        "date_acc": ps("dx_date_acc", "DS-Semibold", 7.0, 9.4, dp["accent"]),
        "title": ps("dx_title", "DS-Bold", 8.4, 11.2, dp["ink"]),
        "title_acc": ps("dx_title_acc", "DS-Bold", 8.4, 11.2, dp["accent"]),
        "title_sm": ps("dx_title_sm", "DS-Bold", 7.6, 10.2, dp["ink"]),
        "title_sm_acc": ps("dx_title_sm_acc", "DS-Bold", 7.6, 10.2, dp["accent"]),
        "body": ps("dx_body", "DS-Regular", 7.1, 10.0, dp["muted"]),
        "body_sm": ps("dx_body_sm", "DS-Regular", 6.7, 9.2, dp["muted"]),
        "c_title": ps("dx_ctitle", "DS-Bold", 8.2, 10.8, dp["ink"], TA_CENTER),
        "c_title_acc": ps("dx_ctitle_acc", "DS-Bold", 8.2, 10.8, dp["accent"], TA_CENTER),
        "c_value": ps("dx_cvalue", "DS-Semibold", 7.2, 9.6, dp["muted"], TA_CENTER),
        "c_center": ps("dx_ccenter", "DS-Semibold", 7.2, 9.6, dp["ink"], TA_CENTER),
        "chip": ps("dx_chip", "DS-Semibold", 7.0, 9.4, dp["ink"]),
        "chip_acc": ps("dx_chip_acc", "DS-Semibold", 7.0, 9.4, dp["accent"]),
        "axis": ps("dx_axis", "DS-Semibold", 6.7, 9.0, dp["soft"]),
        "axis_r": ps("dx_axis_r", "DS-Semibold", 6.7, 9.0, dp["soft"], TA_RIGHT),
        "col_head": ps("dx_colhead", "DS-Semibold", 6.5, 8.6, dp["soft"], TA_CENTER),
        "crit": ps("dx_crit", "DS-Semibold", 7.0, 9.6, dp["soft"]),
        "cell": ps("dx_cell", "DS-Regular", 7.2, 10.0, dp["ink"]),
    }


def _draw_polygon(canvas, pts, fill_hex, stroke_hex, stroke_width=0.75, fill_alpha=None):
    stroke_hex = _LOOK["stroke_map"].get(str(stroke_hex).upper(), stroke_hex)
    canvas.saveState()
    canvas.setLineJoin(1)
    canvas.setFillColor(_hex(fill_hex))
    canvas.setStrokeColor(_hex(stroke_hex))
    canvas.setLineWidth(stroke_width)
    if fill_alpha is not None:
        canvas.setFillAlpha(fill_alpha)
    path = canvas.beginPath()
    path.moveTo(*pts[0])
    for pt in pts[1:]:
        path.lineTo(*pt)
    path.close()
    canvas.drawPath(path, stroke=1, fill=1)
    canvas.restoreState()


def _draw_line(canvas, x1, y1, x2, y2, color_hex, width=0.5):
    canvas.saveState()
    canvas.setStrokeColor(_hex(color_hex))
    canvas.setLineWidth(width)
    canvas.line(x1, y1, x2, y2)
    canvas.restoreState()


def _wrap_h(p, width):
    return p.wrap(width, 10000)[1]


TREE_CARD_MIN_CHARS = 6  # v0.9.8 readability floor: a second-level tree card holds >= 6 Hangul title characters per line


def tree_l1_limit(inner_w, title_size, gap, pad, base_max, cap):
    """Second-level nodes one tree row can hold at this width (v0.9.8). Each card must keep TREE_CARD_MIN_CHARS
    Hangul characters per title line at the 100% title size; the count never drops below the old fixed limit
    (base_max, so every tree that rendered before still does) and never exceeds cap (editorial density)."""
    w_min = TREE_CARD_MIN_CHARS * title_size + 2 * pad  # Noto Sans KR Hangul advance = 1 em
    fit = int((inner_w + gap) // (w_min + gap))
    return max(base_max, min(cap, fit))


class DiagramFlowable(SurveyChartMixin, Flowable):
    """Self-measuring vector editorial diagram flowable for ReportLab."""

    def __init__(self, data, tokens, presentation=False, target_height=None, bare=False):
        super().__init__()
        self.bare = bare  # True: no panel frame (fill and border) around the diagram
        self.data = data
        self.tokens = tokens
        self.dp = tokens["diagram_palette"]
        self.white = tokens["color"]["white"]
        self.presentation = presentation
        self.target_height = target_height
        self.label = float(data.get("label_scale", 1.0))
        self.fit = 1.0  # v0.9.11: text scale of the ratio fit (multiplies the label scale); 1.0 = layout size
        self.fit_h = None  # v0.9.11: a height to fit (pt), set by the slide fit / page glue; None = no height limit
        self.at_floor = False  # v0.9.11: the height fit reached the 4.0pt floor and still overflows
        self.draw_scale = 1.0  # v0.9.11: height fit, laid out at width / draw_scale and drawn scaled by draw_scale
        self.nat_h = 0.0  # drawn height before any growth to target_height (pt)
        self.fit_note = None
        self.fill = False  # v0.9.11 fill=height (16:9): a tree spreads its slide fill over its gaps instead of centring
        self._fit_cache, self.fit_why = {}, ""
        self.styles = diagram_styles_for(self.dp, presentation, self.label, tokens)
        if self.label != 1.0:
            ext = ext_styles_for(self.dp, presentation, self.label, tokens)
            smallest = min(st.fontSize for st in list(self.styles.values()) + list(ext.values()))
            check_label_floor(smallest, self.label, f"diagram({data.get('variant')})")
        self.width = 0
        self.height = 0
        self._layout = {}

    def _set_fit(self, s):
        """Text at label x fit (v0.9.11); LabelFloorError below LABEL_MIN_PT."""
        if s == self.fit:
            return
        self.fit = s
        eff = self.label * s
        self.styles = diagram_styles_for(self.dp, self.presentation, eff, self.tokens)
        if eff != 1.0:
            ext = ext_styles_for(self.dp, self.presentation, eff, self.tokens)
            smallest = min(st.fontSize for st in list(self.styles.values()) + list(ext.values()))
            check_label_floor(smallest, eff, f"diagram({self.data.get('variant')})")

    def wrap(self, avail_width, avail_height):
        """v0.9.11: laid out at the layout ladder (100%). A text that overflows its place (FitOverflow: a label over its
        lines, labels that leave no room for the plot, a title wider than its circle) is laid out again at text x
        available / needed and measured again (ratio_fit.RatioFit, at most FIT_PASSES re-layouts, no search); one the 4.0pt
        floor cannot solve is an error. A figure taller than fit_h is then drawn smaller as a whole (see below)."""
        key = (round(avail_width, 3), None if self.fit_h is None else round(self.fit_h, 3))
        if key in self._fit_cache:
            fit, f, self.at_floor, self.fit_note = self._fit_cache[key]
            self._set_fit(fit)
            return self._wrap_scaled(avail_width, avail_height, f)
        fitter = RatioFit()
        variant = self.data.get("variant")
        out = None
        while True:
            ratio = meas = None
            try:
                self._set_fit(fitter.scale)
                out = self._wrap_scaled(avail_width, avail_height, 1.0)
            except FitOverflow as exc:
                ratio, meas, why = exc.avail / exc.need, (str(exc).split(":")[0], exc.need, exc.avail), str(exc)
            except LabelFloorError as exc:
                if not fitter.floor(exc):
                    raise
                continue
            if ratio is None:
                break
            text_fit = fitter.scale
            if not fitter.overflow(ratio, meas):
                raise ValueError(
                    f"diagram({variant}): does not fit its {avail_width:.0f}pt width even at {text_fit:.0%} text ({why}); "
                    f"it needs about {text_fit * ratio:.0%}, and no text may go below {LABEL_MIN_PT:.1f}pt"
                    f"{' (reached)' if fitter.at_floor else ''}. Use a wider cell or shorter text")
        notes = [fitter.note(f"diagram({variant})", "v0.9.11")]
        # Height (v0.9.11): like a 16:9 SVG figure, a diagram taller than fit_h is laid out wider (width / f) and drawn
        # scaled by f, f = available / needed. Its padding and gaps shrink with it, so its text stays larger than a smaller
        # text re-layout gives (a tree is mostly fixed gaps), and it still spans the whole width. A wider layout is never
        # taller, so the first ratio fits; up to FIT_PASSES - 1 more ratio steps take back the room a shorter wider layout
        # left. No text below 4.0pt: past that floor the rest is left to the caller (slide shrink).
        if variant == "svgchart" and self.fit_h is not None and self.nat_h > self.fit_h + 0.5:
            # a Plot grows taller as it gets wider, so the wider-layout height fit cannot help it
            raise ValueError(f"diagram(svgchart): the panel needs {self.nat_h:.0f}pt but at most {self.fit_h:.0f}pt fit; "
                             f"make the Plot shorter (its height scales with the {avail_width:.0f}pt panel width)")
        f, steps = 1.0, []
        self.at_floor = False
        if self.fit_h is not None and self.nat_h > self.fit_h + 0.5:
            smallest = min(st.fontSize for st in self._text_styles())
            smallest = min(smallest, getattr(self, "_shrunk_min", None) or smallest)
            f_min = min(1.0, LABEL_MIN_PT / smallest)
            lo, hi = None, (1.0, self.nat_h)  # the largest scale that fits, the smallest that overflows: (scale, height)
            for _ in range(FIT_PASSES):
                if lo is None:
                    nf = hi[0] * self.fit_h / hi[1] * 0.999  # ratio: available / needed
                else:  # a wider layout came out shorter: the line through both points, where height = available
                    nf = lo[0] + (hi[0] - lo[0]) * (self.fit_h - lo[1]) / (hi[1] - lo[1]) * 0.999
                nf = min(1.0, max(nf, f_min))
                if (lo and nf <= lo[0] + 1e-4) or nf >= hi[0] - 1e-4:
                    break
                steps.append(f"{f:.0%}->{nf:.0%}")
                f = nf
                self._wrap_scaled(avail_width, avail_height, f)
                if self.nat_h <= self.fit_h + 0.5:
                    lo = (f, self.nat_h)
                else:
                    hi = (f, self.nat_h)
                    if f <= f_min + 1e-9:
                        self.at_floor = True  # even the 4.0pt floor overflows: the caller decides
                        break
            if lo is not None:
                f = lo[0]
            elif f <= f_min + 1e-9:
                self.at_floor = True  # no scale down to the 4.0pt floor fits (or the text is at the floor already)
            out = self._wrap_scaled(avail_width, avail_height, f)
            if f < 1.0:
                notes.append(f"diagram({variant}): drawn at {f:.0%} to fit {self.fit_h:.0f}pt ({len(steps)} ratio step"
                             f"{'s' if len(steps) != 1 else ''}: {', '.join(steps)}"
                             f"{', at the 4.0pt floor' if f <= f_min + 1e-9 else ''}, v0.9.11)")
        self.fit_note = "; ".join(n for n in notes if n) or None
        self._fit_cache[key] = (fitter.scale, f, self.at_floor, self.fit_note)
        return out

    def _text_styles(self):
        eff = self.label * self.fit
        return list(self.styles.values()) + list(ext_styles_for(self.dp, self.presentation, eff, self.tokens).values())

    def _wrap_scaled(self, avail_width, avail_height, f):
        """Lay out at avail_width / f and report the size drawn at f (v0.9.11 height fit)."""
        self.draw_scale = f
        t = self.target_height
        if t and f != 1.0:
            self.target_height = t / f
        try:
            _, h = self._wrap_once(avail_width / f, avail_height / f)
        finally:
            self.target_height = t
        self.nat_h = self._natural * f
        self.height = h * f
        self.width = avail_width
        return avail_width, self.height

    def _wrap_once(self, avail_width, avail_height):
        self.width = avail_width
        pad_x = 12.0 if not self.presentation else 20.0
        self._pad_x = pad_x
        pad_top = 10.0 if not self.presentation else 16.0
        pad_bot = 11.0 if not self.presentation else 18.0
        inner_w = avail_width - 2 * pad_x

        eyebrow_p = _para(self.data["eyebrow"], self.styles["eyebrow"])
        _, eyebrow_h = eyebrow_p.wrap(inner_w, avail_height)
        eyebrow_gap = 8.0 if not self.presentation else 14.0

        variant = self.data["variant"]
        ev_h, ev = 0.0, None  # evidence strip (v0.12.0)
        if variant == "steps":
            body_h, detail = self._measure_steps(inner_w)
        elif variant == "boundary":
            body_h, detail = self._measure_boundary(inner_w)
        elif variant == "pipeline":
            body_h, detail = self._measure_pipeline(inner_w)
        elif variant == "layers":
            body_h, detail = self._measure_layers(inner_w)
        elif variant == "cycle":
            body_h, detail = self._measure_cycle(inner_w)
        elif variant in EXTENDED_DIAGRAM_VARIANTS:
            self.xs = ext_styles_for(self.dp, self.presentation, self.label * self.fit, self.tokens)
            body_h, detail = getattr(self, f"_measure_{variant}")(inner_w)
            if variant != "svgchart":
                ev_h, ev = self._measure_evidence(inner_w)
        else:
            raise ValueError(f"Unsupported diagram variant: {variant}")

        cap_p = None
        cap_h = 0.0
        cap_gap = 5.0
        if self.data.get("caption"):
            cap_p = _para(self.data["caption"], self.styles["caption"])
            _, cap_h = cap_p.wrap(avail_width, avail_height)

        box_h = pad_top + eyebrow_h + eyebrow_gap + body_h + ev_h + pad_bot
        natural_total = box_h + (cap_gap + cap_h if cap_p else 0.0)
        self._natural = natural_total

        body_shift = 0.0
        if self.target_height and self.target_height > natural_total:
            extra = self.target_height - natural_total
            if variant in {"steps", "pipeline"}:
                # Cards grow at most CARD_MAX_GROWTH; the rest becomes breathing room
                # that centers the card row inside the container.
                grow = min(extra, detail["card_h"] * (self.tokens["growth"]["diagram_card"] - 1.0))
                detail["card_h"] += grow
                body_shift = (extra - grow) / 2.0
            elif variant == "boundary":
                detail["zone_h"] += extra
            elif variant == "layers":
                per = extra / len(detail["layers"])
                for linfo in detail["layers"]:
                    linfo["tier_h"] += per
            elif variant == "cycle":
                detail["card_h"] += extra * 0.42
                detail["v_gap"] += extra * 0.16
            elif variant in EXTENDED_DIAGRAM_VARIANTS:
                detail, used = self._grow_extended(variant, detail, extra, inner_w)
                body_shift = (extra - used) / 2.0
            body_h += extra
            box_h += extra

        self.height = box_h + (cap_gap + cap_h if cap_p else 0.0)
        self._layout = {
            "width": avail_width,
            "pad_x": pad_x,
            "pad_top": pad_top,
            "pad_bot": pad_bot,
            "inner_w": inner_w,
            "eyebrow_p": eyebrow_p,
            "eyebrow_h": eyebrow_h,
            "eyebrow_gap": eyebrow_gap,
            "body_h": body_h,
            "body_shift": body_shift,
            "box_h": box_h,
            "detail": detail,
            "ev": ev,
            "ev_h": ev_h,
            "cap_p": cap_p,
            "cap_h": cap_h,
            "cap_gap": cap_gap,
        }
        return avail_width, self.height

    # ── Variant 1: steps ────────────────────────────────────────────────────

    def _measure_steps(self, inner_w):
        nodes = self.data["nodes"]
        connect = self.data.get("connect", True)
        n = len(nodes)
        arrow_gap = (20.0 if connect else 8.0) * (1.5 if self.presentation else 1.0)
        c_pad_x = 9.0 if not self.presentation else 13.0
        c_pad_y = 8.5 if not self.presentation else 13.0
        line_gap = 3.0 if not self.presentation else 4.5

        def role_of(node, key):
            acc = "_accent" if node.get("accent", False) and key in ("eyebrow", "footer") else ""
            return f"node_{key}{acc}"

        texts = [(role_of(node, k), node[k], self.styles[role_of(node, k)], 0.0)
                 for node in nodes for k in ("eyebrow", "title", "body", "footer", "caption") if node.get(k)]
        texts += [("pill", item, self.styles["pill"], 11.0) for node in nodes for item in node.get("items") or []]
        # Padding, gap and shrinking are decided at the unscaled width, not at the wider width of a height fit
        # (draw_scale < 1): they must stay the same there, so that "a wider layout is never taller" still holds.
        pad = getattr(self, "_pad_x", 0.0)
        full_w = (inner_w + 2 * pad) * self.draw_scale - 2 * pad
        k = 1.5 if self.presentation else 1.0
        readable = min(st.fontSize for st in self.styles.values()) if self.presentation else SHRINK_MIN_PT
        floor_pt = max(readable, LABEL_MIN_PT)
        pad_min = STEPS_PAD_MIN * k
        gap_min = (18.0 if self.presentation else STEPS_GAP_MIN) if connect else STEPS_GAP_MIN_PLAIN * k
        widest_w = (full_w - gap_min * (n - 1)) / n - 2 * pad_min  # the most a card can offer its text
        # need: the text width that keeps every chunk whole at full size; space is given up for it before any text shrinks.
        # Exception, eyebrows (small Latin labels): one that no padding, gap or floor size can hold is left to be cut
        # and does not move the cards.
        need, eyebrow, lost = 0.0, 0.0, False
        for role, text, st, extra in texts:
            widest = _para(text, st, role == "node_title").widest_atom()
            if role.startswith("node_eyebrow"):
                eyebrow = max(eyebrow, (widest + extra) * 1.001)
                lost = lost or widest * min(1.0, floor_pt / st.fontSize) + extra > widest_w
            else:
                need = max(need, (widest + extra) * 1.001)
        if not lost:
            need = max(need, eyebrow)
        card_full = (full_w - arrow_gap * (n - 1)) / n
        if need > card_full - 2 * c_pad_x:  # only an overflowing figure changes: padding first, then the gap
            c_pad_x = max(pad_min, min(c_pad_x, (card_full - need) / 2))
            if need > card_full - 2 * c_pad_x:
                arrow_gap = max(gap_min, min(arrow_gap, (full_w - n * (need + 2 * c_pad_x)) / (n - 1)))
        card_w = (inner_w - arrow_gap * (n - 1)) / n
        text_w = card_w - 2 * c_pad_x
        fit_w = (full_w - arrow_gap * (n - 1)) / n - 2 * c_pad_x
        texts = [(role, text, st, fit_w - extra) for role, text, st, extra in texts]
        shrunk = _shrunk_styles(texts, floor_pt)
        self._shrunk_min = min((st.fontSize for st in shrunk.values()), default=None)  # read by the height fit's floor
        styles = {**self.styles, **shrunk}

        measured_nodes = []
        max_card_h = 0.0
        for node in nodes:
            top_parts = [_para(node[k], styles[role_of(node, k)], k == "title") for k in ("eyebrow", "title", "body") if node.get(k)]
            top_m, top_h = _wrap_stack(top_parts, text_w, line_gap)

            pills_m = []
            pills_h = 0.0
            if node.get("items"):
                pill_pad_x = 5.5
                pill_pad_y = 3.5
                pill_gap = 4.0
                for idx, item in enumerate(node["items"]):
                    p = _para(item, styles["pill"])
                    _, ph = p.wrap(text_w - 2 * pill_pad_x, 10000)
                    box_ph = ph + 2 * pill_pad_y
                    pills_m.append((p, ph, box_ph, pill_pad_x, pill_pad_y))
                    pills_h += box_ph + (pill_gap if idx else 0.0)

            bot_parts = [_para(node[k], styles[role_of(node, k)]) for k in ("footer", "caption") if node.get(k)]
            bot_m, bot_h = _wrap_stack(bot_parts, text_w, 2.5) if bot_parts else ([], 0.0)

            h = c_pad_y + top_h + c_pad_y
            if pills_m:
                h += 6.0 + pills_h
            if bot_m:
                h += 10.0 + bot_h
            max_card_h = max(max_card_h, h)
            measured_nodes.append({
                "node": node,
                "top_m": top_m,
                "top_h": top_h,
                "pills_m": pills_m,
                "bot_m": bot_m,
                "bot_h": bot_h,
            })

        total_h = max_card_h
        fnd_detail = None
        if self.data.get("foundation"):
            fnd = self.data["foundation"]
            f_pad_x = 10.0
            f_pad_y = 7.0
            f_parts = [_para(fnd["title"], self.styles["zone_title"])]
            if fnd.get("body"):
                f_parts.append(_para(fnd["body"], self.styles["node_body_ink"]))
            f_m, f_th = _wrap_stack(f_parts, inner_w - 2 * f_pad_x, 3.0)
            f_h = f_th + 2 * f_pad_y
            f_gap = 9.0
            total_h += f_gap + f_h
            fnd_detail = {"parts": f_m, "h": f_h, "gap": f_gap, "pad_x": f_pad_x, "pad_y": f_pad_y}

        return total_h, {
            "card_w": card_w,
            "card_h": max_card_h,
            "arrow_gap": arrow_gap,
            "c_pad_x": c_pad_x,
            "c_pad_y": c_pad_y,
            "line_gap": line_gap,
            "connect": connect,
            "nodes": measured_nodes,
            "foundation": fnd_detail,
        }

    def _draw_steps(self, canvas, x0, body_top, detail):
        dp = self.dp
        card_w = detail["card_w"]
        card_h = detail["card_h"]
        arrow_gap = detail["arrow_gap"]
        c_pad_x = detail["c_pad_x"]
        c_pad_y = detail["c_pad_y"]
        line_gap = detail["line_gap"]
        nodes = detail["nodes"]

        card_y = body_top - card_h
        for idx, item in enumerate(nodes):
            node = item["node"]
            cx = x0 + idx * (card_w + arrow_gap)
            is_accent = node.get("accent", False)
            is_muted = node.get("tone") == "muted" or (bool(node.get("items")) and not is_accent)

            if is_accent:
                fill_c, stroke_c, sw = dp["accent_tint"], dp["accent"], 1.2
            elif is_muted:
                fill_c, stroke_c, sw = dp["paper_2"], dp["rule"], 0.75
            else:
                fill_c, stroke_c, sw = self.white, dp["ink"], 0.75

            _draw_box(canvas, cx, card_y, card_w, card_h, fill_c, stroke_c, sw)

            # Number + title anchor to the top-left even when the card is stretched.
            cursor_y = body_top - c_pad_y
            _draw_stack(canvas, item["top_m"], cx + c_pad_x, cursor_y, line_gap)

            if item["pills_m"]:
                py = cursor_y - item["top_h"] - 6.0
                for p, ph, box_ph, ppx, ppy in item["pills_m"]:
                    _draw_box(canvas, cx + c_pad_x, py - box_ph, card_w - 2 * c_pad_x, box_ph, self.white, dp["rule"], 0.5)
                    p.drawOn(canvas, cx + c_pad_x + ppx, py - box_ph + ppy)
                    py -= box_ph + 4.0

            if item["bot_m"]:
                bot_top = card_y + c_pad_y + item["bot_h"]
                rule_y = bot_top + 5.0
                canvas.saveState()
                canvas.setStrokeColor(_hex(dp["accent"] if is_accent else dp["rule"]))
                canvas.setLineWidth(0.5)
                canvas.line(cx + c_pad_x, rule_y, cx + card_w - c_pad_x, rule_y)
                canvas.restoreState()
                _draw_stack(canvas, item["bot_m"], cx + c_pad_x, bot_top, 2.5)

            if detail["connect"] and idx < len(nodes) - 1:
                next_accent = nodes[idx + 1]["node"].get("accent", False)
                acol = dp["accent"] if (is_accent or next_accent) else dp["muted"]
                ay = card_y + card_h / 2.0
                _draw_arrow(canvas, cx + card_w + 2.5, ay, cx + card_w + arrow_gap - 2.5, ay, acol)

        fnd = detail["foundation"]
        if fnd:
            fy = card_y - fnd["gap"] - fnd["h"]
            _draw_box(canvas, x0, fy, self._layout["inner_w"], fnd["h"], dp["paper_2"], dp["ink"], 0.85)
            _draw_stack(canvas, fnd["parts"], x0 + fnd["pad_x"], fy + fnd["h"] - fnd["pad_y"], 3.0)

    # ── Variant 2: boundary ─────────────────────────────────────────────────

    def _measure_boundary(self, inner_w):
        zones = self.data["zones"]
        connect = self.data.get("connect", True)
        n = len(zones)
        arrow_gap = (21.0 if connect else 10.0) * (1.5 if self.presentation else 1.0)
        weights = [z.get("width", 1) for z in zones]
        usable_w = inner_w - arrow_gap * (n - 1)
        zone_ws = [usable_w * w / sum(weights) for w in weights]

        z_pad_x = 7.5 if not self.presentation else 12.0
        z_pad_y = 9.0 if not self.presentation else 13.0
        sub_pad_x = 6.5 if not self.presentation else 10.0
        sub_pad_y = 6.5 if not self.presentation else 9.0
        sub_gap = 6.5 if not self.presentation else 9.0

        measured_zones = []
        max_h = 0.0
        for zone, zw in zip(zones, zone_ws):
            is_accent = zone.get("accent", False)
            z_style = zone.get("style", "cards")
            inner_zw = zw - 2 * z_pad_x

            title_st = self.styles["zone_title_accent"] if is_accent else self.styles["zone_title"]
            title_p = _para(zone["title"], title_st)
            _, title_h = title_p.wrap(inner_zw, 10000)

            measured_items = []
            items_h = 0.0
            for idx, item in enumerate(zone["items"]):
                t_w = inner_zw - (2 * sub_pad_x if z_style == "cards" else 0.0)
                parts = [_para(item["title"], self.styles["subcard_title"])]
                if item.get("body"):
                    parts.append(_para(item["body"], self.styles["subcard_body"]))
                im, ih = _wrap_stack(parts, t_w, 2.5)
                box_ih = ih + (2 * sub_pad_y if z_style == "cards" else 6.0)
                measured_items.append({"parts": im, "text_h": ih, "box_h": box_ih})
                items_h += box_ih + (sub_gap if idx else 0.0)

            zh = z_pad_y + title_h + 7.5 + items_h + z_pad_y
            max_h = max(max_h, zh)
            measured_zones.append({
                "zone": zone,
                "w": zw,
                "title_p": title_p,
                "title_h": title_h,
                "items": measured_items,
            })

        return max_h, {
            "zone_h": max_h,
            "arrow_gap": arrow_gap,
            "z_pad_x": z_pad_x,
            "z_pad_y": z_pad_y,
            "sub_pad_x": sub_pad_x,
            "sub_pad_y": sub_pad_y,
            "sub_gap": sub_gap,
            "connect": connect,
            "zones": measured_zones,
        }

    def _draw_boundary(self, canvas, x0, body_top, detail):
        dp = self.dp
        zone_h = detail["zone_h"]
        arrow_gap = detail["arrow_gap"]
        z_pad_x = detail["z_pad_x"]
        z_pad_y = detail["z_pad_y"]
        sub_pad_x = detail["sub_pad_x"]
        sub_pad_y = detail["sub_pad_y"]
        sub_gap = detail["sub_gap"]
        zones = detail["zones"]

        zone_y = body_top - zone_h
        cx = x0
        for idx, zinfo in enumerate(zones):
            zone = zinfo["zone"]
            zw = zinfo["w"]
            is_accent = zone.get("accent", False)
            z_style = zone.get("style", "cards")
            tone = zone.get("tone", "white" if z_style == "divided" else "paper_2")

            if is_accent:
                fill_c, stroke_c, sw = dp["accent_tint"], dp["accent"], 1.2
            elif tone == "paper_2":
                fill_c, stroke_c, sw = dp["paper_2"], dp["rule"], 0.75
            else:
                fill_c, stroke_c, sw = self.white, dp["ink"], 0.85

            _draw_box(canvas, cx, zone_y, zw, zone_h, fill_c, stroke_c, sw)

            title_y = body_top - z_pad_y - zinfo["title_h"]
            zinfo["title_p"].drawOn(canvas, cx + z_pad_x, title_y)

            iy = title_y - 7.5
            inner_zw = zw - 2 * z_pad_x
            for i_idx, item in enumerate(zinfo["items"]):
                bh = item["box_h"]
                if z_style == "cards":
                    sub_stroke = dp["accent"] if is_accent else dp["ink"]
                    _draw_box(canvas, cx + z_pad_x, iy - bh, inner_zw, bh, self.white, sub_stroke, 0.65)
                    _draw_stack(canvas, item["parts"], cx + z_pad_x + sub_pad_x, iy - sub_pad_y, 2.5)
                else:
                    if i_idx > 0:
                        canvas.saveState()
                        canvas.setStrokeColor(_hex(dp["rule"]))
                        canvas.setLineWidth(0.5)
                        canvas.line(cx + z_pad_x, iy + sub_gap * 0.5, cx + zw - z_pad_x, iy + sub_gap * 0.5)
                        canvas.restoreState()
                    _draw_stack(canvas, item["parts"], cx + z_pad_x, iy - 3.0, 2.5)
                iy -= bh + sub_gap

            if detail["connect"] and idx < len(zones) - 1:
                next_accent = zones[idx + 1]["zone"].get("accent", False)
                acol = dp["accent"] if (is_accent or next_accent) else dp["muted"]
                ay = zone_y + zone_h / 2.0
                _draw_arrow(canvas, cx + zw + 2.5, ay, cx + zw + arrow_gap - 2.5, ay, acol)

            cx += zw + arrow_gap

    # ── Variant 3: pipeline ─────────────────────────────────────────────────

    def _measure_pipeline(self, inner_w):
        stages = self.data["stages"]
        n = len(stages)
        arrow_gap = (13.0 if n >= 6 else 17.0) * (1.5 if self.presentation else 1.0)
        card_w = (inner_w - arrow_gap * (n - 1)) / n
        pad_x = 6.5 if not self.presentation else 11.0
        pad_y = 7.5 if not self.presentation else 12.0
        text_w = card_w - 2 * pad_x

        measured = []
        max_top_h = 0.0
        max_bot_h = 0.0
        for stg in stages:
            is_accent = stg.get("accent", False)
            top_parts = []
            if stg.get("eyebrow"):
                st = self.styles["pipe_eyebrow_accent"] if is_accent else self.styles["pipe_eyebrow"]
                top_parts.append(_para(stg["eyebrow"], st))
            top_parts.append(_para(stg["title"], self.styles["pipe_title"]))
            top_m, top_h = _wrap_stack(top_parts, text_w, 2.5)

            slot_label = stg.get("slot_label", "출력:")
            val_st = self.styles["pipe_slot_value_accent"] if is_accent else self.styles["pipe_slot_value"]
            bot_parts = [
                _para(slot_label, self.styles["pipe_slot_label"]),
                _para(stg["slot_value"], val_st),
            ]
            bot_m, bot_h = _wrap_stack(bot_parts, text_w, 2.0)

            max_top_h = max(max_top_h, top_h)
            max_bot_h = max(max_bot_h, bot_h)
            measured.append({"stage": stg, "top_m": top_m, "bot_m": bot_m})

        div_gap = 9.0
        card_h = pad_y + max_top_h + div_gap + max_bot_h + pad_y
        return card_h, {
            "card_w": card_w,
            "card_h": card_h,
            "arrow_gap": arrow_gap,
            "pad_x": pad_x,
            "pad_y": pad_y,
            "max_bot_h": max_bot_h,
            "div_gap": div_gap,
            "stages": measured,
        }

    def _draw_pipeline(self, canvas, x0, body_top, detail):
        dp = self.dp
        card_w = detail["card_w"]
        card_h = detail["card_h"]
        arrow_gap = detail["arrow_gap"]
        pad_x = detail["pad_x"]
        pad_y = detail["pad_y"]
        card_y = body_top - card_h
        # Title block hugs the top; divider + output slot are pinned to the bottom.
        bot_top = card_y + pad_y + detail["max_bot_h"]
        div_y = bot_top + detail["div_gap"] * 0.5
        top_y = body_top - pad_y

        stages = detail["stages"]
        for idx, info in enumerate(stages):
            stg = info["stage"]
            is_accent = stg.get("accent", False)
            cx = x0 + idx * (card_w + arrow_gap)
            fill_c = dp["accent_tint"] if is_accent else self.white
            stroke_c = dp["accent"] if is_accent else dp["ink"]
            sw = 1.2 if is_accent else 0.75

            _draw_box(canvas, cx, card_y, card_w, card_h, fill_c, stroke_c, sw)
            _draw_stack(canvas, info["top_m"], cx + pad_x, top_y, 2.5)

            canvas.saveState()
            canvas.setStrokeColor(_hex(dp["accent"] if is_accent else dp["rule"]))
            canvas.setLineWidth(0.5)
            canvas.line(cx + pad_x, div_y, cx + card_w - pad_x, div_y)
            canvas.restoreState()

            _draw_stack(canvas, info["bot_m"], cx + pad_x, bot_top, 2.0)

            if idx < len(stages) - 1:
                next_accent = stages[idx + 1]["stage"].get("accent", False)
                acol = dp["accent"] if (is_accent or next_accent) else dp["muted"]
                ay = card_y + card_h / 2.0
                _draw_arrow(
                    canvas,
                    cx + card_w + 1.8,
                    ay,
                    cx + card_w + arrow_gap - 1.8,
                    ay,
                    acol,
                    head_len=3.8,
                    head_w=2.2,
                )

    # ── Variant 4: layers ───────────────────────────────────────────────────

    def _measure_layers(self, inner_w):
        layers = self.data["layers"]
        direction = self.data.get("direction", "none")
        tier_gap = (14.0 if direction in {"down", "up"} else 7.0) * (1.25 if self.presentation else 1.0)
        pad_x = 10.0 if not self.presentation else 14.0
        pad_y = 7.5 if not self.presentation else 11.0
        measured = []
        total_h = 0.0

        for idx, layer in enumerate(layers):
            is_accent = layer.get("accent", False)
            has_items = bool(layer.get("items"))
            left_w = (inner_w - 2 * pad_x) * (0.30 if has_items else 1.0)
            parts = []
            if layer.get("label"):
                st = self.styles["node_eyebrow_accent"] if is_accent else self.styles["node_eyebrow"]
                parts.append(_para(layer["label"], st))
            parts.append(_para(layer["title"], self.styles["node_title"]))
            if layer.get("body"):
                parts.append(_para(layer["body"], self.styles["node_body"]))
            left_m, left_h = _wrap_stack(parts, left_w, 2.5)

            peer_m = []
            peer_h = 0.0
            if has_items:
                right_gap = 10.0
                right_w = (inner_w - 2 * pad_x) - left_w - right_gap
                n_items = len(layer["items"])
                item_gap = 6.0
                item_w = (right_w - item_gap * (n_items - 1)) / n_items
                for text in layer["items"]:
                    p = _para(text, self.styles["layer_item"])
                    _, ph = p.wrap(item_w - 8.0, 10000)
                    box_h = ph + 8.0
                    peer_h = max(peer_h, box_h)
                    peer_m.append((p, ph, item_w))

            tier_h = max(left_h, peer_h) + 2 * pad_y
            measured.append({
                "layer": layer,
                "left_w": left_w,
                "left_m": left_m,
                "left_h": left_h,
                "peer_m": peer_m,
                "peer_h": peer_h,
                "tier_h": tier_h,
            })
            total_h += tier_h + (tier_gap if idx else 0.0)

        return total_h, {
            "direction": direction,
            "tier_gap": tier_gap,
            "pad_x": pad_x,
            "pad_y": pad_y,
            "layers": measured,
        }

    def _draw_layers(self, canvas, x0, body_top, detail):
        dp = self.dp
        inner_w = self._layout["inner_w"]
        pad_x = detail["pad_x"]
        tier_gap = detail["tier_gap"]
        direction = detail["direction"]
        layers = detail["layers"]

        cursor_top = body_top
        for idx, info in enumerate(layers):
            layer = info["layer"]
            th = info["tier_h"]
            ty = cursor_top - th
            is_accent = layer.get("accent", False)
            is_muted = layer.get("tone") == "muted" and not is_accent

            if is_accent:
                fill_c, stroke_c, sw = dp["accent_tint"], dp["accent"], 1.2
            elif is_muted:
                fill_c, stroke_c, sw = dp["paper_2"], dp["rule"], 0.75
            else:
                fill_c, stroke_c, sw = self.white, dp["ink"], 0.75

            _draw_box(canvas, x0, ty, inner_w, th, fill_c, stroke_c, sw)

            left_top = ty + (th + info["left_h"]) / 2.0
            _draw_stack(canvas, info["left_m"], x0 + pad_x, left_top, 2.5)

            if info["peer_m"]:
                rx = x0 + pad_x + info["left_w"] + 10.0
                ph_box = info["peer_h"]
                py = ty + (th - ph_box) / 2.0
                sub_stroke = dp["accent"] if is_accent else dp["rule"]
                for p, ph, iw in info["peer_m"]:
                    _draw_box(canvas, rx, py, iw, ph_box, self.white, sub_stroke, 0.65)
                    p.drawOn(canvas, rx + 4.0, py + (ph_box - ph) / 2.0)
                    rx += iw + 6.0

            if direction in {"down", "up"} and idx < len(layers) - 1:
                next_accent = layers[idx + 1]["layer"].get("accent", False)
                acol = dp["accent"] if (is_accent or next_accent) else dp["muted"]
                mx = x0 + inner_w / 2.0
                if direction == "down":
                    _draw_arrow(canvas, mx, ty - 2.0, mx, ty - tier_gap + 2.0, acol)
                else:
                    _draw_arrow(canvas, mx, ty - tier_gap + 2.0, mx, ty - 2.0, acol)

            cursor_top = ty - tier_gap

    # ── Variant 5: cycle ────────────────────────────────────────────────────

    def _measure_cycle(self, inner_w):
        nodes = self.data["nodes"]
        n = len(nodes)
        h_gap = 28.0 if not self.presentation else 42.0
        v_gap = 22.0 if not self.presentation else 32.0
        pad_x = 9.5 if not self.presentation else 14.0
        pad_y = 8.0 if not self.presentation else 12.0
        card_w = (inner_w - h_gap) / 2.0
        text_w = card_w - 2 * pad_x

        measured = []
        max_h = 0.0
        for node in nodes:
            is_accent = node.get("accent", False)
            parts = []
            if node.get("eyebrow"):
                st = self.styles["node_eyebrow_accent"] if is_accent else self.styles["node_eyebrow"]
                parts.append(_para(node["eyebrow"], st))
            parts.append(_para(node["title"], self.styles["node_title"]))
            if node.get("body"):
                parts.append(_para(node["body"], self.styles["node_body"]))
            nm, nh = _wrap_stack(parts, text_w, 2.5)
            ch = nh + 2 * pad_y
            max_h = max(max_h, ch)
            measured.append({"node": node, "parts": nm})

        center_p = None
        center_w = 0.0
        center_h = 0.0
        if self.data.get("center_label"):
            center_p = _para(self.data["center_label"], self.styles["center"])
            center_w = min(110.0, inner_w * 0.28)
            _, center_h = center_p.wrap(center_w, 10000)

        total_h = 2 * max_h + v_gap
        return total_h, {
            "count": n,
            "card_w": card_w,
            "card_h": max_h,
            "h_gap": h_gap,
            "v_gap": v_gap,
            "pad_x": pad_x,
            "pad_y": pad_y,
            "nodes": measured,
            "center_p": center_p,
            "center_w": center_w,
            "center_h": center_h,
        }

    def _draw_cycle(self, canvas, x0, body_top, detail):
        dp = self.dp
        inner_w = self._layout["inner_w"]
        cw = detail["card_w"]
        ch = detail["card_h"]
        hg = detail["h_gap"]
        vg = detail["v_gap"]
        pad_x = detail["pad_x"]
        nodes = detail["nodes"]

        top_y = body_top - ch
        bot_y = top_y - vg - ch

        if detail["count"] == 4:
            coords = [
                (x0, top_y),
                (x0 + cw + hg, top_y),
                (x0 + cw + hg, bot_y),
                (x0, bot_y),
            ]
        else:
            coords = [
                (x0 + (inner_w - cw) / 2.0, top_y),
                (x0 + cw + hg, bot_y),
                (x0, bot_y),
            ]

        for info, (nx, ny) in zip(nodes, coords):
            node = info["node"]
            is_accent = node.get("accent", False)
            fill_c = dp["accent_tint"] if is_accent else self.white
            stroke_c = dp["accent"] if is_accent else dp["ink"]
            sw = 1.2 if is_accent else 0.75
            _draw_box(canvas, nx, ny, cw, ch, fill_c, stroke_c, sw)
            # Number + title hug the top-left corner of the container.
            text_top = ny + ch - detail["pad_y"]
            _draw_stack(canvas, info["parts"], nx + pad_x, text_top, 2.5)

        def edge_color(i, j):
            if nodes[i]["node"].get("accent") or nodes[j]["node"].get("accent"):
                return dp["accent"]
            return dp["muted"]

        if detail["count"] == 4:
            _draw_arrow(canvas, x0 + cw + 3.0, top_y + ch / 2.0, x0 + cw + hg - 3.0, top_y + ch / 2.0, edge_color(0, 1))
            _draw_arrow(canvas, x0 + cw + hg + cw / 2.0, top_y - 3.0, x0 + cw + hg + cw / 2.0, bot_y + ch + 3.0, edge_color(1, 2))
            _draw_arrow(canvas, x0 + cw + hg - 3.0, bot_y + ch / 2.0, x0 + cw + 3.0, bot_y + ch / 2.0, edge_color(2, 3))
            _draw_arrow(canvas, x0 + cw / 2.0, bot_y + ch + 3.0, x0 + cw / 2.0, top_y - 3.0, edge_color(3, 0))
        else:
            # 3-node loop: Top -> BR, BR -> BL, BL -> Top
            tx, ty = coords[0]
            brx, bry = coords[1]
            blx, bly = coords[2]
            _draw_arrow(canvas, tx + cw * 0.78, ty - 2.5, brx + cw * 0.5, bry + ch + 2.5, edge_color(0, 1))
            _draw_arrow(canvas, brx - 3.0, bry + ch / 2.0, blx + cw + 3.0, bly + ch / 2.0, edge_color(1, 2))
            _draw_arrow(canvas, blx + cw * 0.5, bly + ch + 2.5, tx + cw * 0.22, ty - 2.5, edge_color(2, 0))

        if detail["center_p"]:
            cx = x0 + (inner_w - detail["center_w"]) / 2.0
            cy = bot_y + ch + (vg - detail["center_h"]) / 2.0
            detail["center_p"].drawOn(canvas, cx, cy)

    # ── Extended variants: shared helpers ───────────────────────────────────

    @property
    def _S(self):
        return 1.35 if self.presentation else 1.0

    def _card_colors(self, accent, tone="default"):
        dp = self.dp
        if accent:
            return dp["accent_tint"], dp["accent"], 1.2
        if tone == "muted":
            return dp["paper_2"], dp["rule"], 0.75
        return self.white, dp["ink"], 0.75

    def _grow_extended(self, variant, detail, extra, inner_w):
        """Absorb slide fill height. Returns (detail, used); the remainder centers the body."""
        if variant in SURVEY_VARIANTS:
            return self._grow_survey(variant, detail, extra)
        if variant == "gantt":
            n = len(detail["rows"])
            per = min(extra / n, detail["row_h"] * 0.5)
            detail["row_h"] += per
            return detail, per * n
        if variant == "line" and "height" in self.data:
            return detail, 0.0   # a set height is kept
        if variant == "line":
            per = min(extra, detail["plot_h"] * 0.6)   # the change panel keeps its height
            detail["plot_h"] += per
            return detail, per
        if variant in {"bar", "dot"}:
            n = len(detail["rows"])
            per = min(extra / n, detail["row_h"] * 0.6)
            detail["row_h"] += per
            return detail, per * n
        if variant == "compare":
            rows = detail["rows"]
            per = min(extra / len(rows), 0.4 * min(r["h"] for r in rows))
            for r in rows:
                r["h"] += per
            return detail, per * len(rows)
        if variant in {"funnel", "pyramid"}:
            n = len(detail["bands"])
            per = min(extra / n, detail["band_h"] * 0.6)
            detail["band_h"] += per
            detail["total_h"] += per * n
            return detail, per * n
        if variant == "quadrant":
            detail["cell_h"] += extra / 2.0
            return detail, extra
        if variant == "tree" and self.fill:
            return self._grow_tree(detail, extra)
        if variant == "venn":
            r_new = min(detail["r_max"], detail["r"] + extra / detail["hf"])
            new_h, new_detail = self._measure_venn(inner_w, r=r_new)
            return new_detail, max(0.0, new_h - detail["total_h"])
        return detail, 0.0

    # ── svgchart: an SVG Plot inside the common panel (v0.10.0) ──────────────

    def _measure_svgchart(self, inner_w):
        """The Plot is measured at the panel's real inner width (no second deduction): scale = inner_w / drawing width,
        aspect ratio kept. The Plot's own text scales with it (viewBox scale); label=NN% applies to the panel text."""
        drawing = self.data.get("_drawing")
        if drawing is None:
            raise ValueError("diagram(svgchart): the SVG Plot was not loaded (path is resolved while building the page)")
        units = self.data.get("_units_w") or drawing.width / 0.75  # SVG user units across the Plot (svglib: px -> 0.75pt)
        drawn_w = inner_w
        if self.presentation:  # a 16:9 panel is wide: do not blow a column-sized Plot up past 1.5 x its own size
            drawn_w = min(inner_w, 1.5 * units)
        scale = drawn_w / drawing.width
        smallest = self.data.get("_min_font")
        if smallest and smallest * drawn_w / units < LABEL_MIN_PT:
            raise ValueError(
                f"diagram(svgchart): the Plot's smallest text ({smallest:g} units) is drawn at {smallest * drawn_w / units:.1f}pt "
                f"in a {drawn_w:.0f}pt-wide Plot, below the {LABEL_MIN_PT:.1f}pt floor. Draw the SVG about {inner_w:.0f} units wide "
                f"(viewBox width) with text of 6.5-9 units")
        return drawing.height * scale, {"drawing": drawing, "scale": scale, "h": drawing.height * scale,
                                        "dx": (inner_w - drawn_w) / 2.0}

    def _draw_svgchart(self, canvas, x0, body_top, detail):
        from reportlab.graphics import renderPDF
        canvas.saveState()
        canvas.translate(x0 + detail["dx"], body_top - detail["h"])
        canvas.scale(detail["scale"], detail["scale"])
        renderPDF.draw(detail["drawing"], canvas, 0, 0)
        canvas.restoreState()

    # ── Variant 6: timeline ─────────────────────────────────────────────────

    def _measure_timeline(self, inner_w):
        S, xs = self._S, self.xs
        ms = self.data["milestones"]
        col_w = inner_w / len(ms)
        pad = 5.0 * S
        text_w = col_w - 2 * pad
        cols, date_h, below_h = [], 0.0, 0.0
        for m in ms:
            acc = m.get("accent", False)
            date_p = _para(m["date"], xs["date_acc"] if acc else xs["date"])
            dh = _wrap_h(date_p, text_w)
            parts = [_para(m["title"], xs["title_acc"] if acc else xs["title"])]
            if m.get("body"):
                parts.append(_para(m["body"], xs["body"]))
            bm, bh = _wrap_stack(parts, text_w, 2.5)
            date_h, below_h = max(date_h, dh), max(below_h, bh)
            cols.append({"m": m, "date_p": date_p, "below": bm})
        dot_r, gap = 3.4 * S, 6.0 * S
        total = date_h + gap + 2 * dot_r + gap + below_h
        return total, {"col_w": col_w, "pad": pad, "dot_r": dot_r, "gap": gap, "date_h": date_h, "cols": cols}

    def _draw_timeline(self, canvas, x0, body_top, detail):
        dp = self.dp
        col_w, pad, r, gap = detail["col_w"], detail["pad"], detail["dot_r"], detail["gap"]
        axis_y = body_top - detail["date_h"] - gap - r
        first_x = x0 + pad + r
        _draw_arrow(canvas, first_x, axis_y, x0 + col_w * len(detail["cols"]) - 2.0, axis_y, dp["muted"])
        for idx, col in enumerate(detail["cols"]):
            cx = x0 + idx * col_w
            acc = col["m"].get("accent", False)
            col["date_p"].drawOn(canvas, cx + pad, axis_y + r + gap)
            canvas.saveState()
            canvas.setLineWidth(1.2 if acc else 1.0)
            canvas.setStrokeColor(_hex(dp["accent"] if acc else dp["ink"]))
            canvas.setFillColor(_hex(dp["accent"] if acc else self.white))
            canvas.circle(cx + pad + r, axis_y, r * (1.2 if acc else 1.0), stroke=1, fill=1)
            canvas.restoreState()
            _draw_stack(canvas, col["below"], cx + pad, axis_y - r - gap, 2.5)

    # ── Variant 7: gantt ────────────────────────────────────────────────────

    def _measure_gantt(self, inner_w):
        S, xs = self._S, self.xs
        cols, tasks = self.data["columns"], self.data["tasks"]
        label_w = inner_w * 0.26
        gap = 10.0 * S
        grid_w = inner_w - label_w - gap
        col_w = grid_w / len(cols)
        heads, head_h = [], 0.0
        for idx, c in enumerate(cols):
            p = _para(c, xs["col_head"])
            h = _wrap_h(p, col_w - 2.0)
            if h > xs["col_head"].leading * 2 + 0.1:
                raise ValueError(
                    f"diagram(gantt).columns[{idx}]: '{c}' does not fit its column width; shorten it or use fewer columns"
                )
            heads.append((p, h))
            head_h = max(head_h, h)
        bar_h, rpad = 9.0 * S, 5.0 * S
        rows, row_h = [], 0.0
        for t in tasks:
            acc = t.get("accent", False)
            p = _para(t["label"], xs["title_sm_acc"] if acc else xs["title_sm"])
            h = _wrap_h(p, label_w)
            rows.append((t, p, h))
            row_h = max(row_h, max(h, bar_h) + 2 * rpad)
        head_gap = 5.0 * S
        total = head_h + head_gap + row_h * len(tasks)
        return total, {
            "label_w": label_w, "gap": gap, "grid_w": grid_w, "col_w": col_w, "heads": heads,
            "head_h": head_h, "head_gap": head_gap, "bar_h": bar_h, "rows": rows, "row_h": row_h,
        }

    def _draw_gantt(self, canvas, x0, body_top, detail):
        dp, S = self.dp, self._S
        col_w, row_h = detail["col_w"], detail["row_h"]
        grid_x = x0 + detail["label_w"] + detail["gap"]
        for idx, (p, h) in enumerate(detail["heads"]):
            p.drawOn(canvas, grid_x + idx * col_w + 1.0, body_top - detail["head_h"])
        grid_top = body_top - detail["head_h"] - detail["head_gap"]
        n = len(detail["rows"])
        grid_bot = grid_top - row_h * n
        _draw_box(canvas, grid_x, grid_bot, detail["grid_w"], grid_top - grid_bot, self.white, dp["rule"], 0.6)
        for c in range(1, len(detail["heads"])):
            gx = grid_x + c * col_w
            _draw_line(canvas, gx, grid_bot, gx, grid_top, dp["rule"], 0.4)
        for idx, (t, p, h) in enumerate(detail["rows"]):
            rb = grid_top - (idx + 1) * row_h
            if idx < n - 1:
                _draw_line(canvas, x0, rb, grid_x + detail["grid_w"], rb, dp["rule"], 0.4)
            p.drawOn(canvas, x0, rb + (row_h - h) / 2.0)
            acc = t.get("accent", False)
            bx = grid_x + (t["start"] - 1) * col_w + 2.5 * S
            bw = (t["end"] - t["start"] + 1) * col_w - 5.0 * S
            col = dp["accent"] if acc else dp["muted"]
            _draw_box(canvas, bx, rb + (row_h - detail["bar_h"]) / 2.0, bw, detail["bar_h"], col, col, 0.1)

    # ── Variant 14/15: bar · dot (quantitative charts) ──────────────────────
    # Colors come from the theme only: primary (positive / series 1 / latest),
    # accent (negative / series 2 / focal row), soft (series 3), rule (grid, path).

    def _chart_fmt(self, v, signed=False, unit=True):
        d = self.data["decimals"]
        body = f"{abs(v):,.{d}f}"
        if float(body.replace(",", "")) == 0:
            sign = ""
        elif v < 0:
            sign = "\u2212"
        else:
            sign = "+" if signed else ""
        return sign + body + (self.data.get("unit", "") if unit else "")

    @staticmethod
    def _nice_ticks(lo, hi):
        span = (hi - lo) or abs(hi) or 1.0
        raw = span / 4.0
        mag = 10 ** math.floor(math.log10(raw))
        step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw - 1e-12)
        t0, t1 = math.floor(lo / step + 1e-9) * step, math.ceil(hi / step - 1e-9) * step
        dec = 0
        while dec < 6 and abs(round(step * 10 ** dec) - step * 10 ** dec) > 1e-6:
            dec += 1
        n = int(round((t1 - t0) / step))
        return [t0 + i * step for i in range(n + 1)], dec

    def _chart_colors(self):
        dp = self.dp
        return [self.tokens["color"]["primary"], dp["accent"], dp["soft"]]

    def _measure_chart(self, inner_w, variant):
        S, xs, d = self._S, self.xs, self.data
        rows_in = d["items"]
        series = d.get("series")
        val_font, val_size = "DS-Semibold", xs["chip"].fontSize
        tick_size = xs["axis"].fontSize
        signed = any(v < 0 for r in rows_in for v in r["values"])

        # row labels: wrap to at most 2 lines inside the label column
        nat = max(pdfmetrics.stringWidth(r["label"], "DS-Bold", xs["title_sm"].fontSize) for r in rows_in)
        label_w = min(nat + 2.0, inner_w * 0.30)
        rows, lab_h = [], 0.0
        for idx, r in enumerate(rows_in):
            p = _para(r["label"], xs["title_sm"] if r.get("accent") else xs["cell"])
            h = _wrap_h(p, label_w)
            if h > p.style.leading * 2 + 0.1:
                raise FitOverflow(f"diagram({variant}).items[{idx}].label: '{r['label']}' needs more than 2 lines; shorten it",
                                  pdfmetrics.stringWidth(r["label"], p.style.fontName, p.style.fontSize), label_w * 2)
            lab_h = max(lab_h, h)
            vals = r["values"]
            if variant == "dot":
                text = f"{self._chart_fmt(vals[0], unit=False)} \u2192 {self._chart_fmt(vals[-1])}"
                side, lo_r, hi_r = "right", min(vals), max(vals)
            else:
                pos = sum(v for v in vals if v > 0)
                neg = sum(v for v in vals if v < 0)
                net = sum(vals)
                text = self._chart_fmt(net, signed=signed)
                side = "right" if (pos > 0 or (net == 0 and neg == 0)) else "left"
                lo_r, hi_r = min(neg, net, 0.0), max(pos, net, 0.0)
            rows.append({"r": r, "p": p, "h": h, "text": text, "side": side, "lo": lo_r, "hi": hi_r})

        lo = min(0.0, min(x["lo"] for x in rows))
        hi = max(0.0, max(x["hi"] for x in rows))
        ticks, tick_dec = self._nice_ticks(lo, hi)
        lo, hi = ticks[0], ticks[-1]

        def tw(text):
            return pdfmetrics.stringWidth(text, val_font, val_size)

        lab_gap = 4.0 * S
        right_m = max([tw(x["text"]) + lab_gap for x in rows if x["side"] == "right"] or [0.0])
        left_m = max([tw(x["text"]) + lab_gap for x in rows if x["side"] == "left"] or [0.0])
        gap = 10.0 * S
        plot_x = label_w + gap + left_m
        plot_w = inner_w - plot_x - right_m - 2.0 * S
        if plot_w < inner_w * 0.35:
            raise FitOverflow(f"diagram({variant}): labels leave too little room for the bars; shorten labels or values",
                              label_w + left_m + right_m, inner_w * 0.65 - gap - 2.0 * S)

        # legend: series swatches (+ net total marker)
        legend = []
        if variant == "dot":
            for i, name in enumerate(series):
                kind = "ring" if i == 0 else ("fill" if i == len(series) - 1 else "small")
                legend.append((kind, name))
        elif series:
            cols = self._chart_colors()
            legend = [("swatch:" + cols[i], name) for i, name in enumerate(series)]
            if d.get("total"):
                legend.append(("net", d["total"]))
        leg_h = xs["axis"].leading if legend else 0.0
        leg_gap = 6.0 * S if legend else 0.0

        bar_h = 9.0 * S
        row_h = max(lab_h, bar_h) + 2 * 4.0 * S
        tick_gap = 4.0 * S
        total = leg_h + leg_gap + row_h * len(rows) + tick_gap + tick_size * 1.2
        return total, {
            "rows": rows, "row_h": row_h, "bar_h": bar_h, "label_w": label_w, "plot_x": plot_x,
            "plot_w": plot_w, "lo": lo, "hi": hi, "ticks": ticks, "tick_dec": tick_dec,
            "legend": legend, "leg_h": leg_h, "leg_gap": leg_gap, "tick_gap": tick_gap,
            "val_font": val_font, "val_size": val_size, "tick_size": tick_size, "lab_gap": lab_gap,
        }

    def _measure_bar(self, inner_w):
        return self._measure_chart(inner_w, "bar")

    def _measure_dot(self, inner_w):
        return self._measure_chart(inner_w, "dot")

    def _chart_frame(self, canvas, x0, body_top, det):
        """Legend, grid, ticks and zero line. Returns (x_of, rows_top)."""
        dp, S, xs = self.dp, self._S, self.xs
        lo, hi = det["lo"], det["hi"]
        px, pw = x0 + det["plot_x"], det["plot_w"]

        def x_of(v):
            return px + (v - lo) / (hi - lo) * pw

        if det["legend"]:
            lx, ly = x0, body_top - det["leg_h"] * 0.78
            canvas.saveState()
            canvas.setFont("DS-Semibold", xs["axis"].fontSize)
            for kind, name in det["legend"]:
                cy = ly + xs["axis"].fontSize * 0.33
                canvas.setLineWidth(1.0)
                if kind.startswith("swatch:"):
                    canvas.setFillColor(_hex(kind.split(":", 1)[1]))
                    canvas.roundRect(lx, cy - 3.2 * S, 6.4 * S, 6.4 * S, 1.2 * S, stroke=0, fill=1)
                elif kind == "net":
                    self._chart_dot(canvas, lx + 3.2 * S, cy, 2.6 * S, dp["ink"], self.white)
                elif kind == "ring":
                    canvas.setFillColor(_hex(self.white))
                    canvas.setStrokeColor(_hex(dp["muted"]))
                    canvas.circle(lx + 3.2 * S, cy, 2.8 * S, stroke=1, fill=1)
                elif kind == "small":
                    canvas.setFillColor(_hex(dp["rule"]))
                    canvas.circle(lx + 3.2 * S, cy, 1.8 * S, stroke=0, fill=1)
                else:
                    self._chart_dot(canvas, lx + 3.2 * S, cy, 3.0 * S, self.tokens["color"]["primary"], self.white)
                canvas.setFillColor(_hex(dp["soft"]))
                canvas.drawString(lx + 9.5 * S, ly, name)
                lx += 9.5 * S + pdfmetrics.stringWidth(name, "DS-Semibold", xs["axis"].fontSize) + 12.0 * S
            canvas.restoreState()

        rows_top = body_top - det["leg_h"] - det["leg_gap"]
        rows_bot = rows_top - det["row_h"] * len(det["rows"])
        for t in det["ticks"]:
            _draw_line(canvas, x_of(t), rows_bot, x_of(t), rows_top, _blend(dp["rule"], self.white, 0.35), 0.5)
        canvas.saveState()
        canvas.setFont("DS-Semibold", det["tick_size"])
        canvas.setFillColor(_hex(dp["soft"]))
        ty = rows_bot - det["tick_gap"] - det["tick_size"]
        for i, t in enumerate(det["ticks"]):
            txt = f"{abs(t):,.{det['tick_dec']}f}"
            if t < 0 and float(txt.replace(",", "")) != 0:
                txt = "\u2212" + txt
            if i == len(det["ticks"]) - 1 and self.data.get("unit"):
                txt += self.data["unit"]
            canvas.drawCentredString(x_of(t), ty, txt)
        canvas.restoreState()
        _draw_line(canvas, x_of(0.0), rows_bot, x_of(0.0), rows_top, dp["muted"], 0.9)
        return x_of, rows_top

    @staticmethod
    def _chart_dot(canvas, cx, cy, r, fill_hex, ring_hex, ring_w=1.0):
        canvas.saveState()
        canvas.setFillColor(_hex(fill_hex))
        canvas.setStrokeColor(_hex(ring_hex))
        canvas.setLineWidth(ring_w)
        canvas.circle(cx, cy, r, stroke=1, fill=1)
        canvas.restoreState()

    def _chart_label(self, canvas, det, row, x_end, cy):
        canvas.saveState()
        canvas.setFont(det["val_font"], det["val_size"])
        canvas.setFillColor(_hex(self.dp["ink"]))
        ty = cy - det["val_size"] * 0.34
        if row["side"] == "right":
            canvas.drawString(x_end + det["lab_gap"], ty, row["text"])
        else:
            canvas.drawRightString(x_end - det["lab_gap"], ty, row["text"])
        canvas.restoreState()

    def _draw_bar(self, canvas, x0, body_top, det):
        dp, S = self.dp, self._S
        x_of, rows_top = self._chart_frame(canvas, x0, body_top, det)
        cols = self._chart_colors()
        stacked = bool(self.data.get("series"))
        diverging = any(v < 0 for row in det["rows"] for v in row["r"]["values"])
        bh, rh = det["bar_h"], det["row_h"]
        seam = 0.8 * S
        for idx, row in enumerate(det["rows"]):
            r = row["r"]
            cy = rows_top - idx * rh - rh / 2.0
            row["p"].drawOn(canvas, x0, cy - row["h"] / 2.0)
            pos_end = neg_end = 0.0
            for j, v in enumerate(r["values"]):
                if v == 0:
                    continue
                if stacked:
                    color = cols[j]
                elif diverging:
                    color = cols[0] if v > 0 else cols[1]
                else:
                    color = cols[1] if r.get("accent") else cols[0]
                start = pos_end if v > 0 else neg_end
                end = start + v
                if v > 0:
                    pos_end = end
                else:
                    neg_end = end
                xa, xb = sorted((x_of(start), x_of(end)))
                if start != 0:  # white seam between stacked segments
                    if v > 0:
                        xa += seam
                    else:
                        xb -= seam
                if xb - xa <= 0.2:
                    continue
                canvas.saveState()
                canvas.setFillColor(_hex(color))
                canvas.roundRect(xa, cy - bh / 2.0, xb - xa, bh, min(1.4 * S, (xb - xa) / 2.0), stroke=0, fill=1)
                canvas.restoreState()
            net = sum(r["values"])
            if stacked and self.data.get("total"):
                self._chart_dot(canvas, x_of(net), cy, 2.6 * S, dp["ink"], self.white)
            x_end = x_of(max(pos_end, 0.0)) if row["side"] == "right" else x_of(neg_end)
            if row["side"] == "right" and stacked and self.data.get("total"):
                x_end = max(x_end, x_of(net) + 2.6 * S)
            self._chart_label(canvas, det, row, x_end, cy)

    def _draw_dot(self, canvas, x0, body_top, det):
        dp, S = self.dp, self._S
        x_of, rows_top = self._chart_frame(canvas, x0, body_top, det)
        primary = self.tokens["color"]["primary"]
        rh = det["row_h"]
        for idx, row in enumerate(det["rows"]):
            r = row["r"]
            vals = r["values"]
            cy = rows_top - idx * rh - rh / 2.0
            row["p"].drawOn(canvas, x0, cy - row["h"] / 2.0)
            canvas.saveState()
            canvas.setStrokeColor(_hex(dp["rule"]))
            canvas.setLineWidth(1.8 * S)
            canvas.setLineCap(1)
            canvas.line(x_of(min(vals)), cy, x_of(max(vals)), cy)
            canvas.restoreState()
            for v in vals[1:-1]:
                canvas.saveState()
                canvas.setFillColor(_hex(_blend(dp["rule"], dp["muted"], 0.35)))
                canvas.circle(x_of(v), cy, 1.8 * S, stroke=0, fill=1)
                canvas.restoreState()
            canvas.saveState()
            canvas.setFillColor(_hex(self.white))
            canvas.setStrokeColor(_hex(dp["muted"]))
            canvas.setLineWidth(1.1 * S)
            canvas.circle(x_of(vals[0]), cy, 2.8 * S, stroke=1, fill=1)
            canvas.restoreState()
            self._chart_dot(canvas, x_of(vals[-1]), cy, 3.0 * S, dp["accent"] if r.get("accent") else primary,
                            self.white, 0.8 * S)
            self._chart_label(canvas, det, row, x_of(max(vals)) + 3.0 * S, cy)

    # ── line: ordered x points, 1-4 series, one y axis ─────────────────────
    # Identity never rests on color alone: series 1-2 solid, 3 dashed, 4 dotted, with
    # alternating round/square markers, a legend (2+ series) and a direct end label.

    def _line_styles(self):
        dp = self.dp
        return [(self.tokens["color"]["primary"], None, "o"), (dp["accent"], None, "s"),
                (dp["muted"], (3.2, 2.0), "o"), (dp["soft"], (1.0, 1.8), "s")]

    def _measure_line(self, inner_w):
        S, xs, d = self._S, self.xs, self.data
        rows = d["items"]
        series = d.get("series") or [""]
        val_font, val_size = "DS-Semibold", xs["chip"].fontSize
        tick_size = xs["axis"].fontSize
        vals = [v for r in rows for v in r["values"]]
        lo, hi = min(vals), max(vals)
        if lo > 0 and lo <= hi * 0.5:
            lo = 0.0   # 값이 0 쪽으로 넓게 퍼지면 0 을 넣는다
        if hi < 0 and hi >= lo * 0.5:
            hi = 0.0
        ticks, tick_dec = self._nice_ticks(lo, hi)
        unit = d.get("unit", "")

        def tick_txt(t):
            txt = f"{abs(t):,.{tick_dec}f}"
            if t < 0 and float(txt.replace(",", "")) != 0:
                txt = "\u2212" + txt
            return txt + unit

        y_lab_w = max(pdfmetrics.stringWidth(tick_txt(t), "DS-Semibold", tick_size) for t in ticks) + 5.0 * S
        ends = []
        for j, name in enumerate(series):
            last = rows[-1]["values"][j]
            text = (name + " " if name else "") + self._chart_fmt(last)
            ends.append({"j": j, "text": text, "w": pdfmetrics.stringWidth(text, val_font, val_size)})
        end_w = max(e["w"] for e in ends) + 12.0 * S
        show_all, change = d.get("labels") == "all", None
        if "change" in d:
            v = [r["values"][0] for r in rows]
            change = [None] + [(b / a - 1.0) * 100.0 for a, b in zip(v, v[1:])]
            c_ticks, c_dec = self._nice_ticks(min(0.0, *change[1:]), max(0.0, *change[1:]))
            c_txt = [("\u2212" if t < -1e-9 else "") + f"{abs(t):,.{c_dec}f}" for t in c_ticks]
            y_lab_w = max(y_lab_w, max(pdfmetrics.stringWidth(t, "DS-Semibold", tick_size) for t in c_txt) + 5.0 * S)
        inset = show_all or change is not None   # points at band centres, so labels and bars stay inside the plot
        if show_all:
            ends, end_w = [], 2.0 * S
        plot_x = y_lab_w
        plot_w = inner_w - plot_x - end_w
        if plot_w < inner_w * 0.5:
            raise FitOverflow("diagram(line): end labels leave too little room for the plot; shorten series names",
                              y_lab_w + end_w, inner_w * 0.5)
        n = len(rows)
        step = plot_w / (n if inset else n - 1)
        for on, texts, what in (
                (show_all, [self._chart_fmt(r["values"][0], unit=False) + "*" * bool(r.get("dashed")) for r in rows], "point labels"),
                (change is not None, [self._change_fmt(c) + "*" * bool(r.get("dashed"))
                                      for c, r in zip(change or [], rows) if c is not None], "change labels")):
            if on:
                w = max(pdfmetrics.stringWidth(t, val_font, val_size) for t in texts) + 1.5 * S
                if w > step:
                    raise FitOverflow(f"diagram(line): {what} are wider than one x step; use fewer points or decimals", w, step)
        x_lab_w = max(pdfmetrics.stringWidth(r["label"], "DS-Semibold", tick_size) for r in rows) + 6.0 * S
        every = 1
        while every < n and step * every < x_lab_w:
            every += 1
        legend = []
        if d.get("series") and len(series) >= 2:
            legend = list(enumerate(series))
        leg_h = xs["axis"].leading if legend else 0.0
        leg_gap = 8.0 * S if legend else 4.0 * S
        plot_h = (150.0 if not self.presentation else 120.0) * S * int(str(d.get("height", "100%")).rstrip("%")) / 100
        tick_gap = 5.0 * S
        title_h = xs["title"].fontSize * 1.5
        if d.get("value_title"):
            leg_h += title_h
        if show_all:
            leg_gap += val_size * 1.2   # room for a label above the top gridline
        total = leg_h + leg_gap + plot_h + tick_gap + tick_size * 1.2
        ch = None
        if change is not None:
            ch = {"vals": change, "ticks": c_ticks, "txt": c_txt, "plot_h": (60.0 if not self.presentation else 46.0) * S,
                  "head": 12.0 * S + title_h + val_size * 1.5,
                  "foot": val_size * 1.2 if any(c is not None and c < 0 for c in change) else 0.0}
            total += ch["head"] + ch["plot_h"] + ch["foot"] + tick_gap + tick_size * 1.2
        return total, {"inset": inset, "show_all": show_all, "change": ch, "title_h": title_h, "plot_x": plot_x, "plot_w": plot_w, "plot_h": plot_h, "lo": ticks[0], "hi": ticks[-1],
                       "ticks": ticks, "tick_txt": [tick_txt(t) for t in ticks], "every": every, "ends": ends,
                       "legend": legend, "leg_h": leg_h, "leg_gap": leg_gap, "tick_gap": tick_gap,
                       "val_font": val_font, "val_size": val_size, "tick_size": tick_size}

    @staticmethod
    def _change_fmt(v):
        body = f"{math.floor(round(abs(v) * 10, 6) + 0.5) / 10:,.1f}"   # half up: 56.25 -> 56.3
        return ("" if float(body.replace(",", "")) == 0 else "\u2212" if v < 0 else "+") + body

    def _draw_line_change(self, canvas, x0, top, det, x_of, pitch):
        """Period-over-period change bars under the line plot, on the same x positions (v0.11.0)."""
        dp, S, ch, rows = self.dp, self._S, det["change"], self.data["items"]
        px, pw, ph = x0 + det["plot_x"], det["plot_w"], ch["plot_h"]
        canvas.saveState()
        canvas.setFont("DS-Bold", self.xs["title"].fontSize)
        canvas.setFillColor(_hex(dp["ink"]))
        canvas.drawString(x0, top - 12.0 * S - self.xs["title"].fontSize, self.data["change"])
        p_top = top - ch["head"]
        bot = p_top - ph
        lo, hi = ch["ticks"][0], ch["ticks"][-1]

        def y_of(v):
            return bot + (v - lo) / (hi - lo) * ph

        canvas.setFont("DS-Semibold", det["tick_size"])
        canvas.setFillColor(_hex(dp["soft"]))
        for t, txt in zip(ch["ticks"], ch["txt"]):
            _draw_line(canvas, px, y_of(t), px + pw, y_of(t), _blend(dp["rule"], self.white, 0.35), 0.5)
            canvas.drawRightString(px - 5.0 * S, y_of(t) - det["tick_size"] * 0.34, txt)
        bw, y0 = pitch * 0.44, y_of(0.0)
        up, down = dp["accent"], self.tokens["color"]["primary"]
        for i, (r, v) in enumerate(zip(rows, ch["vals"])):
            if v is None:
                continue
            color, y = (up if v >= 0 else down), y_of(v)
            canvas.saveState()
            if r.get("dashed"):
                canvas.setFillColor(_hex(_blend(color, self.white, 0.86)))
                canvas.setStrokeColor(_hex(color))
                canvas.setLineWidth(0.9 * S)
                canvas.setDash([2.0 * S, 1.6 * S])
            else:
                canvas.setFillColor(_hex(color))   # solid theme colours, as in `bar`
            canvas.rect(x_of(i) - bw / 2, min(y0, y), bw, abs(y - y0), stroke=1 if r.get("dashed") else 0, fill=1)
            canvas.restoreState()
            canvas.setFont(det["val_font"], det["val_size"])
            canvas.setFillColor(_hex(color))
            ly = y + 2.5 * S if v >= 0 else y - 1.5 * S - det["val_size"] * 0.8
            text = self._change_fmt(v) + ("*" if r.get("dashed") else "")
            w = pdfmetrics.stringWidth(text, det["val_font"], det["val_size"]) + 2.0 * S
            canvas.saveState()   # keep the gridlines out of the label
            canvas.setFillColor(_hex(dp["paper"]))
            canvas.rect(x_of(i) - w / 2, ly - 0.8 * S, w, det["val_size"] * 0.9, stroke=0, fill=1)
            canvas.restoreState()
            canvas.drawCentredString(x_of(i), ly, text)
        canvas.restoreState()
        _draw_line(canvas, px, y0, px + pw, y0, dp["muted"], 0.9)
        return bot - ch["foot"]

    def _line_marker(self, canvas, kind, cx, cy, r, fill_hex):
        canvas.saveState()
        canvas.setFillColor(_hex(fill_hex))
        canvas.setStrokeColor(_hex(self.white))
        canvas.setLineWidth(0.9 * self._S)
        if kind == "s":
            canvas.rect(cx - r * 0.9, cy - r * 0.9, r * 1.8, r * 1.8, stroke=1, fill=1)
        else:
            canvas.circle(cx, cy, r, stroke=1, fill=1)
        canvas.restoreState()

    def _draw_point_labels(self, canvas, det, pts, bot, pitch, color):
        """`labels: all`: a value at every point, placed off the line: below a valley, left of a steep rise, right of a
        steep fall, otherwise above (v0.11.0)."""
        S, size, rows = self._S, det["val_size"], self.data["items"]
        canvas.saveState()
        canvas.setFont(det["val_font"], size)
        for i, (r, (x, y)) in enumerate(zip(rows, pts)):
            text = self._chart_fmt(r["values"][0], unit=False) + ("*" if r.get("dashed") else "")
            w = pdfmetrics.stringWidth(text, det["val_font"], size)
            before = pts[i - 1][1] - y if i else 0.0
            after = pts[i + 1][1] - y if i + 1 < len(pts) else 0.0
            ly, steep = y + 5.0 * S, pitch * 0.5
            if before > 2 * S and after > 2 * S and y - 5.0 * S - size > bot:
                ly = y - 5.0 * S - size * 0.75
            elif after > steep and before <= steep:
                x -= min(w * 0.45, (pitch - w) / 2)
            elif before > steep and after <= steep:
                x += min(w * 0.45, (pitch - w) / 2)
            canvas.setFillColor(_hex(self.dp["accent"] if r.get("dashed") else color))
            canvas.drawCentredString(x, ly, text)
        canvas.restoreState()

    def _draw_line(self, canvas, x0, body_top, det):
        dp, S, xs, d = self.dp, self._S, self.xs, self.data
        rows = d["items"]
        styles = self._line_styles()
        lo, hi = det["lo"], det["hi"]
        px, pw, ph = x0 + det["plot_x"], det["plot_w"], det["plot_h"]
        n = len(rows)
        if det["legend"]:
            lx, ly = px, body_top - det["leg_h"] * 0.78
            canvas.saveState()
            canvas.setFont("DS-Semibold", xs["axis"].fontSize)
            for j, name in det["legend"]:
                color, dash, mk = styles[j]
                cy = ly + xs["axis"].fontSize * 0.33
                canvas.setStrokeColor(_hex(color))
                canvas.setLineWidth(1.6 * S)
                canvas.setDash([v * S for v in dash] if dash else [])
                canvas.line(lx, cy, lx + 14.0 * S, cy)
                canvas.setDash([])
                self._line_marker(canvas, mk, lx + 7.0 * S, cy, 2.2 * S, color)
                canvas.setFillColor(_hex(dp["soft"]))
                canvas.drawString(lx + 18.0 * S, ly, name)
                lx += 18.0 * S + pdfmetrics.stringWidth(name, "DS-Semibold", xs["axis"].fontSize) + 12.0 * S
            canvas.restoreState()
        top = body_top - det["leg_h"] - det["leg_gap"]
        bot = top - ph
        if d.get("value_title"):
            canvas.saveState()
            canvas.setFont("DS-Bold", xs["title"].fontSize)
            canvas.setFillColor(_hex(dp["ink"]))
            canvas.drawString(x0, body_top - (det["leg_h"] - det["title_h"]) - xs["title"].fontSize, d["value_title"])
            canvas.restoreState()
        pitch = pw / (n if det["inset"] else n - 1)

        def x_of(i):
            return px + (i + 0.5 if det["inset"] else i) * pitch

        def y_of(v):
            return bot + (v - lo) / (hi - lo) * ph

        for r_i, r in enumerate(rows):   # 강조 x 위치: 옅은 띠 (플롯 영역 안으로 잘라 끝점에서도 카드 밖으로 나가지 않게)
            if r.get("accent"):
                half = pitch * 0.42
                left = max(px, x_of(r_i) - half)
                right = min(px + pw, x_of(r_i) + half)
                canvas.saveState()
                canvas.setFillColor(_hex(dp["accent_tint"] if "accent_tint" in dp else _blend(dp["accent"], self.white, 0.88)))
                canvas.rect(left, bot, right - left, ph, stroke=0, fill=1)
                canvas.restoreState()
        canvas.saveState()
        canvas.setFont("DS-Semibold", det["tick_size"])
        canvas.setFillColor(_hex(dp["soft"]))
        for t, txt in zip(det["ticks"], det["tick_txt"]):
            _draw_line(canvas, px, y_of(t), px + pw, y_of(t), _blend(dp["rule"], self.white, 0.35), 0.5)
            canvas.drawRightString(px - 5.0 * S, y_of(t) - det["tick_size"] * 0.34, txt)
        ty = bot - det["tick_gap"] - det["tick_size"]
        shown = set(range(0, n, det["every"])) | {n - 1}
        if det["every"] > 1 and (n - 1) % det["every"] and (n - 1) - max(i for i in shown if i < n - 1) < det["every"]:
            shown.discard(max(i for i in shown if i < n - 1))   # 마지막 라벨과 겹치는 바로 앞 라벨
        x_rows = [ty]
        if det["change"]:
            low = self._draw_line_change(canvas, x0, ty - det["tick_size"] * 0.2, det, x_of, pitch)
            x_rows.append(low - det["tick_gap"] - det["tick_size"])
        for row_y in x_rows:
            for i in sorted(shown):
                if rows[i].get("accent"):
                    canvas.setFillColor(_hex(dp["accent"]))
                canvas.drawCentredString(x_of(i), row_y, rows[i]["label"])
                canvas.setFillColor(_hex(dp["soft"]))
        canvas.restoreState()
        if lo < 0 < hi:
            _draw_line(canvas, px, y_of(0.0), px + pw, y_of(0.0), dp["muted"], 0.9)
        else:
            _draw_line(canvas, px, bot, px + pw, bot, dp["muted"], 0.9)
        n_series = len(rows[0]["values"])
        for j in range(n_series - 1, -1, -1):   # 1번 계열을 맨 위에
            color, dash, mk = styles[j]
            pts = [(x_of(i), y_of(r["values"][j])) for i, r in enumerate(rows)]
            canvas.saveState()
            canvas.setStrokeColor(_hex(color))
            canvas.setLineWidth(1.6 * S)
            canvas.setLineJoin(1)
            canvas.setLineCap(1)
            canvas.setDash([v * S for v in dash] if dash else [])
            path = canvas.beginPath()
            path.moveTo(*pts[0])
            n_solid = next((i for i, r in enumerate(rows) if r.get("dashed")), n)
            for pt in pts[1:n_solid]:
                path.lineTo(*pt)
            canvas.drawPath(path, stroke=1, fill=0)
            if n_solid < n:   # provisional tail: dashed accent line, hollow markers
                canvas.setStrokeColor(_hex(dp["accent"]))
                canvas.setLineCap(0)
                canvas.setDash([3.2 * S, 2.2 * S])
                tail = canvas.beginPath()
                tail.moveTo(*pts[n_solid - 1])
                for pt in pts[n_solid:]:
                    tail.lineTo(*pt)
                canvas.drawPath(tail, stroke=1, fill=0)
            canvas.restoreState()
            r_m = 2.2 * S if n <= 12 else 1.7 * S
            for x, y in pts[:n_solid]:
                self._line_marker(canvas, mk, x, y, r_m, color)
            for x, y in pts[n_solid:]:
                canvas.saveState()
                canvas.setFillColor(_hex(self.white))
                canvas.setStrokeColor(_hex(dp["accent"]))
                canvas.setLineWidth(1.3 * S)
                canvas.circle(x, y, r_m, stroke=1, fill=1)
                canvas.restoreState()
            if det["show_all"]:
                self._draw_point_labels(canvas, det, pts, bot, pitch, color)
        if not det["ends"]:
            return
        # 끝 라벨: 마지막 점 높이에 두고 겹치면 위아래로 민다
        gap = det["val_size"] * 1.25
        ends = sorted(({**e, "y": y_of(rows[-1]["values"][e["j"]])} for e in det["ends"]), key=lambda e: e["y"])
        for k in range(1, len(ends)):
            ends[k]["y"] = max(ends[k]["y"], ends[k - 1]["y"] + gap)
        over = ends[-1]["y"] - top if ends else 0
        if over > 0:
            for e in ends:
                e["y"] -= over
            for k in range(len(ends) - 2, -1, -1):
                ends[k]["y"] = min(ends[k]["y"], ends[k + 1]["y"] - gap)
        canvas.saveState()
        canvas.setFont(det["val_font"], det["val_size"])
        for e in ends:
            color, _dash, mk = styles[e["j"]]
            lx = px + pw + 6.0 * S
            if len(ends) > 1:   # 한 계열이면 마지막 점과 겹쳐 보이므로 표식 생략
                self._line_marker(canvas, mk, lx + 2.2 * S, e["y"], 2.2 * S, color)
                tx = lx + 7.5 * S
            else:
                tx = lx
            canvas.setFillColor(_hex(dp["ink"]))
            canvas.drawString(tx, e["y"] - det["val_size"] * 0.34, e["text"])
        canvas.restoreState()

    # ── Variant 8: quadrant ─────────────────────────────────────────────────

    def _measure_quadrant(self, inner_w):
        S, xs, d = self._S, self.xs, self.data
        gutter = 50.0 * S
        grid_w = inner_w - gutter
        cell_w = grid_w / 2.0
        cpad, chip_px, chip_py, chip_gap = 7.0 * S, 5.0 * S, 3.2 * S, 4.0 * S
        titles = d.get("quadrants")
        cells, need_max = {}, 0.0
        for qi, pos in enumerate(("tl", "tr", "bl", "br")):
            t_p, t_h = None, 0.0
            if titles:
                t_p = _para(titles[qi], self.styles["node_eyebrow"])
                t_h = _wrap_h(t_p, cell_w - 2 * cpad)
            chips = []
            for it in d["items"]:
                if it["pos"] != pos:
                    continue
                acc = it.get("accent", False)
                p = _para(it["label"], xs["chip_acc"] if acc else xs["chip"])
                h = _wrap_h(p, cell_w - 2 * cpad - 2 * chip_px)
                chips.append((it, p, h, h + 2 * chip_py))
            need = 2 * cpad + t_h + (5.0 * S if t_p and chips else 0.0)
            need += sum(c[3] for c in chips) + chip_gap * max(0, len(chips) - 1)
            need_max = max(need_max, need)
            cells[pos] = {"t_p": t_p, "t_h": t_h, "chips": chips}
        cell_h = max(64.0 * S, need_max)
        ylab_w = gutter - 12.0 * S
        y_hi = _para(d["y_axis"]["high"], xs["axis"])
        y_lo = _para(d["y_axis"]["low"], xs["axis"])
        for name, p in (("high", y_hi), ("low", y_lo)):
            if _wrap_h(p, ylab_w) > cell_h * 0.9:
                raise FitOverflow(f"diagram(quadrant).y_axis.{name}: label overflows the axis gutter; shorten it",
                                  _wrap_h(p, ylab_w), cell_h * 0.9)
        half = grid_w / 2.0 - 4.0
        x_lo = _para(d["x_axis"]["low"], xs["axis"])
        x_hi = _para(d["x_axis"]["high"], xs["axis_r"])
        x_h = max(_wrap_h(x_lo, half), _wrap_h(x_hi, half))
        axis_gap = 9.0 * S
        total = 2 * cell_h + axis_gap + x_h
        return total, {
            "gutter": gutter, "grid_w": grid_w, "cell_w": cell_w, "cell_h": cell_h, "cpad": cpad,
            "chip_px": chip_px, "chip_py": chip_py, "chip_gap": chip_gap, "cells": cells,
            "y_hi": y_hi, "y_lo": y_lo, "ylab_w": ylab_w, "x_lo": x_lo, "x_hi": x_hi, "half": half,
            "axis_gap": axis_gap,
        }

    def _draw_quadrant(self, canvas, x0, body_top, detail):
        dp, S = self.dp, self._S
        cw, ch, cpad = detail["cell_w"], detail["cell_h"], detail["cpad"]
        grid_x = x0 + detail["gutter"]
        grid_bot = body_top - 2 * ch
        origin = {"tl": (grid_x, grid_bot + ch), "tr": (grid_x + cw, grid_bot + ch), "bl": (grid_x, grid_bot), "br": (grid_x + cw, grid_bot)}
        for pos, (cx, cy) in origin.items():
            _draw_box(canvas, cx, cy, cw, ch, self.white, dp["rule"], 0.6)
        canvas.saveState()
        canvas.setStrokeColor(_hex(dp["ink"]))
        canvas.setLineWidth(0.85)
        canvas.rect(grid_x, grid_bot, 2 * cw, 2 * ch, stroke=1, fill=0)
        canvas.restoreState()
        for pos, (cx, cy) in origin.items():
            cell = detail["cells"][pos]
            top = cy + ch - cpad
            if cell["t_p"]:
                cell["t_p"].drawOn(canvas, cx + cpad, top - cell["t_h"])
                top -= cell["t_h"] + (5.0 * S if cell["chips"] else 0.0)
            for it, p, h, bh in cell["chips"]:
                acc = it.get("accent", False)
                fill_c, stroke_c, sw = (dp["accent_tint"], dp["accent"], 1.0) if acc else (dp["paper_2"], dp["rule"], 0.5)
                _draw_box(canvas, cx + cpad, top - bh, cw - 2 * cpad, bh, fill_c, stroke_c, sw)
                p.drawOn(canvas, cx + cpad + detail["chip_px"], top - bh + detail["chip_py"])
                top -= bh + detail["chip_gap"]
        ax = grid_x - 5.0 * S
        _draw_arrow(canvas, ax, grid_bot, ax, body_top, dp["muted"])
        ay = grid_bot - 5.0 * S
        _draw_arrow(canvas, grid_x, ay, grid_x + 2 * cw, ay, dp["muted"])
        hy = _wrap_h(detail["y_hi"], detail["ylab_w"])
        detail["y_hi"].drawOn(canvas, x0, body_top - hy)
        _wrap_h(detail["y_lo"], detail["ylab_w"])
        detail["y_lo"].drawOn(canvas, x0, grid_bot)
        half = detail["half"]
        lo_h = _wrap_h(detail["x_lo"], half)
        hi_h = _wrap_h(detail["x_hi"], half)
        xy = grid_bot - detail["axis_gap"]
        detail["x_lo"].drawOn(canvas, grid_x, xy - lo_h)
        detail["x_hi"].drawOn(canvas, grid_x + 2 * cw - half, xy - hi_h)

    # ── Variant 9: compare ──────────────────────────────────────────────────

    def _measure_compare(self, inner_w):
        S, xs = self._S, self.xs
        crit, opts = self.data["criteria"], self.data["options"]
        label_w = inner_w * 0.19
        gap, card_gap, cpad, rpad = 10.0 * S, 8.0 * S, 8.0 * S, 6.0 * S
        m = len(opts)
        card_w = (inner_w - label_w - gap - card_gap * (m - 1)) / m
        tw = card_w - 2 * cpad
        heads, head_h = [], 0.0
        for o in opts:
            p = _para(o["title"], xs["title_acc"] if o.get("accent") else xs["title"])
            h = _wrap_h(p, tw)
            heads.append(p)
            head_h = max(head_h, h)
        head_h += 2 * cpad * 0.85
        rows = []
        for k, c in enumerate(crit):
            lp = _para(c, xs["crit"])
            lh = _wrap_h(lp, label_w)
            vals, mh = [], lh
            for o in opts:
                vp = _para(o["values"][k], xs["cell"])
                vh = _wrap_h(vp, tw)
                vals.append((vp, vh))
                mh = max(mh, vh)
            rows.append({"lp": lp, "lh": lh, "vals": vals, "h": mh + 2 * rpad})
        total = head_h + sum(r["h"] for r in rows)
        return total, {
            "label_w": label_w, "gap": gap, "card_gap": card_gap, "card_w": card_w, "cpad": cpad,
            "heads": heads, "head_h": head_h, "rows": rows,
        }

    def _draw_compare(self, canvas, x0, body_top, detail):
        dp = self.dp
        opts = self.data["options"]
        card_w, cpad, head_h = detail["card_w"], detail["cpad"], detail["head_h"]
        total = head_h + sum(r["h"] for r in detail["rows"])
        for j, o in enumerate(opts):
            cx = x0 + detail["label_w"] + detail["gap"] + j * (card_w + detail["card_gap"])
            acc = o.get("accent", False)
            fill_c, stroke_c, sw = self._card_colors(acc)
            _draw_box(canvas, cx, body_top - total, card_w, total, fill_c, stroke_c, sw)
            p = detail["heads"][j]
            ph = _wrap_h(p, card_w - 2 * cpad)
            p.drawOn(canvas, cx + cpad, body_top - head_h / 2.0 - ph / 2.0)
            _draw_line(canvas, cx, body_top - head_h, cx + card_w, body_top - head_h, dp["accent"] if acc else dp["ink"], 0.75)
            y = body_top - head_h
            for k, row in enumerate(detail["rows"]):
                vp, vh = row["vals"][j]
                vp.drawOn(canvas, cx + cpad, y - row["h"] + (row["h"] - vh) / 2.0)
                y -= row["h"]
                if k < len(detail["rows"]) - 1:
                    _draw_line(canvas, cx + cpad, y, cx + card_w - cpad, y, dp["accent"] if acc else dp["rule"], 0.5)
        y = body_top - head_h
        for k, row in enumerate(detail["rows"]):
            row["lp"].drawOn(canvas, x0, y - row["h"] + (row["h"] - row["lh"]) / 2.0)
            y -= row["h"]
            if k < len(detail["rows"]) - 1:
                _draw_line(canvas, x0, y, x0 + detail["label_w"], y, dp["rule"], 0.5)

    # ── Variant 10: tree ────────────────────────────────────────────────────

    def _measure_tree(self, inner_w):
        S, xs = self._S, self.xs
        root = self.data["root"]
        pad, gap, v_gap, indent, c_gap, c_top = 7.0 * S, 10.0 * S, 22.0 * S, 12.0 * S, 6.0 * S, 8.0 * S

        def card(node, w, small):
            acc = node.get("accent", False)
            if small:
                st = xs["title_sm_acc"] if acc else xs["title_sm"]
            else:
                st = xs["title_acc"] if acc else xs["title"]
            parts = [_para(node["title"], st)]
            if node.get("body"):
                parts.append(_para(node["body"], xs["body_sm"] if small else xs["body"]))
            m, h = _wrap_stack(parts, w - 2 * pad, 2.0)
            return {"node": node, "m": m, "h": h + 2 * pad}

        root_w = min(inner_w, max(inner_w * 0.34, 150.0 * S))
        rc = card(root, root_w, False)
        l1 = root["children"]
        lim = DIAGRAM_LIMITS["presentation" if self.presentation else "document"]
        n_max = tree_l1_limit(inner_w, xs["title"].fontSize / (self.label * self.fit), gap, pad, lim["tree_l1_max"], lim["tree_l1_cap"])
        if len(l1) > n_max:
            per = -(-len(l1) // 2)
            if not self.data.get("wrap") or per > n_max:
                hint = "wrap=on (two rows)" if not self.data.get("wrap") else "fewer nodes"
                raise ValueError(
                    f"diagram(tree).root.children: {len(l1)} second-level nodes do not fit one row at this width "
                    f"({inner_w:.0f}pt holds {n_max}: each card keeps {TREE_CARD_MIN_CHARS} title characters per line). "
                    f"Use a wider cell (full 16:9 width holds 8), {hint}, or split the tree")
            return self._measure_tree_wrapped(inner_w, rc, root_w, card, per,
                                              dict(pad=pad, gap=gap, v_gap=v_gap, indent=indent, c_gap=c_gap, c_top=c_top))
        w1 = (inner_w - gap * (len(l1) - 1)) / len(l1)
        l1c = [card(n, w1, False) for n in l1]
        l1_h = max(c["h"] for c in l1c)
        w2 = w1 - indent
        cols, col_h = [], 0.0
        for n in l1:
            kids = [card(c, w2, True) for c in n.get("children", [])]
            h = sum(k["h"] for k in kids) + c_gap * max(0, len(kids) - 1)
            cols.append(kids)
            col_h = max(col_h, h)
        total = rc["h"] + v_gap + l1_h + (c_top + col_h if col_h else 0.0)
        return total, {
            "pad": pad, "gap": gap, "v_gap": v_gap, "indent": indent, "c_gap": c_gap, "c_top": c_top,
            "root_w": root_w, "root": rc, "w1": w1, "l1": l1c, "l1_h": l1_h, "w2": w2, "cols": cols,
        }

    @staticmethod
    def _tree_body_h(d):
        """Height of a measured tree from its parts (both layouts), so a fill can be measured, not predicted."""
        def col_h(cols):
            return max([sum(k["h"] for k in kids) + d["c_gap"] * max(0, len(kids) - 1) for kids in cols] + [0.0])
        if "rows" in d:
            return d["root"]["h"] + sum(d["v_gap"] + r["l1_h"] + (d["c_top"] + col_h(r["cols"]) if col_h(r["cols"]) else 0.0)
                                        for r in d["rows"])
        ch = col_h(d["cols"])
        return d["root"]["h"] + d["v_gap"] + d["l1_h"] + (d["c_top"] + ch if ch else 0.0)

    def _grow_tree(self, detail, extra):
        """v0.9.11 fill=height: the free height goes to the gaps (root to level 2, level 2 to its children, between
        children), one amount per gap on the tallest path; cards keep their size, so nothing is stretched."""
        h0 = self._tree_body_h(detail)
        rows = detail["rows"] if "rows" in detail else [{"cols": detail["cols"]}]
        units = 0
        for r in rows:
            kmax = max([len(k) for k in r["cols"]] + [0])
            units += 1 + (1 + max(0, kmax - 1) if kmax else 0)
        per = extra / max(units, 1)
        for key in ("v_gap", "c_top", "c_gap"):
            detail[key] += per
        used = self._tree_body_h(detail) - h0
        if used > extra + 0.01:  # a shorter column took the c_gap growth too: scale back to the free height
            k = extra / used
            for key in ("v_gap", "c_top", "c_gap"):
                detail[key] -= per * (1 - k)
            used = self._tree_body_h(detail) - h0
        return detail, used

    def _measure_tree_wrapped(self, inner_w, rc, root_w, card, per, g):
        """wrap=on (v0.9.8): second-level nodes over the row limit go in two rows of up to `per` cards, each row centred under
        the root. A spine drops from the root's centre through a gap of row 1 to row 2's bus (see _draw_tree_wrapped)."""
        l1 = self.data["root"]["children"]
        lim = DIAGRAM_LIMITS["presentation" if self.presentation else "document"]
        for i, n in enumerate(l1):  # two stacked rows: on 16:9 a child keeps <= 2 children (3 scale the slide to ~73%)
            if len(n.get("children", [])) > lim["tree_l2_wrap_max"]:
                raise ValueError(f"diagram(tree).root.children[{i}].children: in two rows (wrap=on) a second-level node "
                                 f"takes at most {lim['tree_l2_wrap_max']} third-level nodes on this layout (found "
                                 f"{len(n['children'])}); use a wider cell so the tree fits one row, or fewer nodes")
        w1 = (inner_w - g["gap"] * (per - 1)) / per
        w2 = w1 - g["indent"]
        rows, total = [], rc["h"]
        # Row 1 takes `per` cards, except that an odd total puts the extra card in row 2 when that gives row 1 an even
        # count (9 -> 4 + 5): the spine to row 2 then drops through row 1's centre gap. Card width still follows `per`.
        split = per - 1 if per % 2 and len(l1) % 2 else per
        for chunk in (l1[:split], l1[split:]):
            cards = [card(n, w1, False) for n in chunk]
            l1_h = max(c["h"] for c in cards)
            cols, col_h = [], 0.0
            for n in chunk:
                kids = [card(c, w2, True) for c in n.get("children", [])]
                cols.append(kids)
                col_h = max(col_h, sum(k["h"] for k in kids) + g["c_gap"] * max(0, len(kids) - 1))
            rows.append({"l1": cards, "l1_h": l1_h, "cols": cols, "col_h": col_h})
            total += g["v_gap"] + l1_h + (g["c_top"] + col_h if col_h else 0.0)
        return total, dict(g, root_w=root_w, root=rc, w1=w1, w2=w2, rows=rows)

    def _draw_tree(self, canvas, x0, body_top, detail):
        if "rows" in detail:
            return self._draw_tree_wrapped(canvas, x0, body_top, detail)
        dp = self.dp
        inner_w = self._layout["inner_w"]
        pad = detail["pad"]

        def box(info, x, top, w, h, tone):
            node = info["node"]
            fill_c, stroke_c, sw = self._card_colors(node.get("accent", False), tone)
            if tone == "root" and not node.get("accent"):
                fill_c, stroke_c, sw = self.white, dp["ink"], 1.1
            _draw_box(canvas, x, top - h, w, h, fill_c, stroke_c, sw)
            _draw_stack(canvas, info["m"], x + pad, top - pad, 2.0)

        rc = detail["root"]
        rx = x0 + (inner_w - detail["root_w"]) / 2.0
        box(rc, rx, body_top, detail["root_w"], rc["h"], "root")
        y1 = body_top - rc["h"]
        bus_y = y1 - detail["v_gap"] / 2.0
        l1_top = y1 - detail["v_gap"]
        w1 = detail["w1"]
        centers = [x0 + i * (w1 + detail["gap"]) + w1 / 2.0 for i in range(len(detail["l1"]))]
        _draw_line(canvas, x0 + inner_w / 2.0, y1, x0 + inner_w / 2.0, bus_y, dp["muted"], 0.8)
        _draw_line(canvas, centers[0], bus_y, centers[-1], bus_y, dp["muted"], 0.8)
        for i, info in enumerate(detail["l1"]):
            acc = info["node"].get("accent", False)
            _draw_line(canvas, centers[i], bus_y, centers[i], l1_top, dp["accent"] if acc else dp["muted"], 0.8)
            lx = centers[i] - w1 / 2.0
            box(info, lx, l1_top, w1, detail["l1_h"], "default")
            kids = detail["cols"][i]
            if not kids:
                continue
            spine_x = lx + detail["indent"] / 2.0
            cy = l1_top - detail["l1_h"] - detail["c_top"]
            last_mid = cy
            for k in kids:
                box(k, lx + detail["indent"], cy, detail["w2"], k["h"], "muted")
                mid = cy - k["h"] / 2.0
                k_acc = k["node"].get("accent", False)
                _draw_line(canvas, spine_x, mid, lx + detail["indent"], mid, dp["accent"] if k_acc else dp["muted"], 0.8)
                last_mid = mid
                cy -= k["h"] + detail["c_gap"]
            _draw_line(canvas, spine_x, l1_top - detail["l1_h"], spine_x, last_mid, dp["muted"], 0.8)

    def _draw_tree_wrapped(self, canvas, x0, body_top, detail):
        dp = self.dp
        inner_w = self._layout["inner_w"]
        pad = detail["pad"]

        def box(info, x, top, w, h, tone):
            node = info["node"]
            fill_c, stroke_c, sw = self._card_colors(node.get("accent", False), tone)
            if tone == "root" and not node.get("accent"):
                fill_c, stroke_c, sw = self.white, dp["ink"], 1.1
            _draw_box(canvas, x, top - h, w, h, fill_c, stroke_c, sw)
            _draw_stack(canvas, info["m"], x + pad, top - pad, 2.0)

        rc = detail["root"]
        box(rc, x0 + (inner_w - detail["root_w"]) / 2.0, body_top, detail["root_w"], rc["h"], "root")
        y = body_top - rc["h"]
        cx = x0 + inner_w / 2.0
        _draw_line(canvas, cx, y, cx, y - detail["v_gap"] / 2.0, dp["muted"], 0.8)
        w1, slot = detail["w1"], detail["w1"] + detail["gap"]
        # The spine drops from the root's centre to row 2 through a gap of row 1: the centre gap when row 1 has an even
        # count (symmetric; an odd total is split so that it does). With an odd count (6 = 3 + 3, 10 = 5 + 5) the centre
        # card is in the way, so it steps half a slot left along row 1's bus to the nearest gap. Each row is centred and its bus runs from its first to its last card centre.
        spine = cx if len(detail["rows"][0]["l1"]) % 2 == 0 else cx - slot / 2.0
        prev_bus = None
        for row in detail["rows"]:
            bus_y, l1_top = y - detail["v_gap"] / 2.0, y - detail["v_gap"]
            n = len(row["l1"])
            left = x0 + (inner_w - (n * w1 + (n - 1) * detail["gap"])) / 2.0
            centers = [left + i * slot + w1 / 2.0 for i in range(n)]
            _draw_line(canvas, centers[0], bus_y, centers[-1], bus_y, dp["muted"], 0.8)
            if prev_bus is not None:
                _draw_line(canvas, spine, prev_bus, spine, bus_y, dp["muted"], 0.8)
            prev_bus = bus_y
            for i, info in enumerate(row["l1"]):
                acc = info["node"].get("accent", False)
                _draw_line(canvas, centers[i], bus_y, centers[i], l1_top, dp["accent"] if acc else dp["muted"], 0.8)
                lx = centers[i] - w1 / 2.0
                box(info, lx, l1_top, w1, row["l1_h"], "default")
                kids = row["cols"][i]
                if not kids:
                    continue
                spine_x = lx + detail["indent"] / 2.0
                cy = l1_top - row["l1_h"] - detail["c_top"]
                last_mid = cy
                for k in kids:
                    box(k, lx + detail["indent"], cy, detail["w2"], k["h"], "muted")
                    mid = cy - k["h"] / 2.0
                    k_acc = k["node"].get("accent", False)
                    _draw_line(canvas, spine_x, mid, lx + detail["indent"], mid, dp["accent"] if k_acc else dp["muted"], 0.8)
                    last_mid = mid
                    cy -= k["h"] + detail["c_gap"]
                _draw_line(canvas, spine_x, l1_top - row["l1_h"], spine_x, last_mid, dp["muted"], 0.8)
            y = l1_top - row["l1_h"] - (detail["c_top"] + row["col_h"] if row["col_h"] else 0.0)

    # ── Variants 11–12: funnel / pyramid (shared band stack) ────────────────

    def _measure_bands(self, inner_w, variant):
        S, xs = self._S, self.xs
        levels = self.data["levels"]
        n = len(levels)
        has_body = any(lv.get("body") for lv in levels)
        ann_gap = 16.0 * S
        shape_w = inner_w * (0.54 if has_body else 0.70)
        ann_w = inner_w - shape_w - ann_gap
        if variant == "funnel":
            w_top, w_bot = shape_w, shape_w * 0.40
        else:
            w_top, w_bot = shape_w * 0.30, shape_w
        pad_x, pad_y, band_gap = 8.0 * S, 6.0 * S, 3.0 * S
        max_text = xs["c_title"].leading * 2 + 1.5 + xs["c_value"].leading + 0.5

        def wf(f):
            return w_top + (w_bot - w_top) * f

        bands, band_h = [], 24.0 * S
        for i, lv in enumerate(levels):
            tw = min(wf(i / n), wf((i + 1) / n)) - 2 * pad_x
            if tw < 24.0 * S:
                raise ValueError(f"diagram({variant}).levels[{i}]: band too narrow for its text in its {inner_w:.0f}pt drawing width; use a wider cell (the top band is 30% of the shape at any level count)")
            acc = lv.get("accent", False)
            parts = [_para(lv["title"], xs["c_title_acc"] if acc else xs["c_title"])]
            if lv.get("value"):
                parts.append(_para(lv["value"], xs["c_value"]))
            m, h = _wrap_stack(parts, tw, 1.5)
            if h > max_text:
                raise FitOverflow(
                    f"diagram({variant}).levels[{i}]: title/value wraps past 2 lines inside its band; shorten it", h, max_text)
            ap, ah = None, 0.0
            if lv.get("body"):
                ap = _para(lv["body"], xs["body"])
                ah = _wrap_h(ap, ann_w)
            band_h = max(band_h, h + 2 * pad_y, ah + 2.0)
            bands.append({"lv": lv, "m": m, "h": h, "tw": tw, "ap": ap, "ah": ah})
        total = n * band_h + (n - 1) * band_gap
        return total, {
            "has_body": has_body, "ann_gap": ann_gap, "ann_w": ann_w, "shape_w": shape_w,
            "w_top": w_top, "w_bot": w_bot, "band_gap": band_gap, "band_h": band_h, "bands": bands,
            "total_h": total,
        }

    def _measure_funnel(self, inner_w):
        return self._measure_bands(inner_w, "funnel")

    def _measure_pyramid(self, inner_w):
        return self._measure_bands(inner_w, "pyramid")

    def _draw_bands(self, canvas, x0, body_top, detail):
        dp = self.dp
        inner_w = self._layout["inner_w"]
        bh, g = detail["band_h"], detail["band_gap"]
        n = len(detail["bands"])
        total = n * bh + (n - 1) * g
        shape_w = detail["shape_w"]
        left = x0 if detail["has_body"] else x0 + (inner_w - shape_w) / 2.0
        cx = left + shape_w / 2.0
        ann_x = x0 + shape_w + detail["ann_gap"]

        def wf(off):
            return detail["w_top"] + (detail["w_bot"] - detail["w_top"]) * (off / total)

        for i, b in enumerate(detail["bands"]):
            top_off = i * (bh + g)
            wt, wb = wf(top_off), wf(top_off + bh)
            yt = body_top - top_off
            yb = yt - bh
            fill_c, stroke_c, sw = self._card_colors(b["lv"].get("accent", False))
            _draw_polygon(canvas, [(cx - wt / 2, yt), (cx + wt / 2, yt), (cx + wb / 2, yb), (cx - wb / 2, yb)], fill_c, stroke_c, sw)
            for p, _h in b["m"]:
                p.wrap(b["tw"], 10000)
            _draw_stack(canvas, b["m"], cx - b["tw"] / 2.0, yb + (bh + b["h"]) / 2.0, 1.5)
            if b["ap"]:
                mid = yb + bh / 2.0
                edge = cx + (wt + wb) / 4.0
                _draw_line(canvas, edge + 3.0, mid, ann_x - 4.0, mid, dp["rule"], 0.5)
                _wrap_h(b["ap"], detail["ann_w"])
                b["ap"].drawOn(canvas, ann_x, mid - b["ah"] / 2.0)

    def _draw_funnel(self, canvas, x0, body_top, detail):
        self._draw_bands(canvas, x0, body_top, detail)

    def _draw_pyramid(self, canvas, x0, body_top, detail):
        self._draw_bands(canvas, x0, body_top, detail)

    # ── Variant 13: venn ────────────────────────────────────────────────────

    def _measure_venn(self, inner_w, r=None):
        S, xs = self._S, self.xs
        sets = self.data["sets"]
        n = len(sets)
        d_fac = 1.2 if n == 2 else 1.0
        hf = 2.0 if n == 2 else 2.0 + d_fac * math.sqrt(3) / 2.0
        has_legend = any(st.get("body") for st in sets)
        # 16:9 is short and wide: the legend sits in a right-hand column instead of below.
        side = self.presentation and has_legend
        shape_w = inner_w * 0.58 if side else inner_w
        r_max = shape_w * 0.92 / (2.0 + d_fac)
        if r is None:
            r = min(r_max, (52.0 if side else 64.0) * S)
        tw = r * (0.78 if n == 2 else 0.7)
        titles = []
        for i, st in enumerate(sets):
            p = _para(st["title"], xs["c_title_acc"] if st.get("accent") else xs["c_title"])
            h = _wrap_h(p, tw)
            if h > r * 0.55:
                raise FitOverflow(f"diagram(venn).sets[{i}].title: text overflows its circle; shorten it", h, r * 0.55)
            titles.append((p, h))
        center = None
        if self.data.get("center_label"):
            cw = r * (0.62 if n == 2 else 0.6)
            cp = _para(self.data["center_label"], xs["c_center"])
            chh = _wrap_h(cp, cw)
            if chh > r * (0.5 if n == 2 else 0.4):
                raise FitOverflow("diagram(venn).center_label: text overflows the overlap area; shorten it",
                                  chh, r * (0.5 if n == 2 else 0.4))
            center = (cp, chh, cw)
        legend, legend_h, legend_gap = [], 0.0, 12.0 * S
        side_gap = 20.0 * S
        lw = inner_w - shape_w - side_gap if side else (inner_w - 12.0 * S * (n - 1)) / n
        if has_legend:
            for st in sets:
                acc = st.get("accent", False)
                parts = [_para(st["title"], xs["title_sm_acc"] if acc else xs["title_sm"])]
                if st.get("body"):
                    parts.append(_para(st["body"], xs["body"]))
                m, h = _wrap_stack(parts, lw, 2.0)
                legend.append((m, h))
                legend_h = legend_h + h + (legend_gap if legend_h else 0.0) if side else max(legend_h, h)
        if side:
            total = max(hf * r, legend_h)
        else:
            total = hf * r + (legend_gap + legend_h if legend else 0.0)
        return total, {
            "r": r, "r_max": r_max, "hf": hf, "d": d_fac * r, "tw": tw, "titles": titles, "center": center,
            "legend": legend, "legend_gap": legend_gap, "legend_h": legend_h, "lw": lw, "side": side,
            "shape_w": shape_w, "side_gap": side_gap, "total_h": total,
        }

    def _draw_venn(self, canvas, x0, body_top, detail):
        dp, S = self.dp, self._S
        inner_w = self._layout["inner_w"]
        sets = self.data["sets"]
        r, d = detail["r"], detail["d"]
        cx = x0 + detail["shape_w"] / 2.0
        shape_h = detail["hf"] * r
        yt = body_top - r - (max(0.0, detail["total_h"] - shape_h) / 2.0 if detail["side"] else 0.0)
        if len(sets) == 2:
            centers = [(cx - d / 2.0, yt), (cx + d / 2.0, yt)]
            label_pts = [(cx - d / 2.0 - r * 0.42, yt), (cx + d / 2.0 + r * 0.42, yt)]
            mid = (cx, yt)
        else:
            h = d * math.sqrt(3) / 2.0
            centers = [(cx - d / 2.0, yt), (cx + d / 2.0, yt), (cx, yt - h)]
            gx, gy = cx, yt - h / 3.0
            label_pts = []
            for px, py in centers:
                ux, uy = px - gx, py - gy
                L = math.hypot(ux, uy)
                label_pts.append((px + ux / L * r * 0.48, py + uy / L * r * 0.48))
            mid = (gx, gy)
        for st, (px, py) in zip(sets, centers):
            acc = st.get("accent", False)
            canvas.saveState()
            canvas.setFillColor(_hex(dp["accent_tint"] if acc else dp["paper_2"]))
            canvas.setFillAlpha(0.85 if acc else 0.55)
            canvas.circle(px, py, r, stroke=0, fill=1)
            canvas.restoreState()
        for st, (px, py) in zip(sets, centers):
            acc = st.get("accent", False)
            canvas.saveState()
            canvas.setStrokeColor(_hex(dp["accent"] if acc else dp["ink"]))
            canvas.setLineWidth(1.2 if acc else 0.8)
            canvas.circle(px, py, r, stroke=1, fill=0)
            canvas.restoreState()
        tw = detail["tw"]
        for (p, h), (lx, ly) in zip(detail["titles"], label_pts):
            p.wrap(tw, 10000)
            p.drawOn(canvas, lx - tw / 2.0, ly - h / 2.0)
        if detail["center"]:
            cp, chh, cw = detail["center"]
            cp.wrap(cw, 10000)
            cp.drawOn(canvas, mid[0] - cw / 2.0, mid[1] - chh / 2.0)
        if detail["legend"] and detail["side"]:
            lx = x0 + detail["shape_w"] + detail["side_gap"]
            top = body_top - max(0.0, detail["total_h"] - detail["legend_h"]) / 2.0
            for j, (m, h) in enumerate(detail["legend"]):
                if j:
                    _draw_line(canvas, lx, top + detail["legend_gap"] / 2.0, lx + detail["lw"], top + detail["legend_gap"] / 2.0, dp["rule"], 0.5)
                _draw_stack(canvas, m, lx, top, 2.0)
                top -= h + detail["legend_gap"]
        elif detail["legend"]:
            top = body_top - detail["hf"] * r - detail["legend_gap"]
            for j, (m, h) in enumerate(detail["legend"]):
                _draw_stack(canvas, m, x0 + j * (detail["lw"] + 12.0 * S), top, 2.0)

    # ── Render ──────────────────────────────────────────────────────────────

    def draw(self):
        c = self.canv
        lo = self._layout
        c.saveState()
        if self.fit_note:  # v0.9.11: reported once, as drawn
            import sys
            print(self.fit_note + self.fit_why, file=sys.stderr)
        if self.draw_scale != 1.0:  # v0.9.11 height fit: laid out wider, drawn at draw_scale
            c.scale(self.draw_scale, self.draw_scale)

        box_y = lo["cap_h"] + lo["cap_gap"] if lo["cap_p"] else 0.0
        dp = self.dp
        _LOOK.update({
            "radius": 6.0 if self.presentation else 4.0,
            "stroke_map": {dp["ink"].upper(): _blend(dp["ink"], self.white, 0.62)},
            "fill_map": {dp["paper_2"].upper(): _blend(dp["paper_2"], self.white, 0.45)},
            "accent": dp["accent"], "accent_tint": dp["accent_tint"],
            "arrow_scale": 1.45 if self.presentation else 1.0,
            "shadow": _blend(dp["rule"], self.white, 0.35) if self.data.get("shadow") else None,
            "white": self.white,
        })
        if not self.bare:
            _draw_box(c, 0, box_y, lo["width"], lo["box_h"], _blend(dp["paper"], self.white, 0.35),
                      _blend(dp["rule"], self.white, 0.45), 0.6, radius=8.0 if self.presentation else 6.0)

        eyebrow_y = box_y + lo["box_h"] - lo["pad_top"] - lo["eyebrow_h"]
        lo["eyebrow_p"].drawOn(c, lo["pad_x"], eyebrow_y)

        body_top = eyebrow_y - lo["eyebrow_gap"] - lo["body_shift"]
        variant = self.data["variant"]
        if variant == "steps":
            self._draw_steps(c, lo["pad_x"], body_top, lo["detail"])
        elif variant == "boundary":
            self._draw_boundary(c, lo["pad_x"], body_top, lo["detail"])
        elif variant == "pipeline":
            self._draw_pipeline(c, lo["pad_x"], body_top, lo["detail"])
        elif variant == "layers":
            self._draw_layers(c, lo["pad_x"], body_top, lo["detail"])
        elif variant == "cycle":
            self._draw_cycle(c, lo["pad_x"], body_top, lo["detail"])
        elif variant in EXTENDED_DIAGRAM_VARIANTS:
            getattr(self, f"_draw_{variant}")(c, lo["pad_x"], body_top, lo["detail"])
        if lo["ev"]:
            self._draw_evidence(c, lo["pad_x"], box_y + lo["pad_bot"] + lo["ev_h"], lo["ev"])

        if lo["cap_p"]:
            lo["cap_p"].drawOn(c, 0, 0)

        _LOOK.update({"radius": 0.0, "stroke_map": {}, "fill_map": {}, "shadow": None,
                      "accent": None, "accent_tint": None, "arrow_scale": 1.0})
        c.restoreState()

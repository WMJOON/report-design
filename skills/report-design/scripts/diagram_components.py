#!/usr/bin/env python3
"""Vector editorial diagram components styled after cathrynlavery/diagram-design."""
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Flowable, Paragraph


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


def validate_diagram(data, layout_name, path):
    """Validate diagram component schema, editorial density, and accent budget."""
    limits = DIAGRAM_LIMITS[layout_name]
    variant = data.get("variant")
    if variant not in DIAGRAM_VARIANTS:
        raise ValueError(
            f"{path}.variant: unsupported variant '{variant}'; expected one of {', '.join(sorted(DIAGRAM_VARIANTS))}"
        )

    _require_str(data, "eyebrow", limits["eyebrow"], path, required=True)
    _require_str(data, "title", limits["title"], path, required=False)
    _require_str(data, "caption", limits["caption"], path, required=False)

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


def _diagram_styles(dp, presentation):
    scale = 1.35 if presentation else 1.0

    def ps(name, font, size, leading, color, align=TA_LEFT):
        return ParagraphStyle(
            name,
            fontName=font,
            fontSize=size * scale,
            leading=leading * scale,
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
        "zone_title": ps("dg_ztitle", "DS-Bold", 8.2, 11.0, dp["ink"]),
        "zone_title_accent": ps("dg_ztitle_acc", "DS-Bold", 8.2, 11.0, dp["accent"]),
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


def _para(text, style):
    return Paragraph(_safe_text(text), style)


def _draw_arrow(canvas, x1, y1, x2, y2, color_hex, head_len=4.6, head_w=2.6, line_width=0.9):
    """Draw a crisp orthogonal vector arrow with a solid triangular head."""
    canvas.saveState()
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


def _draw_box(canvas, x, y, w, h, fill_hex, stroke_hex, stroke_width=0.75):
    canvas.saveState()
    canvas.setFillColor(_hex(fill_hex))
    canvas.setStrokeColor(_hex(stroke_hex))
    canvas.setLineWidth(stroke_width)
    canvas.rect(x, y, w, h, stroke=1, fill=1)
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


class DiagramFlowable(Flowable):
    """Self-measuring vector editorial diagram flowable for ReportLab."""

    def __init__(self, data, tokens, presentation=False, target_height=None):
        super().__init__()
        self.data = data
        self.tokens = tokens
        self.dp = tokens["diagram_palette"]
        self.white = tokens["color"]["white"]
        self.presentation = presentation
        self.target_height = target_height
        self.styles = _diagram_styles(self.dp, presentation)
        self.width = 0
        self.height = 0
        self._layout = {}

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        pad_x = 12.0 if not self.presentation else 20.0
        pad_top = 10.0 if not self.presentation else 16.0
        pad_bot = 11.0 if not self.presentation else 18.0
        inner_w = avail_width - 2 * pad_x

        eyebrow_p = _para(self.data["eyebrow"], self.styles["eyebrow"])
        _, eyebrow_h = eyebrow_p.wrap(inner_w, avail_height)
        eyebrow_gap = 8.0 if not self.presentation else 14.0

        variant = self.data["variant"]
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
        else:
            raise ValueError(f"Unsupported diagram variant: {variant}")

        cap_p = None
        cap_h = 0.0
        cap_gap = 5.0
        if self.data.get("caption"):
            cap_p = _para(self.data["caption"], self.styles["caption"])
            _, cap_h = cap_p.wrap(avail_width, avail_height)

        box_h = pad_top + eyebrow_h + eyebrow_gap + body_h + pad_bot
        natural_total = box_h + (cap_gap + cap_h if cap_p else 0.0)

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
            body_h += extra
            box_h += extra

        self.height = box_h + (cap_gap + cap_h if cap_p else 0.0)
        self._layout = {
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
        arrow_gap = (16.0 if connect else 8.0) * (1.35 if self.presentation else 1.0)
        card_w = (inner_w - arrow_gap * (n - 1)) / n
        c_pad_x = 9.0 if not self.presentation else 13.0
        c_pad_y = 8.5 if not self.presentation else 13.0
        text_w = card_w - 2 * c_pad_x
        line_gap = 3.0 if not self.presentation else 4.5

        measured_nodes = []
        max_card_h = 0.0
        for node in nodes:
            is_accent = node.get("accent", False)
            top_parts = []
            if node.get("eyebrow"):
                st = self.styles["node_eyebrow_accent"] if is_accent else self.styles["node_eyebrow"]
                top_parts.append(_para(node["eyebrow"], st))
            top_parts.append(_para(node["title"], self.styles["node_title"]))
            if node.get("body"):
                top_parts.append(_para(node["body"], self.styles["node_body"]))
            top_m, top_h = _wrap_stack(top_parts, text_w, line_gap)

            pills_m = []
            pills_h = 0.0
            if node.get("items"):
                pill_pad_x = 5.5
                pill_pad_y = 3.5
                pill_gap = 4.0
                for idx, item in enumerate(node["items"]):
                    p = _para(item, self.styles["pill"])
                    _, ph = p.wrap(text_w - 2 * pill_pad_x, 10000)
                    box_ph = ph + 2 * pill_pad_y
                    pills_m.append((p, ph, box_ph, pill_pad_x, pill_pad_y))
                    pills_h += box_ph + (pill_gap if idx else 0.0)

            bot_parts = []
            if node.get("footer"):
                st = self.styles["node_footer_accent"] if is_accent else self.styles["node_footer"]
                bot_parts.append(_para(node["footer"], st))
            if node.get("caption"):
                bot_parts.append(_para(node["caption"], self.styles["node_caption"]))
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
        arrow_gap = (18.0 if connect else 10.0) * (1.35 if self.presentation else 1.0)
        weights = [z.get("width", 1) for z in zones]
        usable_w = inner_w - arrow_gap * (n - 1)
        zone_ws = [usable_w * w / sum(weights) for w in weights]

        z_pad_x = 9.0 if not self.presentation else 13.0
        z_pad_y = 9.0 if not self.presentation else 13.0
        sub_pad_x = 7.5 if not self.presentation else 10.0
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
        arrow_gap = (11.0 if n >= 6 else 14.0) * (1.35 if self.presentation else 1.0)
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

    # ── Render ──────────────────────────────────────────────────────────────

    def draw(self):
        c = self.canv
        lo = self._layout
        c.saveState()

        box_y = lo["cap_h"] + lo["cap_gap"] if lo["cap_p"] else 0.0
        _draw_box(c, 0, box_y, self.width, lo["box_h"], self.dp["paper"], self.dp["rule"], 0.7)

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

        if lo["cap_p"]:
            lo["cap_p"].drawOn(c, 0, 0)

        c.restoreState()

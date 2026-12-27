#!/usr/bin/env python3
"""Survey-report charts (v0.12.0): flow, dotgrid, share, upset, and the evidence strip of every extended native chart.

Mixed into diagram_components.DiagramFlowable. Same contract as the other native variants: validated dict -> measure -> draw,
theme colours and the layout text ladder only. Numbers that must add up are checked, never silently adjusted.
"""
import math
import re

from reportlab.pdfbase import pdfmetrics

import diagram_components as dc  # helpers are read at call time (this module is imported by diagram_components)

SURVEY_VARIANTS = {"flow", "dotgrid", "share", "upset"}
SURVEY_KV = {
    "flow": {"unit", "total"},
    "dotgrid": {"unit", "per", "shape"},
    "share": {"unit"},
    "upset": {"unit", "sets", "totals", "other"},
}
SURVEY_FIELDS = {
    "flow": ({"sources", "stages", "decimals"}, {"unit", "total"}),
    "dotgrid": ({"items", "decimals"}, {"unit", "per", "shape"}),
    "share": ({"items", "decimals"}, {"unit"}),
    "upset": ({"sets", "items", "decimals"}, {"unit", "totals", "other"}),
}
SURVEY_LIMITS = {
    "document": {"flow_sources_max": 6, "flow_stages_max": 4, "flow_drops_max": 4, "flow_label": 18,
                 "parts_max": 5, "part_label": 16, "dots_max": 3000,
                 "upset_sets_max": 6, "upset_rows_max": 10, "upset_label": 16},
    "presentation": {"flow_sources_max": 5, "flow_stages_max": 4, "flow_drops_max": 3, "flow_label": 14,
                     "parts_max": 5, "part_label": 14, "dots_max": 3000,
                     "upset_sets_max": 5, "upset_rows_max": 8, "upset_label": 14},
}

EVIDENCE_KEYS = ("basis", "asof", "source", "check", "note")
EVIDENCE_LABELS = {"basis": "모수", "asof": "시점", "source": "출처", "check": "확인", "note": "주의"}
EVIDENCE_WEIGHTS = {"basis": 3.0, "asof": 2.2, "source": 3.2, "check": 1.6}
EVIDENCE_LIMITS = {"basis": 80, "asof": 40, "source": 400, "note": 200}
# value -> (printed label, filled marker = the author saw the primary data or text)
CHECKS = {"direct": ("직접 집계", True), "original": ("원문 확인", True),
          "reported": ("보도로 확인", False), "unverified": ("미확인", False)}
_CHECK_ALIAS = {label: key for key, (label, _) in CHECKS.items()}
_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")


# ── parse ────────────────────────────────────────────────────────────────────

def parse_survey(variant, data, items, path):
    """items: (indent, parts, accent) rows of parse_extended_diagram."""
    dec = 0

    def num(text, where):
        nonlocal dec
        v, d = dc._chart_number(text, where)
        dec = max(dec, d)
        return v

    if variant == "flow":
        data["sources"], data["stages"] = [], []
        for i, (_, parts, acc) in enumerate(items):
            p = f"{path}.items[{i}]"
            kind = parts[0].lower()
            if kind not in {"source", "stage", "drop"} or not 3 <= len(parts) <= (4 if kind == "source" else 3):
                raise ValueError(f"{p}: write 'source | 이름 | 값 [| 다음 단계로 간 값]', 'stage | 이름 | 값' or 'drop | 이름 | 값'")
            node = {"label": parts[1], "value": num(parts[2], p)}
            if acc:
                node["accent"] = True
            if kind == "source":
                if data["stages"]:
                    raise ValueError(f"{p}: every source comes before the first stage")
                if len(parts) == 4:
                    node["kept"] = num(parts[3], p)
                data["sources"].append(node)
            elif kind == "stage":
                data["stages"].append(dict(node, drops=[]))
            else:
                if not data["stages"]:
                    raise ValueError(f"{p}: a drop follows the stage it was removed before")
                if acc:
                    raise ValueError(f"{p}: mark a stage with *, not a drop")
                data["stages"][-1]["drops"].append(node)
    else:
        rows = []
        for i, (_, parts, acc) in enumerate(items):
            p = f"{path}.items[{i}]"
            if len(parts) != 2:
                raise ValueError(f"{p}: write '- 이름 | 값'")
            rows.append(dict({"accent": True} if acc else {}, label=parts[0], value=num(parts[1], p)))
        data["items"] = rows
        if variant == "upset":
            for r in rows:
                r["members"] = [m.strip() for m in r["label"].split(" + ")]
            if "totals" in data:
                data["totals"] = [num(t, f"{path}.totals[{j}]") for j, t in enumerate(data["totals"].split("|"))]
            if "other" in data:
                parts = [s.strip() for s in data["other"].split("|")]
                if len(parts) != 2:
                    raise ValueError(f"{path}.other: write '이름 | 값'")
                data["other"] = {"label": parts[0], "value": num(parts[1], f"{path}.other")}
        if "per" in data:
            data["per"] = num(data["per"], f"{path}.per")
    data["decimals"] = min(dec, 3)


# ── validate ─────────────────────────────────────────────────────────────────

def _same(a, b):
    return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))


def _positive(node, path):
    if node["value"] <= 0:
        raise ValueError(f"{path}: the value must be above 0")


def validate_survey(data, L, path):
    v = data["variant"]
    dc._require_str(data, "unit", L["chart_unit"], path, required=False)
    if v == "flow":
        src, stages = data["sources"], data["stages"]
        dc._ext_count(src, 1, L["flow_sources_max"], f"{path}.sources", "sources")
        dc._ext_count(stages, 1, L["flow_stages_max"], f"{path}.stages", "stages")
        dc._check_accent_budget(src + stages, f"{path}.stages")
        dc._require_str(data, "total", L["flow_label"], path, required=False)
        for n in src + stages + [d for s in stages for d in s["drops"]]:
            dc._require_str(n, "label", L["flow_label"], path)
            _positive(n, f"{path} '{n['label']}'")
        prev, name = sum(s["value"] for s in src), "the sources"
        for s in stages:
            dc._ext_count(s["drops"], 0, L["flow_drops_max"], f"{path} '{s['label']}'.drops", "drops")
            lost = sum(d["value"] for d in s["drops"])
            if not _same(prev, s["value"] + lost):
                raise ValueError(f"{path}: '{s['label']}' does not add up: {name} {prev:,.10g} - drops {lost:,.10g} = "
                                 f"{prev - lost:,.10g}, but the stage says {s['value']:,.10g}")
            prev, name = s["value"], f"'{s['label']}'"
        kept = [s for s in src if "kept" in s]
        if kept:
            if len(kept) != len(src):
                raise ValueError(f"{path}.sources: give the 4th value (kept in the first stage) for every source or for none")
            for s in src:
                if not 0 <= s["kept"] <= s["value"]:
                    raise ValueError(f"{path} '{s['label']}': kept {s['kept']:,.10g} must be between 0 and {s['value']:,.10g}")
            if not _same(sum(s["kept"] for s in src), stages[0]["value"]):
                raise ValueError(f"{path}.sources: kept values add up to {sum(s['kept'] for s in src):,.10g}, "
                                 f"but '{stages[0]['label']}' is {stages[0]['value']:,.10g}")
        return
    rows = data["items"]
    if v == "upset":
        sets = data["sets"]
        dc._ext_count(sets, 2, L["upset_sets_max"], f"{path}.sets", "sets")
        dc._ext_strlist(sets, L["upset_label"], f"{path}.sets")
        if len(set(sets)) != len(sets):
            raise ValueError(f"{path}.sets: names must differ")
        dc._ext_count(rows, 2, L["upset_rows_max"], f"{path}.items", "combinations")
        dc._check_accent_budget(rows, f"{path}.items")
        seen = set()
        for i, r in enumerate(rows):
            _positive(r, f"{path}.items[{i}]")
            bad = [m for m in r["members"] if m not in sets]
            if bad:
                raise ValueError(f"{path}.items[{i}]: '{bad[0]}' is not in sets: (join names with ' + '; use 'other: 이름 | 값' "
                                 f"for the rest)")
            key = frozenset(r["members"])
            if key in seen or len(key) != len(r["members"]):
                raise ValueError(f"{path}.items[{i}]: '{r['label']}' repeats a combination or a name")
            seen.add(key)
        other = data.get("other")
        if other:
            dc._require_str(other, "label", L["upset_label"], f"{path}.other")
            _positive(other, f"{path}.other")
        if "totals" in data:
            if len(data["totals"]) != len(sets):
                raise ValueError(f"{path}.totals: expected {len(sets)} numbers, one per set")
            for name, t in zip(sets, data["totals"]):
                got = sum(r["value"] for r in rows if name in r["members"])
                top = got + (other["value"] if other else 0)
                if t < got - 1e-6 or t > top + 1e-6:
                    raise ValueError(f"{path}.totals: '{name}' {t:,.10g} does not match its combinations "
                                     f"({got:,.10g}{f' to {top:,.10g} with other' if other else ''})")
        return
    dc._ext_count(rows, 2, L["parts_max"], f"{path}.items", "parts")
    dc._check_accent_budget(rows, f"{path}.items", max_accents=1)
    for i, r in enumerate(rows):
        dc._require_str(r, "label", L["part_label"], f"{path}.items[{i}]")
        _positive(r, f"{path}.items[{i}]")
    if v == "dotgrid":
        if data.get("shape", "grid") not in {"grid", "ring"}:
            raise ValueError(f"{path}.shape: '{data['shape']}' is not supported; use grid or ring")
        per = data.get("per", 1.0)
        if per <= 0:
            raise ValueError(f"{path}.per: must be above 0")
        for i, r in enumerate(rows):
            if not _same(r["value"] / per, round(r["value"] / per)) and "per" not in data:
                raise ValueError(f"{path}.items[{i}]: one dot is one item, so write whole numbers (or set 'per:')")
            if dot_count(r["value"], per) < 1:
                raise ValueError(f"{path}.items[{i}]: '{r['label']}' is less than half a dot at per: {per:g}; use a smaller per:")
        n = sum(dot_count(r["value"], per) for r in rows)
        if not 10 <= n <= L["dots_max"]:
            raise ValueError(f"{path}: {n:,} dots; use 10 to {L['dots_max']:,} (set 'per: 10' so that one dot is 10 items)")


def dot_count(value, per):
    return int(math.floor(value / per + 0.5))


def validate_evidence(data, path):
    for key, limit in EVIDENCE_LIMITS.items():
        dc._require_str(data, key, limit, path, required=False)
    if "check" in data:
        key = _CHECK_ALIAS.get(data["check"], data["check"])
        if key not in CHECKS:
            raise ValueError(f"{path}.check: '{data['check']}' is not supported; use {', '.join(CHECKS)}")
        if "source" not in data:
            raise ValueError(f"{path}.check: say what was checked in 'source:'")


# ── ring layout ──────────────────────────────────────────────────────────────

def ring_points(n, r_out, hole=0.48):
    """n points on concentric rings with near-equal spacing, sorted clockwise from the top; returns (points, spacing)."""
    lo, hi = 0.0, r_out
    for _ in range(50):  # the largest spacing whose rings still hold n points
        p = (lo + hi) / 2.0
        if sum(_ring_caps(r_out, hole, p)) >= n:
            lo = p
        else:
            hi = p
    p = lo
    caps = _ring_caps(r_out, hole, p)
    raw = [c * n / sum(caps) for c in caps]
    cnt = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: cnt[i] - raw[i])[:n - sum(cnt)]:
        cnt[i] += 1
    pts = []
    for i, c in enumerate(cnt):
        r = r_out - i * p
        pts += [((k + 0.5) / c, i, r) for k in range(c)]
    pts.sort()
    return [(r * math.sin(2 * math.pi * t), r * math.cos(2 * math.pi * t)) for t, _, r in pts], p


def _ring_caps(r_out, hole, p):
    out, r = [], r_out
    while r >= r_out * hole and r > p / 2.0:
        out.append(int(2 * math.pi * r / p))
        r -= p
    return out


# ── measure / draw ───────────────────────────────────────────────────────────

class SurveyChartMixin:

    # evidence strip ----------------------------------------------------------

    def _measure_evidence(self, inner_w):
        """(height, detail) of the 모수 / 시점 / 출처 / 확인 row and the 주의 line; (0, None) without those keys."""
        d, xs, S = self.data, self.xs, self._S
        if not any(k in d for k in EVIDENCE_KEYS):
            return 0.0, None
        keys = [k for k in EVIDENCE_KEYS[:-1] if k in d]
        gap, col_gap = 6.0 * S, 10.0 * S
        # one row; two cells a row when the check cell would be too narrow for its longest label (a column of --layout academic)
        def widths(row):
            room = inner_w - col_gap * (len(row) - 1)
            return [room * EVIDENCE_WEIGHTS[k] / sum(EVIDENCE_WEIGHTS[j] for j in row) for k in row]

        rows = [keys] if keys else []
        if len(keys) > 2 and min(widths(keys)) < 7.0 * xs["body_sm"].fontSize:
            rows = [keys[i:i + 2] for i in range(0, len(keys), 2)]
        cells, row_h = [], 0.0
        for row in rows:
            y, h, x = row_h + (4.0 * S if row_h else 0.0), 0.0, 0.0
            cols = widths(row) if len(rows) == 1 else [(inner_w - col_gap) / 2.0] * len(row)
            for k, w in zip(row, cols):
                head = dc._para(EVIDENCE_LABELS[k], xs["axis"])
                mark, indent, text = None, 0.0, d[k]
                if k == "check":
                    text, mark = CHECKS[_CHECK_ALIAS.get(text, text)]
                    indent = xs["body_sm"].fontSize * 1.15
                val = dc.Paragraph(self._linked(text), xs["body_sm"])
                hh, vh = dc._wrap_h(head, w), dc._wrap_h(val, w - indent)
                cells.append({"head": head, "hh": hh, "val": val, "vh": vh, "x": x, "y": y, "indent": indent, "mark": mark})
                h = max(h, hh + 1.5 * S + vh)
                x += w + col_gap
            row_h = y + h
        note, note_h, note_x = None, 0.0, 0.0
        if "note" in d:
            nh = dc._para(EVIDENCE_LABELS["note"], xs["axis"])
            note_x = pdfmetrics.stringWidth(EVIDENCE_LABELS["note"], xs["axis"].fontName, xs["axis"].fontSize) + 6.0 * S
            dc._wrap_h(nh, note_x)
            np = dc.Paragraph(self._linked(d["note"]), xs["body_sm"])
            note_h = dc._wrap_h(np, inner_w - note_x)
            note = (nh, np)
        mid = 4.0 * S if cells and note else 0.0
        return 2 * gap + row_h + mid + note_h, {"cells": cells, "row_h": row_h, "note": note, "note_h": note_h,
                                                "note_x": note_x, "gap": gap, "mid": mid, "inner_w": inner_w}

    def _linked(self, text):
        """Escaped text; [이름](https://…) becomes a clickable name."""
        out, pos = [], 0
        for m in _LINK.finditer(text):
            url = dc.escape(m.group(2), {'"': "&quot;"})
            out += [dc._safe_text(text[pos:m.start()]),
                    f'<link href="{url}"><u>{dc._safe_text(m.group(1))}</u></link>']
            pos = m.end()
        return "".join(out) + dc._safe_text(text[pos:])

    def _draw_evidence(self, canvas, x0, top, ev):
        dp, S, xs = self.dp, self._S, self.xs
        y = top - ev["gap"]
        dc._draw_line(canvas, x0, y, x0 + ev["inner_w"], y, dp["rule"], 0.6)
        y -= ev["gap"]
        for c in ev["cells"]:
            c["head"].drawOn(canvas, x0 + c["x"], y - c["y"] - c["hh"])
            vy = y - c["y"] - c["hh"] - 1.5 * S - c["vh"]
            c["val"].drawOn(canvas, x0 + c["x"] + c["indent"], vy)
            if c["mark"] is not None:
                r = xs["body_sm"].fontSize * 0.32
                cy = vy + c["vh"] - xs["body_sm"].leading * 0.55
                ink = self.tokens["color"]["primary"] if c["mark"] else dp["muted"]
                self._chart_dot(canvas, x0 + c["x"] + r + 0.5, cy, r, ink if c["mark"] else self.white, ink, 0.9)
        y -= ev["row_h"] + ev["mid"]
        if ev["note"]:
            head, body = ev["note"]
            head.drawOn(canvas, x0, y - (xs["body_sm"].fontSize - xs["axis"].fontSize) - xs["axis"].leading)  # same baseline
            body.drawOn(canvas, x0 + ev["note_x"], y - ev["note_h"])

    # shared ------------------------------------------------------------------

    def _part_colors(self, rows):
        """One hue in tints for the parts; the focal part takes the accent."""
        prim = self.tokens["color"]["primary"]
        tints = [0.0, 0.42, 0.66, 0.80, 0.88]
        shades = iter(tints)  # the first part that is not focal gets the full colour
        return [self.dp["accent"] if r.get("accent") else dc._blend(prim, self.white, next(shades)) for r in rows]

    @staticmethod
    def _pct(v, total):
        return f"{math.floor(v / total * 1000 + 0.5) / 10:.1f}%"

    def _grow_survey(self, variant, detail, extra):
        if variant == "flow":
            per = min(extra, detail["plot_h"] * 0.5)
            h, new = self._measure_flow(detail["inner_w"], detail["plot_h"] + per)
            return (new, h - detail["h"]) if h - detail["h"] <= extra + 0.1 else (detail, 0.0)
        if variant == "upset":
            per = min(extra, detail["bar_h"] * 0.5)
            detail["bar_h"] += per
            return detail, per
        if variant == "share":
            per = min(extra, detail["bar_h"] * 0.8)
            detail["bar_h"] += per
            return detail, per
        return detail, 0.0

    # flow --------------------------------------------------------------------

    def _flow_label(self, node, width, align="", strong=True, accent=False):
        xs = self.xs
        name = dc._safe_text(node["label"])
        val = dc._safe_text(self._chart_fmt(node["value"]))
        base = xs["title_sm_acc"] if accent else xs["title_sm"]
        if strong:
            color = self.dp["accent"] if accent else self.dp["ink"]
            text = f'<font name="DS-Regular" size="{xs["cell"].fontSize:.2f}">{name}</font><br/><font color="{color}">{val}</font>'
            style = base
        else:
            text, style = f"{name} {val}", xs["body_sm"]
        if align:
            style = dc.ParagraphStyle(style.name + align, parent=style, alignment={"r": dc.TA_RIGHT, "c": dc.TA_CENTER}[align])
        p = dc.Paragraph(text, style)
        return p, dc._wrap_h(p, width)

    def _measure_flow(self, inner_w, plot_h=None):
        S, d, xs = self._S, self.data, self.xs
        plot_h = plot_h or 118.0 * S
        src, stages = d["sources"], d["stages"]
        total = sum(s["value"] for s in src)
        split = "kept" in src[0]
        cols = [{"label": s["label"], "value": s["value"], "drops": s["drops"], "accent": s.get("accent", False)} for s in stages]
        if len(src) > 1 and not split:  # which source lost what is unknown: join the sources before the first stage
            cols.insert(0, {"label": d.get("total", "전체"), "value": total, "drops": [], "accent": False})
        k = plot_h / total
        nw, gut = 6.0 * S, 5.0 * S

        def text_w(nodes):
            return max(max(pdfmetrics.stringWidth(n["label"], "DS-Regular", xs["cell"].fontSize),
                           pdfmetrics.stringWidth(self._chart_fmt(n["value"]), "DS-Bold", xs["title_sm"].fontSize)) for n in nodes)

        left_w = min(text_w(src) + 3.0, inner_w * 0.20)
        drop_w = max([pdfmetrics.stringWidth(f"{n['label']} {self._chart_fmt(n['value'])}", "DS-Regular", xs["body_sm"].fontSize)
                      for n in cols[-1]["drops"]] or [0.0])
        right_w = min(max(text_w([cols[-1]]), drop_w) + 3.0, inner_w * 0.24)
        x_first = left_w + gut
        x_last = inner_w - right_w - gut - nw
        step = (x_last - x_first) / len(cols)
        if step < nw + 48.0 * S:
            raise ValueError(f"diagram(flow): {len(cols) + 1} columns do not fit {inner_w:.0f}pt; use fewer stages or a wider cell")
        # sources: each takes the taller of its node and its label
        y, left = 0.0, []
        for s in src:
            p, h = self._flow_label(s, left_w, "r", accent=s.get("accent", False))
            nh = s["value"] * k
            slot = max(nh, h)
            left.append({"s": s, "p": p, "lh": h, "y": y + (slot - nh) / 2.0, "ly": y + (slot - h) / 2.0, "h": nh})
            y += slot + 5.0 * S
        bottom = y - 5.0 * S
        head_h, nodes = 0.0, []
        for i, c in enumerate(cols):
            last = i == len(cols) - 1
            x = x_first + (i + 1) * step
            h = c["value"] * k
            lw = right_w if last else step - 8.0 * S
            p, lh = self._flow_label(c, lw, "" if last else "c", accent=c["accent"])
            node = {"c": c, "x": x, "h": h, "p": p, "lh": lh, "lw": lw, "last": last, "drop": None}
            floor = h
            if last:
                node["ly"] = max(0.0, (h - lh) / 2.0)
                floor = max(h, node["ly"] + lh)
            else:
                head_h = max(head_h, lh)
            bottom = max(bottom, floor)
            if c["drops"]:
                w = (right_w if last else step - nw - 2 * gut)
                labels = [self._flow_label(dr, w, strong=False) for dr in c["drops"]]
                dh = sum(dr["value"] for dr in c["drops"]) * k
                dy = max(h + 14.0 * S, floor + 5.0 * S)
                node["drop"] = {"y": dy, "h": dh, "labels": labels}
                bottom = max(bottom, dy + max(dh, sum(q[1] for q in labels)))
            nodes.append(node)
        head = head_h + 4.0 * S if head_h else 0.0
        h_all = head + bottom
        return h_all, {"left": left, "nodes": nodes, "k": k, "nw": nw, "gut": gut, "left_w": left_w, "x_first": x_first,
                       "head": head, "plot_h": plot_h, "inner_w": inner_w, "h": h_all, "split": split}

    @staticmethod
    def _ribbon(canvas, xa, ya, xb, yb, h, color, alpha):
        """Band of constant height h between (xa, top ya) and (xb, top yb); y axis up."""
        m = (xa + xb) / 2.0
        canvas.saveState()
        canvas.setFillColor(dc._hex(color))
        canvas.setFillAlpha(alpha)
        p = canvas.beginPath()
        p.moveTo(xa, ya)
        p.curveTo(m, ya, m, yb, xb, yb)
        p.lineTo(xb, yb - h)
        p.curveTo(m, yb - h, m, ya - h, xa, ya - h)
        p.close()
        canvas.drawPath(p, stroke=0, fill=1)
        canvas.restoreState()

    def _node_bar(self, canvas, x, y_top, h, color):
        canvas.saveState()
        canvas.setFillColor(dc._hex(color))
        canvas.rect(x, y_top - max(h, 0.6), self._S * 6.0, max(h, 0.6), stroke=0, fill=1)
        canvas.restoreState()

    def _draw_flow(self, canvas, x0, body_top, det):
        dp, k, nw, gut = self.dp, det["k"], det["nw"], det["gut"]
        prim = self.tokens["color"]["primary"]
        top = body_top - det["head"]
        first = det["nodes"][0]
        fx = x0 + det["x_first"]
        # sources -> first column (kept part above, removed part below)
        ky, dy = 0.0, first["drop"]["y"] if first["drop"] else 0.0
        kept_total = first["c"]["value"]
        for s in det["left"]:
            v = s["s"]["value"]
            keep = s["s"]["kept"] if det["split"] else (kept_total if len(det["left"]) == 1 else v)
            lost = v - keep
            if keep > 0:
                self._ribbon(canvas, fx + nw, top - s["y"], x0 + first["x"], top - ky, keep * k, prim, 0.22)
            if lost > 1e-9 and first["drop"]:
                self._ribbon(canvas, fx + nw, top - s["y"] - keep * k, x0 + first["x"], top - dy, lost * k, dp["soft"], 0.20)
            ky += keep * k
            dy += lost * k
            self._node_bar(canvas, fx, top - s["y"], s["h"], dp["accent"] if s["s"].get("accent") else prim)
            s["p"].drawOn(canvas, x0, top - s["ly"] - s["lh"])
        for i, n in enumerate(det["nodes"]):
            x = x0 + n["x"]
            col = dp["accent"] if n["c"]["accent"] else prim
            if i:
                prev = det["nodes"][i - 1]
                px = x0 + prev["x"] + nw
                self._ribbon(canvas, px, top, x, top, n["h"], col, 0.22)
                if n["drop"]:
                    self._ribbon(canvas, px, top - n["h"], x, top - n["drop"]["y"], n["drop"]["h"], dp["soft"], 0.20)
        for n in det["nodes"]:
            x = x0 + n["x"]
            self._node_bar(canvas, x, top, n["h"], dp["accent"] if n["c"]["accent"] else prim)
            if n["last"]:
                n["p"].drawOn(canvas, x + nw + gut, top - n["ly"] - n["lh"])
            else:
                n["p"].drawOn(canvas, x + nw / 2.0 - n["lw"] / 2.0, top + det["head"] - n["lh"])
            if n["drop"]:
                dr = n["drop"]
                self._node_bar(canvas, x, top - dr["y"], dr["h"], dc._blend(dp["soft"], self.white, 0.45))
                y = top - dr["y"]
                for p, h in dr["labels"]:
                    y -= h
                    p.drawOn(canvas, x + nw + gut, y)

    # share / dotgrid legends -------------------------------------------------

    def _part_legend(self, width, vertical):
        """Swatch, name, value and share of every part."""
        rows, S, xs = self.data["items"], self._S, self.xs
        total = sum(r["value"] for r in rows)
        cw = width if vertical else width / len(rows)
        sw = 11.0 * S
        out = []
        for r in rows:
            acc = r.get("accent", False)
            parts = [dc._para(r["label"], xs["cell"]),
                     dc._para(self._chart_fmt(r["value"]), xs["title_sm_acc"] if acc else xs["title_sm"]),
                     dc._para(self._pct(r["value"], total), xs["body_sm"])]
            m, h = dc._wrap_stack(parts, cw - sw - 4.0 * S, 1.0)
            out.append((m, h))
        return out, cw, sw

    def _legend_entry(self, canvas, x, top, entry, color, sw):
        S = self._S
        size = 6.4 * S
        canvas.saveState()
        canvas.setFillColor(dc._hex(color))
        canvas.roundRect(x, top - self.xs["cell"].leading * 0.5 - size / 2.0, size, size, 1.2 * S, stroke=0, fill=1)
        canvas.restoreState()
        dc._draw_stack(canvas, entry[0], x + sw, top, 1.0)

    def _measure_share(self, inner_w):
        S = self._S
        legend, cw, sw = self._part_legend(inner_w, False)
        bar_h, gap = 26.0 * S, 8.0 * S
        return bar_h + gap + max(h for _, h in legend), {"legend": legend, "cw": cw, "sw": sw, "bar_h": bar_h, "gap": gap,
                                                         "inner_w": inner_w}

    def _draw_share(self, canvas, x0, body_top, det):
        rows = self.data["items"]
        total, cols = sum(r["value"] for r in rows), self._part_colors(rows)
        x, seam = x0, 1.0 * self._S
        for i, r in enumerate(rows):
            w = det["inner_w"] * r["value"] / total
            canvas.saveState()
            canvas.setFillColor(dc._hex(cols[i]))
            canvas.rect(x, body_top - det["bar_h"], max(w - (seam if i < len(rows) - 1 else 0.0), 0.5), det["bar_h"], stroke=0, fill=1)
            canvas.restoreState()
            x += w
            self._legend_entry(canvas, x0 + i * det["cw"], body_top - det["bar_h"] - det["gap"], det["legend"][i], cols[i], det["sw"])

    def _measure_dotgrid(self, inner_w):
        S, d, xs = self._S, self.data, self.xs
        per = d.get("per", 1.0)
        counts = [dot_count(r["value"], per) for r in d["items"]]
        n = sum(counts)
        leg_w = inner_w * 0.30
        area = inner_w - leg_w - 16.0 * S
        legend, cw, sw = self._part_legend(leg_w, True)
        unit = d.get("unit", "개")
        key = dc._para(f"점 하나 = {'약 ' if per != 1 else ''}{per:,.10g}{unit}", xs["axis"])
        key_h = dc._wrap_h(key, leg_w)
        lgap = 7.0 * S
        leg_h = sum(h for _, h in legend) + lgap * len(legend) + key_h
        if d.get("shape", "grid") == "ring":
            r_out = min(area / 2.0, 92.0 * S)
            pts, p = ring_points(n, r_out)
            shape_h = 2 * r_out + p
            pts = [(area / 2.0 + x, shape_h / 2.0 - y) for x, y in pts]
        else:
            # column-major fill: a part is a block of whole columns plus one partial column
            target = 120.0 * S
            p = min(math.sqrt(area * target / n), 11.0 * S)
            n_rows = max(1, min(n, int(target / p)))
            p = min(p, area / math.ceil(n / n_rows))
            pts = [((i // n_rows + 0.5) * p, (i % n_rows + 0.5) * p) for i in range(n)]
            shape_h = min(n_rows, n) * p
        total_h = max(shape_h, leg_h)
        return total_h, {"pts": pts, "p": p, "counts": counts, "legend": legend, "sw": sw, "leg_x": inner_w - leg_w,
                         "lgap": lgap, "key": key, "key_h": key_h, "leg_h": leg_h, "shape_h": shape_h, "h": total_h}

    def _draw_dotgrid(self, canvas, x0, body_top, det):
        cols = self._part_colors(self.data["items"])
        top = body_top - (det["h"] - det["shape_h"]) / 2.0
        r = det["p"] * 0.36
        i = 0
        canvas.saveState()
        for c, cnt in zip(cols, det["counts"]):
            canvas.setFillColor(dc._hex(c))
            for x, y in det["pts"][i:i + cnt]:
                canvas.circle(x0 + x, top - y, r, stroke=0, fill=1)
            i += cnt
        canvas.restoreState()
        y = body_top - (det["h"] - det["leg_h"]) / 2.0
        for entry, c in zip(det["legend"], cols):
            self._legend_entry(canvas, x0 + det["leg_x"], y, entry, c, det["sw"])
            y -= entry[1] + det["lgap"]
        det["key"].drawOn(canvas, x0 + det["leg_x"], y - det["key_h"])

    # upset -------------------------------------------------------------------

    def _measure_upset(self, inner_w):
        S, d, xs = self._S, self.data, self.xs
        sets, rows, other = d["sets"], d["items"], d.get("other")
        totals = d.get("totals")
        if totals is None and not other:  # every combination is listed, so the set totals follow
            totals = [sum(r["value"] for r in rows if s in r["members"]) for s in sets]
        heads, head_w = [], 0.0
        for i, s in enumerate(sets):
            t = self._chart_fmt(totals[i]) if totals else ""
            head_w = max(head_w, pdfmetrics.stringWidth(s, "DS-Bold", xs["title_sm"].fontSize)
                         + (6.0 * S + pdfmetrics.stringWidth(t, "DS-Semibold", xs["axis"].fontSize) if t else 0.0))
            heads.append((s, t))
        if head_w > inner_w * 0.36:
            raise dc.FitOverflow("diagram(upset).sets: names and totals leave too little room for the bars", head_w, inner_w * 0.36)
        cols = [(r["value"], r["members"], r.get("accent", False)) for r in rows]
        if other:
            cols.append((other["value"], None, False))
        cw = (inner_w - head_w - 8.0 * S) / len(cols)
        vals_w = max(pdfmetrics.stringWidth(self._chart_fmt(v, unit=False), "DS-Semibold", xs["chip"].fontSize) for v, _, _ in cols)
        if vals_w > cw - 2.0:
            raise dc.FitOverflow("diagram(upset): a value is wider than its column", vals_w, cw - 2.0)
        other_p = None
        foot = 0.0
        if other:
            other_p = dc.Paragraph(dc._safe_text(other["label"]), xs["col_head"])
            foot = dc._wrap_h(other_p, cw - 2.0)
        bar_h, row_h = 74.0 * S, max(xs["title_sm"].leading, 11.0 * S) + 4.0 * S
        val_h = xs["chip"].leading
        h = val_h + bar_h + 5.0 * S + row_h * len(sets)
        return h, {"heads": heads, "head_w": head_w, "cols": cols, "cw": cw, "bar_h": bar_h, "row_h": row_h, "val_h": val_h,
                   "other_p": other_p, "foot": foot, "inner_w": inner_w}

    def _draw_upset(self, canvas, x0, body_top, det):
        dp, S, xs = self.dp, self._S, self.xs
        prim, muted = self.tokens["color"]["primary"], dc._blend(dp["soft"], self.white, 0.35)
        base = body_top - det["val_h"] - det["bar_h"]
        mat_top = base - 5.0 * S
        rh, cw = det["row_h"], det["cw"]
        gx = x0 + det["head_w"] + 8.0 * S
        vmax = max(v for v, _, _ in det["cols"])
        line_end = x0 + det["inner_w"] - (cw if det["other_p"] else 0.0)  # the 'other' column has no matrix, only its name
        for i, (name, t) in enumerate(det["heads"]):
            dc._draw_line(canvas, x0, mat_top - i * rh, line_end, mat_top - i * rh, dp["rule"], 0.4)
            cy = mat_top - (i + 0.5) * rh
            canvas.saveState()
            canvas.setFillColor(dc._hex(dp["ink"]))
            canvas.setFont("DS-Bold", xs["title_sm"].fontSize)
            canvas.drawString(x0, cy - xs["title_sm"].fontSize * 0.34, name)
            canvas.setFillColor(dc._hex(dp["soft"]))
            canvas.setFont("DS-Semibold", xs["axis"].fontSize)
            canvas.drawRightString(x0 + det["head_w"], cy - xs["axis"].fontSize * 0.34, t)
            canvas.restoreState()
        r = min(3.4 * S, cw * 0.3)
        bw = min(cw * 0.5, 26.0 * S)
        for j, (v, members, acc) in enumerate(det["cols"]):
            cx = gx + (j + 0.5) * cw
            col = dp["accent"] if acc else (muted if members is None else prim)
            h = det["bar_h"] * v / vmax
            canvas.saveState()
            canvas.setFillColor(dc._hex(col))
            canvas.rect(cx - bw / 2.0, base, bw, max(h, 0.6), stroke=0, fill=1)
            canvas.setFillColor(dc._hex(dp["ink"]))
            canvas.setFont("DS-Semibold", xs["chip"].fontSize)
            canvas.drawCentredString(cx, base + h + 3.0 * S, self._chart_fmt(v, unit=False))
            canvas.restoreState()
            if members is None:
                det["other_p"].drawOn(canvas, cx - (cw - 2.0) / 2.0, mat_top - rh * len(det["heads"]) / 2.0 - det["foot"] / 2.0)
                continue
            on = [i for i, (name, _) in enumerate(det["heads"]) if name in members]
            for i in range(len(det["heads"])):
                cy = mat_top - (i + 0.5) * rh
                fill = col if i in on else dc._blend(dp["rule"], self.white, 0.35)
                self._chart_dot(canvas, cx, cy, r, fill, fill, 0.1)
            if len(on) > 1:
                dc._draw_line(canvas, cx, mat_top - (on[0] + 0.5) * rh, cx, mat_top - (on[-1] + 0.5) * rh, col, 1.4 * S)

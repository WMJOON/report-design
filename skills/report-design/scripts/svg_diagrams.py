"""Grid-placed architecture and schema diagrams drawn as SVG (diagram-design style).

`diagram architecture` draws grouped zones, nodes (title + one-line body) and labeled orthogonal
connectors, like a current-state system map. `diagram schema` draws entity/table cards with
field rows and constraint chips (ID, FK, NN ...) joined by labeled relation arrows, like a DB schema.

Both are written in points at the final content width, so text sizes follow the body typography
(node title ~ body size, labels ~ small size) instead of being scaled with the picture.
The SVG is embedded through the same svglib path as `![...](x.svg)` images.
"""
import re
from xml.sax.saxutils import escape

SVG_DIAGRAM_VARIANTS = {"architecture", "schema"}

# Point sizes for A4 documents; slides multiply by SLIDE_SCALE.
DOC_SIZES = {"title": 8.4, "body": 6.8, "label": 6.2, "group": 6.8, "eyebrow": 6.2,
             "head": 7.8, "field": 6.8, "value": 6.2, "chip": 5.2, "foot": 6.0, "legend": 6.0}
SLIDE_SCALE = 1.45


class SvgDiagramError(ValueError):
    pass


def _measure(text, size, bold=False):
    try:
        from reportlab.pdfbase import pdfmetrics
        return pdfmetrics.stringWidth(text, "DS-Bold" if bold else "DS-Regular", size)
    except Exception:
        return sum(size * (0.55 if ord(ch) < 128 else 1.0) for ch in text)


def _split_flags(text):
    """Return (text, focal, dashed): a trailing '*' marks focal, '~dashed' a dashed edge."""
    s = text.strip()
    dashed = "~dashed" in s
    s = s.replace("~dashed", "").strip()
    focal = s.endswith("*")
    if focal:
        s = s[:-1].strip()
    return s, focal, dashed


def _parse_cell(token, path):
    m = re.match(r"^\s*(\d+)\s*,\s*(\d+)\s*$", token)
    if not m:
        raise SvgDiagramError(f"{path}: grid cell must be 'col,row' (for example 2,1); got '{token}'")
    c, r = int(m.group(1)), int(m.group(2))
    if c < 1 or r < 1:
        raise SvgDiagramError(f"{path}: grid cell starts at 1,1; got '{token}'")
    return c, r


def _parse_common_kv(line, data, keys):
    m = re.match(r"^([a-z_]+)\s*:\s*(.*)$", line.strip())
    if m and m.group(1) in keys:
        data[m.group(1)] = m.group(2).strip()
        return True
    return False


def parse_architecture(body):
    data = {"variant": "architecture", "groups": [], "nodes": [], "edges": []}
    for n, raw in enumerate(body.splitlines()):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if _parse_common_kv(line, data, {"eyebrow", "caption"}):
            continue
        if not line.startswith("- "):
            raise SvgDiagramError(f"diagram(architecture).line[{n + 1}]: expected '- ...' or 'eyebrow:'; got '{line}'")
        item = line[2:].strip()
        path = f"diagram(architecture).line[{n + 1}]"
        if item.lower().startswith("group "):
            text, focal, _ = _split_flags(item[6:])
            parts = [p.strip() for p in text.split("|")]
            if len(parts) != 2:
                raise SvgDiagramError(f"{path}: group needs 'group 라벨 | 시작열-끝열'")
            m = re.match(r"^(\d+)\s*-\s*(\d+)$", parts[1]) or re.match(r"^(\d+)$", parts[1])
            if not m:
                raise SvgDiagramError(f"{path}: group span must be 'a-b' or 'a'; got '{parts[1]}'")
            a = int(m.group(1)); b = int(m.group(m.lastindex))
            data["groups"].append({"label": parts[0], "c1": min(a, b), "c2": max(a, b), "focal": focal})
        elif " > " in item.split("|")[0]:
            text, focal, dashed = _split_flags(item)
            parts = [p.strip() for p in text.split("|")]
            src, dst = [p.strip() for p in parts[0].split(" > ", 1)]
            data["edges"].append({"src": src, "dst": dst, "label": parts[1] if len(parts) > 1 else "",
                                  "focal": focal, "dashed": dashed, "path": path})
        else:
            text, focal, _ = _split_flags(item)
            parts = [p.strip() for p in text.split("|")]
            if len(parts) not in (2, 3):
                raise SvgDiagramError(f"{path}: node needs '제목 | 설명 | 열,행' (설명은 생략 가능)")
            c, r = _parse_cell(parts[-1], path)
            data["nodes"].append({"title": parts[0], "body": parts[1] if len(parts) == 3 else "",
                                  "col": c, "row": r, "focal": focal, "path": path})
    if not data["nodes"]:
        raise SvgDiagramError("diagram(architecture): at least one node is required")
    return data


def parse_schema(body):
    data = {"variant": "schema", "tables": [], "edges": []}
    current = None
    for n, raw in enumerate(body.splitlines()):
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        line = raw.rstrip()
        path = f"diagram(schema).line[{n + 1}]"
        if _parse_common_kv(line, data, {"eyebrow", "caption", "frame", "legend"}):
            continue
        indented = line.startswith(("  ", "\t"))
        item = line.strip()
        if not item.startswith("- "):
            raise SvgDiagramError(f"{path}: expected '- ...'; got '{item}'")
        item = item[2:].strip()
        if indented:
            if current is None:
                raise SvgDiagramError(f"{path}: a field row needs a table above it")
            if item.startswith("+ "):
                current["foot"] = item[2:].strip()
                continue
            parts = [p.strip() for p in item.split("|")]
            if len(parts) == 2:
                parts = [parts[0], "", parts[1]]
            if len(parts) != 3:
                raise SvgDiagramError(f"{path}: field row needs '이름 | 칩 | 값' (칩은 생략 가능)")
            current["rows"].append({"field": parts[0], "chip": parts[1], "value": parts[2], "path": path})
        elif item.lower().startswith("table "):
            text, focal, _ = _split_flags(item[6:])
            parts = [p.strip() for p in text.split("|")]
            if len(parts) not in (2, 3):
                raise SvgDiagramError(f"{path}: table needs '이름 | 표지 | 열,행' (표지는 생략 가능)")
            c, r = _parse_cell(parts[-1], path)
            current = {"title": parts[0], "badge": parts[1] if len(parts) == 3 else "", "col": c, "row": r,
                       "focal": focal, "rows": [], "foot": "", "path": path}
            data["tables"].append(current)
        elif " > " in item.split("|")[0]:
            text, focal, dashed = _split_flags(item)
            parts = [p.strip() for p in text.split("|")]
            src, dst = [p.strip() for p in parts[0].split(" > ", 1)]
            data["edges"].append({"src": src, "dst": dst, "label": parts[1] if len(parts) > 1 else "",
                                  "focal": focal, "dashed": dashed, "path": path})
            current = None
        else:
            raise SvgDiagramError(f"{path}: expected 'table ...', an indented field row, or 'A > B | 라벨'")
    if not data["tables"]:
        raise SvgDiagramError("diagram(schema): at least one table is required")
    return data


class _Svg:
    def __init__(self, width, palette, sizes):
        self.w = width
        self.p = palette
        self.s = sizes
        self.out = []
        self.regions = []  # (x, y, w, h, fill): filled zones a label may sit on

    def bg_at(self, x, y):
        for rx, ry, rw, rh, fill in reversed(self.regions):
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                return fill
        return self.p["paper"]

    def rect(self, x, y, w, h, fill="none", stroke="none", sw=0.8, rx=0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" '
                        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, t, size, fill, bold=False, anchor="start"):
        wt = ' font-weight="bold"' if bold else ""
        self.out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size:.2f}" fill="{fill}"{wt} '
                        f'text-anchor="{anchor}">{escape(t)}</text>')

    def label_box(self, x, y, t, size, fill, bold=True):
        """Edge label on a white-out box in the colour of the area under it."""
        tw = _measure(t, size, bold)
        bg = self.bg_at(x, y - size * 0.3)
        self.rect(x - tw / 2 - 2.5, y - size * 0.95, tw + 5, size * 1.35, fill=bg)
        self.text(x, y, t, size, fill, bold=bold, anchor="middle")

    def line_label(self, x, line_y, t, size, fill, outer, bold=True):
        """Label sitting on a frame line: erase only the line under it, so neither side gets a notch."""
        tw = _measure(t, size, bold)
        self.rect(x - tw / 2 - 3, line_y - 1.2, tw + 6, 2.4, fill=outer)
        self.text(x, line_y + size * 0.36, t, size, fill, bold=bold, anchor="middle")

    def chip(self, x, y, t, color):
        size = self.s["chip"]
        tw = _measure(t, size)
        w = tw + 6
        self.rect(x, y - size - 1.6, w, size + 3.6, fill="#FFFFFF", stroke=color, sw=0.5, rx=1.6)
        self.text(x + w / 2, y, t, size, color, anchor="middle")
        return w

    def arrow(self, pts, color, sw, dashed=False):
        head = 4.2 * sw / 0.9
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        dx, dy = xb - xa, yb - ya
        ln = max((dx * dx + dy * dy) ** 0.5, 0.01)
        ux, uy = dx / ln, dy / ln
        tip = (xb, yb)
        base = (xb - ux * head, yb - uy * head)
        line_pts = pts[:-1] + [base]
        d = ' stroke-dasharray="3,2.4"' if dashed else ""
        pl = " ".join(f"{x:.2f},{y:.2f}" for x, y in line_pts)
        self.out.append(f'<polyline points="{pl}" fill="none" stroke="{color}" stroke-width="{sw}"{d}/>')
        px, py = -uy * head * 0.5, ux * head * 0.5
        poly = f"{tip[0]:.2f},{tip[1]:.2f} {base[0] + px:.2f},{base[1] + py:.2f} {base[0] - px:.2f},{base[1] - py:.2f}"
        self.out.append(f'<polygon points="{poly}" fill="{color}" stroke="none"/>')

    def svg(self, height):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:.2f}" height="{height:.2f}" '
                f'viewBox="0 0 {self.w:.2f} {height:.2f}" font-family="Noto Sans KR">')
        return "\n".join([head] + self.out + ["</svg>"])


def _route(edges, boxes, gutter):
    """Give every edge an orthogonal path between box sides; spread ports that share a side."""
    plans = []
    for e in edges:
        a, b = boxes[e["src"]], boxes[e["dst"]]
        if a["row"] == b["row"] or a["col"] != b["col"]:
            sa = "right" if b["col"] > a["col"] or (b["col"] == a["col"] and b["x"] > a["x"]) else "left"
            sb = "left" if sa == "right" else "right"
        else:
            sa = "bottom" if b["row"] > a["row"] else "top"
            sb = "top" if sa == "bottom" else "bottom"
        plans.append({"e": e, "a": a, "b": b, "sa": sa, "sb": sb})

    def side_len(box, side):
        return box["h"] if side in ("left", "right") else box["w"]

    ports = {}
    for i, pl in enumerate(plans):
        ports.setdefault((pl["e"]["src"], pl["sa"]), []).append((i, "a"))
        ports.setdefault((pl["e"]["dst"], pl["sb"]), []).append((i, "b"))
    coord = {}
    for (name, side), uses in ports.items():
        box = boxes[name]

        def other_center(u):
            pl = plans[u[0]]
            o = pl["b"] if u[1] == "a" else pl["a"]
            return o["y"] + o["h"] / 2 if side in ("left", "right") else o["x"] + o["w"] / 2
        uses.sort(key=other_center)
        n = len(uses)
        L = side_len(box, side)
        for k, u in enumerate(uses):
            t = 0.5 if n == 1 else 0.25 + 0.5 * k / (n - 1)
            if side == "left":
                pt = (box["x"], box["y"] + L * t)
            elif side == "right":
                pt = (box["x"] + box["w"], box["y"] + L * t)
            elif side == "top":
                pt = (box["x"] + L * t, box["y"])
            else:
                pt = (box["x"] + L * t, box["y"] + box["h"])
            coord[u] = pt

    # Straighten side-to-side edges whose boxes overlap vertically (avoids tiny jogs).
    for i, pl in enumerate(plans):
        if pl["sa"] not in ("left", "right"):
            continue
        if len(ports[(pl["e"]["src"], pl["sa"])]) > 1 and len(ports[(pl["e"]["dst"], pl["sb"])]) > 1:
            continue
        a, b = pl["a"], pl["b"]
        lo, hi = max(a["y"], b["y"]) + 5.0, min(a["y"] + a["h"], b["y"] + b["h"]) - 5.0
        if hi <= lo:
            continue
        (x1, y1), (x2, y2) = coord[(i, "a")], coord[(i, "b")]
        if len(ports[(pl["e"]["src"], pl["sa"])]) == 1:
            y = min(max(y2, lo), hi) if len(ports[(pl["e"]["dst"], pl["sb"])]) > 1 else min(max(y1, lo), hi)
        else:
            y = min(max(y1, lo), hi)
        coord[(i, "a")], coord[(i, "b")] = (x1, y), (x2, y)

    lanes = {}
    routed = []
    for i, pl in enumerate(plans):
        (x1, y1), (x2, y2) = coord[(i, "a")], coord[(i, "b")]
        if pl["sa"] in ("left", "right"):
            if abs(y1 - y2) < 0.5:
                pts = [(x1, y1), (x2, y2)]
            else:
                sign = 1 if x2 > x1 else -1
                mx = x2 - sign * gutter / 2
                if (mx - x1) * sign < 2:  # target gutter behind the source: use the midpoint
                    mx = (x1 + x2) / 2
                key = round(mx)
                lanes.setdefault(key, []).append(i)
                pts = [(x1, y1), (mx, y1), (mx, y2), (x2, y2)]
        else:
            if abs(x1 - x2) < 0.5:
                pts = [(x1, y1), (x2, y2)]
            else:
                my = (y1 + y2) / 2
                pts = [(x1, y1), (x1, my), (x2, my), (x2, y2)]
        routed.append([pl["e"], pts])
    for key, idxs in lanes.items():  # nudge edges that share a vertical lane
        if len(idxs) < 2:
            continue
        for k, i in enumerate(idxs):
            off = (k - (len(idxs) - 1) / 2) * 3.0
            pts = routed[i][1]
            pts[1] = (pts[1][0] + off, pts[1][1])
            pts[2] = (pts[2][0] + off, pts[2][1])
    return routed


def _draw_edges(svg, routed):
    p, s = svg.p, svg.s
    for e, pts in routed:
        color = p["accent"] if e["focal"] else p["muted"]
        svg.arrow(pts, color, 0.95 if e["focal"] else 0.8, dashed=e["dashed"])
    for e, pts in routed:
        if not e["label"]:
            continue
        segs = list(zip(pts, pts[1:]))
        (xa, ya), (xb, yb) = max(segs, key=lambda sg: abs(sg[0][0] - sg[1][0]) + abs(sg[0][1] - sg[1][1]))
        color = p["accent"] if e["focal"] else p["muted"]
        half = _measure(e["label"], s["label"], e["focal"]) / 2 + 3.5
        if abs(ya - yb) < 0.5:
            # slide the label along the segment so its box does not sit on a zone border
            edges_x = [x for rx, ry, rw, rh, _ in svg.regions if ry <= ya <= ry + rh for x in (rx, rx + rw)]
            lo, hi = min(xa, xb) + half, max(xa, xb) - half
            cx = (xa + xb) / 2
            if lo <= hi:
                steps = [lo + (hi - lo) * k / 40 for k in range(41)]
                free = [x for x in steps if all(abs(x - bx) > half for bx in edges_x)]
                if free:
                    cx = min(free, key=lambda x: abs(x - (xa + xb) / 2))
            svg.label_box(cx, ya - 2.2, e["label"], s["label"], color, bold=e["focal"])
        else:
            edges_y = [y for rx, ry, rw, rh, _ in svg.regions if rx <= xa <= rx + rw for y in (ry, ry + rh)]
            hh = s["label"] * 0.8
            lo, hi = min(ya, yb) + hh, max(ya, yb) - hh
            cy = (ya + yb) / 2
            if lo <= hi:
                steps = [lo + (hi - lo) * k / 40 for k in range(41)]
                free = [y for y in steps if all(abs(y - by) > hh for by in edges_y)]
                if free:
                    cy = min(free, key=lambda y: abs(y - (ya + yb) / 2))
            svg.label_box(xa, cy + s["label"] * 0.35, e["label"], s["label"], color, bold=e["focal"])


def _wrap(text, size, limit, max_lines, path):
    """Break text into at most max_lines lines that fit limit (after spaces, '·' or ',', then any character)."""
    lines, cur = [], ""
    tokens = re.findall(r"[^\s·,]+[·,]?\s*|[·,]\s*", text)  # break after spaces, '·' and ','

    for tok in tokens:
        if _measure((cur + tok).rstrip(), size) <= limit:
            cur += tok
            continue
        if cur:
            lines.append(cur.rstrip())
            cur = ""
        while _measure(tok.rstrip(), size) > limit:  # a long word: cut by characters
            k = len(tok)
            while k > 1 and _measure(tok[:k], size) > limit:
                k -= 1
            lines.append(tok[:k])
            tok = tok[k:]
        cur = tok
    if cur.strip():
        lines.append(cur.rstrip())
    if len(lines) > max_lines:
        raise SvgDiagramError(f"{path}: text '{text}' needs more than {max_lines} lines in its box ({limit:.0f}pt); shorten it")
    return lines


def _check(text, size, limit, path, bold=False):
    if _measure(text, size, bold) > limit:
        raise SvgDiagramError(f"{path}: text '{text}' does not fit its box ({limit:.0f}pt); shorten it")


def _panel(svg, eyebrow):
    p, s = svg.p, svg.s
    top = 8.0
    if eyebrow:
        top = 8.0 + s["eyebrow"] + 8.0
    return top


def _finish(svg, eyebrow, content_h):
    p, s = svg.p, svg.s
    h = content_h + 8.0
    svg.out.insert(0, "")
    panel = []
    panel.append(f'<rect x="0.4" y="0.4" width="{svg.w - 0.8:.2f}" height="{h - 0.8:.2f}" rx="5" '
                 f'fill="{p["paper"]}" stroke="{p["rule"]}" stroke-width="0.6"/>')
    if eyebrow:
        panel.append(f'<text x="10" y="{8 + s["eyebrow"]:.2f}" font-size="{s["eyebrow"]:.2f}" font-weight="bold" '
                     f'fill="{p["muted"]}">{escape(eyebrow)}</text>')
    svg.out[0:1] = panel
    return svg.svg(h)


def build_architecture(data, width, palette, sizes):
    svg = _Svg(width, palette, sizes)
    p, s = palette, sizes
    pad = 10.0
    top = _panel(svg, data.get("eyebrow"))
    has_groups = bool(data["groups"])
    group_head = s["group"] + 6 if has_groups else 0
    ncols = max([n["col"] for n in data["nodes"]] + [g["c2"] for g in data["groups"]])
    nrows = max(n["row"] for n in data["nodes"])
    inner = width - 2 * pad
    col_w = inner / ncols
    label_w = max([_measure(e["label"], s["label"], e["focal"]) for e in data["edges"] if e["label"]] + [0])
    # zones hug their nodes (5pt), so the gutter must hold a label between two zone borders
    gutter = min(max(col_w * 0.2, 22.0, label_w + (20.0 if data["groups"] else 10.0)), col_w * 0.45)
    node_w = col_w - gutter
    bodies = {n["title"]: (_wrap(n["body"], s["body"], node_w - 14, 2, n["path"] + ".body") if n["body"] else [])
              for n in data["nodes"]}
    body_lines = max(len(v) for v in bodies.values())
    node_h = 7.0 + s["title"] + (4.0 + body_lines * (s["body"] + 2.4) if body_lines else 0) + 6.0
    row_gap = max(node_h * 0.8, 22.0)
    y0 = top + group_head + 8.0
    boxes = {}
    for n in data["nodes"]:
        if n["title"] in boxes:
            raise SvgDiagramError(f"{n['path']}: node title '{n['title']}' is used twice; titles name the nodes")
        x = pad + (n["col"] - 1) * col_w + gutter / 2
        y = y0 + (n["row"] - 1) * (node_h + row_gap)
        boxes[n["title"]] = {"x": x, "y": y, "w": node_w, "h": node_h, "col": n["col"], "row": n["row"]}
        _check(n["title"], s["title"], node_w - 14, n["path"] + ".title", bold=True)
    bottom = y0 + nrows * node_h + (nrows - 1) * row_gap + 8.0
    for g in data["groups"]:
        gx = pad + (g["c1"] - 1) * col_w + gutter / 2 - 5.0
        gw = (g["c2"] - g["c1"] + 1) * col_w - gutter + 10.0
        gy = top + s["group"] * 0.5
        fill, stroke = (p["accent_tint"], p["accent"]) if g["focal"] else (p["paper_2"], p["rule"])
        svg.rect(gx, gy, gw, bottom - gy, fill=fill, stroke=stroke, sw=0.9 if g["focal"] else 0.6, rx=4)
        svg.regions.append((gx, gy, gw, bottom - gy, fill))
        _check(g["label"], s["group"], gw - 12, f"diagram(architecture).group '{g['label']}'", bold=True)
        svg.line_label(gx + gw / 2, gy, g["label"], s["group"],
                       p["accent"] if g["focal"] else p["muted"], p["paper"])
    for n in data["nodes"]:
        b = boxes[n["title"]]
        svg.rect(b["x"], b["y"], b["w"], b["h"], fill="#FFFFFF",
                 stroke=p["accent"] if n["focal"] else p["ink"], sw=0.95 if n["focal"] else 0.7, rx=3)
        ty = b["y"] + 7.0 + s["title"]
        svg.text(b["x"] + 7, ty, n["title"], s["title"], p["ink"], bold=True)
        for k, ln in enumerate(bodies[n["title"]]):
            svg.text(b["x"] + 7, ty + 4.0 + s["body"] + k * (s["body"] + 2.4), ln, s["body"], p["muted"])
    for e in data["edges"]:
        for end in ("src", "dst"):
            if e[end] not in boxes:
                raise SvgDiagramError(f"{e['path']}: unknown node '{e[end]}' (use a node title)")
    _draw_edges(svg, _route(data["edges"], boxes, gutter))
    return _finish(svg, data.get("eyebrow"), bottom + 4.0)


def build_schema(data, width, palette, sizes):
    svg = _Svg(width, palette, sizes)
    p, s = palette, sizes
    pad = 10.0
    top = _panel(svg, data.get("eyebrow"))
    frame = data.get("frame")
    if frame:
        top += s["legend"] + 6
    ncols = max(t["col"] for t in data["tables"])
    inner = width - 2 * pad - (8 if frame else 0)
    x_off = pad + (4 if frame else 0)
    col_w = inner / ncols
    label_w = max([_measure(e["label"], s["label"], e["focal"]) for e in data["edges"] if e["label"]] + [0])
    gutter = min(max(col_w * 0.2, 24.0, label_w + 6.0), col_w * 0.27)
    tw = col_w - gutter
    head_h = s["head"] + 9.0
    row_h = s["field"] + 7.0
    foot_h = s["foot"] + 7.0
    heights = {}
    for t in data["tables"]:
        h = head_h + row_h * len(t["rows"]) + (foot_h if t["foot"] else 0)
        heights[t["title"]] = h
    nrows = max(t["row"] for t in data["tables"])
    row_tops, y = [], top + 6.0
    row_gap = 20.0
    for r in range(1, nrows + 1):
        row_tops.append(y)
        hs = [heights[t["title"]] for t in data["tables"] if t["row"] == r] or [0]
        y += max(hs) + row_gap
    bottom = y - row_gap + 6.0
    if frame:
        svg.rect(pad - 4, top - s["legend"] * 0.6, width - 2 * pad + 8, bottom - top + s["legend"] * 0.6 + 4,
                 stroke=p["rule"], sw=0.7, rx=4, dash="3,2.4")
        svg.line_label(pad + 6 + _measure(frame, s["legend"], True) / 2, top - s["legend"] * 0.6,
                       frame, s["legend"], p["muted"], p["paper"])
    boxes = {}
    for t in data["tables"]:
        if t["title"] in boxes:
            raise SvgDiagramError(f"{t['path']}: table name '{t['title']}' is used twice; names identify tables")
        x = x_off + (t["col"] - 1) * col_w + gutter / 2
        y0 = row_tops[t["row"] - 1]
        h = heights[t["title"]]
        boxes[t["title"]] = {"x": x, "y": y0, "w": tw, "h": h, "col": t["col"], "row": t["row"]}
        stroke = p["accent"] if t["focal"] else p["ink"]
        svg.rect(x, y0, tw, h, fill="#FFFFFF", rx=3)
        svg.rect(x, y0, tw, head_h, fill=p["accent_tint"] if t["focal"] else p["paper_2"], rx=3)
        svg.rect(x, y0 + head_h - 3, tw, 3, fill=p["accent_tint"] if t["focal"] else p["paper_2"])
        svg.rect(x, y0 + head_h - 0.3, tw, 0.5, fill=p["rule"])
        outline = (x, y0, tw, h, stroke, 0.95 if t["focal"] else 0.7)
        bw = 0
        if t["badge"]:
            bw = _measure(t["badge"], s["chip"]) + 6
            svg.chip(x + tw - 6 - bw, y0 + head_h / 2 + s["chip"] * 0.4, t["badge"],
                     p["accent"] if t["focal"] else p["muted"])
        _check(t["title"], s["head"], tw - 18 - bw, t["path"] + ".title", bold=True)
        svg.text(x + 6, y0 + head_h / 2 + s["head"] * 0.38, t["title"], s["head"],
                 p["accent"] if t["focal"] else p["ink"], bold=True)
        field_w = max([_measure(r["field"], s["field"]) for r in t["rows"]] + [0])
        chip_x = x + 6 + field_w + 6
        for k, r in enumerate(t["rows"]):
            ry = y0 + head_h + row_h * k
            if k % 2 == 1:
                last = k == len(t["rows"]) - 1 and not t["foot"]
                svg.rect(x, ry, tw, row_h - (3 if last else 0), fill="#FAFAFA")
            base = ry + row_h / 2 + s["field"] * 0.36
            svg.text(x + 6, base, r["field"], s["field"], p["ink"])
            cw = 0
            if r["chip"]:
                cw = svg.chip(chip_x, ry + row_h / 2 + s["chip"] * 0.4, r["chip"],
                              p["accent"] if (t["focal"] and r["chip"].upper() == "FK") else p["muted"])
            room = (x + tw - 6) - (chip_x + cw + 6)
            _check(r["value"], s["value"], room, r["path"] + ".value")
            svg.text(x + tw - 6, base, r["value"], s["value"], p["muted"], anchor="end")
        if t["foot"]:
            fy = y0 + head_h + row_h * len(t["rows"])
            svg.rect(x, fy, tw, 0.45, fill=p["rule"])
            svg.text(x + 6, fy + foot_h / 2 + s["foot"] * 0.36, t["foot"], s["foot"], p["muted"])
        ox, oy, ow, oh, oc, osw = outline
        svg.rect(ox, oy, ow, oh, stroke=oc, sw=osw, rx=3)  # outline last so fills never cover it
    for e in data["edges"]:
        for end in ("src", "dst"):
            if e[end] not in boxes:
                raise SvgDiagramError(f"{e['path']}: unknown table '{e[end]}' (use a table name)")
    _draw_edges(svg, _route(data["edges"], boxes, gutter))
    end = bottom + 4.0
    legend = data.get("legend")
    if legend and legend.lower() not in {"false", "no", "0"}:
        labels = ["개념", "정본 범위", "속성 역할", "관계", "강조 관계"]
        if legend.lower() not in {"true", "yes", "1"}:
            given = [x.strip() for x in legend.split("|")]
            labels = (given + labels[len(given):])[:5]
        ly = end + 6 + s["legend"]
        x = pad
        for k, lab in enumerate(labels):
            if k == 1 and not frame:
                continue
            if k == 0:
                svg.rect(x, ly - s["legend"] * 0.9, 12, s["legend"] * 1.1, fill="#FFFFFF", stroke=p["ink"], sw=0.7, rx=1.5)
                x += 16
            elif k == 1:
                svg.rect(x, ly - s["legend"] * 0.9, 12, s["legend"] * 1.1, stroke=p["rule"], sw=0.7, rx=1.5, dash="2,1.6")
                x += 16
            elif k == 2:
                x += svg.chip(x, ly, "FK", p["muted"]) + 4
            else:
                svg.rect(x, ly - s["legend"] * 0.35, 14, 0.9 if k == 3 else 1.0, fill=p["muted"] if k == 3 else p["accent"])
                x += 18
            svg.text(x, ly, lab, s["legend"], p["muted"])
            x += _measure(lab, s["legend"]) + 16
        end = ly + 6
    return _finish(svg, data.get("eyebrow"), end)


def build_svg_diagram(variant, body, width, palette, presentation=False):
    """Parse the fenced block body and return (svg_text, caption)."""
    sizes = {k: v * (SLIDE_SCALE if presentation else 1.0) for k, v in DOC_SIZES.items()}
    if variant == "architecture":
        data = parse_architecture(body)
        return build_architecture(data, width, palette, sizes), data.get("caption", "")
    if variant == "schema":
        data = parse_schema(body)
        return build_schema(data, width, palette, sizes), data.get("caption", "")
    raise SvgDiagramError(f"unsupported svg diagram variant '{variant}'")

"""Grid-placed architecture and schema diagrams drawn as SVG (diagram-design style).

`diagram architecture` draws grouped zones, nodes (title + one-line body) and labeled orthogonal
connectors, like a current-state system map. `diagram schema` draws entity/table cards with
field rows and constraint chips (ID, FK, NN ...) joined by labeled relation arrows, like a DB schema.

Both are written in points at the final content width, so text sizes follow the body typography
(node title ~ body size, labels ~ small size) instead of being scaled with the picture.
The SVG is embedded through the same svglib path as `![...](x.svg)` images.
"""
import itertools
import re
import sys

import font_metrics
from ratio_fit import FitOverflow
from xml.sax.saxutils import escape

SVG_DIAGRAM_VARIANTS = {"architecture", "schema", "process", "matrix"}

# Tuned A4 point sizes. Since v0.9.9 the renderer passes the layout ladder and these only set the ratios inside each group
# (SVG_LADDER); without a ladder slides multiply them by SLIDE_SCALE (legacy).
DOC_SIZES = {"title": 8.4, "body": 6.8, "label": 6.2, "group": 6.8, "eyebrow": 6.2,
             "head": 7.8, "field": 6.8, "value": 6.2, "chip": 5.2, "foot": 6.0, "legend": 6.0, "colhead": 6.2}
SLIDE_SCALE = 1.45
# Layout ladder (v0.9.9: every variant, A4 and 16:9; v0.9.7-v0.9.8 16:9 architecture/schema only): role -> (ladder group,
# anchor role); the anchor gets the ladder size (layout_ladder in diagram_components: title = body, zone = body,
# body = small), other roles keep their tuned ratio to it. Too tall or wide figures are scaled down by the caller.
SVG_LADDER = {**{r: ("title", r) for r in ("title", "head", "group", "colhead")},
              **{r: ("body", r) for r in ("body", "field", "label", "value")},
              **{r: ("caption", r) for r in ("eyebrow", "chip", "foot", "legend")}}


# process and matrix name their node titles with other roles: process draws a card title with "body" (description
# "label"), matrix draws row names with "label" and column heads with "colhead" (v0.9.11; "eyebrow" until v0.9.10, which
# also drew the panel eyebrow at the title size); those are titles here (= layout body).
PROCESS_LADDER = dict(SVG_LADDER, body=("title", "body"))
MATRIX_LADDER = dict(SVG_LADDER, label=("title", "label"))
VARIANT_LADDER = {"process": PROCESS_LADDER, "matrix": MATRIX_LADDER}


def ladder_sizes(ladder, roles, k=1.0):
    """16:9 SVG sizes from the ladder (see SVG_LADDER), times the label scale k."""
    return {r: DOC_SIZES[r] * ladder[g] / DOC_SIZES[a] * k for r, (g, a) in roles.items()}


class SvgDiagramError(ValueError):
    pass


class SvgOverflow(SvgDiagramError, FitOverflow):
    """A size overflow (v0.9.10): `need` and `avail` (pt) of the measure that broke, so the renderer can compute the text
    scale that fits (avail / need) instead of stopping. Raised only for limits that scale with the text (ratio_fit)."""


class SvgWordOverflow(SvgOverflow):
    """v0.9.11: an identifier (no CJK letters) wider than its box. The renderer first fits the text (ratio fit); only when
    that fails even at the 4.0pt floor does it lay the figure out again with word_break=True (breaks after : _ - . /)."""


SEMI = "semi"  # v0.9.11: bold=SEMI draws and measures DS-Semibold (zone, group, lane and frame titles)


def _measure(text, size, bold=False):
    try:
        from reportlab.pdfbase import pdfmetrics
        return pdfmetrics.stringWidth(text, "DS-Semibold" if bold == SEMI else "DS-Bold" if bold else "DS-Regular", size)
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


MAX_KINDS = 6
MAX_CHIP = 4
GLYPH_MID = 0.395  # default chip text centre (em above the baseline, Noto Sans KR); real value comes from font_metrics
CHIP_TITLE_GAP = 0.54  # em of the title size left clear between a card chip and the title top (same as the title->description gap)
TITLE_DESC_GAP = 0.54  # em of the title size left clear between a title and the description under it (the architecture ratio)
VIZ_NAMES = ("rose", "orange", "amber", "green", "teal", "blue", "violet", "magenta")  # theme visualization palette (face/line/band)
MUTED_TEXT = "#4F5D75"


def _lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _srgb_to_oklab(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    l = 0.4122214708 * c[0] + 0.5363325363 * c[1] + 0.0514459929 * c[2]
    m = 0.2119034982 * c[0] + 0.6806995451 * c[1] + 0.1073969566 * c[2]
    sv = 0.0883024619 * c[0] + 0.2817188376 * c[1] + 0.6299787005 * c[2]
    l, m, sv = l ** (1 / 3), m ** (1 / 3), sv ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * sv,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * sv,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * sv)


def _hex_hue(h):
    """OKLCH hue (degrees) of a hex colour, or None when it is (nearly) grey."""
    import math
    _, a, b = _srgb_to_oklab(h)
    if math.hypot(a, b) < 0.012:
        return None
    return math.degrees(math.atan2(b, a)) % 360


def _oklch_rgb(L, C, hue):
    import math
    a, b = C * math.cos(math.radians(hue)), C * math.sin(math.radians(hue))
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    sv = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * sv,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * sv,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * sv)


def _oklch_hex(L, C, hue):
    """OKLCH -> hex; chroma is lowered until the colour fits sRGB (lightness and hue stay)."""
    while True:
        rgb = _oklch_rgb(L, C, hue)
        if all(-0.0005 <= x <= 1.0005 for x in rgb) or C <= 0:
            break
        C -= 0.005
    out = []
    for x in rgb:
        x = min(max(x, 0.0), 1.0)
        x = 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
        out.append(round(x * 255))
    return "#%02X%02X%02X" % tuple(out)


def _resolve_color(spec, path):
    """'@blue' preset or '@#DCEBFA' hex -> (fill, band). A hex fill must keep 4.5:1 with the muted body text."""
    if spec.startswith("#"):
        if not re.match(r"^#[0-9A-Fa-f]{6}$", spec):
            raise SvgDiagramError(f"{path}: colour '@{spec}' must be a 6-digit hex such as @#DCEBFA")
        ratio = _contrast(spec, MUTED_TEXT)
        if ratio < 4.5:
            raise SvgDiagramError(f"{path}: fill @{spec} is too dark for node text ({ratio:.1f}:1 with the "
                                  f"description colour; need 4.5:1). Use a lighter fill or a preset")
        hue = _hex_hue(spec)
        if hue is None:  # a grey: keep it grey
            line = band = "#%02X%02X%02X" % ((0x5A,) * 3)
            line = _oklch_hex(0.46, 0.0, 0.0)
            band = _oklch_hex(0.60, 0.0, 0.0)
        else:  # same lightness rule as the palette's line (L .46) and band (L .60), keeping the fill's hue
            line, band = _oklch_hex(0.46, 0.115, hue), _oklch_hex(0.60, 0.125, hue)
        return {"face": spec.upper(), "line": line, "band": band}
    if spec not in VIZ_NAMES:
        raise SvgDiagramError(f"{path}: unknown colour '@{spec}' (palette names: {', '.join(VIZ_NAMES)}; or @#RRGGBB)")
    return spec  # resolved against the theme's visualization palette when drawing
MAX_LABEL_LINES = 2
_KIND_KEY = re.compile(r"^[A-Za-z0-9_\uAC00-\uD7A3-]+$")


def _forced_lines(label, path, what="edge label", max_lines=MAX_LABEL_LINES):
    """A literal backslash-n is a forced line break (shared by edge labels and process descriptions)."""
    text = label.replace("\\n", "\n")
    lines = [ln.strip() for ln in text.split("\n")]
    if len(lines) > max_lines:
        raise SvgDiagramError(f"{path}: {what} has {len(lines)} lines; at most {max_lines} "
                              f"(one \\n) are allowed")
    if any(not ln for ln in lines) and len(lines) > 1:
        raise SvgDiagramError(f"{path}: {what} has an empty line around \\n")
    return lines


def _edge_label(label, path):
    """A literal backslash-n in an edge label is a line break; at most 2 lines."""
    return "\n".join(_forced_lines(label, path))


def _label_lines(label):
    return label.split("\n") if label else []


def _label_width(label, size, bold=False):
    return max([_measure(ln, size, bold) for ln in _label_lines(label)] + [0.0])


def _check_chip(text, path):
    """Chip text: 1-4 characters, no spaces; drawn inside nodes by kind-style: chip."""
    if not 1 <= len(text) <= MAX_CHIP:
        raise SvgDiagramError(f"{path}: chip ':{text}' must be 1-{MAX_CHIP} characters (got {len(text)})")
    return text


KIND_STYLES = ("full", "chip", "band")
# process, kind-style: chip -- a node with ~kind shows its kind chip INSTEAD of the lane chip (the lane stays visible in the
# left lane header). Set to False to draw both: lane chip at the top-left, kind chip at the top-right of the card.
CHIP_REPLACES_LANE = True


def _parse_kinds(value, path):
    """'customer=고객 화행 | ai=AI 상담사 화행' -> ordered [(key, label)], at most MAX_KINDS."""
    kinds = []
    for part in value.split("|"):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise SvgDiagramError(f"{path}: kinds entry '{part}' must be '종류=표시 라벨'")
        key, label = [x.strip() for x in part.split("=", 1)]
        color, chip = None, None
        while True:  # trailing '@colour' and ':CHIP' in either order
            mc = re.search(r"\s+@(\S+)$", label)
            mh = re.search(r"\s+:(\S+)$", label)
            if mc and color is None:
                color, label = _resolve_color(mc.group(1), path), label[:mc.start()].strip()
            elif mh and chip is None:
                chip, label = _check_chip(mh.group(1), path), label[:mh.start()].strip()
            else:
                break
        if not _KIND_KEY.match(key):
            raise SvgDiagramError(f"{path}: kind name '{key}' may use letters, digits, '_' and '-' only")
        if not label:
            raise SvgDiagramError(f"{path}: kind '{key}' needs a display label ('{key}=라벨')")
        if any(k[0] == key for k in kinds):
            raise SvgDiagramError(f"{path}: kind '{key}' is declared twice")
        kinds.append((key, label, color, chip))
    if not kinds:
        raise SvgDiagramError(f"{path}: kinds needs at least one '종류=표시 라벨'")
    if len(kinds) > MAX_KINDS:
        raise SvgDiagramError(f"{path}: {len(kinds)} kinds declared; at most {MAX_KINDS} are allowed "
                              f"(colour, border and band cues stop being distinguishable)")
    return kinds


def _split_node_tail(item):
    """Strip trailing flags from a node line: '*' (focal) and '~kind' (kind marker; '~dashed' is ignored)."""
    focal, kind = False, None
    s = item.rstrip()
    while True:
        m = re.search(r"(?:\s+|(?<=\d))\*\s*$", s)
        if m:
            focal, s = True, s[:m.start()].rstrip()
            continue
        m = re.search(r"\s+~([^\s|*~]+)\s*$", s)
        if m:
            if m.group(1) != "dashed":
                kind = m.group(1)
            s = s[:m.start()].rstrip()
            continue
        break
    return s, focal, kind


def parse_architecture(body):
    data = {"variant": "architecture", "groups": [], "nodes": [], "edges": []}
    for n, raw in enumerate(body.splitlines()):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        mks = re.match(r"^kind-style\s*:\s*(\S*)\s*$", line)
        if mks:
            if mks.group(1) not in KIND_STYLES:
                raise SvgDiagramError(f"diagram(architecture).line[{n + 1}]: kind-style must be one of "
                                      f"{', '.join(KIND_STYLES)} (got '{mks.group(1)}')")
            data["kind_style"] = mks.group(1)
            continue
        if _parse_common_kv(line, data, {"eyebrow", "caption", "kinds"}):
            if "kinds" in data and isinstance(data["kinds"], str):
                data["kinds"] = _parse_kinds(data["kinds"], f"diagram(architecture).line[{n + 1}]")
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
            data["edges"].append({"src": src, "dst": dst,
                                  "label": _edge_label(parts[1], path) if len(parts) > 1 else "",
                                  "focal": focal, "dashed": dashed, "path": path})
        else:
            item2, focal2, kind = _split_node_tail(item)
            text, focal, _ = _split_flags(item2)
            focal = focal or focal2
            parts = [p.strip() for p in text.split("|")]
            if len(parts) not in (2, 3):
                raise SvgDiagramError(f"{path}: node needs '제목 | 설명 | 열,행' (설명은 생략 가능)")
            c, r = _parse_cell(parts[-1], path)
            data["nodes"].append({"title": parts[0], "body": parts[1] if len(parts) == 3 else "",
                                  "col": c, "row": r, "focal": focal, "kind": kind, "path": path})
    if not data["nodes"]:
        raise SvgDiagramError("diagram(architecture): at least one node is required")
    return data  # '~kind' names are resolved at build time (kinds: line, concept TTL, built-in concepts)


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
            data["edges"].append({"src": src, "dst": dst,
                                  "label": _edge_label(parts[1], path) if len(parts) > 1 else "",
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
        wt = ' font-weight="600"' if bold == SEMI else ' font-weight="bold"' if bold else ""
        self.out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size:.2f}" fill="{fill}"{wt} '
                        f'text-anchor="{anchor}">{escape(t)}</text>')

    def label_box(self, x, y, t, size, fill, bold=True):
        """Edge label on a white-out box in the colour of the area under it."""
        lines = _label_lines(t)
        extra = (len(lines) - 1) * size * 1.2
        tw = _label_width(t, size, bold)
        bg = self.bg_at(x, y - size * 0.3 - extra / 2)
        self.rect(x - tw / 2 - 2.5, y - size * 0.95 - extra, tw + 5, size * 1.35 + extra, fill=bg)
        for i, ln in enumerate(lines):
            self.text(x, y - extra + i * size * 1.2, ln, size, fill, bold=bold, anchor="middle")

    def line_label(self, x, line_y, t, size, fill, outer, bold=True):
        """Label sitting on a frame line: erase only the line under it, so neither side gets a notch."""
        tw = _measure(t, size, bold)
        self.rect(x - tw / 2 - 3, line_y - 1.2, tw + 6, 2.4, fill=outer)
        self.text(x, line_y + size * 0.36, t, size, fill, bold=bold, anchor="middle")

    def chip_text(self, cx, top, h, t, size, fill, bold=False):
        """Text vertically centred in a box (top, h): Noto Sans KR caps/digits and Hangul bodies both centre about
        about the same height above the baseline; the exact centre is read from the font file (font_metrics) so any
        theme font centres its chip letters, and the baseline sits that far below the box centre."""
        mid = font_metrics.registered_font_mid("DS-Bold" if bold else "DS-Regular", t)  # read from the theme font file
        self.text(cx, top + h / 2 + mid * size, t, size, fill, bold=bold, anchor="middle")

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


# Gap between columns (architecture, schema): an edge label between two neighbouring columns keeps at least this much line
# on each side of its white-out box. 10pt = 20px on a 1920px-wide slide (the 16:9 grid spans 1728px = 858pt of content,
# 1px = 0.497pt) at the layout text size; a figure drawn smaller shortens it in proportion.
EDGE_MIN_RUN = 10.0
LABEL_BOX_PAD = 2.5  # svg.label_box draws its white-out 2.5pt past the text on each side
GUTTER_MAX_SHARE = 0.5  # the gap takes at most half a column; a longer label makes the text smaller (v0.9.10 ratio fit)


def _edge_gutter(base, col_w, cols, edges, size, what):
    """The gap between columns: the old width (base) unless a label on an edge between neighbouring columns needs more,
    label + EDGE_MIN_RUN and the label box padding on each side (architecture zones hug their nodes by 5pt, less than
    EDGE_MIN_RUN, so a label never sits on a zone border and needs nothing extra). Labels of edges
    within one column sit in a row gap and labels of edges over 2+ columns on a detour, so they do not set the gap."""
    lw = max([_label_width(e["label"], size, e["focal"]) for e in edges
              if e["label"] and e["src"] in cols and e["dst"] in cols and abs(cols[e["src"]] - cols[e["dst"]]) == 1] + [0.0])
    fixed = 2 * (EDGE_MIN_RUN + LABEL_BOX_PAD)
    need = lw + fixed if lw else 0.0
    if need <= base:
        return base
    cap = col_w * GUTTER_MAX_SHARE
    if need > cap:
        raise SvgOverflow(f"{what}: an edge label of {lw:.0f}pt needs a {need:.0f}pt gap between columns, more than half a "
                          f"column ({cap:.0f}pt); shorten the label or use a wider cell", lw, max(cap - fixed, 1.0))
    return need


STEM_FIT_MIN = 0.85  # v0.9.12: a gap request may shrink the text to 85% at most (the slide process drawing floor, v0.9.7)
_FIT = {"scale": 1.0}  # the renderer's current overflow-fit scale (set per build), so STEM_FIT_MIN is of the layout size


def _stem_gutter(gutter, stem_need, col_w, what):
    """v0.9.12: the gap that parallel stems and labels beside vertical lines asked for (from a first layout). At most half a
    column: past it, when the text at >= STEM_FIT_MIN of the layout size (overflow fit included, `label=NN%` not) makes
    the labels fit, the text gets smaller (ratio fit);
    otherwise the gap only widens for the channels and the labels left without room are drawn on their line (warned)."""
    need, lw, chan = stem_need
    if need <= gutter:
        return gutter
    cap = col_w * GUTTER_MAX_SHARE
    if need <= cap:
        return need
    fixed = need - lw
    if lw and fixed < cap and _FIT["scale"] * (cap - fixed) / lw >= STEM_FIT_MIN:
        raise SvgOverflow(f"{what}: edge labels of {lw:.0f}pt beside vertical lines need a {need:.0f}pt gap between "
                          f"columns, more than half a column ({cap:.0f}pt); shorten the labels or use a wider cell",
                          lw, cap - fixed)
    return max(gutter, min(cap, chan))


def _row_channels(boxes):
    """y of the free horizontal channels: the middle of each gap between rows of boxes."""
    rows = sorted({b["row"] for b in boxes.values()})
    out = []
    for r, r2 in zip(rows, rows[1:]):
        lo = max(b["y"] + b["h"] for b in boxes.values() if b["row"] == r)
        hi = min(b["y"] for b in boxes.values() if b["row"] == r2)
        if hi > lo:
            out.append((lo + hi) / 2)
    return out


def _detour(pl, p1, p2, boxes, gutter, rects):
    """Paths that keep off every box (gaps between columns, channels between rows); the shortest that is free, or None."""
    (x1, y1), (x2, y2) = p1, p2
    chans = _row_channels(boxes)
    cands = []
    if pl["sa"] in ("left", "right"):
        gx1 = x1 + (gutter / 2 if pl["sa"] == "right" else -gutter / 2)
        gx2 = x2 + (gutter / 2 if pl["sb"] == "right" else -gutter / 2)
        cands.append([(x1, y1), (gx1, y1), (gx1, y2), (x2, y2)])
        for cy in chans:
            cands.append([(x1, y1), (gx1, y1), (gx1, cy), (gx2, cy), (gx2, y2), (x2, y2)])
    else:
        down = pl["sa"] == "bottom"
        a = pl["a"]
        after = [c for c in chans if (c > y1 if down else c < y1)]
        before = [c for c in chans if (c < y2 if down else c > y2)]
        if after and before:
            ry1 = min(after) if down else max(after)
            ry2 = max(before) if down else min(before)
            for gx in (a["x"] + a["w"] + gutter / 2, a["x"] - gutter / 2):
                cands.append([(x1, y1), (x1, ry1), (gx, ry1), (gx, ry2), (x2, ry2), (x2, y2)])

    def cost(pts):
        return sum(abs(q[0] - r[0]) + abs(q[1] - r[1]) for q, r in zip(pts, pts[1:])) + 6.0 * (len(pts) - 2)
    free = [c for c in cands if not path_hits(c, rects)]
    return min(free, key=cost) if free else None


# v0.9.12 parallel stems: vertical runs that share a gap between columns AND overlap in height are drawn at least this far
# apart, 6pt = 12px on a 1920px slide at 1:1 (16:9 content 858pt over 1728px, 1px = 0.497pt; diagram-design rule 3). A figure
# drawn smaller (A4 heading fit, "drawn smaller") shrinks the pitch in proportion, like every other figure measure.
STEM_PITCH = 6.0


COLLINEAR_COST = 3  # two lines on top of each other read as one: worse than a crossing

def _seg_cross(a, b, c, d):
    """1 when two orthogonal segments cross (strictly inside both), COLLINEAR_COST when they run on top of each other."""
    av, cv = abs(a[0] - b[0]) < 0.01, abs(c[0] - d[0]) < 0.01
    if av != cv:
        (v0, v1), (h0, h1) = ((a, b), (c, d)) if av else ((c, d), (a, b))
        x, y = v0[0], h0[1]
        return int(min(h0[0], h1[0]) + 0.01 < x < max(h0[0], h1[0]) - 0.01
                   and min(v0[1], v1[1]) + 0.01 < y < max(v0[1], v1[1]) - 0.01)
    i = 0 if av else 1  # the coordinate shared by a vertical (x) / horizontal (y) run
    j = 1 - i
    return COLLINEAR_COST * int(abs(a[i] - c[i]) < 0.5
                                and min(max(a[j], b[j]), max(c[j], d[j])) - max(min(a[j], b[j]), min(c[j], d[j])) > 0.5)


def _path_cross(p, q):
    return sum(_seg_cross(a, b, c, d) for a, b in zip(p, p[1:]) for c, d in zip(q, q[1:]))


def _stem_span(routed, i, k):
    pts = routed[i][1]
    return min(pts[k][1], pts[k + 1][1]), max(pts[k][1], pts[k + 1][1])


def _stems_overlap(routed, idxs):
    """True when two of the lane's vertical runs share some height (parallel stems), not only the lane x."""
    iv = [_stem_span(routed, i, k) for i, k in idxs]
    return any(min(a[1], b[1]) - max(a[0], b[0]) > 0.5 for m, a in enumerate(iv) for b in iv[m + 1:])


def _free_window(span, covers, need_h):
    """True when `span` (y0, y1) keeps a stretch of need_h clear of every interval in `covers`."""
    cuts = sorted((max(c0, span[0]), min(c1, span[1])) for c0, c1 in covers if c1 > span[0] and c0 < span[1])
    y = span[0]
    for c0, c1 in cuts:
        if c0 - y >= need_h:
            return True
        y = max(y, c1)
    return span[1] - y >= need_h


def _need_gap(need, gap, scalable, chan):
    """Record a gap request: `gap` in all, `scalable` of it label widths (they shrink with the text), `chan` the gap the
    channels need without any label beside them."""
    if gap > need.get("gutter", 0.0):
        need.update(gutter=gap, label=scalable)
    need["chan"] = max(need.get("chan", 0.0), chan)


def _spread_stems(routed, idxs, gutter, size, zpad, need):
    """v0.9.12: give each parallel stem of one lane its own x, STEM_PITCH apart (channel 0 nearest the targets). Of the
    orders of the stems over the channels, the one with the fewest line crossings wins, then the one that leaves every
    labelled stem a place for its label (see plan(): beside it on the target side, v0.9.13 on its last horizontal run,
    or on the source side of the outermost stem), then (v0.9.13) the narrowest gap, then shorter runs nearer the targets. The gap is split so the target side holds a
    label beside the nearest stem (LABEL_SIDE_GAP + label + white-out + zone border zpad) and the source side EDGE_MIN_RUN,
    or a label when the outermost stem carries one there; the group stays centred when the gap allows. What the channels
    and labels need goes to `need` (the builder lays the figure out again with that gap)."""
    x0 = routed[idxs[0][0]][1][idxs[0][1]][0]
    tdir = 1 if sum(1 if routed[i][1][-1][0] > x0 else -1 for i, _ in idxs) >= 0 else -1
    n = len(idxs)
    span = (n - 1) * STEM_PITCH
    spans = [_stem_span(routed, i, k) for i, k in idxs]
    ends = [routed[i][1][k + 1][1] for i, k in idxs]  # height of each stem's last horizontal run (into the target)
    labels = [routed[i][0] for i, _ in idxs]
    lws = [_label_width(e["label"], size, e["focal"]) if e["label"] else 0.0 for e in labels]
    lhs = [size * 1.35 + (len(_label_lines(e["label"])) - 1) * size * 1.2 + 4.0 if e["label"] else 0.0 for e in labels]
    members = {i for i, _ in idxs}
    others = [pts for j, (_, pts) in enumerate(routed) if j not in members]
    if need is not None:
        need.setdefault("spread", set()).update(id(routed[i][0]) for i in members)

    # v0.9.13: a stem's last horizontal run can carry its label only when no other horizontal line runs within half a
    # label height of it between the group's channels and the target (the label sits on the run with a white-out box)
    flat = [(min(a[0], b[0]), max(a[0], b[0]), a[1]) for pts in [p for _, p in routed] for a, b in zip(pts, pts[1:])
            if abs(a[1] - b[1]) < 0.01 and abs(a[0] - b[0]) > 0.5]

    def _h_free(g):
        i, k = idxs[g]
        tx, y = routed[i][1][-1][0], ends[g]
        far = x0 - tdir * (span + STEM_PITCH)  # the runs reach as far as the outermost channel once the stems spread
        lo, hi = min(far, tx), max(far, tx)
        own = {(min(a[0], b[0]), max(a[0], b[0]), a[1]) for a, b in zip(routed[i][1], routed[i][1][1:])}
        return not any(x1 < hi - 0.5 and x2 > lo + 0.5 and abs(yy - y) < lhs[g] / 2 + 2.0
                       for x1, x2, yy in flat if (x1, x2, yy) not in own)
    h_free = [_h_free(g) if lws[g] else True for g in range(n)]

    def xs_for(near):
        return [near - tdir * STEM_PITCH * m for m in range(n)]

    def paths(order, xs):
        out = {i: list(routed[i][1]) for i in members}
        for m, g in enumerate(order):
            i, k = idxs[g]
            out[i][k], out[i][k + 1] = (xs[m], out[i][k][1]), (xs[m], out[i][k + 1][1])
        return out

    def plan(order):
        """Where each labelled stem's label goes and the gap that takes: per channel 't' (beside the stem on the target
        side, where the stems nearer the target are absent), 'h' (v0.9.13: on the stem's last horizontal run, between the
        stems that cross it and the target), 's' (source side of the outermost stem) or '' (no label). The target-side room
        is measured from the nearest channel, so a stem m channels out needs m x STEM_PITCH less (v0.9.13). Returns
        (kinds, room_t, room_s, label widths on the target side, on the source side)."""
        kinds, req_t, req_s, lw_t, lw_s = [], [zpad + EDGE_MIN_RUN], zpad + EDGE_MIN_RUN, 0.0, 0.0
        side_t = LABEL_SIDE_GAP + LABEL_BOX_PAD + 1.0
        for m, g in enumerate(order):
            if not lws[g]:
                kinds.append("")
                continue
            if _free_window(spans[g], [spans[h] for h in order[:m]], lhs[g]):
                kinds.append("t")
                req_t.append(zpad + side_t + lws[g] - m * STEM_PITCH)
                lw_t = max(lw_t, lws[g])
                continue
            # 'h': the last horizontal run goes from the stem to the target; stems nearer the target that span its height
            # cross it, so the label sits past the one nearest the target (j), LABEL_SIDE_GAP clear of it
            cut = [j for j in range(m) if spans[order[j]][0] + 0.5 < ends[g] < spans[order[j]][1] - 0.5]
            j = min(cut) if cut else m
            h_req = zpad + LABEL_SIDE_GAP + lws[g] + 2 * LABEL_BOX_PAD + 1.0 - j * STEM_PITCH
            s_ok = m == n - 1  # nothing lies outside the outermost stem
            s_req = zpad + side_t + lws[g]
            if not h_free[g]:
                kinds.append("s" if s_ok else None)
                if s_ok:
                    req_s, lw_s = max(req_s, s_req), max(lw_s, lws[g])
                continue
            # the outermost stem: its source side when that asks less gap in all than the horizontal run (v0.9.12 choice)
            if s_ok and s_req - req_s <= max(h_req - max(req_t), 0.0):
                kinds.append("s")
                req_s, lw_s = max(req_s, s_req), max(lw_s, lws[g])
            else:
                kinds.append("h")
                req_t.append(h_req)
                lw_t = max(lw_t, lws[g])
        return kinds, max(req_t), req_s, lw_t, lw_s

    def score(order):
        ps = list(paths(order, xs_for(x0 + tdir * span / 2)).values())
        c = sum(_path_cross(p, q) for p in ps for q in others)
        c += sum(_path_cross(ps[a], ps[b]) for a in range(len(ps)) for b in range(a + 1, len(ps)))
        kinds, rt, rs, _, _ = plan(order)
        return c, kinds.count(None), round(rt + rs, 3), [spans[g][1] - spans[g][0] for g in order]  # v0.9.13: then the narrowest gap
    orders = itertools.permutations(range(n)) if n <= 6 else [sorted(range(n), key=lambda g: spans[g][1] - spans[g][0])]
    best = min(orders, key=score)
    _, room_t, room_s, lw_t, lw_s = plan(best)
    total = room_s + span + room_t
    if need is not None:
        _need_gap(need, total, lw_t + lw_s, 2 * (zpad + EDGE_MIN_RUN) + span)
    if total <= gutter:
        tr = min(max((gutter - span) / 2, room_t), gutter - span - room_s)  # target-side room: centred when it fits
    else:  # too narrow for every label: the target side first (it serves the most stems), the source side keeps its run
        tr = max(min(room_t, gutter - span - zpad - EDGE_MIN_RUN), zpad + EDGE_MIN_RUN)
    for i, pts in paths(best, xs_for(x0 + tdir * (gutter / 2 - tr))).items():
        routed[i][1] = pts


def _route(edges, boxes, gutter, label_size=None, zpad=0.0, need=None):
    """Give every edge an orthogonal path between box sides; spread ports that share a side. A path that would cross a
    box is re-routed through the gaps between columns and the channels between rows (v0.9.10). Vertical runs that share a
    gap and overlap in height get their own channels STEM_PITCH apart (v0.9.12, with label_size); the gap they need
    goes to `need` (zpad: the zone border inset)."""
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
    hlanes = {}
    routed = []
    rects = [(b["x"], b["y"], b["w"], b["h"]) for b in boxes.values()]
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
                pts = [(x1, y1), (mx, y1), (mx, y2), (x2, y2)]
        else:
            if abs(x1 - x2) < 0.5:
                pts = [(x1, y1), (x2, y2)]
            else:
                my = (y1 + y2) / 2
                pts = [(x1, y1), (x1, my), (x2, my), (x2, y2)]
        if path_hits(pts, rects):
            alt = _detour(pl, (x1, y1), (x2, y2), boxes, gutter, rects)
            if alt:
                pts = alt
            else:
                print(f"[report-design] diagram: edge {pl['e']['src']} > {pl['e']['dst']} crosses a box; no free route "
                      f"through the gaps between columns and rows", file=sys.stderr)
        # nudge lanes: vertical segments in a gap between columns, horizontal ones in a channel between rows
        for k in range(1, len(pts) - 2):
            (ax, ay), (bx, by) = pts[k], pts[k + 1]
            if abs(ax - bx) < 0.01 and (pl["sa"] in ("left", "right") or len(pts) > 4):
                lanes.setdefault(round(ax), []).append((i, k))
            elif abs(ay - by) < 0.01 and len(pts) > 4:
                hlanes.setdefault(round(ay), []).append((i, k))
        routed.append([pl["e"], pts])
    for key, idxs in lanes.items():  # nudge edges that share a vertical lane
        if len(idxs) < 2:
            continue
        if label_size is not None and _stems_overlap(routed, idxs):  # v0.9.12: parallel stems, one channel each
            _spread_stems(routed, idxs, gutter, label_size, zpad, need)
            continue
        for n, (i, k) in enumerate(idxs):
            off = (n - (len(idxs) - 1) / 2) * 3.0
            pts = routed[i][1]
            pts[k] = (pts[k][0] + off, pts[k][1])
            pts[k + 1] = (pts[k + 1][0] + off, pts[k + 1][1])
    for key, idxs in hlanes.items():  # ... and a shared channel between rows
        if len(idxs) < 2:
            continue
        for n, (i, k) in enumerate(idxs):
            off = (n - (len(idxs) - 1) / 2) * 3.0
            pts = routed[i][1]
            pts[k] = (pts[k][0], pts[k][1] + off)
            pts[k + 1] = (pts[k + 1][0], pts[k + 1][1] + off)
    return routed


# v0.9.11 edge label on a vertical segment: beside the line, not on it (diagram-design rule 2). The text starts this far
# from the line, 4pt = 8px on a 1920px slide (1px = 0.497pt), inside rule 2's 6-10px; its white-out (LABEL_BOX_PAD)
# then ends 1.5pt short of the line, so the line is never masked or crossed.
LABEL_SIDE_GAP = 4.0


def _draw_edges(svg, routed, boxes=None, warn=True):
    """Edges, then their labels. A label on a horizontal segment sits on the line (above it, on a white-out box); on a
    vertical segment it sits beside the line, right side first, then left (v0.9.11): when the old place (on the line, the
    first spot clear of earlier labels) is on a vertical segment, the first side spot along the edge's vertical segments
    whose box clears every node, earlier label, line and zone border and (v0.9.12) is nearer its own line than any other
    is taken; with none free the old place stays, with a warning. Labels whose old place is on a horizontal segment are
    unchanged. v0.9.12: before anything is drawn, a vertical line whose label has no side place moves sideways within its
    gap (nearest first, no new crossing, off every node) to the first x where it has one. v0.9.13: a label still without a
    side place tries its own horizontal runs before the line. Returns (labels left on their line, warned here unless
    warn=False as the builders warn after their final layout; labels with no side place, for the gap request)."""
    p, s = svg.p, svg.s
    placed = []  # label boxes already drawn (x0, y0, x1, y1): a later label never sits on an earlier one (v0.9.7)
    failed = []  # v0.9.12: edges whose label is left on its vertical line (warned)
    no_side = []  # v0.9.13: edges whose label found no side place (on its horizontal run or on the line): gap request

    def _box(cx, y, label, focal):
        nl = len(_label_lines(label))
        extra = (nl - 1) * s["label"] * 1.2
        tw = _label_width(label, s["label"], focal)
        return (cx - tw / 2 - 2.5, y - s["label"] * 0.95 - extra, cx + tw / 2 + 2.5, y - s["label"] * 0.95 + s["label"] * 1.35)

    def _clear(bx):
        return all(bx[2] + 2.0 <= q[0] or q[2] + 2.0 <= bx[0] or bx[3] + 2.0 <= q[1] or q[3] + 2.0 <= bx[1] for q in placed)

    nodes = [(b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]) for b in (boxes or {}).values()]
    borders = []
    for rx, ry, rw, rh, _ in svg.regions:  # zone / group borders: a side label must not mask them either
        borders += [((rx, ry), (rx, ry + rh)), ((rx + rw, ry), (rx + rw, ry + rh)), ((rx, ry), (rx + rw, ry)),
                    ((rx, ry + rh), (rx + rw, ry + rh))]
    segs_all = [sg for _, pts in routed for sg in zip(pts, pts[1:])] + borders

    def _dist(bx, a, b):
        dx = max(min(a[0], b[0]) - bx[2], bx[0] - max(a[0], b[0]), 0.0)
        dy = max(min(a[1], b[1]) - bx[3], bx[1] - max(a[1], b[1]), 0.0)
        return (dx * dx + dy * dy) ** 0.5

    def _free(bx, own=None, segs=None):
        """Side spot: inside the panel, off every node (2pt), every earlier label, every line and zone border (no crossing);
        v0.9.12: and nearer its own line (own = (edge, points)) than any other line by LABEL_SIDE_GAP, so it reads as that
        line's label."""
        if bx[0] < 2.0 or bx[2] > svg.w - 2.0:
            return False
        if any(bx[2] + 2.0 > q[0] and q[2] + 2.0 > bx[0] and bx[3] + 2.0 > q[1] and q[3] + 2.0 > bx[1] for q in nodes):
            return False
        if not _clear(bx) or any(_seg_hits(a, b, (bx[0], bx[1], bx[2] - bx[0], bx[3] - bx[1]), 0.5)
                                 for a, b in (segs_all if segs is None else segs)):
            return False
        if own is not None:
            d_own = min(_dist(bx, a, b) for a, b in zip(own[1], own[1][1:]))
            if any(_dist(bx, a, b) < d_own + LABEL_SIDE_GAP for e2, q in routed if e2 is not own[0] for a, b in zip(q, q[1:])):
                return False
        return True

    def _spots(e, sg):
        """Label anchors (cx, y) along one segment, best first: the old choice (nearest the middle, off zone borders)."""
        (xa, ya), (xb, yb) = sg
        half = _label_width(e["label"], s["label"], e["focal"]) / 2 + 3.5
        if abs(ya - yb) < 0.5:
            edges_x = [x for rx, ry, rw, rh, _ in svg.regions if ry <= ya <= ry + rh for x in (rx, rx + rw)]
            lo, hi = min(xa, xb) + half, max(xa, xb) - half
            mid = (xa + xb) / 2
            if lo > hi:
                return [(mid, ya - 2.2)]
            steps = [lo + (hi - lo) * k / 40 for k in range(41)]
            free = [x for x in steps if all(abs(x - bx) > half for bx in edges_x)]
            return [(x, ya - 2.2) for x in sorted(free or [mid], key=lambda x: abs(x - mid))]
        edges_y = [y for rx, ry, rw, rh, _ in svg.regions if rx <= xa <= rx + rw for y in (ry, ry + rh)]
        nl = len(_label_lines(e["label"]))
        hh = s["label"] * 0.8 + (nl - 1) * s["label"] * 0.6
        lo, hi = min(ya, yb) + hh, max(ya, yb) - hh
        mid = (ya + yb) / 2
        shift = s["label"] * 0.35 + (nl - 1) * s["label"] * 0.6
        if lo > hi:
            return [(xa, mid + shift)]
        steps = [lo + (hi - lo) * k / 40 for k in range(41)]
        free = [y for y in steps if all(abs(y - by) > hh for by in edges_y)]
        return [(xa, y + shift) for y in sorted(free or [mid], key=lambda y: abs(y - mid))]

    def _side(e, sg, c):
        """A vertical-segment spot moved beside the line: right, then left (text LABEL_SIDE_GAP from the line)."""
        (xa, ya), (xb, yb) = sg
        off = LABEL_SIDE_GAP + _label_width(e["label"], s["label"], e["focal"]) / 2
        return [(xa + off, c[1]), (xa - off, c[1])]

    def _place(e, pts):
        """(old place on its line, is it on a vertical segment, side spot or None)."""
        segs = sorted(zip(pts, pts[1:]), key=lambda sg: -(abs(sg[0][0] - sg[1][0]) + abs(sg[0][1] - sg[1][1])))
        # the old place first (on the line, white-out box); only when it is on a vertical segment, a spot beside one
        on_line = [(c, abs(sg[0][0] - sg[1][0]) < 0.5, sg) for sg in segs for c in _spots(e, sg)]
        old = next((o for o in on_line if _clear(_box(o[0][0], o[0][1], e["label"], e["focal"]))), on_line[0])
        if not old[1]:
            return old[0], False, None
        side = [d for c, v, sg in on_line if v for d in _side(e, sg, c)]
        return old[0], True, next((d for d in side if _free(_box(d[0], d[1], e["label"], e["focal"]), (e, pts))), None)

    def _hrun(e, pts):
        """v0.9.13: a spot on one of the edge's own horizontal runs (on the line, white-out box, as a horizontal label),
        the run into the target first: clear of every other line, node, earlier label and zone border, and nearer its
        own line than any other by LABEL_SIDE_GAP. None when there is none."""
        own = set(zip(pts, pts[1:]))
        segs = [sg for sg in segs_all if sg not in own]
        runs = [sg for sg in zip(pts, pts[1:]) if abs(sg[0][1] - sg[1][1]) < 0.01 and abs(sg[0][0] - sg[1][0]) > 0.5]
        runs.sort(key=lambda sg: (sg[1] != pts[-1], -abs(sg[0][0] - sg[1][0])))
        return next((c for sg in runs for c in _spots(e, sg)
                     if _free(_box(c[0], c[1], e["label"], e["focal"]), (e, pts), segs)), None)

    def _shift(n, e, pts):
        """v0.9.12: the edge's points with one vertical run moved sideways (1pt steps, nearest first, up to 60pt; both
        turns kept at least STUB long, off every node, no more crossings than before) to the first x whose run has a free
        side spot for the label; None when there is no such x."""
        others = [q for m, (_, q) in enumerate(routed) if m != n]
        base = sum(_path_cross(pts, q) for q in others)
        rects = [(x0, y0, x1 - x0, y1 - y0) for x0, y0, x1, y1 in nodes]
        fixed = [sg for q in others for sg in zip(q, q[1:])] + borders
        border_set = set(borders)
        for k in sorted(range(1, len(pts) - 2), key=lambda k: -abs(pts[k][1] - pts[k + 1][1])):
            (xa, ya), (xb, yb) = pts[k], pts[k + 1]
            if abs(xa - xb) > 0.01 or abs(ya - yb) < 1.0:
                continue
            xp, xn = pts[k - 1][0], pts[k + 2][0]
            for d in sorted((v for v in range(-60, 61) if v), key=abs):
                nx = xa + d
                if (nx - xp) * (xa - xp) <= 0 or abs(nx - xp) < STUB or (xn - nx) * (xn - xa) <= 0 or abs(xn - nx) < STUB:
                    continue
                q = list(pts)
                q[k], q[k + 1] = (nx, ya), (nx, yb)
                if path_hits(q, rects) or sum(_path_cross(q, o) for o in others) > base:
                    continue
                y0, y1 = min(ya, yb), max(ya, yb)
                if any(abs(a2[0] - b2[0]) < 0.01 and min(max(a2[1], b2[1]), y1) - max(min(a2[1], b2[1]), y0) > 0.5
                       and abs(a2[0] - nx) < (LABEL_SIDE_GAP if (a2, b2) in border_set else STEM_PITCH)
                       for a2, b2 in fixed):  # keeps the stem pitch to other lines and clear of zone borders
                    continue
                sg = (q[k], q[k + 1])
                segs = fixed + list(zip(q, q[1:]))
                if any(_free(_box(d2[0], d2[1], e["label"], e["focal"]), (e, q), segs)
                       for c in _spots(e, sg)[:12] for d2 in _side(e, sg, c)):
                    return q
        return None

    for n, (e, pts) in enumerate(routed):  # v0.9.12: move a lone vertical line whose label has no side place
        if e["label"]:
            _, vertical, side = _place(e, pts)
            if vertical and side is None:
                moved = _shift(n, e, pts)
                if moved:
                    routed[n][1] = moved
                    segs_all[:] = [sg for _, q in routed for sg in zip(q, q[1:])] + borders
    for e, pts in routed:
        color = p["accent"] if e["focal"] else p["muted"]
        svg.arrow(pts, color, 0.95 if e["focal"] else 0.8, dashed=e["dashed"])
    for e, pts in routed:
        if not e["label"]:
            continue
        old, vertical, pick = _place(e, pts)
        if not vertical:
            pick = old
        elif pick is None:
            no_side.append(e)
            pick = _hrun(e, pts)  # v0.9.13: no side place -> on its own horizontal run, before falling back to the line
            if pick is None:
                pick = old
                failed.append(e)
        cx, y = pick
        placed.append(_box(cx, y, e["label"], e["focal"]))
        color = p["accent"] if e["focal"] else p["muted"]
        svg.label_box(cx, y, e["label"], s["label"], color, bold=e["focal"])
    if warn:
        _warn_labels(failed)
    return failed, no_side


def _warn_labels(failed):
    for e in failed:
        print(f"[report-design] diagram: edge label '{e['label']}' ({e['src']} > {e['dst']}) has no free place beside "
              f"its vertical line; drawn on the line. Widen the gap (fewer columns, shorter label)", file=sys.stderr)


def _label_gap(need, no_side, size, zpad, gutter):
    """v0.9.12: a label with no side place on a lone vertical line (not one of the parallel stems) asks for a gap that
    holds it beside its line on either side of the centred line, also when v0.9.13 put it on its horizontal run (the
    wider gap still brings it beside its line, as in v0.9.12); the parallel stems' own request is already in `need`."""
    for e in no_side:
        if id(e) in need.get("spread", ()):
            continue
        lw = _label_width(e["label"], size, e["focal"])
        _need_gap(need, 2 * (zpad + LABEL_SIDE_GAP + lw + LABEL_BOX_PAD + 1.0), 2 * lw, gutter)


_CJK = re.compile(r"[\u1100-\u11ff\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")


# v0.9.11 word_break: set by build_svg_diagram(word_break=True), the renderer's fallback when an identifier does not fit
# even at the 4.0pt text floor; an over-wide identifier may then break after ':', '_', '-', '.' or '/'.
_WORD_BREAK = {"on": False}
_SEP_PIECE = re.compile(r"[^:_\-./]+[:_\-./]*|[:_\-./]+")


def _sep_pieces(word, size, limit, path):
    """An identifier split into lines that fit, breaking only after a separator (: _ - . /), never inside a part."""
    lines, cur = [], ""
    for piece in _SEP_PIECE.findall(word):
        if _measure(cur + piece, size) <= limit:
            cur += piece
            continue
        if cur:
            lines.append(cur)
        if _measure(piece, size) > limit:
            raise SvgWordOverflow(f"{path}: '{piece}' in '{word}' is wider than its box ({limit:.0f}pt) even when the "
                                  f"identifier breaks after : _ - . /", _measure(piece, size), limit)
        cur = piece
    return lines, cur


def _wrap(text, size, limit, max_lines, path):
    """Break text into at most max_lines lines that fit limit (after spaces, '·' or ',', then any character).
    v0.9.11: a token without CJK letters (an identifier such as act:repeated_message_guard, or a Latin word) is never cut:
    wider than the box, it overflows (SvgOverflow) and the ratio fit lays the figure out with smaller text. A token with
    Hangul/CJK letters still breaks by characters (CJK line breaking)."""
    lines, cur = [], ""
    tokens = re.findall(r"[^\s·,]+[·,]?\s*|[·,]\s*", text)  # break after spaces, '·' and ','

    for tok in tokens:
        if _measure((cur + tok).rstrip(), size) <= limit:
            cur += tok
            continue
        if cur:
            lines.append(cur.rstrip())
            cur = ""
        word = tok.rstrip().rstrip("·,")
        if _measure(tok.rstrip(), size) > limit and not _CJK.search(word):
            if not _WORD_BREAK["on"]:
                raise SvgWordOverflow(f"{path}: '{word}' is wider than its box ({limit:.0f}pt) and is not split inside the word",
                                      _measure(tok.rstrip(), size), limit)
            done, rest = _sep_pieces(tok.rstrip(), size, limit, path)  # fallback below the floor: after separators only
            lines.extend(done)
            tok = rest + tok[len(tok.rstrip()):]
        while _measure(tok.rstrip(), size) > limit:  # a long Hangul/CJK word: cut by characters
            k = len(tok)
            while k > 1 and _measure(tok[:k], size) > limit:
                k -= 1
            lines.append(tok[:k])
            tok = tok[k:]
        cur = tok
    if cur.strip():
        lines.append(cur.rstrip())
    if len(lines) > max_lines:
        raise SvgOverflow(f"{path}: text '{text}' needs more than {max_lines} lines in its box ({limit:.0f}pt); shorten it",
                          *_wrap_need(lines, size, max_lines))
    return lines


NO_LINE_START = set("·,.;:!?)]}）］｝」』〉》%")  # never begin a line
NO_LINE_END = set("([{（［｛「『〈《")  # never end a line


def _cut_long_word(word, size, limit):
    """Split one over-wide word into pieces that fit: prefer after '·' or ',', respect the line-start/end bans and
    never leave a single character on the last piece."""
    pieces = []
    while word and _measure(word, size) > limit:  # v0.9.11: `word and` - a limit <= 0 (very narrow cell) looped on ""
        k = len(word)
        while k > 1 and _measure(word[:k], size) > limit:
            k -= 1
        pref = max([i + 1 for i, c in enumerate(word[:k]) if c in "·,"] + [0])  # a natural break inside the piece
        if pref >= max(2, k // 2) and pref < len(word):
            k = pref
        while k > 1 and (word[k - 1] in NO_LINE_END or word[k] in NO_LINE_START):
            k -= 1
        if len(word) - k == 1 and k > 2:  # avoid a one-character orphan tail
            k -= 1
        pieces.append(word[:k])
        word = word[k:]
    if word:
        pieces.append(word)
    return pieces


def _balance_words(words, size, limit):
    """Lines of whole words (space-separated) with the fewest lines and then the most even widths."""
    n = len(words)
    width = lambda i, j: _measure(" ".join(words[i:j]), size)  # noqa: E731
    greedy, i = 0, 0
    while i < n:
        j = i + 1
        while j < n and width(i, j + 1) <= limit:
            j += 1
        greedy, i = greedy + 1, j
    if greedy == 1:
        return [" ".join(words)]
    INF = float("inf")
    best = {(0, 0): (0.0, 0.0, None)}  # (lines used, words used) -> (max width, sum of squares, previous)
    for used in range(1, greedy + 1):
        for j in range(1, n + 1):
            cand = None
            for i in range(used - 1, j):
                prev = best.get((used - 1, i))
                if prev is None:
                    continue
                w = width(i, j)
                if w > limit:
                    continue
                key = (max(prev[0], w), prev[1] + w * w)
                if cand is None or key < cand[:2]:
                    cand = (key[0], key[1], i)
            if cand:
                best[(used, j)] = cand
    if (greedy, n) not in best:
        return None
    out, j = [], n
    for used in range(greedy, 0, -1):
        i = best[(used, j)][2]
        out.append(" ".join(words[i:j]))
        j = i
    return out[::-1]


def _wrap_words(text, size, limit, max_lines, path):
    """Process description/tool text: a literal \\n forces a line break; each part is wrapped at spaces (whole words,
    balanced line lengths); a word wider than the box is cut by characters. Over max_lines is an error."""
    parts = _forced_lines(text, path, "text", max_lines)
    lines = []
    for part in parts:
        words = part.split()
        if not words:
            continue
        if _measure(" ".join(words), size) <= limit:
            lines.append(" ".join(words))
            continue
        balanced = None if any(_measure(w, size) > limit for w in words) else _balance_words(words, size, limit)
        if balanced is None:  # a long word: greedy with character cuts
            cur = ""
            for w in words:
                if _measure(w, size) > limit:
                    if cur:
                        lines.append(cur)
                        cur = ""
                    pieces = _cut_long_word(w, size, limit)
                    lines.extend(pieces[:-1])
                    cur = pieces[-1]
                elif cur and _measure(cur + " " + w, size) <= limit:
                    cur += " " + w
                else:
                    if cur:
                        lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
        else:
            lines.extend(balanced)
    if len(lines) > max_lines:
        raise SvgOverflow(f"{path}: text '{text}' needs more than {max_lines} lines in its box ({limit:.0f}pt); shorten it",
                          *_wrap_need(lines, size, max_lines))
    return lines


def _wrap_need(lines, size, max_lines):
    """(need, avail) for a text over its line count (v0.9.10): the whole text width against the width the allowed lines
    actually took when wrapped (line breaks waste the rest of each line), so avail / need < 1 is the text scale estimate."""
    need = sum(_measure(ln, size) for ln in lines)
    return need, sum(_measure(ln, size) for ln in lines[:max_lines])


def _check(text, size, limit, path, bold=False):
    if _measure(text, size, bold) > limit:
        raise SvgOverflow(f"{path}: text '{text}' does not fit its box ({limit:.0f}pt); shorten it", _measure(text, size, bold), limit)


# v0.9.11 fill=height: the panel is made `to` tall and the content moved down by `dy` (half the height the growable parts
# could not take), so the frame reaches the bottom of its slide body / cell and the content sits in its middle.
_FILL = {"dy": 0.0, "to": None}
FILL_NODE_MAX = 0.6  # fill=height: a node / matrix row grows to at most 1.6x its height; row gaps and lanes are not capped


def _panel(svg, eyebrow):
    p, s = svg.p, svg.s
    top = 8.0
    if eyebrow:
        top = 8.0 + s["eyebrow"] + 8.0
    return top + _FILL["dy"]


def _finish(svg, eyebrow, content_h):
    p, s = svg.p, svg.s
    h = max(content_h + 8.0, _FILL["to"] or 0.0)
    svg.out.insert(0, "")
    panel = []
    panel.append(f'<rect x="0.4" y="0.4" width="{svg.w - 0.8:.2f}" height="{h - 0.8:.2f}" rx="5" '
                 f'fill="{p["paper"]}" stroke="{p["rule"]}" stroke-width="0.6"/>')
    if eyebrow:
        panel.append(f'<text x="10" y="{8 + s["eyebrow"]:.2f}" font-size="{s["eyebrow"]:.2f}" font-weight="bold" '
                     f'fill="{p["muted"]}">{escape(eyebrow)}</text>')
    svg.out[0:1] = panel
    return svg.svg(h)


def _mix(hex_color, amount):
    """Blend a palette colour toward white (amount = share of the colour kept)."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02X%02X%02X" % tuple(round(255 - (255 - c) * amount) for c in (r, g, b))


STRIPE_W, STRIPE_GAP = 1.4, 0.9


def _resolve_kinds(data, p, where):
    """One place that turns '~name' node references into legend entries (architecture and process alike).

    Lookup per name: a `kinds:` line of the block, else a project concept TTL, else a built-in concept.
    A `kinds:` name that also exists in a project concept file is a conflict (error). Returns
    (kinds [(key, label, colour)], extras {key: {dash, stripes}}); legend order = kinds: lines, then
    concepts by first use.
    """
    kinds = list(data.get("kinds", []))
    cs = p.get("concepts") or {"project": {}, "builtin": {}}
    extras, keys = {}, {k[0] for k in kinds}
    for nd in data["nodes"]:
        name = nd.get("kind")
        if not name:
            continue
        if name in {k[0] for k in data.get("kinds", [])}:
            if name in cs["project"]:
                raise SvgDiagramError(f"{nd['path']}: kind '~{name}' is declared by a kinds: line and by the project "
                                      f"concepts file ({cs['project'][name]['source']}); remove one of them")
            continue
        if name in keys:
            continue
        concept = cs["project"].get(name) or cs["builtin"].get(name)
        if concept is None:
            known = ", ".join(list(cs["project"]) + [n for n in cs["builtin"] if n not in cs["project"]])
            raise SvgDiagramError(f"{nd['path']}: kind '~{name}' is not defined (kinds: line, concept file or "
                                  f"built-in concept; known concepts: {known})")
        keys.add(name)
        kinds.append((name, concept["label"], concept["color"], concept.get("chip")))
        extras[name] = {"dash": concept["dash"], "stripes": concept["stripes"]}
    if len(kinds) > MAX_KINDS:
        raise SvgDiagramError(f"{where}: {len(kinds)} kinds in use; at most {MAX_KINDS} are allowed")
    return kinds, extras


def _kind_styles(kinds, p, extras=None, mode="full"):
    """Per-kind look from the theme palette only (no accent: it stays reserved for focal marks).

    Print-safe cues besides fill: border dash pattern and the number of left stripes (1..4).
    """
    base = [
        ("#FFFFFF", p["ink"]),
        (_mix(p["muted"], 0.18), p["muted"]),
        (p["paper_2"], p["soft"]),
        (_mix(p["ink"], 0.14), p["ink"]),
        ("#FFFFFF", p["muted"]),
        (p["paper_2"], p["ink"]),
    ]
    dashes = [None, "3,2", "1,1.8", "6,1.8,1.2,1.8", "8,2.4", "2,2,2,2,6,2"]
    out, chips = {}, {}
    for i, (key, label, color, chip) in enumerate(kinds):
        if isinstance(color, str):
            viz = p.get("viz", {})
            if color not in viz:
                raise SvgDiagramError(f"diagram(architecture).kinds: theme has no visualization colour '{color}'")
            color = viz[color]
        if color:
            fill, band, line = color["face"], color["band"], color["line"]
        else:
            (fill, band), line = base[i], p["ink"]
        ex = (extras or {}).get(key, {})
        out[key] = {"fill": fill, "band": band, "line": line, "dash": ex.get("dash") or dashes[i],
                    "stripes": ex.get("stripes") or i % 4 + 1, "label": label, "mode": mode,
                    "chip": chip or key[:3].upper()}
        if mode != "full":  # white card; the kind shows as a chip (letters) or a left band (stripe count), not as a fill
            out[key]["fill"] = "#FFFFFF"
            out[key]["line"] = p["ink"]
            if color:
                out[key]["chip_fill"] = line
            else:
                out[key]["chip_fill"] = band
            if mode == "chip":
                out[key]["dash"] = None
                if out[key]["chip"] in chips:
                    raise SvgDiagramError(f"diagram(architecture).kinds: chip '{out[key]['chip']}' is used by kinds "
                                          f"'{chips[out[key]['chip']]}' and '{key}'; give each kind its own chip (:XXX)")
                chips[out[key]["chip"]] = key
    return out


def _stripes_width(n, k=1.0):
    return n * STRIPE_W * k + max(n - 1, 0) * STRIPE_GAP * k


def _draw_stripes(svg, x, y, h, color, n, k=1.0, inset=3.5):
    for i in range(n):
        svg.rect(x + 2.4 + i * (STRIPE_W + STRIPE_GAP) * k, y + inset, STRIPE_W * k, h - 2 * inset, fill=color)


def _draw_kind_legend(svg, styles, top, width, pad, path, centered=False):
    """Colour/border/stripe swatches + labels under the picture; wraps to new rows, returns the height used."""
    s, p = svg.s, svg.p
    size = s["legend"]
    sw_h = size * 1.35
    row_h = size * 1.35 + 4.0
    x, y, rows = pad, top, 1
    for key, st in styles.items():
        sw_w = 17.0
        if st["mode"] == "chip":
            sw_w = max(17.0, _measure(st["chip"], s["chip"], True) + 7.0)
        item_w = sw_w + 4 + _measure(st["label"], size)
        if item_w > width - 2 * pad:
            raise SvgOverflow(f"{path}: kind label '{st['label']}' is wider than the picture; shorten it", item_w, width - 2 * pad)
        if x > pad and x + item_w > width - pad:
            x, y, rows = pad, y + row_h, rows + 1
        if st["mode"] == "chip":
            svg.rect(x, y, sw_w, sw_h, fill=st["chip_fill"], rx=2)
            if centered:  # process: letters centred in the chip; architecture keeps its original baseline
                svg.chip_text(x + sw_w / 2, y, sw_h, st["chip"], s["chip"], "#FFFFFF", bold=True)
            else:
                svg.text(x + sw_w / 2, y + sw_h * 0.72, st["chip"], s["chip"], "#FFFFFF", bold=True, anchor="middle")
        else:
            svg.rect(x, y, sw_w, sw_h, fill=st["fill"], stroke=st["line"], sw=0.7, rx=2, dash=st["dash"])
            sx = x + 1.6
            for i in range(st["stripes"]):
                kk = 1.5 if st["mode"] == "band" else 1.0
                svg.rect(sx + i * (STRIPE_W * 0.75 + 0.6) * kk, y + 1.8, STRIPE_W * 0.75 * kk, sw_h - 3.6, fill=st["band"])
        svg.text(x + sw_w + 4, y + sw_h * 0.75, st["label"], size, p["muted"])
        x += item_w + 14
    return rows * row_h


# 16:9 architecture nodes (v0.9.3): a title that does not fit on one line wraps to 2, a subtitle may take 3 lines (A4: 1 and 2).
# Every node box grows to the tallest text, so nothing overlaps or is cut; the whole diagram must stay under this height
# (slide figure box ~318pt -> text >= ~91% of the normal slide size), otherwise it is rejected with a clear error.
ARCH_SLIDE_TITLE_LINES = 2
ARCH_SLIDE_BODY_LINES = 3
ARCH_SLIDE_EXPANDED_MAX_H = 350.0


def _arch_title_lines(title, size, limit, path, presentation):
    """Title lines: one line as before; on slides a too-wide title wraps (after spaces, '·' or ',') into at most 2 lines."""
    if _measure(title, size, True) <= limit or not presentation:
        _check(title, size, limit, path, bold=True)
        return [title]
    lines = _wrap(title, size, limit * 0.94, ARCH_SLIDE_TITLE_LINES, path)
    for ln in lines:
        _check(ln, size, limit, path, bold=True)
    return lines


def build_architecture(data, width, palette, sizes, presentation=False, gap_extra=0.0, node_extra=0.0, fill=False,
                       stem_need=None):
    relayout = (presentation, gap_extra, node_extra, fill)  # kept for the v0.9.12 second layout (`fill` is reused below)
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
    label_w = max([_label_width(e["label"], s["label"], e["focal"]) for e in data["edges"] if e["label"]] + [0])
    kinds, kextra = _resolve_kinds(data, p, "diagram(architecture).kinds")
    kmode = data.get("kind_style", "full")
    kstyle = _kind_styles(kinds, p, kextra, kmode) if kinds else {}
    chip_mode = kmode == "chip" and bool(kstyle)
    chip_h = s["chip"] + 4.2 if chip_mode else 0.0
    sk = 1.9 if kmode == "band" else 1.0  # band mode: wider bars so the kind reads at a glance
    tx = 7.0 if chip_mode or not kinds else max(7.0, 6.0 + _stripes_width(max(st["stripes"] for st in kstyle.values()), sk))  # clears the stripes
    # zones hug their nodes (5pt), so the gutter must hold a label between two zone borders
    gutter = min(max(col_w * 0.2, 22.0, label_w + (20.0 if data["groups"] else 10.0)), col_w * 0.45)
    gutter = _edge_gutter(gutter, col_w, {n["title"]: n["col"] for n in data["nodes"]}, data["edges"], s["label"],
                          "diagram(architecture)")
    if stem_need:  # v0.9.12: second layout with the gap the parallel stems asked for
        gutter = _stem_gutter(gutter, stem_need, col_w, "diagram(architecture)")
    node_w = col_w - gutter
    body_max = ARCH_SLIDE_BODY_LINES if presentation else 2
    bodies = {n["title"]: (_wrap(n["body"], s["body"], node_w - 7 - tx, body_max, n["path"] + ".body") if n["body"] else [])
              for n in data["nodes"]}
    titles = {n["title"]: _arch_title_lines(n["title"], s["title"], node_w - 7 - tx, n["path"] + ".title", presentation)
              for n in data["nodes"]}
    body_lines = max(len(v) for v in bodies.values())
    title_lines = max(len(v) for v in titles.values())
    title_lh = s["title"] * 1.2
    expanded = presentation and (title_lines > 1 or body_lines > 2)
    node_h = (7.0 + (chip_h + 2.6 if chip_mode else 0.0) + s["title"] + (title_lines - 1) * title_lh
              + (4.0 + body_lines * (s["body"] + 2.4) if body_lines else 0) + 6.0)
    row_gap = max(node_h * 0.8, 22.0)
    # v0.9.7 height fit: a taller cell widens the row gaps, at most to 2x; fill=height (v0.9.11) lifts that cap
    row_gap += gap_extra if fill else min(gap_extra, row_gap)
    node_grow = 0.0
    if node_extra:  # v0.9.11 fill=height: half the free height to taller nodes (each <= 1.6x, text centred), the rest to the gaps
        node_grow = min(node_extra / (2 * nrows) if nrows > 1 else node_extra, node_h * FILL_NODE_MAX)
        if nrows > 1:
            row_gap += (node_extra - nrows * node_grow) / (nrows - 1)
    node_h += node_grow
    y0 = top + group_head + 8.0
    boxes = {}
    for n in data["nodes"]:
        if n["title"] in boxes:
            raise SvgDiagramError(f"{n['path']}: node title '{n['title']}' is used twice; titles name the nodes")
        x = pad + (n["col"] - 1) * col_w + gutter / 2
        y = y0 + (n["row"] - 1) * (node_h + row_gap)
        boxes[n["title"]] = {"x": x, "y": y, "w": node_w, "h": node_h, "col": n["col"], "row": n["row"]}
    bottom = y0 + nrows * node_h + (nrows - 1) * row_gap + 8.0
    for g in data["groups"]:
        gx = pad + (g["c1"] - 1) * col_w + gutter / 2 - 5.0
        gw = (g["c2"] - g["c1"] + 1) * col_w - gutter + 10.0
        gy = top + s["group"] * 0.5
        fill, stroke = (p["accent_tint"], p["accent"]) if g["focal"] else (p["paper_2"], p["rule"])
        svg.rect(gx, gy, gw, bottom - gy, fill=fill, stroke=stroke, sw=0.9 if g["focal"] else 0.6, rx=4)
        svg.regions.append((gx, gy, gw, bottom - gy, fill))
        _check(g["label"], s["group"], gw - 12, f"diagram(architecture).group '{g['label']}'", bold=SEMI)
        svg.line_label(gx + gw / 2, gy, g["label"], s["group"],
                       p["accent"] if g["focal"] else p["muted"], p["paper"], bold=SEMI)
    sub_rows = {n["row"] for n in data["nodes"] if bodies[n["title"]]}
    for n in data["nodes"]:
        b = boxes[n["title"]]
        ks = kstyle.get(n["kind"]) if n.get("kind") else None
        svg.rect(b["x"], b["y"], b["w"], b["h"], fill=ks["fill"] if ks else "#FFFFFF",
                 stroke=p["accent"] if n["focal"] else (ks["line"] if ks else p["ink"]),
                 sw=0.95 if n["focal"] else 0.7, rx=3, dash=ks["dash"] if ks else None)
        if ks and kmode == "chip":
            cw = _measure(ks["chip"], s["chip"], True) + 7.0
            svg.rect(b["x"] + 5.0, b["y"] + 5.0, cw, chip_h, fill=ks["chip_fill"], rx=2)
            svg.text(b["x"] + 5.0 + cw / 2, b["y"] + 5.0 + chip_h * 0.74, ks["chip"], s["chip"], "#FFFFFF", bold=True, anchor="middle")
        elif ks:
            _draw_stripes(svg, b["x"], b["y"], b["h"], ks["band"], ks["stripes"], sk, 1.5 if sk > 1 else 3.5)
        ty = b["y"] + 7.0 + (chip_h + 2.6 if chip_mode else 0.0) + s["title"] + node_grow / 2
        tl = titles[n["title"]]
        if n["row"] not in sub_rows:
            # v0.9.7: a node without a subtitle centres its name on the box's optical centre (below the chip in chip
            # mode). One Hangul centre for every node, so boxes of the same height share one baseline.
            # v0.9.11: only when no node of its row has a subtitle; in a mixed row every name sits on the subtitled
            # nodes' baseline right under the chip, so the names of one row line up.
            area_top = b["y"] + (5.0 + chip_h if chip_mode else 0.0)
            centre = (area_top + b["y"] + b["h"]) / 2
            ty = centre + font_metrics.registered_font_mid("DS-Bold", "가") * s["title"] - (len(tl) - 1) * title_lh / 2
        for k, ln in enumerate(tl):
            svg.text(b["x"] + tx, ty + k * title_lh, ln, s["title"], p["ink"], bold=True)
        ty += (len(tl) - 1) * title_lh
        for k, ln in enumerate(bodies[n["title"]]):
            svg.text(b["x"] + tx, ty + 4.0 + s["body"] + k * (s["body"] + 2.4), ln, s["body"], p["muted"])
    for e in data["edges"]:
        for end in ("src", "dst"):
            if e[end] not in boxes:
                raise SvgDiagramError(f"{e['path']}: unknown node '{e[end]}' (use a node title)")
    need, zpad = {}, 5.0 if data["groups"] else 0.0
    routed = _route(data["edges"], boxes, gutter, s["label"], zpad, need)
    failed, no_side = _draw_edges(svg, routed, boxes, warn=False)
    _label_gap(need, no_side, s["label"], zpad, gutter)
    if stem_need is None and need.get("gutter", 0.0) > gutter + 0.01:  # v0.9.12: lay out again with the gap asked for
        return build_architecture(data, width, palette, sizes, *relayout, (need["gutter"], need["label"], need["chan"]))
    _warn_labels(failed)
    end = bottom + 4.0
    if kstyle:
        end += 4.0 + _draw_kind_legend(svg, kstyle, end + 2.0, width, pad, "diagram(architecture).kinds")
    if expanded and end > ARCH_SLIDE_EXPANDED_MAX_H and not gap_extra and not fill:  # judged on the natural height, not a cell fill
        raise SvgOverflow(f"diagram(architecture): node text needs {title_lines} title and {body_lines} subtitle lines, so the "
                              f"diagram is {end:.0f}pt tall; 16:9 keeps text readable up to {ARCH_SLIDE_EXPANDED_MAX_H:.0f}pt. "
                              f"Use fewer rows, shorter titles or subtitles", end, ARCH_SLIDE_EXPANDED_MAX_H, "height")
    return _finish(svg, data.get("eyebrow"), end)


def build_schema(data, width, palette, sizes, gap_extra=0.0, fill=False, stem_need=None):
    relayout = (gap_extra, fill)  # kept for the v0.9.12 second layout
    svg = _Svg(width, palette, sizes)
    p, s = palette, sizes
    pad = 10.0
    top = _panel(svg, data.get("eyebrow"))
    frame = data.get("frame")
    if frame:
        top += s["group"] + 6
    ncols = max(t["col"] for t in data["tables"])
    inner = width - 2 * pad - (8 if frame else 0)
    x_off = pad + (4 if frame else 0)
    col_w = inner / ncols
    label_w = max([_label_width(e["label"], s["label"], e["focal"]) for e in data["edges"] if e["label"]] + [0])
    gutter = min(max(col_w * 0.2, 24.0, label_w + 6.0), col_w * 0.27)
    gutter = _edge_gutter(gutter, col_w, {t["title"]: t["col"] for t in data["tables"]}, data["edges"], s["label"],
                          "diagram(schema)")
    if stem_need:  # v0.9.12: second layout with the gap the parallel stems asked for
        gutter = _stem_gutter(gutter, stem_need, col_w, "diagram(schema)")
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
    row_gap = 20.0 + (gap_extra if fill else min(gap_extra, 20.0))  # v0.9.7: at most 2x; fill=height (v0.9.11): no cap
    for r in range(1, nrows + 1):
        row_tops.append(y)
        hs = [heights[t["title"]] for t in data["tables"] if t["row"] == r] or [0]
        y += max(hs) + row_gap
    bottom = y - row_gap + 6.0
    if frame:
        svg.rect(pad - 4, top - s["group"] * 0.6, width - 2 * pad + 8, bottom - top + s["group"] * 0.6 + 4,
                 stroke=p["rule"], sw=0.7, rx=4, dash="3,2.4")
        svg.line_label(pad + 6 + _measure(frame, s["group"], SEMI) / 2, top - s["group"] * 0.6,
                       frame, s["group"], p["muted"], p["paper"], bold=SEMI)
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
            if _measure(r["value"], s["value"]) > room:
                # report the whole row (field, chip, value, paddings) against the table width, so the v0.9.10 ratio fit gets
                # a ratio that follows the text size instead of the few points left for the value
                raise SvgOverflow(f"{r['path']}.value: text '{r['value']}' does not fit its box ({room:.0f}pt); shorten it",
                                  (chip_x + cw + 6 - x) + _measure(r["value"], s["value"]) + 6, tw)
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
    need = {}
    routed = _route(data["edges"], boxes, gutter, s["label"], 0.0, need)
    failed, no_side = _draw_edges(svg, routed, boxes, warn=False)
    _label_gap(need, no_side, s["label"], 0.0, gutter)
    if stem_need is None and need.get("gutter", 0.0) > gutter + 0.01:  # v0.9.12: lay out again with the gap asked for
        return build_schema(data, width, palette, sizes, *relayout, (need["gutter"], need["label"], need["chan"]))
    _warn_labels(failed)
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


# --------------------------------------------------------------------------------------
# process: lane x step grid (who does what, which data goes in/out, which tool)
# --------------------------------------------------------------------------------------
PROCESS_LIMITS = {  # (min, max) per layout
    "document": {"lanes": (2, 5), "steps": (3, 6), "data": 5},
    "presentation": {"lanes": (2, 4), "steps": (3, 8), "data": 5},
    # A4 landscape: ~1.5x the width of portrait but a shorter page -> more steps, one more lane than slides
    "landscape": {"lanes": (2, 4), "steps": (3, 10), "data": 5},
}
_PROC_KEY = re.compile(r"^[A-Za-z0-9]{1,4}$")
PROCESS_SLIDE_SCALE = 1.0
PROCESS_SLIDE_4LANE_PAD = 4.0  # vertical padding per lane on 16:9 when there are 4 lanes (3 or fewer keep 10)
PROCESS_MIN_LANE_PAD = 4.0  # v0.9.7 height fit: lane padding may shrink to this before the figure is scaled down
PROCESS_MAX_LANE_PAD = 36.0  # v0.9.7 height fit: a cell taller than the grid grows lane padding up to this (cards stay centred)
DATA_CHIP_COLORS = ("blue", "green", "amber", "rose", "violet")  # visualization palette names, by declaration order


def _kv_pairs(value, path, what, max_key=None):
    out = []
    for part in value.split("|"):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise SvgDiagramError(f"{path}: {what} entry '{part}' must be '코드=이름'")
        k, v = [x.strip() for x in part.split("=", 1)]
        if not k or not v:
            raise SvgDiagramError(f"{path}: {what} entry '{part}' needs both a code and a name")
        if not _PROC_KEY.match(k) or (max_key and len(k) > max_key):
            raise SvgDiagramError(f"{path}: {what} code '{k}' must be 1-{max_key or 4} letters/digits")
        if any(k.upper() == o[0].upper() for o in out):
            raise SvgDiagramError(f"{path}: {what} code '{k}' is declared twice")
        out.append((k, v))
    if not out:
        raise SvgDiagramError(f"{path}: {what} needs at least one '코드=이름'")
    return out


def _lane_entry(key, value, path):
    """'대화창 @amber' / '연동 시스템 @#C8E6C9' / '고객 ~Customer' -> lane with an optional chip colour or concept."""
    name, color, concept = value, None, None
    mc = re.search(r"\s+@(\S+)$", name)
    if mc:
        color, name = _resolve_color(mc.group(1), path), name[:mc.start()].strip()
    else:
        mk = re.search(r"\s+~(\S+)$", name)
        if mk:
            concept, name = mk.group(1), name[:mk.start()].strip()
    if not name:
        raise SvgDiagramError(f"{path}: lane '{key}' needs a name before its colour")
    return {"key": key.upper(), "name": name, "color": color, "concept": concept, "path": path}


def _lane_colors(lanes, p):
    """Lane chip colours as {face, line, band} dicts (None = default grey chip)."""
    cs = p.get("concepts") or {"project": {}, "builtin": {}}
    out = {}
    for l in lanes:
        color = l.get("color")
        if l.get("concept"):
            c = cs["project"].get(l["concept"]) or cs["builtin"].get(l["concept"])
            if c is None:
                raise SvgDiagramError(f"{l['path']}: lane '{l['key']}' uses concept '~{l['concept']}' that is not defined "
                                      f"(concept file or built-in concept)")
            color = c["color"]
        if isinstance(color, str):
            viz = p.get("viz", {})
            if color not in viz:
                raise SvgDiagramError(f"{l['path']}: theme has no visualization colour '{color}'")
            color = viz[color]
        if color and _contrast(color["line"], "#FFFFFF") < 4.5:
            raise SvgDiagramError(f"{l['path']}: lane '{l['key']}' colour is too light for white chip letters "
                                  f"({_contrast(color['line'], '#FFFFFF'):.1f}:1; need 4.5:1). Pick a darker colour")
        out[l["key"]] = color
    return out


def _parse_endpoint(token, path):
    m = re.match(r"^\s*([A-Za-z0-9]{1,4})\s*,\s*(\d+)\s*$", token)
    if not m:
        raise SvgDiagramError(f"{path}: arrow end must be '레인코드,단계' (for example CUS,2); got '{token}'")
    return m.group(1).upper(), int(m.group(2))


def parse_process(body):
    data = {"variant": "process", "lanes": [], "steps": [], "datas": [], "nodes": [], "arrows": []}
    for n, raw in enumerate(body.splitlines()):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        path = f"diagram(process).line[{n + 1}]"
        mks = re.match(r"^kind-style\s*:\s*(\S*)\s*$", line)
        if mks:
            if mks.group(1) not in KIND_STYLES:
                raise SvgDiagramError(f"{path}: kind-style must be one of {', '.join(KIND_STYLES)} (got '{mks.group(1)}')")
            data["kind_style"] = mks.group(1)
            continue
        mlt = re.match(r"^lane-tint\s*:\s*(\S*)\s*$", line)
        if mlt:
            if mlt.group(1) not in ("on", "off"):
                raise SvgDiagramError(f"{path}: lane-tint must be on or off (got '{mlt.group(1)}')")
            data["lane_tint"] = mlt.group(1)
            continue
        m = re.match(r"^([a-z_]+)\s*:\s*(.*)$", line)
        if m and m.group(1) in {"eyebrow", "caption", "kinds", "lanes", "steps", "data"}:
            key, val = m.group(1), m.group(2).strip()
            if key in ("eyebrow", "caption"):
                data[key] = val
            elif key == "kinds":
                data["kinds"] = _parse_kinds(val, path)
            elif key == "lanes":
                data["lanes"] = [_lane_entry(k, v, path) for k, v in _kv_pairs(val, path, "lane")]
            elif key == "data":
                data["datas"] = [{"code": k.upper(), "name": v} for k, v in _kv_pairs(val, path, "data", 3)]
            else:
                steps = []
                for part in val.split("|"):
                    label, focal, _ = _split_flags(part)
                    if label:
                        steps.append({"label": label, "focal": focal})
                if not steps:
                    raise SvgDiagramError(f"{path}: steps needs at least one label")
                data["steps"] = steps
            continue
        if not line.startswith("- "):
            raise SvgDiagramError(f"{path}: expected '- ...' or one of lanes:/steps:/data:/kinds:/eyebrow:; got '{line}'")
        item = line[2:].strip()
        if " > " in item.split("|")[0]:
            parts = [x.strip() for x in item.split("|")]
            a, b = [x.strip() for x in parts[0].split(" > ", 1)]
            style = (parts[1] if len(parts) > 1 else "normal").lower()
            if style not in ("normal", "focal", "trigger"):
                raise SvgDiagramError(f"{path}: arrow style must be normal, focal or trigger; got '{style}'")
            data["arrows"].append({"src": _parse_endpoint(a, path), "dst": _parse_endpoint(b, path),
                                   "style": style, "path": path})
            continue
        item2, focal, kind = _split_node_tail(item)
        parts = [x.strip() for x in item2.split("|")]
        if not 3 <= len(parts) <= 6:
            raise SvgDiagramError(f"{path}: node needs '레인코드 | 단계 | 제목 | 설명 | 도구 | in:코드 out:코드' "
                                  f"(설명·도구·칩은 생략 가능)")
        parts += [""] * (6 - len(parts))
        if not re.match(r"^\d+$", parts[1]):
            raise SvgDiagramError(f"{path}: step must be a number (1 = first step); got '{parts[1]}'")
        chips = {"in": None, "out": None}
        if parts[5]:
            for tok in parts[5].split():
                mc = re.match(r"^(in|out):([A-Za-z0-9]{1,3})$", tok)
                if not mc:
                    raise SvgDiagramError(f"{path}: chips must look like 'in:DB out:LS'; got '{tok}'")
                chips[mc.group(1)] = mc.group(2).upper()
        data["nodes"].append({"lane": parts[0].upper(), "step": int(parts[1]), "title": parts[2], "sub": parts[3],
                              "tool": parts[4], "chips": chips, "focal": focal, "kind": kind, "path": path})
    return data


def _validate_process(data, presentation, orientation="portrait"):
    key = "presentation" if presentation else ("landscape" if orientation == "landscape" else "document")
    lim = PROCESS_LIMITS[key]
    mode = {"presentation": "16:9", "landscape": "A4 landscape", "document": "A4"}[key]
    base = "diagram(process)"
    if not data["lanes"]:
        raise SvgDiagramError(f"{base}: 'lanes: 코드=이름 | ...' is required")
    if not data["steps"]:
        raise SvgDiagramError(f"{base}: 'steps: 단계 | 단계 | ...' is required")
    if not data["nodes"]:
        raise SvgDiagramError(f"{base}: at least one node is required")
    lo, hi = lim["lanes"]
    if not lo <= len(data["lanes"]) <= hi:
        raise SvgDiagramError(f"{base}.lanes: {len(data['lanes'])} lanes; {mode} allows {lo}-{hi}")
    lo, hi = lim["steps"]
    if not lo <= len(data["steps"]) <= hi:
        raise SvgDiagramError(f"{base}.steps: {len(data['steps'])} steps; {mode} allows {lo}-{hi}")
    if len(data["datas"]) > lim["data"]:
        raise SvgDiagramError(f"{base}.data: {len(data['datas'])} data codes; at most {lim['data']}")
    if sum(1 for st in data["steps"] if st["focal"]) > 1:
        raise SvgDiagramError(f"{base}.steps: only one step may be marked focal (*)")
    if sum(1 for nd in data["nodes"] if nd["focal"]) > 1:
        raise SvgDiagramError(f"{base}: only one node may be marked focal (*)")
    lanes = {l["key"]: i for i, l in enumerate(data["lanes"])}
    codes = {d["code"] for d in data["datas"]}
    seen = {}
    for nd in data["nodes"]:
        if nd["lane"] not in lanes:
            raise SvgDiagramError(f"{nd['path']}: unknown lane '{nd['lane']}' (lanes: {', '.join(lanes)})")
        if not 1 <= nd["step"] <= len(data["steps"]):
            raise SvgDiagramError(f"{nd['path']}: step {nd['step']} is outside 1-{len(data['steps'])}")
        if (nd["lane"], nd["step"]) in seen:
            raise SvgDiagramError(f"{nd['path']}: cell {nd['lane']},{nd['step']} already holds a node")
        seen[(nd["lane"], nd["step"])] = nd
        nd["row"], nd["col"] = lanes[nd["lane"]], nd["step"] - 1
        for side in ("in", "out"):
            c = nd["chips"][side]
            if c and c not in codes:
                raise SvgDiagramError(f"{nd['path']}: data code '{c}' is not declared (add 'data: {c}=이름 | ...')")
    focal_cell = next(((nd["lane"], nd["step"]) for nd in data["nodes"] if nd["focal"]), None)
    for a in data["arrows"]:
        for end in ("src", "dst"):
            if a[end] not in seen:
                raise SvgDiagramError(f"{a['path']}: no node at {a[end][0]},{a[end][1]} (arrow ends must be nodes)")
        (sl, ss), (dl, ds) = a["src"], a["dst"]
        if sl == dl and ds == ss:
            raise SvgDiagramError(f"{a['path']}: a node cannot point to itself")
        if ds < ss or (sl == dl and ds <= ss):
            raise SvgDiagramError(f"{a['path']}: an arrow must go to a later step (step {ss} -> {ds}); "
                                  f"arrows between different lanes may also stay in the same step")
        a["focal"] = a["style"] == "focal" or (focal_cell is not None and focal_cell in (a["src"], a["dst"]))



# ---- process connector routing -------------------------------------------------------------------------------
# An arrow first tries its classic route (right-middle -> target column -> up/down into the card). Only when that
# route would touch another card does it take a corridor route: out of the source, along the free gaps between the
# lanes (tracks next to the lane rules) and the free channels between the step columns, into the target card.
STUB = 6.0  # straight run out of / into a card before the first turn (longer than the arrow head)
SHORT_STUB = 2.0  # short exit on the right side (no arrow head at the tail)
AWAY_PORT = 2 * STUB  # extra start cost of the top/bottom side facing away from the target (the backtrack it forces)
HIT_PAD = 1.5  # minimum clearance kept from other cards
HIT_PAD_WIDE = 3.0  # preferred clearance; used only when its route costs at most WIDE_COST_FACTOR x the HIT_PAD route
WIDE_COST_FACTOR = 1.15  # the clearance may not buy a much longer / more bent route (cost = length + 3 per bend + crossings)


def _seg_hits(a, b, rect, pad=0.0):
    """Does the axis-parallel segment a-b pass through the interior of rect (x, y, w, h) grown by pad?"""
    x, y, w, h = rect
    x1, y1, x2, y2 = x - pad, y - pad, x + w + pad, y + h + pad
    (ax, ay), (bx, by) = a, b
    if abs(ay - by) < 0.01:  # horizontal
        return y1 < ay < y2 and max(min(ax, bx), x1) < min(max(ax, bx), x2) - 1e-9
    return x1 < ax < x2 and max(min(ay, by), y1) < min(max(ay, by), y2) - 1e-9


def path_hits(pts, rects, pad=0.0):
    """Indices of rects crossed by the polyline."""
    return [i for i, r in enumerate(rects) if any(_seg_hits(pts[k], pts[k + 1], r, pad) for k in range(len(pts) - 1))]


def _simplify(pts):
    out = []
    for q in pts:
        if out and abs(out[-1][0] - q[0]) < 1e-6 and abs(out[-1][1] - q[1]) < 1e-6:
            continue
        out.append(q)
    res = [out[0]]
    for k in range(1, len(out) - 1):
        a, b, c = res[-1], out[k], out[k + 1]
        if (abs(a[0] - b[0]) < 1e-6 and abs(b[0] - c[0]) < 1e-6) or (abs(a[1] - b[1]) < 1e-6 and abs(b[1] - c[1]) < 1e-6):
            continue
        res.append(b)
    res.append(out[-1])
    return res


def _corridor_route(src, dst, others, xs, ys, used, dst_key, head, pad=HIT_PAD, want_cost=False, src_key=None):
    """Cheapest orthogonal route from src to dst avoiding other cards (grid of channel/track coordinates).
    Segments of routes already drawn to a different target never overlap; crossing them costs extra; sharing a
    run with a route to the same target is free (a shared trunk). Returns the point list (or (points, cost) with want_cost) or None."""
    import heapq
    # a side port facing away from the target (top when the target lies lower, bottom when higher) must come back
    # at least the two stubs it went out: charge that backtrack up front so the right/near side wins a near tie
    down = dst["y"] + dst["h"] / 2 > src["y"] + src["h"] / 2 + 0.01
    up = dst["y"] + dst["h"] / 2 < src["y"] + src["h"] / 2 - 0.01
    # (name, attach point, outward direction, extra cost, stub length). The right side also has a short exit: the
    # tail carries no arrow head, so a line can turn 2pt out of the card into the near side of the column gap and
    # enter the next column's card from the left without a jog across the gap.
    ports_s = [("R", (src["x"] + src["w"], src["y"] + src["h"] / 2), (1, 0), 0.0, STUB),
               ("R", (src["x"] + src["w"], src["y"] + src["h"] / 2), (1, 0), 0.0, SHORT_STUB),
               ("B", (src["x"] + src["w"] / 2, src["y"] + src["h"]), (0, 1), 5.0 + (AWAY_PORT if up else 0.0), STUB),
               ("T", (src["x"] + src["w"] / 2, src["y"]), (0, -1), 5.0 + (AWAY_PORT if down else 0.0), STUB)]
    ports_d = [("T", (dst["x"] + dst["w"] / 2, dst["y"]), (0, -1), 0.0, STUB),
               ("B", (dst["x"] + dst["w"] / 2, dst["y"] + dst["h"]), (0, 1), 0.0, STUB),
               ("L", (dst["x"], dst["y"] + dst["h"] / 2), (-1, 0), 4.0, STUB)]
    rects = [(o["x"], o["y"], o["w"], o["h"]) for o in others] + [(src["x"], src["y"], src["w"], src["h"]),
                                                                 (dst["x"], dst["y"], dst["w"], dst["h"])]
    stub = lambda pt, d, ln: (pt[0] + d[0] * ln, pt[1] + d[1] * ln)  # noqa: E731
    xs, ys = set(xs), set(ys)
    for _n, pt, d, _c, ln in ports_s + ports_d:
        q = stub(pt, d, ln)
        xs.add(round(q[0], 3))
        ys.add(round(q[1], 3))
    xs, ys = sorted(xs), sorted(ys)
    xi = {round(v, 3): i for i, v in enumerate(xs)}
    yi = {round(v, 3): i for i, v in enumerate(ys)}
    goals = {}
    for n, pt, d, c, ln in ports_d:
        q = stub(pt, d, ln)
        if overlaps_other_route([pt, q], used, dst_key):
            continue
        goals[(xi[round(q[0], 3)], yi[round(q[1], 3)])] = (n, pt, q, c, d)
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    heap, best, prev = [], {}, {}
    for n, pt, d, c, ln in ports_s:
        q = stub(pt, d, ln)
        st = (xi[round(q[0], 3)], yi[round(q[1], 3)], dirs.index(d))
        # a stub that already sits inside another card is not usable
        # lines leaving the same node may share its first stub; a stub on another node's line is not usable
        if any(_seg_hits(pt, q, r, 0.0) for r in rects[:-2]) or overlaps_other_route([pt, q], used, dst_key, src_key):
            continue
        if st in best and best[st] <= c + ln:
            continue
        heapq.heappush(heap, (c + ln, st))
        best[st] = c + ln
        prev[st] = ("start", n, pt, q)
    found = None
    while heap:
        cost, st = heapq.heappop(heap)
        if cost > best.get(st, 1e18) + 1e-9:
            continue
        i, j, di = st
        if (i, j) in goals and dirs[di] != goals[(i, j)][4]:  # arriving along the stub's outward direction would fold back
            found = (cost + goals[(i, j)][3], st)
            break
        for dj, (ddx, ddy) in enumerate(dirs):
            if (ddx, ddy) == (-dirs[di][0], -dirs[di][1]):
                continue
            ni, nj = i + ddx, j + ddy
            if not (0 <= ni < len(xs) and 0 <= nj < len(ys)):
                continue
            a, b = (xs[i], ys[j]), (xs[ni], ys[nj])
            if any(_seg_hits(a, b, r, pad) for r in rects):
                continue
            length = abs(b[0] - a[0]) + abs(b[1] - a[1])
            extra = 0.0 if dj == di else 3.0
            blocked = False
            for (o, c0, lo, hi, key, _src) in used:
                horiz = abs(a[1] - b[1]) < 0.01
                if horiz and o == "h" and abs(c0 - a[1]) < 0.05 and min(max(a[0], b[0]), hi) - max(min(a[0], b[0]), lo) > 0.01:
                    if key != dst_key:
                        blocked = True
                        break
                    length *= 0.8  # shared trunk (mildly preferred)
                elif not horiz and o == "v" and abs(c0 - a[0]) < 0.05 and min(max(a[1], b[1]), hi) - max(min(a[1], b[1]), lo) > 0.01:
                    if key != dst_key:
                        blocked = True
                        break
                    length *= 0.8
                elif key != dst_key and ((horiz and o == "v" and min(a[0], b[0]) < c0 < max(a[0], b[0]) and lo < a[1] < hi)
                                         or (not horiz and o == "h" and min(a[1], b[1]) < c0 < max(a[1], b[1]) and lo < a[0] < hi)):
                    extra += 5.0  # crossing another route
            if blocked:
                continue
            ns_ = (ni, nj, dj)
            nc = cost + length + extra
            if nc < best.get(ns_, 1e18) - 1e-9:
                best[ns_] = nc
                prev[ns_] = st
                heapq.heappush(heap, (nc, ns_))
    if not found:
        return None
    _total, st = found
    n, pt_end, q_end, _c, _d = goals[(st[0], st[1])]
    chain = []
    cur = st
    while True:
        chain.append((xs[cur[0]], ys[cur[1]]))
        pv = prev[cur]
        if pv[0] == "start":
            pts = [pv[2]] + chain[::-1] + [pt_end]
            return (_simplify(pts), _total) if want_cost else _simplify(pts)
        cur = pv


def overlaps_other_route(pts, used, dst_key, src_key=None):
    """True when a straight run of pts lies on top of a run already drawn to a different target
    (runs of lines from src_key, when given, are ignored: lines leaving the same node share its first stub)."""
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        horiz = abs(a[1] - b[1]) < 0.01
        for (o, c0, lo, hi, key, src) in used:
            if key == dst_key or (src_key is not None and src == src_key):
                continue
            if horiz and o == "h" and abs(c0 - a[1]) < 0.05 and min(max(a[0], b[0]), hi) - max(min(a[0], b[0]), lo) > 0.01:
                return True
            if not horiz and o == "v" and abs(c0 - a[0]) < 0.05 and min(max(a[1], b[1]), hi) - max(min(a[1], b[1]), lo) > 0.01:
                return True
    return False


def _register_route(used, pts, dst_key, src_key=None):
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        if abs(a[1] - b[1]) < 0.01:
            used.append(("h", a[1], min(a[0], b[0]), max(a[0], b[0]), dst_key, src_key))
        else:
            used.append(("v", a[0], min(a[1], b[1]), max(a[1], b[1]), dst_key, src_key))


def build_process(data, width, palette, sizes, presentation=False, orientation="portrait", lane_pad=None):
    _validate_process(data, presentation, orientation)
    svg = _Svg(width, palette, sizes)
    p, s = palette, sizes
    pad = 10.0
    top = _panel(svg, data.get("eyebrow"))
    lanes, steps, nodes = data["lanes"], data["steps"], data["nodes"]
    nl, ns = len(lanes), len(steps)
    kinds, kextra = _resolve_kinds(data, p, "diagram(process).kinds")
    kmode = data.get("kind_style", "full")
    kstyle = _kind_styles(kinds, p, kextra, kmode) if kinds else {}
    chip_mode = kmode == "chip" and bool(kstyle)
    sk = 1.9 if kmode == "band" else 1.0
    # text starts right of the stripes/band (the wrap width below shrinks by the same amount)
    tx = 5.0 if chip_mode or not kinds else max(5.0, 4.0 + _stripes_width(max(st["stripes"] for st in kstyle.values()), sk))
    lane_col = _lane_colors(data["lanes"], p)
    # lane label column: lane name (bold) with its code under it
    name_w = max(_measure(l["name"], s["group"], SEMI) for l in lanes)
    label_w = min(max(name_w + 10.0, 34.0 * (s["label"] / 6.2)), width * 0.2)
    for l in lanes:
        _check(l["name"], s["group"], label_w - 6, f"diagram(process).lanes '{l['name']}'", bold=SEMI)
    x0 = pad + label_w
    slot = (width - pad - x0) / ns
    node_w = slot - 8.0
    r = s["label"] * 0.85
    head_h = 2 * r + 3.0 + s["eyebrow"] + 6.0
    has_sub = any(nd["sub"] for nd in nodes)
    has_tool = any(nd["tool"] for nd in nodes)
    has_chips = any(nd["chips"]["in"] or nd["chips"]["out"] for nd in nodes)
    ch = s["chip"] + 3.4
    # description and tool wrap to at most 2 lines inside the text width (stripes/band already subtracted)
    wrapped = {}
    for nd in nodes:
        tw = (x0 + 0 * slot) and (slot - 8.0) - tx - 4.0
        wrapped[id(nd)] = (_wrap_words(nd["sub"], s["label"], tw, 2, nd["path"] + ".sub") if nd["sub"] else [],
                           _wrap_words(nd["tool"], s["label"], tw, 2, nd["path"] + ".tool") if nd["tool"] else [])
    # title -> description: the visible gap is TITLE_DESC_GAP (0.54em, as in architecture) of the title size
    desc_extra = ((TITLE_DESC_GAP + 0.077) * s["body"] + 0.827 * s["label"]) - (0.35 * s["body"] + 0.85 * s["label"]) if (has_sub or has_tool) else 0.0
    # chip bottom -> title top: visible gap CHIP_TITLE_GAP of the title size (Hangul top = 0.827em, baseline at 0.85)
    chip_title = CHIP_TITLE_GAP * s["body"] - (0.85 - 0.827) * s["body"]

    def card_h(nd):
        """Each card is as tall as its own content (chip, title, its description/tool lines, its data-chip row)."""
        sub_l, tool_l = wrapped[id(nd)]
        h = 3.0 + ch + chip_title + s["body"] * 1.2
        if sub_l or tool_l:
            h += desc_extra + (len(sub_l) + len(tool_l)) * s["label"] * 1.3
        if nd["chips"]["in"] or nd["chips"]["out"]:
            h += ch + 2.0
        return h + 3.0

    node_hs = {id(nd): card_h(nd) for nd in nodes}
    node_h = max(node_hs.values())  # the lane is as tall as its tallest card; shorter cards are centred in it
    # 16:9 with 4 lanes: tighter lane padding so the grid keeps its text size when it is fitted to the slide height
    lane_h = node_h + (lane_pad if lane_pad is not None else (PROCESS_SLIDE_4LANE_PAD if presentation and nl >= 4 else 10.0))
    y0 = top + head_h
    ybot = y0 + nl * lane_h
    # lane bands, dividers, label column
    for k, l in enumerate(lanes):
        ly = y0 + k * lane_h
        lcb = lane_col.get(l["key"]) if data.get("lane_tint") == "on" else None  # tint is an opt-in: lanes are structure, colour is style
        if lcb or k % 2 == 0:
            band_fill = _mix(lcb["face"], 0.6) if lcb else p["paper_2"]
            svg.rect(x0 - 2, ly, width - pad - x0 + 2, lane_h, fill=band_fill)
            svg.regions.append((x0 - 2, ly, width - pad - x0 + 2, lane_h, band_fill))
        cy = ly + lane_h / 2
        svg.text(pad + label_w / 2, cy - 0.5, l["name"], s["group"], p["muted"], bold=SEMI, anchor="middle")
        lcc = lane_col.get(l["key"])
        svg.text(pad + label_w / 2, cy + s["chip"] + 2.5, l["key"], s["chip"], lcc["line"] if lcc else p["soft"],
                 anchor="middle", bold=bool(lcc))
    for k in range(nl + 1):
        svg.out.append(f'<line x1="{pad:.2f}" y1="{y0 + k * lane_h:.2f}" x2="{width - pad:.2f}" y2="{y0 + k * lane_h:.2f}" '
                       f'stroke="{p["rule"]}" stroke-width="0.5"/>')
    svg.out.append(f'<line x1="{x0 - 2:.2f}" y1="{y0:.2f}" x2="{x0 - 2:.2f}" y2="{ybot:.2f}" stroke="{p["rule"]}" stroke-width="0.7"/>')
    # step header
    for j, st in enumerate(steps):
        cx = x0 + j * slot + slot / 2
        col_t = p["accent"] if st["focal"] else p["muted"]
        svg.out.append(f'<circle cx="{cx:.2f}" cy="{top + r:.2f}" r="{r:.2f}" fill="{p["accent_tint"] if st["focal"] else p["rule"]}" '
                       f'stroke="{p["accent"] if st["focal"] else "none"}" stroke-width="0.7"/>')
        svg.text(cx, top + r + s["chip"] * 0.36, str(j + 1), s["chip"], p["accent"] if st["focal"] else p["ink"],
                 bold=True, anchor="middle")
        _check(st["label"], s["eyebrow"], slot - 3, f"diagram(process).steps '{st['label']}'", bold=st["focal"])
        svg.text(cx, top + 2 * r + 3.0 + s["eyebrow"] * 0.85, st["label"], s["eyebrow"], col_t, bold=st["focal"], anchor="middle")
    # node boxes
    lane_idx = {l["key"]: i for i, l in enumerate(lanes)}
    boxes = {}
    for nd in nodes:
        bx = x0 + nd["col"] * slot + 4.0
        nh = node_hs[id(nd)]
        by = y0 + nd["row"] * lane_h + (lane_h - nh) / 2  # centred: the connector attach points (card middle) stay on the lane centre
        boxes[(nd["lane"], nd["step"])] = {"x": bx, "y": by, "w": node_w, "h": nh, "nd": nd}
        tw = node_w - tx - 4.0
        _check(nd["title"], s["body"], tw, nd["path"] + ".title", bold=True)
    # connectors first (z-order), then nodes over them
    used_styles = set()
    route_used = []
    pending = []
    for a in data["arrows"]:
        sb, db = boxes[a["src"]], boxes[a["dst"]]
        sx, sy = sb["x"] + sb["w"], sb["y"] + sb["h"] / 2
        if a["src"][0] == a["dst"][0]:
            pts = [(sx, sy), (db["x"], sy)]
        elif a["dst"][1] == a["src"][1]:  # same step column, different lane: straight up/down
            scx = sb["x"] + sb["w"] / 2
            pts = [(scx, sb["y"] + sb["h"] if db["y"] > sb["y"] else sb["y"]), (scx, db["y"] if db["y"] > sb["y"] else db["y"] + db["h"])]
        else:
            dcx = db["x"] + db["w"] / 2
            ey = db["y"] if db["y"] > sy else db["y"] + db["h"]
            pts = [(sx, sy), (dcx, sy), (dcx, ey)]
        others = [(bx["x"], bx["y"], bx["w"], bx["h"]) for k, bx in boxes.items() if k not in (a["src"], a["dst"])]
        a["pts"], a["clash"] = pts, bool(path_hits(pts, others, 0.6)) or overlaps_other_route(pts, route_used, a["dst"])
        if not a["clash"]:
            _register_route(route_used, pts, a["dst"], a["src"])
    chan_xs = [x0 + j * slot + off for j in range(ns + 1) for off in (-2.0, 0.0, 2.0)]
    track_ys = [y0 + k * lane_h + off for k in range(nl + 1) for off in (-4.2, -2.8, -1.4, 1.4, 2.8, 4.2)
                if y0 + 1.0 < y0 + k * lane_h + off < ybot - 1.0]
    track_ys += [y0 + (k + 0.5) * lane_h for k in range(nl)]
    for a in data["arrows"]:
        if a["clash"]:
            sb, db = boxes[a["src"]], boxes[a["dst"]]
            others = [bx for k, bx in boxes.items() if k not in (a["src"], a["dst"])]
            narrow = _corridor_route(sb, db, others, chan_xs, track_ys, route_used, a["dst"], 4.7, HIT_PAD, True, a["src"])
            wide = _corridor_route(sb, db, others, chan_xs, track_ys, route_used, a["dst"], 4.7, HIT_PAD_WIDE, True, a["src"])
            # the 3pt clearance is only worth it when it does not make the route much longer or more bent
            pick = wide if wide and (not narrow or wide[1] <= narrow[1] * WIDE_COST_FACTOR + 1e-9) else narrow
            pts = pick[0] if pick else None
            if pts is None:
                raise SvgDiagramError(f"{a['path']}: no free route for this arrow between {a['src'][0]},{a['src'][1]} and "
                                      f"{a['dst'][0]},{a['dst'][1]}; move a node to another step or lane")
            a["pts"] = pts
            _register_route(route_used, pts, a["dst"], a["src"])
    for a in data["arrows"]:
        style = "focal" if a["focal"] else a["style"]
        used_styles.add(style)
        color = p["accent"] if style == "focal" else p["muted"]
        sw_ = 1.0 if style == "focal" else 0.8
        svg.arrow(a["pts"], color, sw_, dashed=(style == "trigger"))
    for nd in nodes:
        b = boxes[(nd["lane"], nd["step"])]
        ks = kstyle.get(nd["kind"]) if nd["kind"] else None
        fill = p["accent_tint"] if nd["focal"] else (ks["fill"] if ks else "#FFFFFF")  # chip/band styles keep the card white
        stroke = p["accent"] if nd["focal"] else (ks["line"] if ks else p["ink"])
        svg.rect(b["x"], b["y"], b["w"], b["h"], fill=fill, stroke=stroke, sw=1.0 if nd["focal"] else 0.7, rx=3,
                 dash=ks["dash"] if (ks and not nd["focal"]) else None)
        if ks and kmode != "chip":
            _draw_stripes(svg, b["x"], b["y"], b["h"], ks["band"], ks["stripes"], sk, 1.5 if sk > 1 else 3.5)
        cx0 = b["x"] + tx
        cy0 = b["y"] + 3.0
        kw = _measure(nd["lane"], s["chip"], True) + 5.0
        lc = lane_col.get(nd["lane"])
        if ks and kmode == "chip" and CHIP_REPLACES_LANE:  # the kind chip takes the lane chip's place (top-left)
            kcw = _measure(ks["chip"], s["chip"], True) + 5.0
            svg.rect(cx0, cy0, kcw, ch, fill=ks["chip_fill"], rx=1.6)
            svg.chip_text(cx0 + kcw / 2, cy0, ch, ks["chip"], s["chip"], "#FFFFFF", bold=True)
        elif nd["focal"] or not lc:
            svg.rect(cx0, cy0, kw, ch, fill=p["accent"] if nd["focal"] else p["rule"], rx=1.6)
            svg.chip_text(cx0 + kw / 2, cy0, ch, nd["lane"], s["chip"], "#FFFFFF" if nd["focal"] else p["ink"], bold=True)
        else:  # lane colour: solid chip in the lane's line colour with white letters (the card stays white)
            svg.rect(cx0, cy0, kw, ch, fill=lc["line"], rx=1.6)
            svg.chip_text(cx0 + kw / 2, cy0, ch, nd["lane"], s["chip"], "#FFFFFF", bold=True)
        if ks and kmode == "chip" and not CHIP_REPLACES_LANE:  # both chips: kind chip at the top-right
            kcw = _measure(ks["chip"], s["chip"], True) + 6.0
            svg.rect(b["x"] + b["w"] - 4.0 - kcw, cy0, kcw, ch, fill=ks["chip_fill"], rx=1.6)
            svg.chip_text(b["x"] + b["w"] - 4.0 - kcw / 2, cy0, ch, ks["chip"], s["chip"], "#FFFFFF", bold=True)
        cur = cy0 + ch + chip_title
        svg.text(cx0, cur + s["body"] * 0.85, nd["title"], s["body"], p["ink"], bold=True)
        cur += s["body"] * 1.2 + (desc_extra if (nd["sub"] or nd["tool"]) else 0.0)
        sub_l, tool_l = wrapped[id(nd)]
        for k, ln in enumerate(sub_l):
            svg.text(cx0, cur + s["label"] * 0.85 + k * s["label"] * 1.3, ln, s["label"], p["muted"])
        cur += len(sub_l) * s["label"] * 1.3
        for k, ln in enumerate(tool_l):
            svg.text(cx0, cur + s["label"] * 0.85 + k * s["label"] * 1.3, ln, s["label"], p["soft"])
        cur += len(tool_l) * s["label"] * 1.3
        if nd["chips"]["in"] or nd["chips"]["out"]:
            for side in ("in", "out"):
                code = nd["chips"][side]
                if not code:
                    continue
                idx = [d["code"] for d in data["datas"]].index(code)
                col = (p.get("viz", {}).get(DATA_CHIP_COLORS[idx]) or {}).get("line", p["muted"])
                cwid = _measure(code, s["chip"], True) + 6.0
                cxx = cx0 if side == "in" else b["x"] + b["w"] - 4.0 - cwid
                svg.rect(cxx, b["y"] + b["h"] - ch - 3.0, cwid, ch, fill=col, rx=1.6)
                svg.chip_text(cxx + cwid / 2, b["y"] + b["h"] - ch - 3.0, ch, code, s["chip"], "#FFFFFF", bold=True)
    # legend: data codes, flow styles, kinds
    end = ybot + 6.0
    size = s["legend"]
    row_h = size * 1.35 + 4.0
    if data["datas"] and has_chips:
        x, y = pad, end + size
        svg.text(x, y, "DATA", s["chip"], p["soft"], bold=True)
        x += _measure("DATA", s["chip"], True) + 6
        for i, d in enumerate(data["datas"]):
            col = (p.get("viz", {}).get(DATA_CHIP_COLORS[i]) or {}).get("line", p["muted"])
            cwid = _measure(d["code"], s["chip"], True) + 6.0
            item_w = cwid + 3 + _measure(d["name"], size) + 12
            if x + item_w > width - pad and x > pad + 30:
                x, y = pad, y + row_h
            svg.rect(x, y - ch + 1.5, cwid, ch, fill=col, rx=1.6)
            svg.chip_text(x + cwid / 2, y - ch + 1.5, ch, d["code"], s["chip"], "#FFFFFF", bold=True)
            svg.text(x + cwid + 3, y, d["name"], size, p["muted"])
            x += item_w
        y += row_h
        svg.text(pad, y, "왼쪽 칩 = 들어오는 데이터 · 오른쪽 칩 = 나가는 데이터", size, p["soft"])
        end = y + 5.0
    flows = [("normal", "순차 전달"), ("focal", "핵심 전달"), ("trigger", "실행 트리거")]
    flows = [(k, t) for k, t in flows if k in used_styles]
    if flows:
        x, y = pad, end + size
        svg.text(x, y, "FLOW", s["chip"], p["soft"], bold=True)
        x += _measure("FLOW", s["chip"], True) + 6
        for k, t in flows:
            svg.arrow([(x, y - size * 0.3), (x + 16, y - size * 0.3)], p["accent"] if k == "focal" else p["muted"],
                      1.0 if k == "focal" else 0.8, dashed=(k == "trigger"))
            svg.text(x + 20, y, t, size, p["muted"])
            x += 20 + _measure(t, size) + 14
        end = y + 5.0
    if kstyle and chip_mode:  # chip style: lane identity lives in the left lane header; the legend lists only the kinds used
        used = [n["kind"] for n in nodes if n.get("kind")]
        kleg = {k: v for k, v in kstyle.items() if k in used}
        if kleg:
            svg.text(pad, end + size, "KINDS", s["chip"], p["soft"], bold=True)
            end += 2.0 + _draw_kind_legend(svg, kleg, end, width, pad + _measure("KINDS", s["chip"], True) + 6, "diagram(process).kinds", True)
    elif kstyle:
        end += 2.0 + _draw_kind_legend(svg, kstyle, end, width, pad, "diagram(process).kinds", True)
    if chip_mode or any(lane_col.values()):
        svg.text(pad, end + size + 2.0, "레인은 구조, 색은 별도 스타일입니다. 레인 칩 색과 종류 칩 색은 서로 맞출 필요가 없습니다.", size, p["soft"])
        end += size + 6.0
    return _finish(svg, data.get("eyebrow"), end + 2.0)


# --------------------------------------------------------------------------------------
# matrix: item rows x state columns, each cell holds 0-3 short value chips (coloured by value)
# --------------------------------------------------------------------------------------
MATRIX_LIMITS = {  # (min, max) rows / cols per layout and the tallest drawing that still prints at 1:1
    # max_h: render_md shrinks a figure taller than ~0.9 of the frame (0.78 on slides); past this height the text
    # would get smaller than the body typography, so the render stops instead
    "document": {"rows": (2, 16), "cols": (2, 4), "max_h": 640.0},
    "landscape": {"rows": (2, 12), "cols": (2, 6), "max_h": 420.0},
    "presentation": {"rows": (2, 10), "cols": (2, 6), "max_h": 340.0},  # 0.78 frame minus a caption line
}
MATRIX_MAX_CHIPS = 3  # chips in one cell
MATRIX_MAX_VALUES = MAX_KINDS  # same distinguishability limit as kinds
_MX_ID = re.compile(r"^[A-Za-z0-9_.\-]+$")


def _wrap_dotted(ident, size, limit, max_lines, path):
    """A dotted identifier (shop.purchase.void_ask) breaks only after '.', so a copied id never loses a character."""
    segs = re.findall(r"[^.]+\.?|\.", ident)
    lines, cur = [], ""
    for sg in segs:
        if _measure(sg, size) > limit:
            raise SvgOverflow(f"{path}: identifier part '{sg.rstrip('.')}' of '{ident}' is wider than the row header "
                              f"({limit:.0f}pt); shorten it", _measure(sg, size), limit)
        if cur and _measure(cur + sg, size) > limit:
            lines.append(cur)
            cur = ""
        cur += sg
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        raise SvgDiagramError(f"{path}: identifier '{ident}' needs more than {max_lines} lines in the row header; shorten it")
    return lines


def _matrix_value(part, path):
    """'OK=정상 처리 @green' -> (code, label, colour spec or None)."""
    if "=" not in part:
        raise SvgDiagramError(f"{path}: values entry '{part}' must be '코드=라벨 @색'")
    key, label = [x.strip() for x in part.split("=", 1)]
    color = None
    mc = re.search(r"\s+@(\S+)$", label)
    if mc:
        color, label = _resolve_color(mc.group(1), path), label[:mc.start()].strip()
    if not _PROC_KEY.match(key):
        raise SvgDiagramError(f"{path}: value code '{key}' must be 1-4 letters/digits")
    if not label:
        raise SvgDiagramError(f"{path}: value '{key}' needs a label ('{key}=라벨')")
    return key.upper(), label, color


def parse_matrix(body):
    data = {"variant": "matrix", "rows": [], "cols": [], "values": [], "cells": []}
    for n, raw in enumerate(body.splitlines()):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        path = f"diagram(matrix).line[{n + 1}]"
        m = re.match(r"^([a-z_]+)\s*:\s*(.*)$", line)
        if m and m.group(1) in {"eyebrow", "caption", "rows", "row", "cols", "values"}:
            key, val = m.group(1), m.group(2).strip()
            if key in ("eyebrow", "caption"):
                data[key] = val
            elif key == "rows":  # short form: rows: A=이름 | B=이름
                for k, v in _kv_pairs(val, path, "row"):
                    data["rows"].append({"code": k.upper(), "name": v, "ident": "", "path": path})
            elif key == "row":  # long form, one row per line: row: 코드 | 이름 | dotted.identifier
                parts = [x.strip() for x in val.split("|")]
                if not 2 <= len(parts) <= 3 or not parts[0] or not parts[1]:
                    raise SvgDiagramError(f"{path}: row needs '코드 | 이름 | 식별자' (식별자는 생략 가능)")
                if not _PROC_KEY.match(parts[0]):
                    raise SvgDiagramError(f"{path}: row code '{parts[0]}' must be 1-4 letters/digits")
                ident = parts[2] if len(parts) > 2 else ""
                if ident and not _MX_ID.match(ident):
                    raise SvgDiagramError(f"{path}: identifier '{ident}' may use letters, digits, '.', '_' and '-' only")
                data["rows"].append({"code": parts[0].upper(), "name": parts[1], "ident": ident, "path": path})
            elif key == "cols":
                cols = [x.strip() for x in val.split("|") if x.strip()]
                if not cols:
                    raise SvgDiagramError(f"{path}: cols needs at least one name")
                data["cols"] = [{"label": c, "path": path} for c in cols]
            else:
                for part in val.split("|"):
                    if part.strip():
                        code, label, color = _matrix_value(part.strip(), path)
                        if any(v["code"] == code for v in data["values"]):
                            raise SvgDiagramError(f"{path}: value code '{code}' is declared twice")
                        data["values"].append({"code": code, "label": label, "color": color, "path": path})
            continue
        if not line.startswith("- "):
            raise SvgDiagramError(f"{path}: expected '- 행코드 | 열번호 | 값코드, 값코드 | 참조' or one of "
                                  f"rows:/row:/cols:/values:/eyebrow:/caption:; got '{line}'")
        parts = [x.strip() for x in line[2:].split("|")]
        if not 3 <= len(parts) <= 4:
            raise SvgDiagramError(f"{path}: cell needs '행코드 | 열번호 | 값코드, 값코드 | 참조' (참조는 생략 가능)")
        if not re.match(r"^\d+$", parts[1]):
            raise SvgDiagramError(f"{path}: column must be a number (1 = first column); got '{parts[1]}'")
        vals = [v.strip().upper() for v in parts[2].split(",") if v.strip()]
        data["cells"].append({"row": parts[0].upper(), "col": int(parts[1]), "vals": vals,
                              "ref": parts[3] if len(parts) > 3 else "", "path": path})
    return data


def _validate_matrix(data, presentation, orientation="portrait"):
    key = "presentation" if presentation else ("landscape" if orientation == "landscape" else "document")
    lim = MATRIX_LIMITS[key]
    mode = {"presentation": "16:9", "landscape": "A4 landscape", "document": "A4"}[key]
    base = "diagram(matrix)"
    if not data["rows"]:
        raise SvgDiagramError(f"{base}: 'rows: 코드=이름 | ...' or 'row: 코드 | 이름 | 식별자' lines are required")
    if not data["cols"]:
        raise SvgDiagramError(f"{base}: 'cols: 이름 | 이름 | ...' is required")
    if not data["values"]:
        raise SvgDiagramError(f"{base}: 'values: 코드=라벨 @색 | ...' is required")
    lo, hi = lim["rows"]
    if not lo <= len(data["rows"]) <= hi:
        raise SvgDiagramError(f"{base}.rows: {len(data['rows'])} rows; {mode} allows {lo}-{hi}")
    lo, hi = lim["cols"]
    if not lo <= len(data["cols"]) <= hi:
        raise SvgDiagramError(f"{base}.cols: {len(data['cols'])} columns; {mode} allows {lo}-{hi}")
    if len(data["values"]) > MATRIX_MAX_VALUES:
        raise SvgDiagramError(f"{base}.values: {len(data['values'])} values; at most {MATRIX_MAX_VALUES} "
                              f"(colours stop being distinguishable)")
    rows = {}
    for r in data["rows"]:
        if r["code"] in rows:
            raise SvgDiagramError(f"{r['path']}: row code '{r['code']}' is declared twice")
        rows[r["code"]] = r
    codes = {v["code"] for v in data["values"]}
    seen = set()
    for c in data["cells"]:
        if c["row"] not in rows:
            raise SvgDiagramError(f"{c['path']}: unknown row '{c['row']}' (rows: {', '.join(rows)})")
        if not 1 <= c["col"] <= len(data["cols"]):
            raise SvgDiagramError(f"{c['path']}: column {c['col']} is outside 1-{len(data['cols'])}")
        if (c["row"], c["col"]) in seen:
            raise SvgDiagramError(f"{c['path']}: cell {c['row']},{c['col']} is given twice; list all its values on one line")
        seen.add((c["row"], c["col"]))
        if not c["vals"]:
            raise SvgDiagramError(f"{c['path']}: a cell line needs at least one value code (leave an empty cell out)")
        if len(c["vals"]) > MATRIX_MAX_CHIPS:
            raise SvgDiagramError(f"{c['path']}: {len(c['vals'])} values in one cell; at most {MATRIX_MAX_CHIPS}")
        if len(set(c["vals"])) != len(c["vals"]):
            raise SvgDiagramError(f"{c['path']}: a value is repeated in one cell")
        for v in c["vals"]:
            if v not in codes:
                raise SvgDiagramError(f"{c['path']}: value code '{v}' is not declared (add 'values: {v}=라벨 | ...')")


def _matrix_colors(values, p):
    """{code: (face, line)}: chip filled with the light face, label and border in the line colour (>= 4.5:1)."""
    out = []
    for i, v in enumerate(values):
        col = v["color"]
        if isinstance(col, str):
            viz = p.get("viz", {})
            if col not in viz:
                raise SvgDiagramError(f"{v['path']}: theme has no visualization colour '{col}'")
            col = viz[col]
        if col:
            face, line = col["face"], col["line"]
        else:  # no colour: a neutral chip
            face, line = p["paper_2"], p["ink"]
        ratio = _contrast(line, face)
        if ratio < 4.5:
            raise SvgDiagramError(f"{v['path']}: value '{v['code']}' label colour has {ratio:.1f}:1 on its fill; need 4.5:1. "
                                  f"Use a lighter fill or a palette name")
        out.append((v["code"], face, line))
    return {c: (f, l) for c, f, l in out}


def build_matrix(data, width, palette, sizes, presentation=False, orientation="portrait", fit_h=None, row_extra=0.0):
    _validate_matrix(data, presentation, orientation)
    key = "presentation" if presentation else ("landscape" if orientation == "landscape" else "document")
    svg = _Svg(width, palette, sizes)
    p, s = palette, sizes
    pad = 10.0
    top = _panel(svg, data.get("eyebrow"))
    rows, cols, vals = data["rows"], data["cols"], data["values"]
    nr, nc = len(rows), len(cols)
    colors = _matrix_colors(vals, p)
    label_of = {v["code"]: v["label"] for v in vals}
    fs_name, fs_id, fs_chip, fs_ref = s["label"], s["chip"], s["value"], s["chip"]  # v0.9.11: title / meta / sub / meta
    lh_name, lh_id = fs_name * 1.2, fs_id * 1.2
    # row header: as wide as the longest name / identifier, capped at 30% of the width
    want = max([_measure(r["name"], fs_name, True) for r in rows] + [_measure(r["ident"], fs_id) for r in rows if r["ident"]])
    head_w = min(max(want + 12.0, 60.0 * (s["label"] / 6.2)), width * 0.3)
    hx = pad + 4.0
    hlim = head_w - 8.0
    heads = {}
    for r in rows:
        nm = _wrap_words(r["name"], fs_name, hlim, 2, r["path"] + ".name")
        ids = _wrap_dotted(r["ident"], fs_id, hlim, 2, r["path"] + ".identifier") if r["ident"] else []
        heads[r["code"]] = (nm, ids)
    x0 = pad + head_w
    col_w = (width - pad - x0) / nc
    cpad, cpad_y = 4.0, 2.8  # cell padding (sides, top/bottom)
    inner = col_w - 2 * cpad
    # column header: number circle + label (2 lines at most), as in process
    rr = s["label"] * 0.85
    col_lines = [_wrap_words(c["label"], s["colhead"], col_w - 6, 2, c["path"] + f".cols '{c['label']}'") for c in cols]
    head_h = 2 * rr + 3.0 + max(len(cl) for cl in col_lines) * s["colhead"] * 1.2 + 5.0
    # chips: label wrapped to 2 lines inside the cell; chips flow left to right and wrap
    chip_lh = fs_chip * 1.2
    chip_pad_x, chip_pad_y, gap = 3.0, 2.2, 2.5
    ref_clear = fs_ref * 1.2  # minimum clear space between the last chip and the reference text on the same line
    chip_cache = {}

    def chip_box(code, path):
        if code not in chip_cache:
            ln = _wrap_words(label_of[code], fs_chip, inner - 2 * chip_pad_x, 2, path + f".value '{code}'")
            w = max(_measure(t, fs_chip) for t in ln) + 2 * chip_pad_x
            h = len(ln) * chip_lh + 2 * chip_pad_y - (chip_lh - fs_chip)
            chip_cache[code] = (ln, w, h)
        return chip_cache[code]

    def layout_cell(c):
        """[(code, x, y)] relative to the cell's inner top-left, ref position, used height."""
        placed, x, y, line_h = [], 0.0, 0.0, 0.0
        for v in c["vals"]:
            ln, w, h = chip_box(v, c["path"])
            if x > 0 and x + w > inner:
                x, y, line_h = 0.0, y + line_h + gap, 0.0
            placed.append((v, x, y))
            x += w + gap
            line_h = max(line_h, h)
        ref = None
        if c["ref"]:
            rw = _measure(c["ref"], fs_ref)
            if rw > inner:
                raise SvgOverflow(f"{c['path']}: reference '{c['ref']}' is wider than the cell ({inner:.0f}pt); shorten it", rw, inner)
            # v0.9.4: the reference shares the last chip line only if it keeps ref_clear (1.2 em) from the last chip's edge
            # (x - gap); otherwise it goes on its own line under the chips (option "row grows", never a reserved column,
            # so single-chip cells and every cell that already had room keep their shape).
            if not placed or inner - rw - (x - gap) >= ref_clear:  # same line as the last chip, right-aligned
                ref = (inner - rw, y + line_h - chip_pad_y)
            else:
                y, line_h = y + line_h + 1.5, fs_ref * 1.2
                ref = (inner - rw, y + fs_ref)
        return placed, ref, y + line_h

    cells = {(c["row"], c["col"]): c for c in data["cells"]}
    lay = {k: layout_cell(c) for k, c in cells.items()}
    row_hs = []
    for r in rows:
        nm, ids = heads[r["code"]]
        hh = len(nm) * lh_name + len(ids) * lh_id
        ch_ = max([lay[(r["code"], j + 1)][2] for j in range(nc) if (r["code"], j + 1) in lay] + [0.0])
        rh = max(hh, ch_) + 2 * cpad_y
        row_hs.append(rh + min(row_extra, rh * FILL_NODE_MAX))  # v0.9.11 fill=height: taller rows, content centred
    y0 = top + head_h
    ybot = y0 + sum(row_hs)
    # bands, rules, header column
    y = y0
    for i, r in enumerate(rows):
        if i % 2 == 0:
            svg.rect(pad, y, width - 2 * pad, row_hs[i], fill=p["paper_2"])
        nm, ids = heads[r["code"]]
        hh = len(nm) * lh_name + len(ids) * lh_id
        ty = y + (row_hs[i] - hh) / 2
        for k, t in enumerate(nm):
            svg.text(hx, ty + fs_name * 0.88 + k * lh_name, t, fs_name, p["ink"], bold=True)
        ty += len(nm) * lh_name
        for k, t in enumerate(ids):
            svg.text(hx, ty + fs_id * 0.88 + k * lh_id, t, fs_id, p["soft"])
        y += row_hs[i]
    y = y0
    for i in range(nr + 1):
        svg.out.append(f'<line x1="{pad:.2f}" y1="{y:.2f}" x2="{width - pad:.2f}" y2="{y:.2f}" stroke="{p["rule"]}" stroke-width="0.5"/>')
        if i < nr:
            y += row_hs[i]
    for j in range(nc + 1):
        xx = x0 + j * col_w
        sw_ = 0.7 if j == 0 else 0.35
        svg.out.append(f'<line x1="{xx:.2f}" y1="{y0:.2f}" x2="{xx:.2f}" y2="{ybot:.2f}" stroke="{p["rule"]}" stroke-width="{sw_}"/>')
    for j, c in enumerate(cols):
        cx = x0 + j * col_w + col_w / 2
        svg.out.append(f'<circle cx="{cx:.2f}" cy="{top + rr:.2f}" r="{rr:.2f}" fill="{p["rule"]}" stroke="none"/>')
        svg.text(cx, top + rr + s["chip"] * 0.36, str(j + 1), s["chip"], p["ink"], bold=True, anchor="middle")
        for k, t in enumerate(col_lines[j]):
            svg.text(cx, top + 2 * rr + 3.0 + s["colhead"] * 0.85 + k * s["colhead"] * 1.2, t, s["colhead"], p["muted"],
                     anchor="middle")
    # cells
    used = []
    y = y0
    for i, r in enumerate(rows):
        for j in range(nc):
            k = (r["code"], j + 1)
            if k not in lay:
                continue  # an empty cell stays empty
            placed, ref, hgt = lay[k]
            cx0 = x0 + j * col_w + cpad
            cy0 = y + (row_hs[i] - hgt) / 2
            for code, dx, dy in placed:
                ln, w, h = chip_box(code, cells[k]["path"])
                face, line = colors[code]
                svg.rect(cx0 + dx, cy0 + dy, w, h, fill=face, stroke=line, sw=0.5, rx=2)
                for q, t in enumerate(ln):
                    if len(ln) == 1:
                        svg.chip_text(cx0 + dx + w / 2, cy0 + dy, h, t, fs_chip, line)
                    else:
                        svg.text(cx0 + dx + chip_pad_x, cy0 + dy + chip_pad_y + fs_chip * 0.86 + q * chip_lh, t, fs_chip, line)
                if code not in used:
                    used.append(code)
            if ref:
                svg.text(cx0 + ref[0], cy0 + ref[1], cells[k]["ref"], fs_ref, p["soft"])
        y += row_hs[i]
    # legend: the values actually used, in declaration order
    end = ybot + 6.0
    size = s["legend"]
    row_h = size * 1.35 + 4.0
    x, ly = pad, end + size
    svg.text(x, ly, "VALUES", s["chip"], p["soft"], bold=True)
    x += _measure("VALUES", s["chip"], True) + 6
    for v in vals:
        if v["code"] not in used:
            continue
        face, line = colors[v["code"]]
        sw_w, sw_h = 12.0, size * 1.2
        n_used = sum(1 for c in data["cells"] if v["code"] in c["vals"])
        lab = f"{v['label']} ({n_used})"
        item_w = sw_w + 4 + _measure(lab, size) + 12
        if x + item_w > width - pad and x > pad + 40:
            x, ly = pad, ly + row_h
        svg.rect(x, ly - sw_h + 1.6, sw_w, sw_h, fill=face, stroke=line, sw=0.5, rx=2)
        svg.text(x + sw_w + 4, ly, lab, size, p["muted"])
        x += item_w
    end = ly + 4.0
    if any(c["ref"] for c in data["cells"]):
        svg.text(pad, end + size + 1.0, "칸 오른쪽 아래 작은 글자는 참조 표기입니다. 빈 칸은 해당 없음입니다.", size, p["soft"])
        end += size + 5.0
    total = end + 2.0 + 8.0
    limit = max(MATRIX_LIMITS[key]["max_h"], fit_h or 0.0, _FILL["to"] or 0.0)  # a slide column that fills the slide body may be taller
    if total > limit:
        raise SvgOverflow(f"diagram(matrix): the matrix is {total:.1f}pt tall; "
                              f"{ {'presentation': '16:9', 'landscape': 'A4 landscape', 'document': 'A4'}[key]} fits "
                              f"{limit:.0f}pt at full size. Use fewer rows, fewer values per cell "
                              f"or shorter value labels", total, limit, "height")
    return _finish(svg, data.get("eyebrow"), end + 2.0)


def build_svg_diagram(variant, body, width, palette, presentation=False, orientation="portrait", bare=False, fit_h=None,
                      label_scale=1.0, text_factor=None, proc_fit=None, ladder=None, stretch_h=None, fit_scale=1.0,
                      fill_h=None, word_break=False):
    """Parse the fenced block body and return (svg_text, caption). bare=True drops the panel frame (fill and border).
    fit_scale (v0.9.10): the renderer's fit scale for an overflowing figure; text = layout size x label_scale x fit_scale.
    fit_h (pt): the height a figure may take at full size when it sits in a slide column that fills the slide body (matrix guard).
    text_factor: process text size over the A4 sizes (v0.9.7: layout body / 8.9; None = the old SLIDE_SCALE on slides).
    word_break (v0.9.11): an over-wide identifier may break after : _ - . / (the renderer sets it only after the text fit
    failed at the 4.0pt floor); otherwise identifiers are never split."""
    _WORD_BREAK["on"] = bool(word_break)
    try:
        return _build_svg_diagram_once(variant, body, width, palette, presentation, orientation, bare, fit_h, label_scale,
                                       text_factor, proc_fit, ladder, stretch_h, fit_scale, fill_h)
    finally:
        _WORD_BREAK["on"] = False


def _build_svg_diagram_once(variant, body, width, palette, presentation, orientation, bare, fit_h, label_scale, text_factor,
                            proc_fit, ladder, stretch_h, fit_scale, fill_h):
    label_scale = label_scale * fit_scale
    _FIT["scale"] = fit_scale
    if fill_h:
        svg_text, caption = _fill_svg_diagram(variant, body, width, palette, presentation, orientation, fit_h, label_scale,
                                              text_factor, ladder, fill_h)
    else:
        svg_text, caption = _build_svg_diagram(variant, body, width, palette, presentation, orientation, fit_h, label_scale,
                                               text_factor, proc_fit, ladder, stretch_h)
    if label_scale != 1.0:
        from diagram_components import check_label_floor  # lazy: keeps this module importable without reportlab
        sizes_used = [float(v) for v in re.findall(r'font-size="([\d.]+)"', svg_text)]
        if sizes_used:
            check_label_floor(min(sizes_used), label_scale, f"diagram({variant})")
    if bare:
        svg_text = re.sub(r'<rect x="0\.4" y="0\.4" [^>]*/>', "", svg_text, count=1)
    return svg_text, caption


def _svg_h(out):
    return float(re.search(r'<svg[^>]*height="([\d.]+)"', out).group(1))


def _fill_svg_diagram(variant, body, width, palette, presentation, orientation, fit_h, label_scale, text_factor, ladder, fill_h):
    """v0.9.11 fill=height: the figure is made fill_h (SVG units) tall with its text unchanged. The height it lacks goes to
    the parts that may grow, one rule for every variant: row gaps (architecture, schema; no 2x cap), lane padding (process),
    and node / row height up to 1.6x where there is no gap to widen (a one-row architecture, matrix rows). What they cannot
    take is split above and below the content, inside a panel that is fill_h tall. Measured, not predicted: the growth is
    applied, the result measured, and the rest centred."""
    def build(grow=0.0, dy=0.0, to=None):
        _FILL.update(dy=dy, to=to)
        try:
            return _build_svg_diagram(variant, body, width, palette, presentation, orientation, fit_h, label_scale,
                                      text_factor, None, ladder, None, grow=grow)
        finally:
            _FILL.update(dy=0.0, to=None)
    out, cap = build()
    h0 = _svg_h(out)
    if fill_h <= h0 + 0.5:
        return out, cap
    out, cap = build(grow=fill_h - h0)
    h1 = _svg_h(out)
    return build(grow=fill_h - h0, dy=max(0.0, fill_h - h1) / 2.0, to=fill_h)


def _build_svg_diagram(variant, body, width, palette, presentation=False, orientation="portrait", fit_h=None,
                       label_scale=1.0, text_factor=None, proc_fit=None, ladder=None, stretch_h=None, grow=0.0):
    k = label_scale  # v0.9.7 label=NN%: every text size shrinks; widths and wraps are measured from it (x1.0 is exact)
    tf = text_factor if text_factor is not None else (SLIDE_SCALE if presentation else 1.0)
    sizes = {k2: v * tf * k for k2, v in DOC_SIZES.items()}
    if ladder:  # v0.9.9: every variant on every layout takes its text from the body/small ladder (16:9 arch/schema since v0.9.7)
        sizes = ladder_sizes(ladder, VARIANT_LADDER.get(variant, SVG_LADDER), k)
    if variant in ("architecture", "schema"):
        parse, build = (parse_architecture, build_architecture) if variant == "architecture" else (parse_schema, build_schema)
        extra = {"presentation": presentation} if variant == "architecture" else {}
        data = parse(body)
        rows = max(n["row"] for n in (data["nodes"] if variant == "architecture" else data["tables"]))
        if grow:  # v0.9.11 fill=height (see _fill_svg_diagram): architecture node height + row gaps, schema row gaps
            if variant == "architecture":
                extra.update(node_extra=grow, fill=True)
            elif rows > 1:
                extra.update(gap_extra=grow / (rows - 1), fill=True)
            else:
                extra.update(fill=True)
            return build(data, width, palette, sizes, **extra), data.get("caption", "")
        out = build(data, width, palette, sizes, **extra)
        if stretch_h and rows > 1:
            # v0.9.7 height fit with fixed text: a taller cell is filled by wider row gaps (each at most doubled); what is
            # left over stays below the figure (top-aligned). One row has no gap to widen.
            h0 = float(re.search(r'<svg[^>]*height="([\d.]+)"', out).group(1))
            if stretch_h > h0 + 0.5:
                out = build(parse(body), width, palette, sizes, gap_extra=(stretch_h - h0) / (rows - 1), **extra)
        return out, data.get("caption", "")
    if variant == "process":
        if presentation and text_factor is None and not ladder:  # legacy: a lane x step grid kept A4 text on slides
            sizes = {k2: v * PROCESS_SLIDE_SCALE * k for k2, v in DOC_SIZES.items()}
        data = parse_process(body)
        if grow:  # v0.9.11 fill=height: lane padding, no cap (cards stay centred in their lanes)
            base = PROCESS_SLIDE_4LANE_PAD if presentation and len(data["lanes"]) >= 4 else 10.0
            return (build_process(data, width, palette, sizes, presentation, orientation, lane_pad=base + grow / len(data["lanes"])),
                    data.get("caption", ""))
        out = build_process(data, width, palette, sizes, presentation, orientation)
        if proc_fit:
            # v0.9.7 height fit with fixed text: lane padding absorbs the difference to the target height. It shrinks (down to
            # PROCESS_MIN_LANE_PAD) when the grid is too tall and, in a height-fit cell (stretch), grows (up to
            # PROCESS_MAX_LANE_PAD) when the cell is taller. Whatever is still too tall is scaled down by the caller as before.
            target, stretch = proc_fit
            base = PROCESS_SLIDE_4LANE_PAD if presentation and len(data["lanes"]) >= 4 else 10.0
            h0 = float(re.search(r'<svg[^>]*height="([\d.]+)"', out).group(1))
            pad = base + (target - h0) / len(data["lanes"])
            pad = max(PROCESS_MIN_LANE_PAD, min(pad, PROCESS_MAX_LANE_PAD if stretch else base))
            if abs(pad - base) > 0.01:
                out = build_process(parse_process(body), width, palette, sizes, presentation, orientation, lane_pad=pad)
        return out, data.get("caption", "")
    if variant == "matrix":
        if presentation and not ladder:  # legacy (no ladder): a dense grid keeps document-size text on slides
            sizes = {k2: v * PROCESS_SLIDE_SCALE * k for k2, v in DOC_SIZES.items()}
        data = parse_matrix(body)
        row_extra = grow / len(data["rows"]) if grow else 0.0  # v0.9.11 fill=height: taller rows (at most 1.6x)
        return build_matrix(data, width, palette, sizes, presentation, orientation, fit_h, row_extra), data.get("caption", "")
    raise SvgDiagramError(f"unsupported svg diagram variant '{variant}'")

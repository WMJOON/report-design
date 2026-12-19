"""svgchart (v0.10.0): safe loading and theme-role mapping of a vector Plot for the common Diagram panel.

The panel (background, border, eyebrow, caption) is drawn by DiagramFlowable; this module only prepares the Plot:

* asset path: relative to the Markdown file, never absolute, never outside the asset root (the Markdown file's folder);
* safety: no DOCTYPE / ENTITY, <script>, <foreignObject>, <image>, <iframe>, <style> with @import / url(non-#),
  event attributes, or any href that is not an in-document '#id'; at most MAX_BYTES;
* theme: with `theme: inherit`, an element carrying data-rd-role="<role>" gets the theme colour of that role for the
  paint properties it uses (fill, stroke; text without fill gets a fill). data-rd-fill / data-rd-stroke override the role
  for one property. `theme: preserve` keeps every colour of the file (the roles are ignored).
Only declared roles are mapped (no global colour-string replacement). Gradients and CSS rules are not mapped.
"""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

MAX_BYTES = 512 * 1024
THEMES = ("inherit", "preserve")
DATA_KINDS = ("conceptual", "synthetic", "measured")
ROLES = ("primary", "primary-tint", "accent", "accent-tint", "ink", "muted", "soft", "rule", "paper", "paper-2", "white")
FORBIDDEN_TAGS = {"script", "foreignobject", "image", "iframe", "object", "embed", "audio", "video", "animate", "set",
                  "animatetransform", "animatemotion"}
_NS = "http://www.w3.org/2000/svg"
_NONE_PAINT = {"none", "transparent", "inherit", "currentcolor", ""}


class SvgChartError(ValueError):
    pass


def resolve_asset(path_str, base_dir):
    """The SVG file for `path:`; it must stay inside the asset root (the Markdown file's folder)."""
    if base_dir is None:
        raise SvgChartError("diagram(svgchart): no asset root (the Markdown file's folder) to resolve path against")
    raw = str(path_str).strip()
    if re.match(r"^[a-z][a-z0-9+.-]*:", raw, re.I) or raw.startswith(("/", "\\", "~")):
        raise SvgChartError(f"diagram(svgchart): path '{raw}' must be relative to the Markdown file "
                            f"(no absolute paths, no URLs)")
    root = Path(base_dir).resolve()
    target = (root / raw).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise SvgChartError(f"diagram(svgchart): path '{raw}' leaves the asset root {root}; keep the SVG next to the "
                            f"Markdown file or in a sub-folder") from None
    if target.suffix.lower() != ".svg":
        raise SvgChartError(f"diagram(svgchart): path '{raw}' must be an .svg file")
    if not target.is_file():
        raise FileNotFoundError(f"diagram(svgchart): SVG not found: {target}")
    return target


def _local(tag):
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def _check_safe(root, source):
    for el in root.iter():
        name = _local(el.tag)
        if name in FORBIDDEN_TAGS:
            raise SvgChartError(f"diagram(svgchart): {source}: <{name}> is not allowed (vector plot only)")
        if name == "style":
            css = el.text or ""
            if re.search(r"@import|url\(\s*(?!['\"]?#)", css, re.I):
                raise SvgChartError(f"diagram(svgchart): {source}: <style> may not import or reference external files")
        for attr, val in el.attrib.items():
            a = _local(attr)
            if a.startswith("on"):
                raise SvgChartError(f"diagram(svgchart): {source}: event attribute '{a}' is not allowed")
            if a == "href" and not str(val).strip().startswith("#"):
                raise SvgChartError(f"diagram(svgchart): {source}: external reference '{val}' is not allowed "
                                    f"(only in-document '#id' references)")
            if re.search(r"url\(\s*(?!['\"]?#)", str(val), re.I):
                raise SvgChartError(f"diagram(svgchart): {source}: attribute '{a}' references an external file")
            if re.search(r"javascript:", str(val), re.I):
                raise SvgChartError(f"diagram(svgchart): {source}: script URL in attribute '{a}'")


def role_colors(tokens):
    """Theme colours per role (from the resolved tokens; nothing hard-coded)."""
    from diagram_components import _blend
    dp, col = tokens["diagram_palette"], tokens["color"]
    white = col["white"]
    return {
        "primary": col["primary"], "primary-tint": _blend(col["primary"], white, 0.88),
        "accent": dp["accent"], "accent-tint": dp["accent_tint"],
        "ink": dp["ink"], "muted": dp["muted"], "soft": dp["soft"], "rule": dp["rule"],
        "paper": _blend(dp["paper"], white, 0.35), "paper-2": dp["paper_2"], "white": white,
    }


def _style_dict(el):
    out = {}
    for part in (el.get("style") or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def _set_prop(el, prop, value):
    st = _style_dict(el)
    if prop in st:
        st[prop] = value
        el.set("style", ";".join(f"{k}:{v}" for k, v in st.items()))
    else:
        el.set(prop, value)


def _get_prop(el, prop):
    return _style_dict(el).get(prop, el.get(prop))


def _paints(value):
    return (value or "").strip().lower() not in _NONE_PAINT and not (value or "").strip().lower().startswith("url(")


def apply_roles(root, colors, source="svg"):
    """Map data-rd-role / data-rd-fill / data-rd-stroke to theme colours. Returns the number of mapped properties."""
    n = 0
    for el in root.iter():
        role = el.attrib.pop("data-rd-role", None)
        frole = el.attrib.pop("data-rd-fill", None)
        srole = el.attrib.pop("data-rd-stroke", None)
        for r in (role, frole, srole):
            if r is not None and r not in colors:
                raise SvgChartError(f"diagram(svgchart): {source}: unknown data-rd-role '{r}' "
                                    f"(known: {', '.join(ROLES)})")
        if not (role or frole or srole):
            continue
        name = _local(el.tag)
        fill, stroke = _get_prop(el, "fill"), _get_prop(el, "stroke")
        if frole:
            _set_prop(el, "fill", colors[frole]); n += 1
        elif role and (_paints(fill) or (fill is None and stroke is None) or (name == "text" and fill is None)):
            _set_prop(el, "fill", colors[role]); n += 1
        if srole:
            _set_prop(el, "stroke", colors[srole]); n += 1
        elif role and _paints(stroke):
            _set_prop(el, "stroke", colors[role]); n += 1
    return n


def strip_roles(root):
    for el in root.iter():
        for a in ("data-rd-role", "data-rd-fill", "data-rd-stroke"):
            el.attrib.pop(a, None)


def prepare_svg(path, theme, tokens):
    """Read, check and theme an SVG file; returns SVG text ready for svglib. `theme` is inherit | preserve."""
    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise SvgChartError(f"diagram(svgchart): {path.name} is larger than {MAX_BYTES // 1024} KB")
    text = path.read_text(encoding="utf-8")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
        raise SvgChartError(f"diagram(svgchart): {path.name}: DOCTYPE / ENTITY declarations are not allowed")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise SvgChartError(f"diagram(svgchart): {path.name}: malformed SVG ({exc})") from None
    if _local(root.tag) != "svg":
        raise SvgChartError(f"diagram(svgchart): {path.name}: the root element must be <svg>")
    _check_safe(root, path.name)
    if theme == "inherit":
        apply_roles(root, role_colors(tokens), path.name)
    else:
        strip_roles(root)
    ET.register_namespace("", _NS)
    return ET.tostring(root, encoding="unicode")

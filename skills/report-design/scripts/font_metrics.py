"""Vertical centre of chip letters, read from the theme font file (no new dependency: reportlab's TTFontFile).

Chips hold short codes (mostly capitals/digits, sometimes Hangul). For each font we read the glyph boxes (yMin/yMax
from the `glyf` table) of representative capitals/digits and Hangul syllables and take the mean box middle of each
group; the group that matches the chip text is used (capitals/digits for Latin codes, Hangul for Korean text). A small optical offset (OPTICAL_EM) is added: it
was calibrated by measuring rendered chips at 300 dpi so the letters look centred, not just their boxes.
Results are cached per font file. A missing file, unreadable table or a font without any sample glyph falls back to
DEFAULT_MID with a one-time warning (never an exception during rendering).
"""
import sys
from pathlib import Path

CAPS_SAMPLE = "HEZ0189"
HANGUL_SAMPLE = "가한글"
OPTICAL_EM = 0.025
DEFAULT_MID = 0.395  # Noto Sans KR result, used when a font cannot be read
_cache = {}
_warned = set()


class FontMetricsError(RuntimeError):
    pass


def _warn(key, msg):
    if key not in _warned:
        _warned.add(key)
        print(f"warning: {msg}; using the default chip text centre {DEFAULT_MID} em", file=sys.stderr)


def glyph_boxes(font_path, chars):
    """{char: (yMin, yMax) in em} for the characters the font has outlines for (TrueType `glyf`)."""
    from reportlab.pdfbase.ttfonts import TTFontFile
    path = Path(font_path)
    if not path.exists():
        raise FontMetricsError(f"font file not found: {path}")
    try:
        f = TTFontFile(str(path))
        em = float(f.unitsPerEm)
        out = {}
        for ch in chars:
            g = f.charToGlyph.get(ord(ch))
            if g is None or g + 1 >= len(f.glyphPos):
                continue
            if f.glyphPos[g + 1] == f.glyphPos[g]:  # empty glyph
                continue
            f.seek_table("glyf")
            f.skip(f.glyphPos[g])
            f.read_short()  # number of contours
            f.read_short()  # xMin
            y0, _x1, y1 = f.read_short(), f.read_short(), f.read_short()
            out[ch] = (y0 / em, y1 / em)
        return out
    except FontMetricsError:
        raise
    except Exception as exc:  # corrupt or CFF-only font
        raise FontMetricsError(f"cannot read glyph boxes from {path}: {exc}") from exc


def _group_mid(boxes):
    mids = [(a + b) / 2 for a, b in boxes.values()]
    return sum(mids) / len(mids) if mids else None


def _is_hangul(ch):
    return "\uAC00" <= ch <= "\uD7A3" or "\u1100" <= ch <= "\u11FF" or "\u3130" <= ch <= "\u318F"


def group_mids(font_path):
    """(caps/digits centre, Hangul centre) in em for a font file, None for a group the font lacks (cached)."""
    key = str(font_path)
    if key in _cache:
        return _cache[key]
    try:
        boxes = glyph_boxes(font_path, CAPS_SAMPLE + HANGUL_SAMPLE)
    except FontMetricsError as exc:
        _warn(key, str(exc))
        _cache[key] = (None, None)
        return _cache[key]
    caps = _group_mid({c: boxes[c] for c in CAPS_SAMPLE if c in boxes})
    han = _group_mid({c: boxes[c] for c in HANGUL_SAMPLE if c in boxes})
    if caps is None and han is None:
        _warn(key, f"{font_path} has none of the sample glyphs ({CAPS_SAMPLE}{HANGUL_SAMPLE})")
    _cache[key] = (caps, han)
    return _cache[key]


def text_mid_em(font_path, text=""):
    """Visual centre of chip letters in em above the baseline for this font file.

    The group follows the text: Hangul when the text has Hangul, capitals/digits otherwise (chip codes are mostly
    Latin capitals); the other group stands in when the font lacks the preferred one; DEFAULT_MID when it has neither.
    """
    caps, han = group_mids(font_path)
    first, second = (han, caps) if any(_is_hangul(c) for c in text) else (caps, han)
    mid = first if first is not None else second
    return DEFAULT_MID if mid is None else mid + OPTICAL_EM


def registered_font_mid(font_name, text=""):
    """Centre for a font already registered with reportlab (DS-Bold, ...); the default when it is not registered."""
    try:
        from reportlab.pdfbase import pdfmetrics
        path = pdfmetrics.getFont(font_name).face.filename
    except Exception:
        return DEFAULT_MID
    return text_mid_em(path, text)

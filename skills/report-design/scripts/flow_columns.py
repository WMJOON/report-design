#!/usr/bin/env python3
"""Continuous two-column body flow (v0.10.0, `--layout academic`).

Only the title block and the overview are full width. The whole body is one two-column flow in source order:
left column, right column, next page. No section, table, chart or formula changes the column count or forces a page.
  1. `split_overview` separates the overview from the body; `body_bands` cuts the body at honoured `pagebreak`s only.
  2. The caller builds the flowables at their real width (text width for the header, column width for the body).
  3. `PagePlanner` measures with a dry-run frame (same spacing and splitting rules as ReportLab's Frame, nothing is drawn),
     fills the left column, then the right, then the next page. Only the columns of the LAST page are balanced, over a
     bounded set of candidate heights, and a candidate is kept only if the page count and the order are unchanged.
     Each page becomes a PageTemplate whose frames were planned, so the real render places exactly what was planned.
Indivisible units: a heading stays with the first two lines of the text after it (or with the whole figure/formula that
follows), figures and captions are KeepTogether groups, a formula carries its own margins. Fonts are never shrunk.
"""
import copy
import re
import sys

from xml.sax.saxutils import escape as _xml_escape

from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, FrameBreak, PageBreak, PageTemplate, NextPageTemplate, Spacer
from reportlab.platypus.doctemplate import ActionFlowable
from reportlab.platypus.frames import Frame
import io

FLOW_RE = re.compile(r"^\s*<!--\s*flow\s*:\s*(\S+?)\s*-->\s*$", re.I)
OVERVIEW_RE = re.compile(r"^\s*(개요|overview|초록|요약|abstract|summary)\s*$", re.I)


def parse_flow_marker(line, line_no):
    """`<!-- flow: ... -->` -> its raw value, None when the line is not such a marker. The Academic profile has no mid-body
    full-width band (v0.10.0), so the marker is only diagnosed (see warn_flow_markers), never executed."""
    m = FLOW_RE.match(line)
    return m.group(1) if m else None


def split_overview(blocks):
    """-> (overview_blocks, body_blocks). The overview is the section whose heading is the document's first body heading and
    reads 개요/Overview (Abstract/초록/요약/Summary are accepted aliases), up to the next heading of the same or a higher
    level. With no such heading, plain paragraphs before the first heading are the overview (compatibility path). Without
    either there is no overview. A '개요' heading anywhere else is ordinary body text."""
    blocks = [b for b in blocks if b["kind"] != "flow"]
    first = next((i for i, b in enumerate(blocks) if b["kind"] == "heading"), None)
    if first is None:
        return [], blocks
    lead = []
    for b in blocks[:first]:
        if b["kind"] in ("paragraph", "footnotes"):
            lead.append(b)
        else:
            return [], blocks  # something other than prose precedes the first heading: no implicit overview
    head = blocks[first]
    if OVERVIEW_RE.match(head["text"]):
        end = first + 1
        while end < len(blocks) and not (blocks[end]["kind"] == "heading" and blocks[end]["level"] <= head["level"]):
            end += 1
        return lead + blocks[first:end], blocks[end:]
    return lead, blocks[first:]


def body_bands(blocks, honor_breaks):
    """Body blocks -> [("cols", [blocks]) | ("break", [])]. `pagebreak` is ignored (natural flow) unless the layout opts in;
    returns (bands, ignored_pagebreaks)."""
    bands, ignored = [], 0
    for blk in blocks:
        if blk["kind"] == "pagebreak":
            if honor_breaks:
                if bands and bands[-1][0] != "break":
                    bands.append(("break", []))
            else:
                ignored += 1
            continue
        if bands and bands[-1][0] == "cols":
            bands[-1][1].append(blk)
        else:
            bands.append(("cols", [blk]))
    while bands and bands[-1][0] == "break":
        bands.pop()
    return bands, ignored


def _spacers_to_space_after(flows):
    """Top-level Spacers become spaceAfter of the flowable before them (Frame drops space at the top of a column, a Spacer is
    kept), so the right column starts level with the left one."""
    out = []
    for f in flows:
        if isinstance(f, Spacer) and not getattr(f, "_rd_heading", False) and out:
            prev = out[-1]
            prev.spaceAfter = max(prev.getSpaceAfter(), f.height)
            continue
        if isinstance(f, Spacer) and not out:
            continue
        out.append(f)
    while out and isinstance(out[-1], Spacer):
        out.pop()
    return out


def column_flows(flows):
    """Flowables of a `cols` band, ready for the planner: heading KeepTogether wrappers are opened (KeepTogether.wrap always
    asks for a split, so a heading could not be placed as one piece) and Spacers fold into spaceAfter."""
    from reportlab.platypus import KeepTogether
    flat = []
    for f in flows:
        if isinstance(f, KeepTogether) and getattr(f, "_rd_heading", False):
            for c in f._content:
                c._rd_heading = True
                flat.append(c)
        else:
            flat.append(f)
    return _spacers_to_space_after(flat)


def wide_band(flows):
    out = list(flows)
    while out and isinstance(out[-1], Spacer):
        out.pop()
    return out


def missing_glyphs(text, font_names=("DS-Regular", "DS-Semibold", "DS-Bold")):
    """{font: sorted chars the font has no glyph for}. Printable characters only; math/code are checked by their own paths."""
    from reportlab.pdfbase import pdfmetrics
    chars = {c for c in text if c.isprintable() and not c.isspace()}
    out = {}
    for name in font_names:
        try:
            face = pdfmetrics.getFont(name).face
            cmap = face.charToGlyph
        except Exception:
            continue
        miss = sorted(c for c in chars if ord(c) not in cmap)
        if miss:
            out[name] = miss
    return out


def warn_flow_markers(lines):
    if lines:
        print(f"flow: {len(lines)} `<!-- flow: ... -->` marker(s) ignored (line {', '.join(map(str, lines))}): the Academic profile "
              "keeps the whole body in one continuous two-column flow; use a one-column layout for full-width blocks", file=sys.stderr)


# ── ReportLab CJK split workaround ───────────────────────────────────────────────────────────────────────────────
# Paragraph.split() rebuilds the remainder of a single-style CJK paragraph from its line strings, which no longer carry the
# space at each break, so "policies under" prints as "policiesunder". `_exact_remainder` rebuilds that remainder from the
# paragraph's own text. Enabled by the Academic story only (SPLIT_FIX["on"]); other layouts are untouched.
SPLIT_FIX = {"on": False}

_FUZZ = 1e-6
MIN_HEAD_LINES = 2  # a heading is followed by at least this many lines of the next paragraph in its column
MIN_WIDE_ROOM = 30.0
MIN_COLS_ROOM = 60.0
SLACK = 2.0  # extra frame height in the real render so float noise never pushes a planned line out


class SimFrame(Frame):
    """ReportLab's Frame arithmetic (space before/after, collapse, atTop) without drawing."""

    def _add(self, flowable, canv, trySplit=0):
        flowable._frame = self
        flowable.canv = canv
        try:
            y, p = self._y, self._y1p
            s = 0
            aW = self._getAvailableWidth()
            if not self._atTop:
                s = flowable.getSpaceBefore()
                if self._oASpace:
                    s = max(s - self._prevASpace, 0)
            h = y - p - s
            if h <= 0:
                return 0
            w, h = flowable.wrap(aW, h)
            h += s
            y -= h
            if y < p - _FUZZ:
                return 0
            sa = flowable.getSpaceAfter()
            y -= sa
            if self._oASpace:
                self._prevASpace = sa
            if y != self._y:
                self._atTop = 0
            self._y = y
            return 1
        finally:
            for a in ("canv", "_frame"):
                if hasattr(flowable, a):
                    delattr(flowable, a)

    add = _add


class PlanError(ValueError):
    pass


def _is_head(f):
    return getattr(f, "_rd_heading", False)


def _text_lines(piece):
    bl = getattr(piece, "blPara", None)
    return len(bl.lines) if bl is not None and hasattr(bl, "lines") else None


def _thin_table_split(pieces):
    """A split table whose first piece is the header plus at most one data row, with more rows still to come."""
    first = pieces[0]
    rows = getattr(first, "_cellvalues", None)
    return rows is not None and len(pieces) > 1 and len(rows) <= 2


def _nlines(piece, width=None):
    """Lines of a split piece, read from the blPara that Paragraph.split already filled. Never wrap a piece here: wrapping a
    split remainder in place re-flows it from its fragments and drops the space at its line breaks (CJK mode)."""
    bl = getattr(piece, "blPara", None)
    return len(bl.lines) if bl is not None and hasattr(bl, "lines") else None


def _split_paragraph_core(fr, f, canv, width, placed_before):
    """Frame split with widow/orphan control done here: ReportLab's own allowWidows=0 drops the space at the break of a
    CJK-wrapped paragraph, so the style keeps the defaults and this keeps at least two lines on both sides of a split.
    [] = do not split here (the paragraph moves to the next column whole)."""
    S = fr.split(f, canv)
    if not S or isinstance(S[0], ActionFlowable) or not isinstance(f, Paragraph) or len(S) < 2:
        return S
    n0, nr = _nlines(S[0], width), _nlines(S[-1], width)
    total = _nlines(f, width)  # f was wrapped by the split; a fresh remainder has no blPara yet
    if nr is None and n0 is not None and total is not None:
        nr = total - n0
    if n0 is None or nr is None:
        return S
    if n0 < 2:
        return []
    if nr < 2:
        if n0 >= 4:  # take the last line of the first piece along, so the remainder has two lines
            before = 0 if fr._atTop else f.getSpaceBefore()
            h = fr._y - fr._y1p - before - f.style.leading
            S2 = f.split(width, h) if h > 0 else None
            if S2 and len(S2) > 1 and (_nlines(S2[0], width) or 0) >= 2 and (_nlines(S2[-1], width) or 2) >= 2:
                return S2
        return []
    return S


def _exact_remainder(f, S):
    """Paragraph.split() rebuilds a single-style CJK paragraph's remainder from its line strings, which no longer carry the space
    at each break ("policies" + "under" -> "policiesunder"). Rebuild the remainder from the paragraph's own text instead."""
    if not SPLIT_FIX["on"] or type(f) is not Paragraph or len(S) != 2 or type(S[1]) is not Paragraph:
        return S
    bl = getattr(f, "blPara", None)
    n0 = _nlines(S[0])
    if bl is None or getattr(bl, "kind", None) != 0 or n0 is None or len(f.frags) != 1 or not hasattr(f.frags[0], "text"):
        return S
    full, pos = f.frags[0].text, 0
    for ln in bl.lines[:n0]:
        piece = ln[1][0] if isinstance(ln[1], (list, tuple)) else ln[1]
        i = full.find(piece, pos)
        if i < 0:
            return S  # cannot align the lines with the text: keep ReportLab's remainder
        pos = i + len(piece)
    rest = full[pos:].lstrip(" ")
    if not rest:
        return S
    style = S[1].style
    p2 = Paragraph(_xml_escape(rest), style)
    for k in ("_rd_para", "_rd_heading", "autoLeading"):
        if hasattr(f, k):
            setattr(p2, k, getattr(f, k))
    return [S[0], p2]


def split_paragraph(fr, f, canv, width, placed_before):
    return _exact_remainder(f, _split_paragraph_core(fr, f, canv, width, placed_before))


def _snapshot(fr):
    return fr._y, fr._atTop, fr._prevASpace


def _restore(fr, snap):
    fr._y, fr._atTop, fr._prevASpace = snap


def fill(flows, width, height, canv, heading_rule=True):
    """Place flows top-down in one frame of width x height. Returns (placed, rest, used_height).
    Splits like ReportLab's doctemplate; with heading_rule a heading is never left without MIN_HEAD_LINES of text after it."""
    fr = SimFrame(0, 0, width, height, 0, 0, 0, 0)
    queue = list(flows)
    placed = []
    guard = 0
    while queue:
        guard += 1
        if guard > 20000:
            raise PlanError("column planning did not converge")
        f = queue[0]
        if isinstance(f, ActionFlowable):
            queue.pop(0)
            if isinstance(f, (type(FrameBreak), PageBreak)):
                break
            continue
        if heading_rule and _is_head(f):
            ok, taken, consumed = _place_heading_group(fr, queue, canv)
            if ok:
                placed.extend(taken)
                del queue[:consumed]
                continue
            if placed:
                break  # the heading group moves to the next column with its text
            # at the top of an empty column: fall through and place it as it is
        if fr.add(f, canv, trySplit=1):
            placed.append(f)
            queue.pop(0)
            continue
        if getattr(f, "_rd_nosplit", False) and (placed or not fr._atTop):
            break  # a short table that fits a column stays whole: it moves to the next column
        try:
            S = split_paragraph(fr, f, canv, width, bool(placed))
        except UnboundLocalError as exc:  # ReportLab KeepTogether.split fails when the frame is only a few points high
            raise PlanError(f"{type(f).__name__} cannot be split in a {height:.0f}pt column") from exc
        if S:
            if isinstance(S[0], ActionFlowable):
                queue[0:1] = S
                continue
            if placed and _thin_table_split(S):
                break  # header-only / header + one row would be left at the bottom: the table moves on whole
            if not fr.add(S[0], canv, trySplit=0):
                raise PlanError(f"split piece does not fit its own frame ({type(f).__name__})")
            placed.append(S[0])
            queue[0:1] = S[1:]
            continue
        if fr._atTop and not placed:
            raise PlanError(f"{type(f).__name__} is taller than the available {height:.0f}pt (or wider than {width:.0f}pt)")
        break
    used = max(0.0, height - fr._y - (fr._prevASpace if placed else 0.0))
    return placed, queue, used


def _place_heading_group(fr, queue, canv):
    """Heading flowables (+ their spacers) followed by the next block: place all when the heading leaves room for the whole
    next block, or for MIN_HEAD_LINES of a paragraph. Returns (ok, flowables placed, queue items consumed)."""
    snap = _snapshot(fr)
    taken, i = [], 0
    while i < len(queue) and _is_head(queue[i]):
        if not fr.add(queue[i], canv, trySplit=0):
            _restore(fr, snap)
            return False, [], 0
        taken.append(queue[i])
        i += 1
    if i >= len(queue):
        return True, taken, i
    nxt = queue[i]
    if isinstance(nxt, ActionFlowable):
        return True, taken, i
    if fr.add(nxt, canv, trySplit=0):
        taken.append(nxt)
        return True, taken, i + 1
    S = split_paragraph(fr, nxt, canv, fr._getAvailableWidth(), True)
    if S and not isinstance(S[0], ActionFlowable):
        lines = _text_lines(S[0])
        if lines is None or lines >= MIN_HEAD_LINES:
            if fr.add(S[0], canv, trySplit=0):
                taken.append(S[0])
                queue[i:i + 1] = [S[0]] + list(S[1:])  # the rest continues in the next column
                return True, taken, i + 1
    _restore(fr, snap)
    return False, [], 0


class PagePlanner:
    """Collects bands in order and produces per-page lists of frames: [(x, y_from_top, width, height, flows)]."""

    def __init__(self, content_width, col_width, col_gap, band_gap, page_height, balance_last):
        self.cw, self.colw, self.gap, self.bgap = content_width, col_width, col_gap, band_gap
        self.H, self.balance = page_height, balance_last
        self.canv = Canvas(io.BytesIO())
        self.pages = [[]]
        self.used = 0.0
        self.diag = {"balance": "off" if not balance_last else "not-needed", "candidates": 0}

    def _new_page(self):
        if self.pages[-1]:
            self.pages.append([])
        self.used = 0.0

    def _band_gap(self):
        return self.bgap if self.pages[-1] else 0.0

    def page_break(self):
        self._new_page()

    def add_wide(self, flows):
        rest = list(flows)
        while rest:
            gap = self._band_gap()
            avail = self.H - self.used - gap
            if avail < MIN_WIDE_ROOM and self.pages[-1]:
                self._new_page()
                continue
            placed, rest, used = fill(rest, self.cw, avail, self.canv, heading_rule=False)
            if not placed:
                if not self.pages[-1]:
                    raise PlanError("a full-width block does not fit an empty page")
                self._new_page()
                continue
            self.pages[-1].append(("wide", placed, used, gap))
            self.used += gap + used
            if rest:
                self._new_page()

    def _two(self, flows, h):
        try:
            left, rest, _ = fill(flows, self.colw, h, self.canv)
            right, rest2, _ = fill(rest, self.colw, h, self.canv) if rest else ([], [], 0.0)
        except PlanError:  # a column this short cannot hold the next block: it does not fit
            return [], [], list(flows)
        return left, right, rest2

    def add_cols(self, flows, final=True):
        """Flow `flows` into columns from the current position. `final` = the band that ends the document: its last page is
        balanced (rd:balanceLastColumns); a band that ends at an explicit page break is not (only the last page is)."""
        rest = list(flows)
        while rest:
            gap = self._band_gap()
            avail = self.H - self.used - gap
            if avail < MIN_COLS_ROOM and self.pages[-1]:
                self._new_page()
                continue
            left, right, rest2 = self._two(rest, avail)
            if not left:
                if not self.pages[-1]:
                    fill(rest, self.colw, avail, self.canv)  # raises the specific error (which block is too tall)
                    raise PlanError("a column block does not fit an empty page")
                self._new_page()
                continue
            if rest2:  # the page is full: this band continues on the next page
                self.pages[-1].append(("cols", left, right, avail, gap))
                self.used = self.H
                self._new_page()
                rest = rest2
                continue
            h = avail
            if self.balance and final:
                left, right, h = self._balance(rest, avail, left, right)
            elif not final:
                h = max(self._used_height(left), self._used_height(right))
            else:
                self.diag["balance"] = "off"
            self.pages[-1].append(("cols", left, right, h, gap))
            self.used += gap + h
            rest = []

    def _balance(self, rest, avail, left0, right0):
        """Bounded search for the column height that keeps everything on this page with the smallest |left - right|."""
        lo, hi = 0.0, avail
        while hi - lo > 0.5:
            mid = (lo + hi) / 2.0
            l2, _, rem = self._two(rest, mid)
            if l2 and not rem:
                hi = mid
            else:
                lo = mid
        best = None
        n = 0
        for k in range(0, 17):  # the fit is not monotonic (indivisible blocks): look a little above the bisection result too
            h = min(avail, hi + 3.0 * k)
            l2, r2, rem = self._two(rest, h)
            if rem or not l2:
                continue
            n += 1
            diff = abs(self._used_height(l2) - self._used_height(r2))
            if best is None or diff < best[0] - 1e-6:
                best = (diff, h, l2, r2)
        self.diag["candidates"] = n
        base = abs(self._used_height(left0) - self._used_height(right0))
        if best is None or best[0] >= base - 1e-6:  # nothing better than the natural flow: keep it and say so
            self.diag["balance"] = "kept-natural-flow"
            return left0, right0, avail
        self.diag["balance"] = "balanced"
        return best[2], best[3], best[1]

    def _used_height(self, flows):
        return fill(flows, self.colw, self.H, self.canv, heading_rule=False)[2] if flows else 0.0

    def report(self):
        """Diagnostics: per page the used height of every column block, and how the last page was balanced."""
        pages = []
        for blocks in self.pages:
            cols = [(round(self._used_height(b[1]), 1), round(self._used_height(b[2]), 1)) for b in blocks if b[0] == "cols"]
            wide = [round(b[2], 1) for b in blocks if b[0] == "wide"]
            pages.append({"wide": wide, "columns": cols})
        last = next((c for p in reversed(pages) for c in reversed(p["columns"])), None)
        return {"pages": pages, "page_count": len(pages), "last_columns": last,
                "last_diff": abs(last[0] - last[1]) if last else None, **self.diag}

    # ── emit ────────────────────────────────────────────────────────────────────────────────
    def emit(self, left_x, page_bottom_y, chrome, page_size):
        """Returns (story, [PageTemplate]) for the planned pages."""
        templates, story = [], []
        n = len(self.pages)
        for pi, blocks in enumerate(self.pages):
            frames, y_top = [], page_bottom_y + self.H
            used = 0.0
            lists = []
            for blk in blocks:
                if blk[0] == "wide":
                    _, flows, h, gap = blk
                    used += gap
                    frames.append(Frame(left_x, y_top - used - h - SLACK, self.cw, h + SLACK, 0, 0, 0, 0, id=f"a{pi}-{len(frames)}"))
                    lists.append(flows)
                    used += h
                else:
                    _, left, right, h, gap = blk
                    used += gap
                    for k, fl in enumerate((left, right)):
                        x = left_x + k * (self.colw + self.gap)
                        frames.append(Frame(x, y_top - used - h - SLACK, self.colw, h + SLACK, 0, 0, 0, 0, id=f"a{pi}-{len(frames)}"))
                        lists.append(fl)
                    used += h
            if not frames:
                frames = [Frame(left_x, page_bottom_y, self.cw, self.H, 0, 0, 0, 0, id=f"a{pi}-0")]
                lists = [[]]
            templates.append(PageTemplate(id=f"acad-{pi}", frames=frames, onPage=chrome, pagesize=page_size))
            for fi, fl in enumerate(lists):
                story.extend(fl)
                if fi < len(lists) - 1:
                    story.append(FrameBreak())
            if pi < n - 1:
                story.append(NextPageTemplate(f"acad-{pi + 1}"))
                story.append(PageBreak())
        return story, templates

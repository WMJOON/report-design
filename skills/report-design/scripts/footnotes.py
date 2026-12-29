#!/usr/bin/env python3
"""Markdown footnotes: `[^label]` markers and `[^label]: text` definitions.

A marker with a definition becomes a superscript of the label as written (no renumbering); the definitions stay where
they were written, as a small list (bottom-of-page placement is not supported). Nothing is dropped: a marker without a
definition stays literal, an unreferenced or repeated definition is listed, and each case is warned once on stderr.
"""
import re
import sys
from xml.sax.saxutils import escape

DEF_RE = re.compile(r"^ {0,3}\[\^([^\]\s]+)\]:[ \t]*(.*)$")
MARK_RE = re.compile(r"\[\^([^\]\s\x00]+)\]")

# superscript of a marker, relative to the surrounding text (ReportLab's own default floats half a line up, into the line above)
RISE, SIZE = "33%", "70%"

_STATE = {"defined": set(), "used": [], "missing": [], "repeated": []}  # one render at a time


def begin(labels=()):
    """Start a render: `labels` are all definition labels of the document, repeats included."""
    labels = list(labels)
    _STATE["defined"] = set(labels)
    _STATE["used"], _STATE["missing"] = [], []
    _STATE["repeated"] = sorted({x for x in labels if labels.count(x) > 1}, key=labels.index)


def parse_definitions(lines, i):
    """lines[i] is a definition -> ([(label, text)], next index). Consecutive definitions (blank lines between them allowed)
    make one group; indented lines directly under a definition continue it, up to a blank line, a code fence or `$$`."""
    items = []
    while i < len(lines):
        m = DEF_RE.match(lines[i])
        if not m:
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j > i and j < len(lines) and DEF_RE.match(lines[j]):
                i = j
                continue
            break
        label, parts = m.group(1), [m.group(2).strip()]
        i += 1
        while i < len(lines) and lines[i].startswith(("  ", "\t")) and not DEF_RE.match(lines[i]):
            cont = lines[i].strip()
            if not cont or cont.startswith(("```", "$$")):
                break
            parts.append(cont)
            i += 1
        items.append((label, " ".join(p for p in parts if p)))
    return items, i


def stash(text, keep):
    """Replace each defined marker in `text` (code spans already removed) by `keep(xml)`'s placeholder."""
    def repl(m):
        label = m.group(1)
        at_line_start = m.start() == 0 or m.string[m.start() - 1] == "\n"
        if at_line_start and m.string.startswith(":", m.end()):
            return m.group(0)  # a definition where definitions are not read (inside a quote): keep it as written
        if label not in _STATE["defined"]:
            _note("missing", label)
            return m.group(0)
        _note("used", label)
        return keep(f'<super rise="{RISE}" size="{SIZE}">{escape(label)}</super>')
    return MARK_RE.sub(repl, text)


def plain(text):
    """`text` with defined markers reduced to their label, for measuring table columns."""
    return MARK_RE.sub(lambda m: m.group(1) if m.group(1) in _STATE["defined"] else m.group(0), text)


def strip(text):
    """`text` without defined markers, for plain strings (PDF title, running header and footer)."""
    return MARK_RE.sub(lambda m: "" if m.group(1) in _STATE["defined"] else m.group(0), text)


def report():
    for label in _STATE["missing"]:
        print(f"footnotes: [^{label}] has no definition; kept as written", file=sys.stderr)
    for label in sorted(_STATE["defined"] - set(_STATE["used"])):
        print(f"footnotes: definition [^{label}] has no rendered marker; listed anyway", file=sys.stderr)
    for label in _STATE["repeated"]:
        print(f"footnotes: [^{label}] is defined more than once; every definition is listed", file=sys.stderr)


def _note(key, label):
    if label not in _STATE[key]:
        _STATE[key].append(label)

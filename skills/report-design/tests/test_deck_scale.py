#!/usr/bin/env python3
"""One scale for a set of diagrams: ```diagram architecture group=<key> / scale=fixed (v0.9.8, issue #3).

Run: `.venv/bin/python tests/test_deck_scale.py`.
- option parsing: group=<key>, scale=fixed, one of them once, architecture/schema only
- no option: each figure keeps its own height-fit scale (v0.9.7 path, 0.756 / 0.899 / 1 / 1 on the fictional deck)
- group=<key>: every member is drawn at the smallest scale of its key; shorter members keep their row gaps (space below)
- scale=fixed: one group for the whole deck; separate keys do not mix
- the 4.0pt floor is checked on the scaled text and names the group
"""
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import render_md as rm  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(detail)))
    if not ok:
        fails.append(name)


def err_of(fn):
    try:
        fn()
    except Exception as e:  # noqa: BLE001
        return str(e)
    return ""


# ── measurement hooks: effective text factor = drawn width / laid-out width (as scratch measure.py) ──────────────
RECORD = []
_last = {}
_orig_build = rm.build_svg_diagram


def _build(variant, body, width, *a, **k):
    out = _orig_build(variant, body, width, *a, **k)
    _last.update(width=width, stretch=k.get("stretch_h"))
    return out


_orig_init = rm.SvgFlowable.__init__


def _init(self, drawing, w, h):
    _orig_init(self, drawing, w, h)
    RECORD.append({"factor": w / _last["width"], "h": h, "stretch": _last["stretch"]})


rm.build_svg_diagram = _build
rm.SvgFlowable.__init__ = _init

NAMES = ["수집", "정제", "분류", "저장", "조회", "배포", "감사", "보관", "알림", "집계", "검증", "보고"]


def arch_slide(title, rows, fence_opts="", cols=3, cell="4/6"):
    out = ["---", "", f"## {title}", "", f"````columns 2 {cell} bare=all", "- 모든 항목은 가상의 예시입니다", "|||",
           f"```diagram architecture{fence_opts}", "eyebrow: ARCHITECTURE · " + title]
    for r in range(1, rows + 1):
        names = [f"{NAMES[(r * cols + c) % len(NAMES)]}{r}{c}" for c in range(1, cols + 1)]
        out += [f"- {n} | 가상 단계 설명 | {c},{r}" for c, n in enumerate(names, 1)]
        out += [f"- {a} > {b}" for a, b in zip(names, names[1:])]
    return out + ["```", "````", ""]


def render(slides, tmp, name):
    """Render a deck (list of slide line lists); return the per-figure records of the final pass."""
    md = Path(tmp) / f"{name}.md"
    md.write_text("\n".join(sum(slides, [])[2:]), encoding="utf-8")  # drop the leading '---' (no cover)
    RECORD.clear()
    rm.render_markdown_pdf(md, "slide", "editorial", Path(tmp) / f"{name}.pdf", Path.home() / "Library" / "Fonts")
    n = sum(1 for s in slides if any("```diagram" in ln for ln in s))
    return RECORD[-n:]  # a grouped deck records the measure pass first; keep the final pass


def close(a, b, tol=0.002):
    return abs(a - b) <= tol


# ── 1. Option parsing ──────────────────────────────────────────────────────────────────────────────────────────
S = rm._split_scale_option
check("group=<key> parsed", S(" group=arch-flow", "architecture") == (" ", "arch-flow"), S(" group=arch-flow", "architecture"))
check("scale=fixed is the deck key", S(" scale=fixed", "schema")[1] == rm.SCALE_DECK_KEY)
check("other options pass through", S(" label=85% group=a_1", "architecture") == (" label=85%", "a_1"))
check("no option -> None", S("", "architecture") == (" ", None))
check("scale=80% rejected", "use scale=fixed" in err_of(lambda: S(" scale=80%", "architecture")))
check("bad key rejected", "1-32 letters" in err_of(lambda: S(" group=a/b", "architecture")))
check("empty key rejected", "1-32 letters" in err_of(lambda: S(" group=", "architecture")))
check("both options rejected", "once" in err_of(lambda: S(" group=a scale=fixed", "architecture")))
check("process rejected", "lane padding" in err_of(lambda: S(" group=a", "process")))
check("matrix rejected", "architecture and schema only" in err_of(lambda: S(" group=a", "matrix")))
check("native rejected", "never scaled" in err_of(lambda: S(" scale=fixed", "tree")))
check("unknown-option message lists group", "group=<key>" in err_of(lambda: rm._parse_diagram_options(" foo=1", "architecture")))
_, blks = rm.parse_markdown("## T\n\n```diagram architecture group=g1\n- A | a | 1,1\n```\n", "slide")
check("svg block carries the key", any(b.get("scale_group") == "g1" for b in blks))
check("deck without options has no groups", not rm._has_scale_groups(rm.parse_markdown("\n".join(arch_slide("X", 3)), "slide")[1], "slide"))
check("a key inside a columns cell is found",
      rm._has_scale_groups(rm.parse_markdown("\n".join(arch_slide("X", 3, " group=g")), "slide")[1], "slide"))

ROWS = [6, 5, 3, 2]
with tempfile.TemporaryDirectory() as tmp:
    # ── 2. Without an option: v0.9.7 path, each figure its own scale ────────────────────────────────────────────
    base = render([arch_slide(f"흐름 {i}", r) for i, r in enumerate(ROWS, 1)], tmp, "base")
    f0 = [r["factor"] for r in base]
    check("no option: scales differ by row count (v0.9.7)", f0[0] < f0[1] < 1.0 and close(f0[2], 1) and close(f0[3], 1),
          [round(x, 3) for x in f0])
    check("no option: short figures widen their row gaps (stretch)", base[3]["stretch"] is not None)

    # ── 3. group=<key>: one scale, the smallest ─────────────────────────────────────────────────────────────────
    grp = render([arch_slide(f"흐름 {i}", r, " group=arch-flow") for i, r in enumerate(ROWS, 1)], tmp, "group")
    fg = [r["factor"] for r in grp]
    check("group: every member at the smallest scale", all(close(x, min(f0)) for x in fg), [round(x, 3) for x in fg])
    check("group: subtitle size equal across slides (9pt x scale)", len({round(9 * x, 2) for x in fg}) == 1)
    check("group: no row-gap stretch", all(r["stretch"] is None for r in grp))
    check("group: fewer rows -> shorter figure (space below)", grp[0]["h"] > grp[1]["h"] > grp[2]["h"] > grp[3]["h"],
          [round(r["h"]) for r in grp])
    check("group: tallest member as tall as without the option", close(grp[0]["h"], base[0]["h"], 0.5))

    # ── 4. scale=fixed and separate keys ─────────────────────────────────────────────────────────────────────────
    fx = render([arch_slide(f"흐름 {i}", r, " scale=fixed") for i, r in enumerate(ROWS, 1)], tmp, "fixed")
    check("scale=fixed == one deck group", all(close(a["factor"], b["factor"]) for a, b in zip(fx, grp)))
    two = render([arch_slide("A1", 6, " group=a"), arch_slide("A2", 3, " group=a"),
                  arch_slide("B1", 3, " group=b"), arch_slide("B2", 2, " group=b")], tmp, "two")
    ft = [r["factor"] for r in two]
    check("keys do not mix", close(ft[0], ft[1]) and close(ft[2], 1) and close(ft[3], 1) and ft[0] < 0.8,
          [round(x, 3) for x in ft])
    mixed = render([arch_slide("G", 6, " group=a"), arch_slide("free", 5)], tmp, "mixed")
    check("a diagram without the option keeps its own scale", close(mixed[1]["factor"], f0[1]), mixed[1]["factor"])
    lab = render([arch_slide("L1", 6, " group=a label=85%"), arch_slide("L2", 2, " group=a label=85%")], tmp, "label")
    check("label=NN% combines with group", close(lab[0]["factor"], lab[1]["factor"]) and lab[0]["factor"] > 0.5)

    # ── 5. 4.0pt floor on the scaled text ────────────────────────────────────────────────────────────────────────
    tall = [arch_slide("T1", 12, " group=tall", cols=4, cell="3/7"), arch_slide("T2", 2, " group=tall", cols=4, cell="3/7")]
    msg = err_of(lambda: render(tall, tmp, "tall"))
    check("too small a group scale stops at the 4.0pt floor", "4.0pt floor" in msg and "group=tall" in msg and "T1" in msg, msg)
    msg = err_of(lambda: render([arch_slide("T1", 12, cols=4, cell="3/7")], tmp, "tall0"))
    check("the same figure without the option renders as in v0.9.7", msg == "", msg)

    # ── 6. A4: no wider re-layout in the measure pass; the apply pass lays members out at width / f ───────────────
    def a4_arch(title, rows):
        out = [f"## {title}", "", "```diagram architecture group=g", f"eyebrow: {title}"]
        for r in range(1, rows + 1):
            ns = [f"N{r}{c}" for c in range(1, 4)]
            out += [f"- {n} | 가상 단계 설명 | {c},{r}" for c, n in enumerate(ns, 1)] + [f"- {a} > {b}" for a, b in zip(ns, ns[1:])]
        return out + ["```", ""]
    md = Path(tmp) / "a4.md"
    md.write_text("\n".join(["# 가상 문서", ""] + a4_arch("큰 그림", 12) + a4_arch("작은 그림", 2)), encoding="utf-8")
    RECORD.clear()
    rm.render_markdown_pdf(md, "document", "editorial", Path(tmp) / "a4.pdf", Path.home() / "Library" / "Fonts")
    fa = RECORD[-2:]
    check("A4 group: both members at the same scale < 1", close(fa[0]["factor"], fa[1]["factor"]) and fa[0]["factor"] < 0.95,
          [round(r["factor"], 3) for r in fa])
    check("A4 group: the short member is not stretched (space below)", fa[1]["stretch"] is None and fa[1]["h"] < fa[0]["h"] / 3)

    # ── 7. A whole-slide fit that also shrinks a group member warns ─────────────────────────────────────────────
    import contextlib
    import io
    md = Path(tmp) / "warn.md"
    md.write_text("\n".join(["## 경고 확인", "", "가상 리드 문단입니다. " * 30, "", "- 항목", "- 항목", "- 항목", ""]
                            + arch_slide("W", 6, " group=w")[3:]), encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        rm.render_markdown_pdf(md, "slide", "editorial", Path(tmp) / "warn.pdf", Path.home() / "Library" / "Fonts")
    check("slide fit over a group member warns", "group=w diagram, so it no longer matches" in buf.getvalue(), buf.getvalue())

print(f"\n{len(fails)} failed" if fails else "\nall passed")
sys.exit(1 if fails else 0)

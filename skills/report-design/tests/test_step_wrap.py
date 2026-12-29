#!/usr/bin/env python3
"""Line breaks inside diagram cards: run `python3 tests/test_step_wrap.py`.

A number with its unit and a Latin word are not cut when they fit the line; a chunk wider than the card shrinks the
text. A steps card first gives up side padding, then arrow gap, then text size (A4 not below 7pt); Korean title words
stay whole. Only then is a chunk is cut between characters. All texts are made up.
"""
import sys
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))

from reportlab.pdfbase.pdfmetrics import stringWidth  # noqa: E402

import diagram_components as dc  # noqa: E402
from render_md import register_fonts  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


tokens, _ = load_design_system("academic", "editorial")
register_fonts(tokens, Path.home() / "Library" / "Fonts")
ST = dc._diagram_styles(tokens["diagram_palette"], False)["node_body"]
W = lambda t: stringWidth(t, ST.fontName, ST.fontSize)


def lines(text, width, style=ST):
    p = dc._para(text, style)
    p.wrap(width, 10000)
    if p.blPara.kind == 0:
        return ["".join(w) for _, w in p.blPara.lines]
    return ["".join(f.text for f in ln.words) for ln in p.blPara.lines]


def whole(name, text, chunk, width, style=ST):
    got = lines(text, width, style)
    check(name, any(chunk in ln for ln in got), got)


whole("number+unit, cut inside the digits before", "문의 12,000건", "12,000건", W("문의 12,00") + 0.1)
whole("number+unit, only the unit fell off before", "문의 12,000건", "12,000건", W("문의 12,000") + 0.1)
whole("other number, percent", "오류 유출 37.5% 감소", "37.5%", W("오류 유출 37.") + 0.1)
whole("currency", "총 예산 $1,250,000", "$1,250,000", W("총 예산 $1,25") + 0.1)
whole("Latin word after Korean", "평가지표인calibration", "calibration", W("평가지표인calib") + 0.1)
whole("several frags (line feed)", "가상 지표\n누적 값 48,500명", "48,500명", W("누적 값 48,5") + 0.1)
got = lines("12,000건", W("12,0"))
check("a chunk wider than the line is still cut", len(got) > 1 and "".join(got) == "12,000건", got)
check("text that already fits is one line", lines("문의 12,000건", W("문의 12,000건") + 1) == ["문의 12,000건"])


def steps(body, inner_w):
    d = dc.DiagramFlowable({"variant": "steps", "eyebrow": "가상", "nodes": [{"title": "입력", "body": body},
                            {"title": "출력", "body": "값"}, {"title": "검수", "body": "값"}]},
                           tokens)
    _, detail = d._measure_steps(inner_w)
    ps = [n["top_m"][1][0] for n in detail["nodes"]]
    return ps, d.styles["node_body"].fontSize


chunk = "1,234,567,890건"
full = W(chunk) * 8.2 / ST.fontSize  # width of the chunk at the card body size (8.2pt)


def inner_for(text_w):
    """inner width whose 3 cards are text_w wide once padding and gap are at their minimum"""
    return 3 * (text_w + 9) + 2 * 14


ps, base = steps(chunk, inner_for(full * 0.92))
size = ps[0].style.fontSize
check("steps: still too wide after the space is used -> the text shrinks", 7.0 <= size < base, (size, base))
check("steps: and then stays on one line", len(ps[0].blPara.lines) == 1, ps[0].blPara.lines)
check("steps: every card of the role gets the same size", len({p.style.fontSize for p in ps}) == 1,
      [p.style.fontSize for p in ps])
ps, base = steps(chunk, inner_for(full * 0.81))
got = ["".join(f.text for f in ln.words) if ps[0].blPara.kind else "".join(ln[1]) for ln in ps[0].blPara.lines]
check("steps: shrinking stops at 7pt", abs(ps[0].style.fontSize - 7.0) < 1e-6, ps[0].style.fontSize)
check("steps: at the floor the number and its unit are parted first", got == ["1,234,567,890", "건"], got)
ps, base = steps("9" * 60 + "건", inner_for(30))
check("steps: a number wider than the card is cut between characters", len(ps[0].blPara.lines) > 2)


def card(nodes, inner_w, connect=True):
    d = dc.DiagramFlowable({"variant": "steps", "eyebrow": "가상", "connect": connect, "nodes": nodes}, tokens)
    d._pad_x = 12.0
    return d, d._measure_steps(inner_w)[1]


def texts(part):
    p = part[0] if isinstance(part, tuple) else part
    return [("".join(f.text for f in ln.words) if p.blPara.kind else "".join(ln[1])).strip() for ln in p.blPara.lines]


def part(detail, i, j):
    q = detail["nodes"][i]["top_m"][j]
    return q[0] if isinstance(q, tuple) else q


# four cards in one academic column (216.4pt inside the panel)
FOUR = [{"title": "접수 확인", "body": "문의 34,500건"}, {"title": "확신도 보정", "body": "구간"},
        {"title": "라우팅", "body": "정책"}, {"title": "검수", "body": "용량"}]
d, det = card(FOUR, 216.4)
body, title = part(det, 0, 1), part(det, 1, 0)
check("column width: body and title keep their size", body.style.fontSize == d.styles["node_body"].fontSize
      and title.style.fontSize == d.styles["node_title"].fontSize, (body.style.fontSize, title.style.fontSize))
check("column width: every text is at least 7pt", all((q[0] if isinstance(q, tuple) else q).style.fontSize >= 7.0
      for n in det["nodes"] for q in n["top_m"]))
check("column width: number and unit stay together", "34,500건" in texts(body), texts(body))
check("column width: a Korean title word is not cut", texts(title) == ["확신도", "보정"], texts(title))
check("column width: padding and gap gave way", det["c_pad_x"] < 9 and 14 <= det["arrow_gap"] <= 20,
      (det["c_pad_x"], det["arrow_gap"]))
_, det = card(FOUR, 480)
check("roomy figure: padding 9 and gap 20 are unchanged", det["c_pad_x"] == 9.0 and det["arrow_gap"] == 20.0,
      (det["c_pad_x"], det["arrow_gap"]))
pad_only = [{"title": "가", "body": "1234567890"}, {"title": "나"}]
need = W("1234567890") * 8.2 / ST.fontSize
_, det = card(pad_only, 2 * (need + 12) + 20)
check("padding gives way before the gap", 4.5 <= det["c_pad_x"] < 9 and det["arrow_gap"] == 20.0,
      (det["c_pad_x"], det["arrow_gap"]))

d = dc.DiagramFlowable({"variant": "steps", "eyebrow": "가상", "nodes": [
    {"eyebrow": "UPSTREAM", "title": "입력", "accent": True}, {"eyebrow": "DOWNSTREAMING", "title": "출력"},
    {"eyebrow": "ASSET", "title": "검수"}]}, tokens)
sizes = [n["top_m"][0][0].style.fontSize for n in d._measure_steps(3 * 66 + 10)[1]["nodes"]]
check("steps: accent and plain cards shrink alike", len(set(sizes)) == 1 and sizes[0] < d.styles["node_eyebrow"].fontSize, sizes)

nodes = [{"title": "입력", "body": "문의 12,000건"}] + [{"title": "검수", "body": "가상 설명 문장을 조금 길게 적는다 " * 2}] * 2
d = dc.DiagramFlowable({"variant": "steps", "eyebrow": "가상", "nodes": nodes}, tokens)
d.wrap(175, 100000)
d.fit_h = d.nat_h * 0.9
d.wrap(175, 100000)
size = min([x for x in (getattr(d, "_shrunk_min", None), d.styles["node_eyebrow"].fontSize) if x])
check("height fit with shrunk text: fits, or stops at the floor", d.nat_h <= d.fit_h + 0.5 or d.at_floor, (d.nat_h, d.fit_h))
check("height fit with shrunk text: drawn text stays >= LABEL_MIN_PT",
      size * d.draw_scale >= dc.LABEL_MIN_PT - 1e-6, (size, d.draw_scale))

# one chunk that nothing can hold must not stop the others from getting the space
for name, extra_node in (("title", {"title": "라우팅정책검증자동화"}), ("body", {"title": "나", "body": "Supercalifragilisticexpialidocious"})):
    d, det = card([{"title": "확신도 보정", "body": "문의 12,000건"}, extra_node, {"title": "다"}, {"title": "라"}], 216.4)
    check(f"unfittable {name}: padding and gap are still used first", det["c_pad_x"] == 4.5 and det["arrow_gap"] == 14.0,
          (det["c_pad_x"], det["arrow_gap"]))
    title_words = " ".join(texts(part(det, 0, 0))).split()
    check(f"unfittable {name}: the fitting chunks stay whole", title_words == ["확신도", "보정"]
          and "12,000건" in texts(part(det, 0, 1)), (title_words, texts(part(det, 0, 1))))
_, det = card([{"title": "라우팅정책검증자동화"}, {"title": "가"}, {"title": "나"}, {"title": "다"}], 216.4)
check("only an unfittable title: space before text size", det["c_pad_x"] == 4.5 and det["arrow_gap"] == 14.0,
      (det["c_pad_x"], det["arrow_gap"]))

slide_tokens, _ = load_design_system("slide", "editorial")
d = dc.DiagramFlowable({"variant": "steps", "eyebrow": "가상", "nodes": [{"title": "입력", "body": "9" * 30},
                        {"title": "출력", "body": "값"}]}, slide_tokens, presentation=True)
got = d._measure_steps(200)[1]["nodes"][0]["top_m"][1][0].style.fontSize
meta = min(st.fontSize for st in d.styles.values())
check("steps on a slide: not shrunk below the meta size", abs(got - meta) < 1e-6, (got, meta))

sys.exit(1 if fails else 0)

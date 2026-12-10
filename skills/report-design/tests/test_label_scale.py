#!/usr/bin/env python3
"""Diagram label scale ```diagram <variant> label=NN% (v0.9.7) and edge-label collision avoidance.

Run: `.venv/bin/python tests/test_label_scale.py`.
- option parsing (70..100%, whole percent only), shadow=on still native-only
- native and SVG text sizes scale exactly; boxes are re-measured (fewer wrapped lines -> shorter figure)
- the 4.0pt floor stops a too-small scale with the lowest passing percentage
- text-length limits grow as 1/label, counts stay
- 100% is the old code path (identical output)
- architecture / schema edge labels never sit on an earlier label
"""
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import diagram_components as dc  # noqa: E402
import render_md as rm  # noqa: E402
import svg_diagrams as sd  # noqa: E402
from ttl_loader import load_design_system  # noqa: E402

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


tokens, _ = load_design_system("slide", "editorial")
rm.register_fonts(tokens, Path.home() / "Library" / "Fonts")
PAL = dict(tokens["diagram_palette"], viz=tokens.get("viz_palette", {}), concepts=None)

# ── 1. Option parsing ────────────────────────────────────────────────────────
P = rm._parse_diagram_options
check("label=85% parsed", P(" label=85%", "tree") == (False, 0.85), P(" label=85%", "tree"))
check("shadow=on label=85% together", P(" shadow=on label=85%", "tree") == (True, 0.85))
check("label=70% and label=100% are the bounds", P(" label=70%", "steps")[1] == 0.7 and P(" label=100%", "steps")[1] == 1.0)
check("label= allowed on SVG variants", P(" label=85%", "matrix") == (False, 0.85))
check("no option -> 100%", P("", "tree") == (False, 1.0))
for bad, needle in (("label=69%", "outside 70%..100%"), ("label=101%", "outside 70%..100%"),
                    ("label=0.85", "whole percentage"), ("label=85", "whole percentage"), ("label=abc", "whole percentage")):
    e = err_of(lambda b=bad: P(" " + b, "tree"))
    check(f"{bad} rejected", needle in e, e)
e = err_of(lambda: P(" shadow=on label=85%", "process"))
check("shadow=on still rejected on SVG variants", "native diagrams only" in e, e)
e = err_of(lambda: P(" glow=on", "tree"))
check("unknown option lists label=NN%", "label=NN%" in e, e)

# ── 2. Native: sizes scale exactly, boxes re-measured ────────────────────────
for pres in (False, True):
    a, b = dc._diagram_styles(PAL, pres), dc._diagram_styles(PAL, pres, 0.85)
    ok = all(abs(b[k].fontSize - a[k].fontSize * 0.85) < 1e-9 and abs(b[k].leading - a[k].leading * 0.85) < 1e-9 for k in a)
    xa, xb = dc._ext_styles(PAL, pres), dc._ext_styles(PAL, pres, 0.85)
    ok = ok and all(abs(xb[k].fontSize - xa[k].fontSize * 0.85) < 1e-9 for k in xa)
    check(f"native styles x0.85 ({'slide' if pres else 'A4'})", ok)
check("native 100% styles identical to the old call", all(
    dc._diagram_styles(PAL, True)[k].fontSize == dc._diagram_styles(PAL, True, 1.0)[k].fontSize for k in dc._diagram_styles(PAL, True)))

TREE = ("eyebrow: TREE · 가상\n- 가상 서비스 | 주문과 배송과 결제와 상담을 묶은 가상 체계\n"
        "  - 주문 | 주문 접수와 변경 흐름을 모두 다루는 영역\n    - 조회\n  - 배송 | 배송 흐름\n    - 조회\n")


def tree_h(label, mode="slide", width=330.0):
    data = rm.parse_diagram_block("tree", TREE, mode, label)
    if label != 1.0:
        data["label_scale"] = label
    fl = dc.DiagramFlowable(data, tokens, presentation=(mode == "slide"))
    return fl.wrap(width, 2000)[1]


h100, h85 = tree_h(1.0), tree_h(0.85)
check("native tree: smaller text -> shorter figure (wraps drop)", h85 < h100 * 0.95, (h100, h85))
check("native 70% passes the floor (smallest native text is ~6.8pt at 100% on A4)", tree_h(0.7, "document") > 0)

# ── 3. SVG: font sizes scale, layout re-measured, floor ──────────────────────
ARCH = """eyebrow: 가상 구조
- group 처리 영역 | 2
- 고객 앱 | 주문 요청 | 1,1
- 주문 API 요청 검증 라우팅 | 요청 검증과 라우팅 | 2,1
- 결제 처리 | 승인 | 2,2
- 고객 앱 > 주문 API 요청 검증 라우팅 | 주문
"""


TF = 10.5 / 8.9  # 16:9 text factor (body / A4 body): process text, what render_md passes
LADDER = {"title": 10.5, "zone": 10.5, "body": 9.0, "caption": 8.0}  # 16:9 ladder: architecture / schema text


def svg(variant, body, width, label=1.0, pres=True):
    return sd.build_svg_diagram(variant, body, width, PAL, presentation=pres, label_scale=label,
                                text_factor=TF if pres else 1.0, ladder=LADDER if pres else None)[0]


def sizes(t):
    return sorted(float(v) for v in re.findall(r'font-size="([\d.]+)"', t))


def height(t):
    return float(re.search(r'height="([\d.]+)"', t).group(1))


a, b = svg("architecture", ARCH, 300, 1.0), svg("architecture", ARCH, 300, 0.85)
sa, sb = sizes(a), sizes(b)
ua, ub = sorted(set(sa)), sorted(set(sb))  # distinct sizes: a smaller label may wrap into fewer lines (fewer <text> elements)
check("SVG font sizes x0.85", len(ua) == len(ub) and all(abs(y - x * 0.85) < 0.011 for x, y in zip(ua, ub)), (ua, ub))
check("SVG architecture: smaller title wraps less -> shorter figure", height(b) < height(a) - 3, (height(a), height(b)))
check("SVG 100% equals the old call (no label argument)",
      svg("architecture", ARCH, 300, 1.0) == sd.build_svg_diagram("architecture", ARCH, 300, PAL, presentation=True, text_factor=TF, ladder=LADDER)[0])

PROC = (SK / "examples" / "sample-process.md").read_text(encoding="utf-8")
PROC = re.search(r"```diagram process\n(.*?)```", PROC, re.S).group(1)
e = err_of(lambda: svg("process", PROC, 480, 0.7, False))
check("process 70% below the 4.0pt floor (A4) names the fix", "below the 4.0pt floor" in e and "use label=77% or more" in e, e)
e = err_of(lambda: svg("process", PROC, 860, 0.7, True))
check("16:9 process passes at 70% (process text x body/8.9: chip 6.1pt -> 4.3pt)", e == "", e)
e = err_of(lambda: svg("process", PROC, 480, 0.77, False))
check("process 77% passes (A4)", e == "", e)
check("architecture without chips passes at 70%", err_of(lambda: svg("architecture", ARCH, 300, 0.7)) == "")
SCH = "eyebrow: S\n- table 고객 | public | 1,1\n  - id | PK | uuid\n- table 주문 | public | 2,1\n  - customer_id | FK | uuid\n- 주문 > 고객 | 참조\n"
e = err_of(lambda: svg("schema", SCH, 860, 0.7, True))
check("16:9 schema passes at 70% (16:9 ladder: chip 6.9pt -> 4.8pt)", e == "", e)
e = err_of(lambda: svg("schema", SCH, 480, 0.7, False))
check("A4 schema at 70% stops at the floor (chip 5.2pt -> 3.6pt)", "use label=77% or more" in e, e)

# ── 4. Limits: text lengths grow as 1/label, counts stay ─────────────────────
L = dc.scaled_limits(dc.DIAGRAM_LIMITS["presentation"], 0.85)
check("tree_body 24 -> 28 at 85%", L["tree_body"] == 28, L["tree_body"])
check("tree_body 24 -> 29 at 82%", dc.scaled_limits(dc.DIAGRAM_LIMITS["presentation"], 0.82)["tree_body"] == 29)
check("counts unchanged (pyramid_max, tree_l1_max, steps_min)",
      (L["pyramid_max"], L["tree_l1_max"], L["steps_min"]) == (6, 5, 2), (L["pyramid_max"], L["tree_l1_max"]))
check("title (drawn outside the diagram, full size) is not scaled", L["title"] == dc.DIAGRAM_LIMITS["presentation"]["title"], L["title"])
check("100% returns the same limits object", dc.scaled_limits(dc.DIAGRAM_LIMITS["presentation"], 1.0) is dc.DIAGRAM_LIMITS["presentation"])
body29 = "주문·배송·결제를 묶은 가상 고객 지원 체계 안내문이에요"[:29]
T29 = f"eyebrow: T\n- 가상 서비스 | {body29}\n  - 주문 | 주문\n    - 조회\n  - 배송 | 배송\n    - 조회\n"
e = err_of(lambda: rm.parse_diagram_block("tree", T29, "slide"))
check("16:9 tree root body 29 chars rejected at 100%", "exceeds limit 24" in e, e)
check("... passes at 82%", err_of(lambda: rm.parse_diagram_block("tree", T29, "slide", 0.82)) == "")
PYR = "eyebrow: P\n- 기반 | 데이터\n- 수집 | 로그\n- 분석 | 지표\n- 판단 | 결정\n- 실행 | 개선\n- 공유 | 확산\n- 보관 | 기록\n"
e = err_of(lambda: rm.parse_diagram_block("pyramid", PYR, "slide", 0.7))
check("16:9 pyramid 7 levels still rejected at 70% (count limit 6 since v0.9.8)", "requires 3 to 6 levels" in e, e)

# ── 5. Edge labels never overlap an earlier label ────────────────────────────
TWO_WAY = """eyebrow: 가상 상담 연동
- group 고객 채널 | 1
- group 상담 처리 | 2
- 고객 앱 | 문의 작성 | 1,1
- 상담 서버 | 배정과 응답 | 2,1
- 알림 서비스 | 푸시 발송 | 1,2
- 이력 저장소 | 대화 보관 | 2,2
- 고객 앱 > 상담 서버 | 문의 전송
- 상담 서버 > 고객 앱 | 답변 회신
- 상담 서버 > 이력 저장소 | 대화 저장
- 상담 서버 > 알림 서비스 | 알림 요청
"""
SCHEMA = """eyebrow: 가상 주문 데이터
- table 고객 | public | 1,1
  - id | PK | uuid
- table 주문 | public | 2,1
  - id | PK | uuid
- table 결제 | public | 3,1
  - order_id | FK | uuid
- table 주문 품목 | public | 2,2
  - order_id | FK | uuid
- table 상품 | public | 1,2
  - id | PK | uuid
- table 배송 | public | 3,2
  - order_id | FK | uuid
- 주문 > 고객 | 고객 참조
- 결제 > 주문 | 주문 참조
- 주문 품목 > 주문 | 주문 연결
- 주문 품목 > 상품 | 상품 참조
- 배송 > 주문 | 출고 대상
- 결제 > 주문 품목 | 결제 품목
- 고객 > 주문 품목 | 구매 이력
"""


def label_boxes(t, labels, size):
    out = {}
    for m in re.finditer(r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)"[^>]*text-anchor="middle">([^<]+)</text>', t):
        x, y, fs, txt = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
        if txt in labels:
            w = sd._label_width(txt, fs)
            out[txt] = (x - w / 2, y - fs * 0.95, x + w / 2, y + fs * 0.4)
    return out


def overlaps(bx):
    ks = list(bx)
    return [(a, b) for i, a in enumerate(ks) for b in ks[i + 1:]
            if not (bx[a][2] <= bx[b][0] or bx[b][2] <= bx[a][0] or bx[a][3] <= bx[b][1] or bx[b][3] <= bx[a][1])]


t = svg("architecture", TWO_WAY, 860)
bx = label_boxes(t, {"문의 전송", "답변 회신", "대화 저장", "알림 요청"}, 0)
check("architecture two-way pair: all 4 labels drawn", len(bx) == 4, list(bx))
check("architecture two-way pair: labels do not overlap", not overlaps(bx), overlaps(bx))
t = svg("schema", SCHEMA, 860)
bx = label_boxes(t, {"고객 참조", "주문 참조", "주문 연결", "상품 참조", "출고 대상", "결제 품목", "구매 이력"}, 0)
check("schema shared lane: all 7 labels drawn", len(bx) == 7, list(bx))
check("schema shared lane: labels do not overlap", not overlaps(bx), overlaps(bx))

sys.exit(1 if fails else 0)

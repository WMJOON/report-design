#!/usr/bin/env python3
"""Native diagram cards are flat by default; ```diagram <variant> shadow=on brings the drop shadow back (v0.9.5).

Run: `.venv/bin/python tests/test_shadow.py`. Renders in-process and counts the translucent shadow
rectangles drawn under white cards (fill alpha 0.55), for A4, landscape and 16:9 slide layouts.
"""
import contextlib
import io
import runpy
import sys
import tempfile
from pathlib import Path

from reportlab.pdfgen import canvas as rl_canvas

SK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
fails = []

# Record every rectangle filled while a translucent fill alpha is active: that is the card shadow.
_state = {"alpha": 1.0, "shadow_rects": 0}
_orig = {n: getattr(rl_canvas.Canvas, n) for n in ("setFillAlpha", "rect", "roundRect", "saveState", "restoreState")}
_stack = []


def _set_alpha(self, a):
    _state["alpha"] = a
    return _orig["setFillAlpha"](self, a)


def _count(name):
    def f(self, *args, **kw):
        if _state["alpha"] < 1.0 and kw.get("fill", args[-1] if args else 0):
            _state["shadow_rects"] += 1
        return _orig[name](self, *args, **kw)
    return f


def _save(self):
    _stack.append(_state["alpha"])
    return _orig["saveState"](self)


def _restore(self):
    _state["alpha"] = _stack.pop() if _stack else 1.0
    return _orig["restoreState"](self)


rl_canvas.Canvas.setFillAlpha = _set_alpha
rl_canvas.Canvas.rect = _count("rect")
rl_canvas.Canvas.roundRect = _count("roundRect")
rl_canvas.Canvas.saveState = _save
rl_canvas.Canvas.restoreState = _restore

TREE = """eyebrow: TREE · 가상 서비스 분류
- 가상 서비스 | 최상위
  - 주문 | 주문 흐름
    - 주문 조회
    - 주문 취소
  - 배송 | 배송 흐름 *
    - 배송 조회
  - 결제 | 결제 수단
    - 결제 오류
"""
STEPS = """eyebrow: STEPS · 가상 단계
- 접수 | 요청 받기
- 검토 | 조건 확인 *
- 처리 | 결과 회신
"""


def render(variant, body, layout, opts=""):
    d = Path(tempfile.mkdtemp())
    head = "## h\n\n" if layout == "slide" else "---\ntitle: t\n---\n\n## h\n\n"
    (d / "t.md").write_text(head + f"```diagram {variant}{opts}\n{body}```\n", encoding="utf-8")
    _state.update(alpha=1.0, shadow_rects=0)
    argv = sys.argv
    sys.argv = ["render_md.py", "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout]
    err = ""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(str(SK / "scripts" / "render_md.py"), run_name="__main__")
    except SystemExit as e:
        if e.code not in (0, None):
            err = str(e.code)
    except Exception as e:  # noqa: BLE001 - report any render error as a test failure message
        err = f"{type(e).__name__}: {e}"
    finally:
        sys.argv = argv
    return _state["shadow_rects"], err


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + detail))
    if not ok:
        fails.append(name)


for layout in ("document", "landscape", "slide"):
    for variant, body in (("tree", TREE), ("steps", STEPS)):
        n, err = render(variant, body, layout)
        check(f"{layout} {variant}: default has no shadow rect", not err and n == 0, f"shadows={n} err={err}")
        n, err = render(variant, body, layout, " shadow=off")
        check(f"{layout} {variant}: shadow=off has no shadow rect", not err and n == 0, f"shadows={n} err={err}")
        n, err = render(variant, body, layout, " shadow=on")
        check(f"{layout} {variant}: shadow=on draws shadow rects", not err and n > 0, f"shadows={n} err={err}")

n, err = render("tree", TREE, "slide", " shadow=maybe")
check("unknown shadow value is rejected", "shadow=on|off" in err, f"err={err!r}")
n, err = render("tree", TREE, "slide", " glow=on")
check("unknown option is rejected", "unknown option 'glow=on'" in err, f"err={err!r}")
n, err = render("matrix", "", "slide", " shadow=on")
check("shadow=on on an SVG diagram is rejected", "native diagrams only" in err, f"err={err!r}")

sys.exit(1 if fails else 0)

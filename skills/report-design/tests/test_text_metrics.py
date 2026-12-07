#!/usr/bin/env python3
"""process card text rhythm: chip letters vertically centred, title->description gap like architecture.
Run `python3 tests/test_text_metrics.py` (the pixel check needs numpy + scipy and pdftoppm; it is skipped otherwise)."""
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
sys.path.insert(0, str(SK / "scripts"))
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


import svg_diagrams as sd  # noqa: E402
import font_metrics as fm  # noqa: E402

# Noto Sans KR: caps/digits 0..0.733em, Hangul body -0.077..0.827em (measured with fontTools)
CAP, HAN_LO, HAN_HI = 0.733, -0.077, 0.827
size, h = sd.DOC_SIZES["chip"], sd.DOC_SIZES["chip"] + 3.4
base_off = h / 2 + sd.GLYPH_MID * size  # baseline below the chip top
top_m, bot_m = base_off - CAP * size, h - base_off
check("chip caps: space above and below the letters differ by <= 0.3pt (1.25px at 300dpi)", abs(top_m - bot_m) <= 0.3, (top_m, bot_m))
top_h, bot_h = base_off - HAN_HI * size, h - base_off - (-HAN_LO * size)
check("chip Hangul body is centred too (<= 0.3pt)", abs(top_h - bot_h) <= 0.3, (top_h, bot_h))

# title -> description visible gap in a process card equals architecture's ratio (0.54em of the title size)
s = sd.DOC_SIZES
arch_gap = (4.0 + s["body"]) - 0.077 * s["title"] - 0.827 * s["body"]
arch_ratio = arch_gap / s["title"]
proc_d = (0.35 * s["body"] + 0.85 * s["label"]) + ((sd.TITLE_DESC_GAP + 0.077) * s["body"] + 0.827 * s["label"]) - (0.35 * s["body"] + 0.85 * s["label"])
proc_gap = proc_d - 0.077 * s["body"] - 0.827 * s["label"]
check("process title->description gap ratio matches architecture (+-0.03em)", abs(proc_gap / s["body"] - arch_ratio) <= 0.03, (proc_gap / s["body"], arch_ratio))


# font metrics are read from the font file (no hard-coded Noto value)
import contextlib
import io
import os
import tempfile as _tf
try:
    import reportlab  # noqa: F401
    have_rl = True
except ImportError:
    have_rl = False
if not have_rl:
    print("SKIP font metric checks (reportlab not importable in this python; run with the skill .venv)")
else:
    noto = Path.home() / "Library/Fonts/NotoSansKR-Bold.ttf"
    vera = Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"
    if noto.exists():
        v = fm.text_mid_em(noto, "CUS")
        check("Noto Sans KR caps centre is about 0.395 em (the calibrated value)", abs(v - 0.395) <= 0.01, v)
        check("Noto Sans KR Hangul centre read too", abs(fm.text_mid_em(noto, "고객") - 0.395) <= 0.02)
    else:
        print("SKIP Noto Sans KR value check (font not installed)")
    vv = fm.text_mid_em(vera, "CUS")
    check("another font (Vera) gives a different centre than the default", abs(vv - fm.DEFAULT_MID) > 0.003 and 0.3 < vv < 0.5, vv)
    boxes = fm.glyph_boxes(vera, "H")
    check("glyph box of H in Vera is read from the glyf table (yMin 0, yMax about 0.73)", abs(boxes["H"][0]) < 0.01 and 0.7 < boxes["H"][1] < 0.76, boxes)
    no_hangul = fm.group_mids(vera)
    check("Vera has capitals but no Hangul; Hangul text falls back to the capitals centre", no_hangul[0] is not None and no_hangul[1] is None
          and fm.text_mid_em(vera, "고객") == fm.text_mid_em(vera, "CUS"))
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        miss = fm.text_mid_em("/nonexistent/font.ttf", "CUS")
    check("missing font file falls back to the default with a warning", miss == fm.DEFAULT_MID and "font file not found" in err.getvalue(), err.getvalue())
    bad = Path(tempfile.mkdtemp()) / "bad.ttf"
    bad.write_bytes(b"not a font")
    with contextlib.redirect_stderr(io.StringIO()):
        check("unreadable font file falls back to the default", fm.text_mid_em(bad, "CUS") == fm.DEFAULT_MID)
    try:
        fm.glyph_boxes("/nonexistent/font.ttf", "H")
        check("glyph_boxes on a missing file raises FontMetricsError", False)
    except fm.FontMetricsError:
        check("glyph_boxes on a missing file raises FontMetricsError", True)
    check("an unregistered font name uses the default", fm.registered_font_mid("DS-NoSuchFace", "CUS") == fm.DEFAULT_MID)


# chip -> title gap and content-proportional card height (analytic, from the generated SVG)
import re
from ttl_loader import load_design_system
_tk, _ = load_design_system("document", "editorial")
_pal = dict(_tk["diagram_palette"], viz=_tk["viz_palette"], concepts=None)
_src = ("lanes: A=고객 | B=운영\nsteps: 가 | 나 | 다\n- A | 1 | 접수 | 한 줄 |\n"
        "- B | 2 | 확인 | 한 줄\\n둘째 줄 | 도구\n- A,1 > B,2\n")
_svg = sd.build_svg_diagram("process", _src, 520, _pal)[0]
_t = re.search(r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="([\d.]+)" rx="1.6".*?<text x="[\d.]+" y="([\d.]+)" font-size="6.80"', _svg, re.S)
_gap = float(_t.group(3)) - 0.827 * 6.8 - (float(_t.group(1)) + float(_t.group(2)))
check("chip bottom -> Hangul title top is 0.54em of the title size (was ~0.28em)", abs(_gap / 6.8 - 0.54) <= 0.02, _gap / 6.8)
_h = sorted(float(v) for v in re.findall(r'height="([\d.]+)" rx="3"', _svg))
check("a one-line card is shorter than a three-line card (height follows content)", _h[0] < _h[-1] - 8, _h)

# pixel check on a rendered synthetic process (300 dpi)
try:
    import numpy as np  # noqa: F401
    from PIL import Image  # noqa: F401
    from scipy import ndimage  # noqa: F401
    have = True
except ImportError:
    have = False
if have:
    import numpy as np
    from PIL import Image
    from scipy import ndimage as ndi
    d = Path(tempfile.mkdtemp())
    (d / "t.md").write_text("""---
title: t
---

---

## h

```diagram process
lanes: A=고객 @amber | B=운영 @blue | C=재무
steps: 주문 | 확인 | 배정 | 종료
data: DB=기록
kinds: gate=검수 @violet :GATE
kind-style: chip
- A | 1 | 주문 접수 | 설명 줄 | 도구 | out:DB
- B | 2 | 주문 확인 | 설명 줄 | 도구 | in:DB ~gate
- B | 3 | 재고 배정 | 설명 줄 | 도구 | in:DB
- C | 4 | 정산 | 설명 줄 | 도구 |
- A,1 > B,2
- B,2 > B,3
- B,3 > C,4
```
""", encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", "landscape"], capture_output=True, text=True)
    check("synthetic process renders", r.returncode == 0, r.stderr[-200:])
    subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", str(d / "o.pdf"), str(d / "o")], check=False)
    im = np.array(Image.open(d / "o.png").convert("RGB")).astype(int)
    lab, n = ndi.label(ndi.binary_closing(im.sum(axis=2) / 3 < 140, iterations=2))
    diffs = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        y, x = sl
        hh, ww = y.stop - y.start, x.stop - x.start
        if not (14 <= ww <= 140 and 28 <= hh <= 60) or ww < hh * 1.1:
            continue
        filled = ndi.binary_fill_holes(lab[y, x] == i)
        if filled.sum() < 0.8 * ww * hh:
            continue
        light = filled & (im[y, x].sum(axis=2) / 3 > 200)
        rows = np.where(light.any(axis=1))[0]
        if len(rows):
            diffs.append(rows.min() - ((hh - 1) - rows.max()))
    check("found chips to measure", len(diffs) >= 5, len(diffs))
    check("every chip: letters centred within 1px at 300 dpi", all(abs(v) <= 1 for v in diffs), diffs)
else:
    print("SKIP pixel check (numpy/scipy/Pillow not importable)")
sys.exit(1 if fails else 0)

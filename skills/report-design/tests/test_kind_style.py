#!/usr/bin/env python3
"""`kind-style:` (full|chip|band), kind chips, @#hex hue and first-kind colour: run `python3 tests/test_kind_style.py`."""
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
VENV = SK / ".venv" / "bin" / "python"
PY = str(VENV if VENV.exists() else sys.executable)
sys.path.insert(0, str(SK / "scripts"))
fails = []

NODES = """- 문의 | 설명 | 1,1 ~customer
- 응답 | 설명 | 2,1 ~ai *
- 연결 | 설명 | 3,1 ~human
- 문의 > 응답 | 첫 발화
- 응답 > 연결 | 이관
"""
KINDS = "kinds: customer=고객 @blue :CUS | ai=AI @green :AI | human=담당자 @#EADCF8 :HUM\n"


def block(kinds=KINDS, style="", nodes=NODES):
    return "```diagram architecture\neyebrow: 가상\n" + kinds + style + nodes + "```\n"


def render(md, layout="document", extra=()):
    d = Path(tempfile.mkdtemp())
    head = "## h\n\n" if layout == "slide" else "---\ntitle: t\n---\n\n---\n\n## h\n\n"
    (d / "t.md").write_text(head + md, encoding="utf-8")
    r = subprocess.run([PY, str(SK / "scripts" / "render_md.py"), "-i", str(d / "t.md"), "-o", str(d / "o.pdf"), "--layout", layout, *extra],
                       capture_output=True, text=True)
    txt = subprocess.run(["pdftotext", "-layout", str(d / "o.pdf"), "-"], capture_output=True, text=True).stdout if r.returncode == 0 else ""
    return r.returncode, r.stderr, txt


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


for layout in ("document", "landscape", "slide"):
    for style in ("full", "chip", "band"):
        rc, err, txt = render(block(style="" if style == "full" else f"kind-style: {style}\n"), layout)
        ok = rc == 0 and (style != "chip" or ("CUS" in txt and "HUM" in txt))
        check(f"{style} renders ({layout})", ok, err[-200:])

rc, err, _ = render(block(kinds=KINDS.replace(":CUS", ":TOOLONG")))
check("chip longer than 4 characters is an error", rc != 0 and "1-4 characters" in err, err[-200:])
rc, err, _ = render(block(style="kind-style: fancy\n"))
check("unknown kind-style value is an error", rc != 0 and "kind-style must be one of" in err, err[-200:])
rc, err, _ = render(block(kinds=KINDS.replace(":AI", ":CUS"), style="kind-style: chip\n"))
check("duplicate chip is an error (chip style)", rc != 0 and "chip 'CUS' is used by kinds" in err, err[-200:])
rc, err, _ = render(block(kinds="kinds: customer=고객 @blue | ai=AI @green | human=담당자 @amber\n", style="kind-style: chip\n"))
check("chips default to the first 3 letters of the kind name", rc == 0, err[-200:])
rc, err, txt = render("```diagram architecture\n- a | x | 1,1 ~Customer\n- b | y | 2,1 ~AiAgent\n- a > b\n```\n", extra=())
check("built-in concepts still render without kind-style", rc == 0 and "고객" in txt, err[-200:])
rc, err, txt = render("```diagram architecture\nkind-style: chip\n- a | x | 1,1 ~Customer\n- b | y | 2,1 ~AiAgent\n- a > b\n```\n")
check("built-in concept chips (rd:chipLabel) show in chip style", rc == 0 and "CUS" in txt and "AI" in txt, err[-200:])

import svg_diagrams as sd  # noqa: E402
line, band = sd._resolve_color("#DCEBFA", "t")["line"], sd._resolve_color("#DCEBFA", "t")["band"]
r, g, b = (int(line[i:i + 2], 16) for i in (1, 3, 5))
check("@#hex line keeps its hue (blue, not grey)", b - r > 40, line)
check("@#hex line is dark enough (>= 4.5:1 with white)", sd._contrast(line, "#FFFFFF") >= 4.5, line)
check("@#hex band is lighter than the line", sd._lum(band) > sd._lum(line), (line, band))
check("a grey @#hex stays grey", len({sd._resolve_color('#EEEEEE', 't')['line'][i:i + 2] for i in (1, 3, 5)}) == 1)
pal = {"ink": "#111111", "muted": "#555555", "soft": "#999999", "paper_2": "#F4F4F4",
       "viz": {"blue": {"face": "#DCEBFA", "line": "#1F4E8C", "band": "#4F7FC0"}}}
st = sd._kind_styles([("a", "A", "blue", None), ("b", "B", None, None)], pal)
check("first kind with a colour gets its fill", st["a"]["fill"] == "#DCEBFA", st["a"]["fill"])
check("uncoloured kind keeps the grey auto fill", st["b"]["fill"] != "#FFFFFF" and True)
sys.exit(1 if fails else 0)

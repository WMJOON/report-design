#!/usr/bin/env bash
# setup_venv.sh — report-design 전용 가상환경(.venv)을 스킬 폴더 안에 만든다.
#
#   bash scripts/setup_venv.sh            # .venv 생성 + requirements.txt 설치 + 점검
#   bash scripts/setup_venv.sh --force    # 기존 .venv 를 지우고 새로 만든다
#   PYTHON=/path/to/python3 bash scripts/setup_venv.sh   # 사용할 Python 지정 (3.10 이상, reportlab 요구)
#
# uv 가 있으면 uv 로, 없으면 표준 venv + pip 로 설치한다.
# 설치 후 렌더링: .venv/bin/python scripts/render_md.py --input ... --output ...
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$SKILL_DIR/.venv"
REQ="$SKILL_DIR/requirements.txt"

# Python 3.10 이상을 고른다 (PYTHON 지정 → python3.13…3.10 → python3 순).
py_ok() { "$1" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; }
PY=""
for cand in ${PYTHON:-} python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$cand" >/dev/null 2>&1 && py_ok "$cand"; then PY="$(command -v "$cand")"; break; fi
done
if [ -n "${PYTHON:-}" ] && [ "$PY" != "$(command -v "$PYTHON" 2>/dev/null)" ]; then
  echo "PYTHON=$PYTHON 은 3.10 이상이 아니거나 찾을 수 없습니다." >&2; exit 1
fi

case "${1:-}" in
  --force) rm -rf "$VENV" ;;
  -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
  "") ;;
  *) echo "알 수 없는 옵션: $1 (--force, --help)" >&2; exit 2 ;;
esac

if [ -x "$VENV/bin/python" ] && ! py_ok "$VENV/bin/python"; then
  echo "[0] 기존 .venv 가 Python 3.10 미만이라 다시 만듭니다."
  rm -rf "$VENV"
fi
if [ -x "$VENV/bin/python" ]; then
  echo "[1] 기존 가상환경 사용: $VENV"
elif command -v uv >/dev/null 2>&1; then
  echo "[1] uv 로 가상환경 생성: $VENV"
  uv venv -q --python "${PY:->=3.10}" "$VENV"   # 3.10+ 가 없으면 uv 가 내려받는다
elif [ -n "$PY" ]; then
  echo "[1] $PY -m venv 로 가상환경 생성: $VENV"
  "$PY" -m venv "$VENV"
else
  echo "Python 3.10 이상을 찾지 못했습니다. uv 를 설치하거나(https://docs.astral.sh/uv/) PYTHON=/path/to/python3.10+ 로 지정하세요." >&2
  exit 1
fi

echo "[2] 의존성 설치: $(tr '\n' ' ' < "$REQ")"
if command -v uv >/dev/null 2>&1; then
  uv pip install -q --python "$VENV/bin/python" -r "$REQ"
else
  "$VENV/bin/python" -m pip install -q --upgrade pip
  "$VENV/bin/python" -m pip install -q -r "$REQ"
fi

echo "[3] 점검"
"$VENV/bin/python" -c "import reportlab, pypdf, rdflib, svglib; print('    reportlab', reportlab.Version, '/ pypdf', pypdf.__version__, '/ rdflib', rdflib.__version__, '/ svglib ok')"
command -v pdftoppm >/dev/null 2>&1 \
  && echo "    pdftoppm 있음 (PNG 출력 가능)" \
  || echo "    pdftoppm 없음: PNG 출력(--export-png-dir)을 쓰려면 poppler 설치 (macOS: brew install poppler)"
FONT_DIR="${FONT_DIR:-$HOME/Library/Fonts}"
missing=""
for w in Regular SemiBold Bold; do [ -f "$FONT_DIR/NotoSansKR-$w.ttf" ] || missing="$missing NotoSansKR-$w.ttf"; done
[ -z "$missing" ] \
  && echo "    한글 글꼴 있음 ($FONT_DIR)" \
  || echo "    한글 글꼴 없음:$missing → $FONT_DIR 에 두거나 렌더링 때 --font-dir 지정"

echo "완료. 렌더링:"
echo "  $VENV/bin/python $SKILL_DIR/scripts/render_md.py --input doc.md --output doc.pdf"

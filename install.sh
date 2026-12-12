#!/usr/bin/env sh
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
PY_SCRIPT="$SCRIPT_DIR/scripts/install.py"

if command -v python3 >/dev/null 2>&1; then
  exec python3 -X utf8 "$PY_SCRIPT" "$@"
elif command -v python >/dev/null 2>&1; then
  exec python -X utf8 "$PY_SCRIPT" "$@"
else
  echo "未找到 python3 或 python，请先安装 Python 3.10+" >&2
  exit 1
fi

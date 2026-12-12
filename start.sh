#!/usr/bin/env bash
# 一键启动（macOS / Linux）
set -e
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  PY=python3
else
  PY=python
fi
exec "$PY" boot.py "$@"

#!/usr/bin/env bash
# Bật server rồi mở http://127.0.0.1:8000
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
[ -x "$PY" ] || PY=.venv/Scripts/python.exe
echo "Mở http://127.0.0.1:8000 trên trình duyệt"
"$PY" -m uvicorn backend.api.main:app --reload --reload-dir backend

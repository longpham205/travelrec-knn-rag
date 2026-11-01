#!/usr/bin/env bash
# Kiểm tra style (ruff) rồi chạy test (pytest)
set -euo pipefail
cd "$(dirname "$0")/.."
BIN=.venv/bin
[ -d "$BIN" ] || BIN=.venv/Scripts
"$BIN/ruff" check .
"$BIN/python" -m pytest

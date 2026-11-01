#!/usr/bin/env bash
# Chạy các bước pipeline trong scripts/
#   bin/pipeline.sh          chạy 01 02 03 05 06 (các bước không tốn quota Gemini)
#   bin/pipeline.sh 04 06    chỉ chạy bước 04 và 06
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
[ -x "$PY" ] || PY=.venv/Scripts/python.exe
steps=("$@")
[ ${#steps[@]} -gt 0 ] || steps=(01 02 03 05 06)
for s in "${steps[@]}"; do
    for f in scripts/"$s"_*.py; do
        echo; echo "===== $f ====="
        "$PY" "$f"
    done
done

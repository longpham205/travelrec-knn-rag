#!/usr/bin/env bash
# Tạo môi trường ảo .venv, cài thư viện và tạo file .env từ mẫu
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || python3 -m venv .venv
PY=.venv/bin/python
[ -x "$PY" ] || PY=.venv/Scripts/python.exe  # Git Bash trên Windows
"$PY" -m pip install --upgrade pip
"$PY" -m pip install -r requirements-dev.txt
"$PY" -m pip install -e .
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Đã tạo .env - hãy điền GROQ_API_KEY (LLM mặc định) và GEMINI_API_KEY (sinh câu hỏi) vào file này."
fi
echo "Cài đặt xong. Tiếp theo: bin/pipeline.sh rồi bin/run.sh"

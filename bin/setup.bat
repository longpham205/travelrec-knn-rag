@echo off
rem Tao moi truong ao .venv, cai thu vien va tao file .env tu mau
cd /d "%~dp0.."
if not exist .venv (
    python -m venv .venv || exit /b 1
)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements-dev.txt || exit /b 1
.venv\Scripts\python -m pip install -e . || exit /b 1
if not exist .env (
    copy .env.example .env >nul
    echo Da tao .env - hay dien GEMINI_API_KEY vao file nay.
)
echo Cai dat xong. Tiep theo: bin\pipeline.bat roi bin\run.bat

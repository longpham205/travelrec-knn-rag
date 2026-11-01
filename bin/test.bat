@echo off
rem Kiem tra style (ruff) roi chay test (pytest)
cd /d "%~dp0.."
.venv\Scripts\ruff check . || exit /b 1
.venv\Scripts\python -m pytest

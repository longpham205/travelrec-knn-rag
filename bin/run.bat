@echo off
rem Bat server va mo giao dien web
cd /d "%~dp0.."
start "" http://127.0.0.1:8000
.venv\Scripts\python -m uvicorn backend.api.main:app --reload --reload-dir backend

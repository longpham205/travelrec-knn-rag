@echo off
rem Chay cac buoc pipeline trong scripts\
rem   bin\pipeline.bat          chay 01 02 03 05 06 (cac buoc khong ton quota Gemini)
rem   bin\pipeline.bat 04 06    chi chay buoc 04 va 06
cd /d "%~dp0.."
set STEPS=%*
if "%STEPS%"=="" set STEPS=01 02 03 05 06
for %%s in (%STEPS%) do (
    for %%f in (scripts\%%s_*.py) do (
        echo.
        echo ===== %%f =====
        .venv\Scripts\python "%%f" || exit /b 1
    )
)

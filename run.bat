@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m src.main
) else if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m src.main
) else (
    echo Mediul virtual .venv nu a fost gasit. Ruleaza: py -3.11 -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
    pause
)

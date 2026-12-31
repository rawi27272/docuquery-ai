@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run setup_full_ai_windows.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" scripts\start.py --mode full
pause

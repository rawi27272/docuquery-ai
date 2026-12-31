@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run setup_windows.bat first, or use START_HERE.bat.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" scripts\start.py --mode lite
pause

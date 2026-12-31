@echo off
setlocal
cd /d "%~dp0"
echo Installing DocuQuery AI - CPU-friendly edition...
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo Install Python 3.12 from python.org and retry.
        pause
        exit /b 1
    )
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Setup complete. Run run_windows.bat.
pause
exit /b 0
:fail
echo Installation failed. Review the error above.
pause
exit /b 1

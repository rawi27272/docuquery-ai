@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Setting up the virtual environment...
    py -3.12 -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -c "import streamlit,fastapi,PyPDF2,httpx; import docuquery.retrieval" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto fail
)
echo Launching DocuQuery AI. Open http://localhost:8501 if your browser does not open.
".venv\Scripts\python.exe" scripts\start.py --mode lite
pause
exit /b 0
:fail
echo Setup failed. Install Python 3.12 and check your internet connection.
pause
exit /b 1

@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto fail
echo Installing CPU PyTorch and full Hugging Face / FAISS stack. Internet required.
".venv\Scripts\python.exe" -m pip install "torch>=2.6,<3" --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements-ai.txt
if errorlevel 1 goto fail
echo Downloading pretrained models. This can take several minutes...
".venv\Scripts\python.exe" scripts\download_models.py
if errorlevel 1 goto fail
echo Full AI setup complete. Run run_full_ai_windows.bat.
pause
exit /b 0
:fail
echo Setup failed. Review the error above. The light setup is also available.
pause
exit /b 1

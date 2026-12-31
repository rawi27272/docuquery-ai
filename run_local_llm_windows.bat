@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run START_HERE.bat first to create the project environment.
    pause
    exit /b 1
)
echo Local generative mode uses Ollama on localhost:11434.
echo Install the official Ollama Windows application and run: ollama pull qwen2.5:1.5b
echo If the model is unavailable, extractive document answers remain available.
".venv\Scripts\python.exe" scripts\start.py --mode ollama
pause

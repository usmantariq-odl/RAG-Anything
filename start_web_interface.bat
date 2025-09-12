@echo off
echo Starting RAG-Anything Web Interface...
echo.

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found. Please run setup first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" run_web_interface.py

pause

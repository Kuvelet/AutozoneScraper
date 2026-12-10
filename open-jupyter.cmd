@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Read docs/RECREATE.md and set up the notebook environment first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" "tools\launch.py" notebook
if errorlevel 1 pause

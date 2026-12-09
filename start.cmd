@echo off
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not exist "workflow.py" (
 echo Copy these files into event_ai beside main.py first.
 pause
 exit /b 1
)
set "FEED=live"
set "CALENDAR=google"
if not defined USE_OLLAMA set "USE_OLLAMA=1"
echo Open http://127.0.0.1:8000 in your browser after startup.
"%PY%" -m uvicorn ui:app --host 127.0.0.1 --port 8000
pause

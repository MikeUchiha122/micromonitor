@echo off
REM MicroMonitor-RT — Windows launcher
REM Usage: start.bat [port]

SET HOST=%1
IF "%HOST%"=="" SET HOST=127.0.0.1
SET PORT=%2
IF "%PORT%"=="" SET PORT=8088

cd /d "%~dp0"

IF NOT EXIST ".venv" (
    echo =^> Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

REM Actualizar pip correctamente en Windows (evita el error de modificacion)
.venv\Scripts\python.exe -m pip install -q --upgrade pip
.venv\Scripts\python.exe -m pip install -q -r requirements.txt

echo =^> Starting http://%HOST%:%PORT%
REM Open dashboard in default browser ~2s after server boots (silent if no browser)
start "" /B .venv\Scripts\python.exe -c "import time,webbrowser; time.sleep(2); webbrowser.open('http://localhost:%PORT%')"
uvicorn main:app --host %HOST% --port %PORT% --log-level info
pause

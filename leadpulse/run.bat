@echo off
cd /d %~dp0
python -m pip install -q -r requirements.txt
start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:8000"
python -m uvicorn api.app:app --port 8000

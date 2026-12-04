@echo off
cd /d "%~dp0"
if not exist "config\deploy.yaml" (
    copy /Y "config\deploy.template-cn.yaml" "config\deploy.yaml" >nul
)
echo Starting QQSpeedAutoScript ALAS WebUI on http://127.0.0.1:22267 ...
".venv\Scripts\python.exe" gui.py --host 127.0.0.1 --port 22267
pause

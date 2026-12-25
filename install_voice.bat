@echo off
cd /d %~dp0
echo Installing FREE open-source voice packages. No payment, no API key.
python -m pip install --upgrade pip
python -m pip install -r requirements-voice.txt
echo.
echo Done Hari. Now double-click run_voice.bat
pause

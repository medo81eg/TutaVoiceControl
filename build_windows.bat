@echo off
cd /d %~dp0
where py >nul 2>nul && set PY=py -3 || set PY=python
%PY% -m pip install -r requirements.txt pyinstaller
%PY% -m PyInstaller --onefile --name TutaVoiceControl tuta_voice.py
echo Done: dist\TutaVoiceControl.exe - put config.json next to it
pause

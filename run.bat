@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d %~dp0
py -3.12 --version >nul 2>nul && set PY=py -3.12 || set PY=py -3
%PY% -m pip install -r requirements.txt
%PY% -m pywin32_postinstall -install >nul 2>nul
%PY% tuta_voice.py
pause

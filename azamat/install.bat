@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py -3 -m venv venv) || (python -m venv venv)
if not exist venv\Scripts\python.exe (
  echo Python not found. Install it from python.org and tick "Add Python to PATH".
  pause
  exit /b 1
)
venv\Scripts\python.exe -X utf8 install.py
if "%1"=="" pause

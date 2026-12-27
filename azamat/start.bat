@echo off
chcp 65001 >nul
cd /d "%~dp0"
set NEED=
if not exist venv\Scripts\python.exe set NEED=1
if not exist model\am\final.mdl set NEED=1
if defined NEED call install.bat nopause
:run
venv\Scripts\python.exe -X utf8 azamat.py
set CODE=%ERRORLEVEL%
if "%CODE%"=="42" goto run
if "%CODE%"=="0" goto end
if not exist updated.flag goto end
copy /y backup\*.* . >nul
del updated.flag
goto run
:end
pause

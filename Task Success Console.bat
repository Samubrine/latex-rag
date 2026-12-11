@echo off
title Task Success Console
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 src\task_success\app.py
) else (
  python src\task_success\app.py
)
echo.
echo The console has stopped. You can close this window.
pause

@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe goto setup
if not exist packaging\windows\runtime\origin.json goto setup
goto start
:setup
call packaging\windows\setup.cmd || goto failed
:start
".venv\Scripts\python.exe" -B src\zedykeys\main.py %* || goto failed
exit /b 0
:failed
echo Check your internet connection and 64-bit Python 3.11 installation.
pause
exit /b 1

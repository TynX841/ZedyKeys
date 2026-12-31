@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe goto setup
if not exist src\zedykeys\zedy_audio.dll goto setup
goto start
:setup
call packaging\windows\setup.cmd || goto failed
:start
".venv\Scripts\python.exe" -B src\zedykeys\main.py %* || goto failed
exit /b 0
:failed
echo Check Python 3.11 x64, Visual Studio C++ Build Tools, and your internet connection.
pause
exit /b 1

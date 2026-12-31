@echo off
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv || exit /b 1
)
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r packaging\windows\requirements.txt || exit /b 1
call packaging\windows\build_native.cmd || exit /b 1
exit /b 0

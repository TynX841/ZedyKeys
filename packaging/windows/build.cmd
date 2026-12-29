@echo off
cd /d "%~dp0..\.."
call packaging\windows\setup.cmd || exit /b 1
".venv\Scripts\python.exe" -m pip install "pyinstaller>=6.11,<7" || exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --clean --noconfirm --onedir --windowed --name ZedyKeys ^
 --add-data "src\zedykeys\*.txt;src\zedykeys" ^
 --add-data "src\zedykeys\patterns.json;src\zedykeys" ^
 --add-data "src\pixmaps;src\pixmaps" ^
 --add-data "packaging\windows\sound;packaging\windows\sound" ^
 --add-data "packaging\windows\runtime;packaging\windows\runtime" ^
 --add-data "packaging\windows\fonts;packaging\windows\fonts" ^
 --collect-all rtmidi src\zedykeys\main.py || exit /b 1
exit /b 0

@echo off
cd /d "%~dp0..\.."
call packaging\windows\setup.cmd || exit /b 1
".venv\Scripts\python.exe" -m pip install "pyinstaller>=6.11,<7" || exit /b 1
".venv\Scripts\python.exe" packaging\windows\version_info.py build\zedykeys-version.txt || exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --clean --noconfirm --onedir --windowed --name ZedyKeys --version-file build\zedykeys-version.txt ^
 --add-data "src\zedykeys\*.txt;src\zedykeys" ^
 --add-data "src\zedykeys\rtc.js;src\zedykeys" ^
 --add-data "src\zedykeys\patterns.json;src\zedykeys" ^
 --add-data "src\pixmaps;src\pixmaps" ^
 --add-data "packaging\windows\sound;packaging\windows\sound" ^
 --add-binary "src\zedykeys\zedy_audio.dll;src\zedykeys" ^
 --add-data "packaging\windows\fonts;packaging\windows\fonts" ^
 --collect-all rtmidi src\zedykeys\main.py || exit /b 1
copy /Y docs\licensing.md dist\ZedyKeys\THIRD-PARTY-NOTICES.md >nul || exit /b 1
copy /Y LICENSE dist\ZedyKeys\LICENSE >nul || exit /b 1
".venv\Scripts\python.exe" packaging\collect_notices.py dist\ZedyKeys\licenses || exit /b 1
exit /b 0

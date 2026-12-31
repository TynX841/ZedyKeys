@echo off
cd /d "%~dp0..\.."
where cl >nul 2>nul
if errorlevel 1 (
  for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do call "%%i\VC\Auxiliary\Build\vcvars64.bat"
)
where cl >nul 2>nul || exit /b 1
if not exist build mkdir build
cl /nologo /std:c++17 /EHsc /O2 /MT /LD /Fo:build\zedy_audio.obj src\native\zedy_audio.cpp /link /OUT:src\zedykeys\zedy_audio.dll /IMPLIB:build\zedy_audio.lib winmm.lib || exit /b 1
exit /b 0

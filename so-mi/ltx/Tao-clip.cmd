@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "OMP_NUM_THREADS=5"
if not exist ".venv\Scripts\python.exe" (
  echo Run Cai-LTX.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" newshot.py %*
if /I "%~1"=="--check" exit /b %ERRORLEVEL%
pause

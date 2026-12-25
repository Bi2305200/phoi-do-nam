@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" py -3.12 -m venv .venv
if not exist "%PY%" goto fail
"%PY%" -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0 || goto fail
"%PY%" -m pip install -r requirements.txt || goto fail
if /i "%~1"=="--gpu" (
  "%PY%" -m pip install --no-deps --target gpu nvidia-cuda-runtime-cu12==12.9.79 nvidia-cublas-cu12==12.9.2.10 || goto fail
  "%PY%" -m pip install --no-deps --target rtc nvidia-cuda-nvrtc-cu12==12.9.86 || goto fail
)
"%PY%" get.py || goto fail
"%PY%" newshot.py --check || goto fail
echo OK. Open Tao-clip.cmd.
exit /b 0
:fail
echo Setup failed. Check the message above.
pause
exit /b 1

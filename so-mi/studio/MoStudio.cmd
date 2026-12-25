@echo off
setlocal
pushd "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
where ffmpeg.exe >nul 2>&1 || goto ff
where ffprobe.exe >nul 2>&1 || goto ff
set "V=%LOCALAPPDATA%\PhoiDoNam\Studio-v1"
if not exist "%V%\Scripts\python.exe" (
  echo Dang tao moi truong Python cuc bo...
  py -3.12 -m venv "%V%" || goto failed
)
"%V%\Scripts\python.exe" -c "import cv2,scenedetect,fal_client,PIL,httpx,tkinter" >nul 2>&1
if errorlevel 1 (
  echo Dang cai thu vien cho rieng ung dung...
  "%V%\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: -r "app\requirements.txt" || goto failed
)
if /i "%~1"=="--test" (
  "%V%\Scripts\python.exe" -B "app\studio.py" --test
  if errorlevel 1 goto failed
) else (
  start "" "%V%\Scripts\pythonw.exe" -B "app\studio.py"
)
popd
exit /b 0
:ff
echo Thieu FFmpeg hoac FFprobe. Xem HuongDan.txt.
goto stop
:failed
echo Hay kiem tra Python 3.12 va ket noi Internet. Xem HuongDan.txt.
:stop
popd
pause
exit /b 1

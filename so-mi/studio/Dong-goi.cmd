@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
if not exist .venv\Scripts\python.exe exit /b 1
.venv\Scripts\python.exe -m pip install -r app\requirements.txt pyinstaller==6.22.3 || exit /b 1
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed --name PhoiDoNam --noupx --add-data "Anh;Anh" --add-data "app\chu.ass;app" --add-data "app\nen.m4a;app" --add-data "HuongDan.txt;." --add-data "SoMi.mp4;." --copy-metadata fal-client --copy-metadata scenedetect app\studio.py

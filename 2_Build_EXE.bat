@echo off
chcp 65001 >nul
title Awaaz Studio - Build EXE
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name "AwaazStudio" ^
  --collect-all edge_tts ^
  awaaz_studio.py
echo.
echo Done! The EXE is here:  dist\AwaazStudio.exe
pause

@echo off
chcp 65001 >nul
title Awaaz Studio - Install and Run
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Please install Python from https://www.python.org/downloads/
  echo ^(tick "Add Python to PATH" during installation^).
  pause
  exit /b
)
echo Installing required packages...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt
echo.
echo Starting Awaaz Studio...
python awaaz_studio.py
if errorlevel 1 pause

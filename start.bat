@echo off
cd /d "%~dp0"
where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo FFmpeg missing. Install with: winget install Gyan.FFmpeg
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[ui]"
if errorlevel 1 (
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
pause

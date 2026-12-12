@echo off
cd /d "%~dp0"
python -c "import numpy, numba, matplotlib" >nul 2>&1
if errorlevel 1 (
  echo Python or dependencies are missing. Install a compatible Python first, then run:
  echo python -m pip install -r requirements.txt
  pause
  exit /b 1
)
python app.py
pause

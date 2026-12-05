@echo off
setlocal
cd /d "%~dp0"
echo Installing Python dependency (openpyxl)...
py -3 -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check that Python 3.10+ and pip are installed.
  pause
  exit /b 1
)
echo Starting MHW Artian Sequence Generator...
py -3 main.py
if errorlevel 1 pause
endlocal

@echo off
rem One-time setup: creates a private Python environment and installs the libraries.
cd /d "%~dp0"
py -3 -m venv .venv || python -m venv .venv
if errorlevel 1 (
  echo Python was not found. Install Python 3.11 or newer from python.org and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Installation failed. Check the internet connection and run setup.bat again.
  pause
  exit /b 1
)
echo.
echo Setup complete. Double-click run.bat to start the dashboard.
pause

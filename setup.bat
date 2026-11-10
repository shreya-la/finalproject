@echo off
rem One-time setup: creates a private Python environment and installs the libraries.
cd /d "%~dp0"

rem Find a Python that is 3.11 or newer: first the py launcher, then python on PATH.
set "PY="
set "CHECK=import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
py -3 -c "%CHECK%" >nul 2>&1 && set "PY=py -3"
if not defined PY (
  python -c "%CHECK%" >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo Python 3.11 or newer was not found.
  echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
  echo then run setup.bat again.
  pause
  exit /b 1
)
echo Using:
%PY% --version

%PY% -m venv .venv
if errorlevel 1 (
  echo Could not create the Python environment in .venv.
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

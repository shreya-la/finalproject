@echo off
rem Runs the automated tests.
cd /d "%~dp0"
.venv\Scripts\python -m pytest -q
pause

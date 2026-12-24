@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup_windows.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" --version >nul 2>&1
if errorlevel 1 (
  echo The virtual environment is broken. Delete the .venv folder and run setup_windows.bat again.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" app.py
pause

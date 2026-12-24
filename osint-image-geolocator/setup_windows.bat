@echo off
cd /d "%~dp0"

rem ---- find a real Windows Python (the py launcher first, then python) ----
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
  python --version >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo Python 3.9 or newer was not found.
  echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
echo Using:
%PY% --version

rem ---- remove a broken virtual environment (for example one made by another Python) ----
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" --version >nul 2>&1 || rmdir /s /q ".venv"
) else (
  if exist ".venv" rmdir /s /q ".venv"
)

if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv
  if errorlevel 1 (
    echo Could not create the virtual environment.
    pause
    exit /b 1
  )
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Package install failed. Check your internet connection.
  pause
  exit /b 1
)
echo.
echo Setup complete. Start the tool with run_windows.bat
pause

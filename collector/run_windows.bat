@echo off
chcp 65001 > nul
cd /d "%~dp0"
rem Install packages if needed (window shows only briefly), then start the server without a console window.
python -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo Package install failed. Check your internet connection.
  pause
  exit /b 1
)
where pythonw >nul 2>nul
if errorlevel 1 (
  rem pythonw not found: fall back to the console version
  python app.py
  if errorlevel 1 pause
  exit /b
)
start "" pythonw "%~dp0app.py"
exit /b 0

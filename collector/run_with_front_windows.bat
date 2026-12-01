@echo off
chcp 65001 > nul
rem Team screen launcher. Opens ONE window ("team screen + collector") that runs the collector
rem (without its own page) and the team screen (front) dev server, and opens the team screen in the browser.
rem Closing that window (X) or pressing Ctrl+C in it stops BOTH programs together (see run_with_front.py).
rem To enter or change the API key, use run_windows.bat (it opens the collector page).
cd /d "%~dp0"
python -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo Package install failed. Check your internet connection.
  pause
  exit /b 1
)
if not exist "%~dp0..\front\node_modules" (
  echo Installing the team screen packages for the first time...
  pushd "%~dp0..\front"
  call npm install --no-audit --no-fund
  popd
)
start "team screen + collector" python "%~dp0run_with_front.py"
exit /b 0

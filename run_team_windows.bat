@echo off
chcp 65001 > nul
rem Team tool launcher (Windows). Double-click to open ONE window ("team screen") that runs
rem the collector (8766), the analysis backend (back, 8765) and the team screen (front, 5173) together,
rem then opens http://localhost:5173. Close that window (X) or press Ctrl+C in it to stop all of them.
rem See run_team.py for details.
cd /d "%~dp0"
python -m pip install -q -r collector\requirements.txt -r back\requirements.txt
if errorlevel 1 (
  echo Package install failed. Check your internet connection and that Python 3.13 or newer is installed.
  pause
  exit /b 1
)
if not exist "%~dp0front\node_modules" (
  echo Installing the team screen packages for the first time...
  pushd "%~dp0front"
  call npm install --no-audit --no-fund
  popd
)
start "team screen" python "%~dp0run_team.py"
exit /b 0

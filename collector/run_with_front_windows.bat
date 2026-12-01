@echo off
chcp 65001 > nul
rem Team screen launcher: start the collector WITHOUT its own page, start the team screen (front) dev server,
rem and open the team screen in the browser. The team screen keeps the collector alive while it is open
rem (heartbeat). Close the team screen and the collector stops by itself after 5 minutes.
rem To enter or change the API key, use run_windows.bat (it opens the collector page).
cd /d "%~dp0"
python -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo Package install failed. Check your internet connection.
  pause
  exit /b 1
)
rem NO_BROWSER: the collector does not open its own page. If a collector is already running it is reused
rem (an older version is replaced automatically, same as run_windows.bat).
set NO_BROWSER=1
where pythonw >nul 2>nul
if errorlevel 1 (
  start "collector" python app.py
) else (
  start "" pythonw "%~dp0app.py"
)

rem If the team screen is already running, just open it (a second dev server would move to another port).
curl -s -o nul -m 2 http://localhost:5173/ && goto open
cd /d "%~dp0..\front"
if not exist node_modules (
  echo Installing the team screen packages for the first time...
  call npm install --no-audit --no-fund
)
rem The team screen runs in this new window. Close the window (or press Ctrl+C there) to stop it.
start "team screen (npm run dev)" cmd /k npm run dev -- --strictPort
rem Wait up to 60 seconds for the team screen to answer, then open the browser.
for /l %%i in (1,1,30) do (
  curl -s -o nul -m 2 http://localhost:5173/ && goto open
  timeout /t 2 /nobreak > nul
)
echo The team screen did not start. Check the "team screen" window for errors.
pause
exit /b 1

:open
start "" http://localhost:5173
exit /b 0

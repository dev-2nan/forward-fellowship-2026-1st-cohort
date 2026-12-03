@echo off
chcp 65001 > nul
rem Setup and launch (Windows). Run this once, and again after an update.
rem It installs the packages, makes the app shortcut next to this file, starts it, and closes this window.
rem After that, double-click the shortcut. See run.py for details.
cd /d "%~dp0"
where python > nul 2> nul
if errorlevel 1 (
  echo Python is not installed. Install Python 3.13 or newer from python.org, then run this again.
  pause
  exit /b 1
)
python "%~dp0run.py" --setup
if errorlevel 1 exit /b 1
exit /b 0

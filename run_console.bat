@echo off
chcp 65001 > nul
rem Run with the logs shown in a window (for troubleshooting).
rem Close that window or press Ctrl+C in it to stop everything it started. See run.py for details.
cd /d "%~dp0"
start "proposal analysis - log" python "%~dp0run.py"
exit /b 0

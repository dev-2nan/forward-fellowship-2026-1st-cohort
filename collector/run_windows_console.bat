@echo off
chcp 65001 > nul
cd /d "%~dp0"
rem Troubleshooting launcher: keeps the black console window open so errors are visible.
python -m pip install -q -r requirements.txt
python app.py
if errorlevel 1 pause

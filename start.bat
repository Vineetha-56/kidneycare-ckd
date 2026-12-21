@echo off
cd /d "%~dp0"
set "PYTHONW=C:\Users\vinee\AppData\Local\Programs\Python\Python311\pythonw.exe"
if not exist "%PYTHONW%" set "PYTHONW=pythonw"

echo Starting KidneyCare Screening Portal on http://127.0.0.1:5000 ...
start "" "%PYTHONW%" "%~dp0run_background.py"
timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:5000"

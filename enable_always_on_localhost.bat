@echo off
cd /d "%~dp0"
set "PYTHONW=C:\Users\vinee\AppData\Local\Programs\Python\Python311\pythonw.exe"
if not exist "%PYTHONW%" set "PYTHONW=pythonw"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\KidneyCarePortal.lnk"

powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%STARTUP%'); $s.TargetPath = '%PYTHONW%'; $s.Arguments = '\"%~dp0run_background.py\"'; $s.WorkingDirectory = '%~dp0'; $s.Description = 'KidneyCare Screening Portal (http://127.0.0.1:5000)'; $s.Save()"

if exist "%STARTUP%" (
    echo [OK] Auto-start enabled! http://127.0.0.1:5000 will launch automatically when you sign into Windows.
    start "" "%PYTHONW%" "%~dp0run_background.py"
    timeout /t 2 /nobreak >nul
    start "" "http://127.0.0.1:5000"
) else (
    echo [Error] Could not create startup shortcut.
)
pause

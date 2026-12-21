@echo off
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\KidneyCarePortal.lnk"
if exist "%STARTUP%" (
    del "%STARTUP%"
    echo [OK] Auto-start disabled. Removed KidneyCarePortal from Windows Startup.
) else (
    echo Auto-start shortcut was not installed.
)
pause

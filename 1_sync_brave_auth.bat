@echo off
title X Agent - Brave Auth Sync
color 0B
cd /d C:\x_agent

echo ======================================================================
echo           X AGENT - ONE-CLICK BRAVE AUTHENTICATION SYNC
echo ======================================================================
echo.
echo [*] Looking for Brave browser executable...

set BRAVE_EXE=
if exist "C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe" (
    set "BRAVE_EXE=C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
) else if exist "%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe" (
    set "BRAVE_EXE=%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe"
)

if "%BRAVE_EXE%"=="" (
    echo [ERROR] Brave executable not found in default paths!
    pause
    exit /b 1
)

echo [*] Found Brave at: "%BRAVE_EXE%"
echo.
echo [*] Launching Brave with automation debug port on 9222...
start "" "%BRAVE_EXE%" --remote-debugging-port=9222 --user-data-dir="C:\x_agent\brave_session" "https://x.com"

echo [*] Waiting 6 seconds for Brave to establish port...
timeout /t 6 >nul

echo [*] Running sync_session.py to export session tokens...
python core\sync_session.py

if %errorlevel% equ 0 (
    echo.
    echo ======================================================================
    echo  [SUCCESS] Session saved to C:\x_agent\x_auth.json!
    echo  You can now close the opened Brave window and run 2_run_agent.bat.
    echo ======================================================================
) else (
    echo.
    echo [FAIL] Could not capture session. Ensure you are logged into X in the browser window.
)
echo.
pause

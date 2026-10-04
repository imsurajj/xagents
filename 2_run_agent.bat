@echo off
title X Autonomous Agent - Execution Engine
color 0A
cd /d C:\x_agent

:loop
cls
echo ======================================================================
echo           X AGENT - AUTONOMOUS LOCAL OLLAMA OPERATOR
echo ======================================================================
echo  Time: %date% %time%
echo  Model: llama3 (Ollama local)
echo  Auth:  C:\x_agent\x_auth.json
echo  Logs:  http://127.0.0.1:5050
echo ======================================================================
echo.

:: 1. Check Ollama API Status
echo [*] Checking local Ollama service...
curl -s http://127.0.0.1:11434/api/tags >nul 2>&1
if %errorlevel% equ 0 goto ollama_ready

:: 2. Auto-Start Ollama if not running
echo [!] Ollama is not active. Auto-starting Ollama service in background...
start "" /b ollama serve >nul 2>&1

:: Wait loop until Ollama port 11434 is live
set RETRY_COUNT=0
:wait_ollama
set /a RETRY_COUNT+=1
timeout /t 120 >nul
curl -s http://127.0.0.1:11434/api/tags >nul 2>&1
if %errorlevel% equ 0 goto ollama_ready

if %RETRY_COUNT% leq 15 (
    echo [*] Waiting for Ollama engine to boot (attempt %RETRY_COUNT%/15)...
    goto wait_ollama
)

echo [ERROR] Failed to start Ollama automatically. Check if Ollama is installed on PATH.
pause
goto loop

:ollama_ready
echo [OK] Ollama is active and listening on port 11434.
echo.

:: 3. Verify Auth Storage Exists
if not exist "C:\x_agent\x_auth.json" (
    echo [ALERT] C:\x_agent\x_auth.json not found!
    echo [ACTION] Please run 1_sync_brave_auth.bat first to export your login session.
    pause
    goto loop
)

:: 4. Run Execution Cycle (Feed Replier & Likes)
echo ----------------------- [ CYCLE START ] -----------------------
python core\x_engine.py
echo ----------------------- [ CYCLE END ] -------------------------
echo.

:: 5. Cooldown Interval
echo [*] Sleeping for 2.5 hours (120s) before next automatic cycle...
echo [*] You can minimize this window. Press Ctrl+C anytime to stop.
timeout /t 120
goto loop

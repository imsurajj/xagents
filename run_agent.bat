@echo off
title X Autonomous Agent Daemon
cd /d C:\x_agent

:loop
echo [%date% %time%] Verifying Ollama server availability...
curl -s http://127.0.0.1:11434/api/tags >nul 2>&1
if %errorlevel% neq 0 (
    echo [ALERT] Ollama is not running! Start it with 'ollama serve'.
    timeout /t 60
    goto loop
)

echo [%date% %time%] Triggering autonomous X execution cycle...
python core\x_engine.py

echo [%date% %time%] Execution completed. Sleeping for next interval (2.5 hours)...
timeout /t 9000 >nul
goto loop

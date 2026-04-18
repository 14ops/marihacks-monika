@echo off
REM Just Monika Service Launcher for Windows
REM This script runs the AI companion as a background process

REM Set the working directory to the script location
cd /d "%~dp0.."

REM Check if Python is available
where python >nul 2>&1
if errorlevel 1 (
    echo Python not found in PATH. Please install Python 3.11+ and add it to PATH.
    pause
    exit /b 1
)

REM Check if Ollama is running (optional check)
echo Checking if Ollama is accessible...
curl -s http://host.docker.internal:11434/api/tags >nul
if errorlevel 1 (
    echo Warning: Ollama may not be accessible at host.docker.internal:11434
    echo Make sure Ollama is running and accessible for full functionality
    echo.
)

REM Start the service
echo Starting Just Monika 24/7 AI Companion Service...
echo Logs will be written to logs/service.log
echo Press Ctrl+C to stop the service.
echo.

python service\run_service.py
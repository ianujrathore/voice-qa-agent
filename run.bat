@echo off
REM ===========================================
REM Voice Q&A Agent - Windows Run Script
REM ===========================================

setlocal EnableDelayedExpansion

echo.
echo ===========================================================
echo   Voice Q&A Agent
echo   Production-Grade Voice-Powered Document Q&A
echo ===========================================================
echo.

REM Check for .env file
if not exist ".env" (
    echo [ERROR] .env file not found!
    echo.
    echo Please create a .env file from the template:
    echo   copy .env.example .env
    echo.
    echo Then fill in your API keys.
    pause
    exit /b 1
)
echo [OK] Environment file found

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('python --version') do echo [OK] %%i detected

REM Check ffmpeg
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo [WARNING] FFmpeg not found.
    echo.
    echo Install FFmpeg for Windows:
    echo   1. Download from https://ffmpeg.org/download.html
    echo   2. Extract and add the bin folder to your PATH
    echo   OR use winget: winget install ffmpeg
    echo.
    echo Press any key to continue anyway, or Ctrl+C to cancel...
    pause >nul
)

REM Create virtual environment if needed
if not exist "venv" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
)
echo [OK] Virtual environment ready

REM Activate virtual environment
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)
echo [OK] Virtual environment activated

REM Install/upgrade dependencies
echo [INFO] Installing dependencies...
pip install --upgrade pip -q
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)
echo [OK] Dependencies installed

REM Download Whisper model
echo [INFO] Downloading Whisper model (first run may take a moment)...
python -c "import whisper; whisper.load_model('base')" 2>nul
echo [OK] Whisper model ready

REM Start the application
echo.
echo Starting Voice Q&A Agent...
echo.
echo   Local:   http://localhost:8000
echo   API:     http://localhost:8000/api
echo   Docs:    http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop
echo.

REM Load .env and run uvicorn on localhost (required for microphone access)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

pause

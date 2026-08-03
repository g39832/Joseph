@echo off
setlocal enabledelayedexpansion
echo ============================================
echo  JOSEPH AI Assistant - Full Production Setup
echo ============================================
echo.

REM ------------------------------------------------------------
REM 1. Check Python
REM ------------------------------------------------------------
python --version >NUL 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

REM ------------------------------------------------------------
REM 2. Create virtual environment (if missing)
REM ------------------------------------------------------------
if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
) else (
    echo Virtual environment already exists.
)
call venv\Scripts\activate.bat

REM ------------------------------------------------------------
REM 3. Install ALL dependencies from requirements.txt
REM ------------------------------------------------------------
echo.
echo Installing all dependencies from requirements.txt...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo Installing voice extras (pyttsx3 local TTS)...
pip install pyttsx3 pywin32

REM ------------------------------------------------------------
REM 4. Create required directories
REM ------------------------------------------------------------
echo.
echo Creating data / log / backup directories...
if not exist "data" mkdir data
if not exist "logs" mkdir logs
if not exist "exports" mkdir exports
if not exist "backups" mkdir backups

REM ------------------------------------------------------------
REM 5. Create .env from template (if missing)
REM ------------------------------------------------------------
echo.
echo Creating .env from template (if missing)...
if not exist ".env" (
    (
        echo OLLAMA_MODEL=qwen2.5:14b
        echo OLLAMA_FALLBACK_MODEL=qwen2.5:0.5b
        echo OLLAMA_BASE_URL=http://localhost:11434
        echo VOICE_ENABLED=true
        echo TTS_ENABLED=true
        echo AMBIENT_AWARENESS_ENABLED=true
        echo BACKUP_ENABLED=true
    ) > .env
    echo .env created.
) else (
    echo .env already exists - leaving as-is.
)

REM ------------------------------------------------------------
REM 6. Verify Ollama and pull required models
REM ------------------------------------------------------------
echo.
echo Checking Ollama...
where ollama >NUL 2>&1
if errorlevel 1 (
    echo WARNING: ollama CLI not found on PATH.
    echo          Start Ollama from the Start Menu, then run:
    echo            ollama pull qwen2.5:14b
    echo            ollama pull qwen2.5:0.5b
) else (
    echo Ollama found. Pulling models (large download on first run)...
    ollama pull qwen2.5:14b
    ollama pull qwen2.5:0.5b
)

echo.
echo ============================================
echo  Setup Complete!
echo ============================================
echo.
echo Run Joseph:   run.bat          (desktop GUI + HUD)
echo               python main.py --cli   (terminal)
echo HUD URL:      http://127.0.0.1:8000/hud
echo.
pause

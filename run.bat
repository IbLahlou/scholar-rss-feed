@echo off
echo Google Scholar RSS Feed Generator
echo ==================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH.
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Install dependencies if needed
pip show requests >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
)

echo Starting server on http://localhost:8080
echo Press Ctrl+C to stop
echo.
python scholar_rss.py serve --port 8080

pause

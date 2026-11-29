@echo off
echo Building Windows Executable
echo ===========================
echo.

REM Install PyInstaller if not present
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

echo Building scholar-rss.exe...
pyinstaller --onefile --name scholar-rss --icon=NONE scholar_rss.py

echo.
echo Done! Executable is in the dist\ folder.
echo.
pause

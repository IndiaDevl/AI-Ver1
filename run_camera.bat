@echo off
cd /d "%~dp0"
python camera_app.py
if errorlevel 1 (
    echo.
    echo The camera app could not start.
    echo Run: python -m pip install -r requirements.txt
    pause
)

@echo off
REM Run Insurance Filing Automation
echo Starting Insurance Filing Automation...
echo.

REM Activate virtual environment and run
.venv\Scripts\python.exe src\main.py

echo.
echo Press any key to exit...
pause > nul

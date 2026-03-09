@echo off
REM Clear all sensitive data from the automation
echo.
echo ========================================
echo   CLEARING SENSITIVE DATA
echo ========================================
echo.

echo Clearing screenshots...
if exist "data\output\screenshots\*" (
    del /Q "data\output\screenshots\*"
    echo ✓ Screenshots cleared
) else (
    echo ✓ No screenshots found
)

echo.
echo Clearing output files...
if exist "data\output\*.xlsx" (
    del /Q "data\output\*.xlsx"
    echo ✓ Output files cleared
) else (
    echo ✓ No output files found
)

echo.
echo Clearing logs...
if exist "logs\*.log" (
    del /Q "logs\*.log"
    echo ✓ Logs cleared
) else (
    echo ✓ No logs found
)

echo.
echo ========================================
echo   CLEANUP COMPLETE
echo ========================================
echo All temporary data has been removed.
echo Browser does not store any data between runs.
echo.
pause

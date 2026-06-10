@echo off
setlocal

cd /d "%~dp0"

set "PYTHON_CMD="
where python >nul 2>&1 && set "PYTHON_CMD=python"
if not defined PYTHON_CMD (
    where py >nul 2>&1 && set "PYTHON_CMD=py -3"
)

if not defined PYTHON_CMD (
    echo Python was not found in PATH.
    echo Install Python or add it to PATH, then try again.
    pause
    exit /b 1
)

echo Starting SmartFinance at http://127.0.0.1:8000/
call %PYTHON_CMD% -u manage.py runserver 127.0.0.1:8000 --noreload

if errorlevel 1 (
    echo.
    echo The server stopped because of an error.
    pause
)

@echo off
setlocal
set "ROOT=%~dp0"
set "APP=%ROOT%dist\KeyMaster\KeyMaster.exe"

rem Prefer the packaged application so double-clicking always works.
if exist "%APP%" (
    start "" "%APP%"
    exit /b 0
)

rem Fall back to the source checkout when the build is missing.
where pythonw >nul 2>nul
if not errorlevel 1 (
    start "" pythonw "%ROOT%KeyMaster.pyw"
    exit /b 0
)

where python >nul 2>nul
if not errorlevel 1 (
    python "%ROOT%main.py"
    if errorlevel 1 pause
    exit /b 0
)

echo Python was not found. Install Python 3.11 or newer, then run:
echo     pip install -r "%ROOT%requirements.txt"
echo or build the application with:
echo     powershell -ExecutionPolicy Bypass -File "%ROOT%build_windows.ps1"
pause
exit /b 1

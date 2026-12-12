@echo off
setlocal
cd /d "%~dp0"
rem Start the GUI without attaching its lifetime to this console window.
where pyw >nul 2>nul
if not errorlevel 1 (
    start "" pyw -3 "%~dp0app.py"
    exit /b 0
)
where pythonw >nul 2>nul
if not errorlevel 1 (
    start "" pythonw "%~dp0app.py"
    exit /b 0
)
echo [ERROR] Python GUI launcher (pyw/pythonw) not found.
echo Install Python 3 with the Windows GUI launcher.
pause
exit /b 1

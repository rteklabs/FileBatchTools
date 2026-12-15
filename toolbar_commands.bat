@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel%==0 (
    py -3 toolbar_commands.py
) else (
    python toolbar_commands.py
)
pause

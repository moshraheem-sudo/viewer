@echo off
setlocal
cd /d "%~dp0"

REM Try Python 3.12 launcher, fallback to standard python
where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    py -3.12 main.py %*
) else (
    python main.py %*
)

endlocal


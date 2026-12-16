@echo off
setlocal
cd /d "%~dp0"

echo =======================================================
echo   Building OmniView Premium Platform Release Executable
echo =======================================================

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set PY_CMD=py -3.12
) else (
    set PY_CMD=python
)

echo Installing / Verifying requirements...
%PY_CMD% -m pip install -r requirements.txt

echo Running Unit Tests before packaging...
%PY_CMD% -m unittest discover -s tests
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Unit tests failed! Aborting build.
    exit /b %ERRORLEVEL%
)

echo Building with PyInstaller...
%PY_CMD% -m PyInstaller OmniView.spec --noconfirm --clean

if %ERRORLEVEL% EQU 0 (
    echo =======================================================
    echo   BUILD SUCCESSFUL!
    echo   Standalone EXE generated at: dist\OmniView.exe
    echo =======================================================
) else (
    echo [ERROR] Build failed!
)

endlocal


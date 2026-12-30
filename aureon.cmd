@echo off
setlocal
set "AUREON_ROOT=%~dp0"
if exist "%AUREON_ROOT%.venv\Scripts\python.exe" (
    "%AUREON_ROOT%.venv\Scripts\python.exe" -m aureon.cli %*
    exit /b %ERRORLEVEL%
)
python -m aureon.cli %*
exit /b %ERRORLEVEL%

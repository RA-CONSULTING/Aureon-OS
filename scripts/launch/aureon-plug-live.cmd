@echo off
setlocal
set "POWERSHELL_PATH=C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%POWERSHELL_PATH%" set "POWERSHELL_PATH=powershell.exe"
"%POWERSHELL_PATH%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0aureon-plug-live.ps1" %*
exit /b %ERRORLEVEL%

#Requires -Version 5.1
# One-command autonomous plug-and-play launcher for Aureon-OS + Built-In Aureon 7B LLM (Windows).
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location -LiteralPath $Root

$VenvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $VenvPy)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 -m venv (Join-Path $Root ".venv")
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        & python -m venv (Join-Path $Root ".venv")
    } else {
        Write-Error "Python 3.11+ is required on PATH."
        exit 1
    }
    & $VenvPy -m pip install -U pip
    & $VenvPy -m pip install -e ".[operator]" -r (Join-Path $Root "requirements.txt")
}

$ViteJs = Join-Path $Root "frontend\node_modules\vite\bin\vite.js"
if (-not (Test-Path -LiteralPath $ViteJs) -and (Get-Command npm -ErrorAction SilentlyContinue)) {
    & npm ci --ignore-scripts --prefix frontend
}

& $VenvPy (Join-Path $Root "scripts\aureon_autonomous_plug_and_play.py") @args
exit $LASTEXITCODE

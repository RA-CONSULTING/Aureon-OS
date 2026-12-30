$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPy = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (Test-Path $VenvPy) {
    & $VenvPy -m aureon.cli @args
    exit $LASTEXITCODE
}
& python -m aureon.cli @args
exit $LASTEXITCODE

param(
    [switch]$ResetDb
)

$ErrorActionPreference = "Stop"
$WindowsScriptsDir = Split-Path -Parent $PSScriptRoot
$RootDir = Split-Path -Parent (Split-Path -Parent $WindowsScriptsDir)
$BackendDir = Join-Path $RootDir "backend"
Set-Location $RootDir

if ($ResetDb) {
    & (Join-Path $WindowsScriptsDir "db-test.ps1") -Reset
} else {
    & (Join-Path $WindowsScriptsDir "db-test.ps1")
}

$runtime = if (Get-Command docker -ErrorAction SilentlyContinue) { "docker" } else { "podman" }
for ($i = 0; $i -lt 20; $i++) {
    & $runtime exec stockplus-postgres-test pg_isready -U stockplus_test -d stockplus_test *> $null
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Seconds 1
}

$venvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    throw "Ambiente de testes do backend não encontrado em '$venvPython'."
}

Write-Host "Executando testes da API FastAPI (backend/tests)..." -ForegroundColor Cyan
Set-Location $BackendDir
& $venvPython -m pytest -v
exit $LASTEXITCODE

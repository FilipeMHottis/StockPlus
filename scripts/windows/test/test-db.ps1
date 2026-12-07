param(
    [switch]$ResetDb
)

$ErrorActionPreference = "Stop"
$WindowsScriptsDir = Split-Path -Parent $PSScriptRoot
$RootDir = Split-Path -Parent (Split-Path -Parent $WindowsScriptsDir)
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

$venvPython = Join-Path $RootDir "database\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    throw "Ambiente de testes do banco não encontrado em '$venvPython'."
}

Write-Host "Executando testes de estrutura e operações do banco (database/tests)..." -ForegroundColor Cyan
& $venvPython -m pytest "database/tests" -v
exit $LASTEXITCODE

param(
    [ValidateSet("test", "prod")]
    [string]$Mode = "test",
    [switch]$Docker,
    [switch]$ResetDb,
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RootDir "backend"
Set-Location $RootDir

if ($Mode -eq "prod" -and $Docker) {
    if (Get-Command docker -ErrorAction SilentlyContinue) {
        $runtime = "docker"
    } elseif (Get-Command podman -ErrorAction SilentlyContinue) {
        $runtime = "podman"
    } else {
        throw "Nem 'docker' nem 'podman' foi encontrado no PATH."
    }

    Write-Host "Subindo PostgreSQL + Backend em container (modo producao)..." -ForegroundColor Cyan
    & $runtime compose --profile api up -d --build
    exit $LASTEXITCODE
}

$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    throw "Ambiente virtual não encontrado em '$VenvPython'. Crie com: python -m venv backend/.venv && backend/.venv/Scripts/python.exe -m pip install -e 'backend[dev]'"
}

if ($Mode -eq "test") {
    Write-Host "Preparando banco de TESTE (.env.test, porta 5433)..." -ForegroundColor Cyan
    if ($ResetDb) {
        & (Join-Path $PSScriptRoot "db-test.ps1") -Reset
    } else {
        & (Join-Path $PSScriptRoot "db-test.ps1")
    }

    # Aguarda PostgreSQL de teste responder
    $runtime = if (Get-Command docker -ErrorAction SilentlyContinue) { "docker" } else { "podman" }
    for ($i = 0; $i -lt 20; $i++) {
        & $runtime exec stockplus-postgres-test pg_isready -U stockplus_test -d stockplus_test *> $null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 1
    }

    # Carrega variáveis de .env.test e aponta a API para o banco de teste
    $envTestPath = Join-Path $RootDir ".env.test"
    $envMap = @{}
    Get-Content $envTestPath | ForEach-Object {
        if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
            $envMap[$matches[1].Trim()] = $matches[2].Trim()
        }
    }

    $dbUser = $envMap["POSTGRES_USER"]
    $dbPass = $envMap["POSTGRES_PASSWORD"]
    $dbName = $envMap["POSTGRES_DB"]
    $dbPort = $envMap["POSTGRES_TEST_PORT"]

    $env:APP_ENV = "test"
    $env:DEBUG = "true"
    $env:DATABASE_URL = "postgresql+pg8000://${dbUser}:${dbPass}@127.0.0.1:${dbPort}/${dbName}"

    Set-Location $BackendDir
    # Garante senha padrão 'teste123' nos usuários fictícios para login imediato no /docs
    & $VenvPython -m app.core.seed_admin --seed-test-users

    Write-Host "Iniciando FastAPI em MODO DE TESTE -> http://127.0.0.1:$Port/docs" -ForegroundColor Green
    Write-Host "Login de teste: admin.teste / teste123 (ou caixa.teste / teste123)" -ForegroundColor Yellow
    & $VenvPython -m uvicorn app.main:app --reload --host 127.0.0.1 --port $Port
}
else {
    Write-Host "Preparando banco NORMAL (porta 5432)..." -ForegroundColor Cyan
    if ($ResetDb) {
        & (Join-Path $PSScriptRoot "db-init.ps1") -Reset
    } else {
        & (Join-Path $PSScriptRoot "db-init.ps1")
    }

    $envFile = Join-Path $BackendDir ".env"
    if (-not (Test-Path $envFile)) {
        Write-Warning "Arquivo backend/.env não encontrado; usando defaults de desenvolvimento. Copie backend/.env.example para backend/.env em produção!"
    }

    $env:APP_ENV = "production"
    $env:DEBUG = "false"

    Set-Location $BackendDir
    Write-Host "Iniciando FastAPI em MODO PRODUCAO -> http://0.0.0.0:$Port/docs" -ForegroundColor Green
    & $VenvPython -m uvicorn app.main:app --host 0.0.0.0 --port $Port
}

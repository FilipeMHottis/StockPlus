param(
    [switch]$Reset
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $RootDir

if (Get-Command docker -ErrorAction SilentlyContinue) {
    $runtime = "docker"
} elseif (Get-Command podman -ErrorAction SilentlyContinue) {
    $runtime = "podman"
    $env:PODMAN_COMPOSE_WARNING_LOGS = "false"
} else {
    throw "Nem 'docker' nem 'podman' foi encontrado no PATH."
}

if ($Reset) {
    & $runtime compose --env-file .env.test --profile test stop postgres-test
    & $runtime compose --env-file .env.test --profile test rm -f postgres-test
    & $runtime volume rm -f stockplus_test_pgdata | Out-Null
}

& $runtime compose --env-file .env.test --profile test up -d postgres-test
exit $LASTEXITCODE

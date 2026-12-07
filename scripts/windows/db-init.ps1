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
    & $runtime compose stop postgres
    & $runtime compose rm -f postgres
    & $runtime volume rm -f stockplus_pgdata | Out-Null
}

& $runtime compose up -d postgres
exit $LASTEXITCODE

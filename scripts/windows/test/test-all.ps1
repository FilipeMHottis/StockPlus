param(
    [switch]$ResetDb
)

$ErrorActionPreference = "Stop"

if ($ResetDb) {
    & (Join-Path $PSScriptRoot "test-db.ps1") -ResetDb
} else {
    & (Join-Path $PSScriptRoot "test-db.ps1")
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& (Join-Path $PSScriptRoot "test-backend.ps1")
exit $LASTEXITCODE

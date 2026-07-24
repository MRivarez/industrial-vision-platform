[CmdletBinding()]
param(
    [string]$Version = 'v2.0.0'
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$releaseRoot = Join-Path $projectRoot 'release'
$archivePath = Join-Path $releaseRoot "industrial-vision-platform-$Version.zip"

New-Item -ItemType Directory -Force -Path $releaseRoot | Out-Null
if (Test-Path $archivePath) { Remove-Item -LiteralPath $archivePath -Force }

Push-Location $projectRoot
try {
    git diff --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Uncommitted changes found. Commit first so the release archive is reproducible.' }
    & git archive --format=zip --output=$archivePath HEAD
}
finally {
    Pop-Location
}

Write-Host "Release archive created: $archivePath" -ForegroundColor Green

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
    if ($LASTEXITCODE -ne 0) { throw '存在未提交变更。请先完成提交，确保发布包可复现。' }
    & git archive --format=zip --output=$archivePath HEAD
}
finally {
    Pop-Location
}

Write-Host "已生成发布包：$archivePath" -ForegroundColor Green

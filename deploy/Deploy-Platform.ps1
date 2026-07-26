[CmdletBinding()]
param(
    [switch]$SkipFrontendBuild
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $projectRoot 'backend'
$frontendRoot = Join-Path $projectRoot 'frontend'
$venvPython = Join-Path $backendRoot 'venv\Scripts\python.exe'

function Require-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command not found: $Name. Install Python 3.11 and Node.js 20 LTS, then retry."
    }
}

Require-Command py
Require-Command npm

if (-not (Test-Path $venvPython)) {
    Write-Host '[1/4] Creating backend virtual environment...'
    & py -3.11 -m venv (Join-Path $backendRoot 'venv')
}

Write-Host '[2/4] Installing backend dependencies...'
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r (Join-Path $backendRoot 'requirements.txt')
& $venvPython (Join-Path $backendRoot 'scripts\init_user.py')

Write-Host '[3/4] Installing frontend dependencies...'
Push-Location $frontendRoot
try {
    & npm ci
    if (-not $SkipFrontendBuild) {
        Write-Host '[4/4] Building frontend...'
        & npm run build
    }
}
finally {
    Pop-Location
}

Write-Host ''
Write-Host 'Deployment preparation complete. Run deploy\Start-Platform.bat to start the platform.' -ForegroundColor Green

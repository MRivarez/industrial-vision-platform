[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $projectRoot 'backend'
$frontendRoot = Join-Path $projectRoot 'frontend'
$venvPython = Join-Path $backendRoot 'venv\Scripts\python.exe'

if (-not (Test-Path $venvPython) -or -not (Test-Path (Join-Path $frontendRoot 'node_modules'))) {
    throw 'Dependencies are not deployed. Run deploy\Deploy-Platform.ps1 first.'
}

Start-Process -FilePath $venvPython -WorkingDirectory $backendRoot -ArgumentList @('-m', 'uvicorn', 'main:app', '--host', '127.0.0.1', '--port', '9001')
Start-Process -FilePath 'npm.cmd' -WorkingDirectory $frontendRoot -ArgumentList @('run', 'dev', '--', '--host', '127.0.0.1')

Write-Host 'Services are starting. Open http://127.0.0.1:3000/workspace in a browser.' -ForegroundColor Green

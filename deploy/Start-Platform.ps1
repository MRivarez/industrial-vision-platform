[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $projectRoot 'backend'
$frontendRoot = Join-Path $projectRoot 'frontend'
$venvPython = Join-Path $backendRoot 'venv\Scripts\python.exe'

if (-not (Test-Path $venvPython) -or -not (Test-Path (Join-Path $frontendRoot 'node_modules'))) {
    throw '尚未部署依赖。请先双击 deploy\Deploy-Platform.ps1，或在 PowerShell 中执行该脚本。'
}

Start-Process -FilePath $venvPython -WorkingDirectory $backendRoot -ArgumentList @('-m', 'uvicorn', 'main:app', '--host', '127.0.0.1', '--port', '9001')
Start-Process -FilePath 'npm.cmd' -WorkingDirectory $frontendRoot -ArgumentList @('run', 'dev', '--', '--host', '127.0.0.1')

Write-Host '服务正在启动，请在浏览器打开 http://127.0.0.1:3000/workspace' -ForegroundColor Green

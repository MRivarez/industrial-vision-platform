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
        throw "未找到 $Name。请安装 Python 3.11 和 Node.js 20 LTS 后重试。"
    }
}

Require-Command py
Require-Command npm

if (-not (Test-Path $venvPython)) {
    Write-Host '[1/4] 创建后端虚拟环境...'
    & py -3.11 -m venv (Join-Path $backendRoot 'venv')
}

Write-Host '[2/4] 安装后端依赖...'
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r (Join-Path $backendRoot 'requirements.txt')

Write-Host '[3/4] 安装前端依赖...'
Push-Location $frontendRoot
try {
    & npm ci
    if (-not $SkipFrontendBuild) {
        Write-Host '[4/4] 构建前端...'
        & npm run build
    }
}
finally {
    Pop-Location
}

Write-Host ''
Write-Host '部署准备完成。请运行 deploy\Start-Platform.bat 启动系统。' -ForegroundColor Green

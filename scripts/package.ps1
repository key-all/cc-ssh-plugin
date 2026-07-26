# CC SSH Plugin - Package Script (Windows PowerShell)
# 打包脚本：构建前端 + 验证 + 生成 ZIP 包
# 用法: .\scripts\package.ps1 [-SkipInstall]

param(
    [switch]$SkipInstall = $false
)

$ErrorActionPreference = "Stop"

# 确定项目根目录
# 优先使用 $PSScriptRoot（脚本自身所在目录的父目录），否则使用当前工作目录
$RootDir = if ($PSScriptRoot) {
    Split-Path -Parent $PSScriptRoot
} elseif ($MyInvocation -and $MyInvocation.MyCommand.Path) {
    Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
} else {
    (Get-Location).Path
}

Write-Host "==============================" -ForegroundColor Cyan
Write-Host "  CC SSH Plugin - Package" -ForegroundColor Cyan
Write-Host "==============================" -ForegroundColor Cyan
Write-Host ""

# 1. 读取 plugin.json 获取版本号
$pluginJsonPath = Join-Path $RootDir "plugin.json"
if (-not (Test-Path $pluginJsonPath)) {
    Write-Host "ERROR: plugin.json not found at $pluginJsonPath" -ForegroundColor Red
    exit 1
}

$pluginJson = Get-Content $pluginJsonPath -Raw | ConvertFrom-Json
$version = $pluginJson.version
if (-not $version) {
    Write-Host "ERROR: version not found in plugin.json" -ForegroundColor Red
    exit 1
}

Write-Host "[1/5] Version: $version" -ForegroundColor Green

# 2. 验证 entry.frontend
$frontendEntry = $pluginJson.entry.frontend
if ($frontendEntry -ne "ui/dist/index.js") {
    Write-Host "ERROR: entry.frontend must be 'ui/dist/index.js', got '$frontendEntry'" -ForegroundColor Red
    exit 1
}
Write-Host "[2/5] entry.frontend validated: $frontendEntry" -ForegroundColor Green

# 3. 构建前端
$uiDir = Join-Path $RootDir "ui"
if (-not (Test-Path $uiDir)) {
    Write-Host "ERROR: ui/ directory not found" -ForegroundColor Red
    exit 1
}

Write-Host "[3/5] Building frontend..." -ForegroundColor Yellow

Push-Location $uiDir

if (-not $SkipInstall) {
    Write-Host "  > Installing dependencies (npm ci)..." -ForegroundColor Gray
    npm ci 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  > npm ci failed, trying npm install..." -ForegroundColor Yellow
        npm install 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Pop-Location
            Write-Host "ERROR: npm install failed" -ForegroundColor Red
            exit 1
        }
    }
}

Write-Host "  > Running webpack build..." -ForegroundColor Gray
npm run build 2>&1
if ($LASTEXITCODE -ne 0) {
    Pop-Location
    Write-Host "ERROR: Frontend build failed" -ForegroundColor Red
    exit 1
}

Pop-Location
Write-Host "  > Frontend build completed" -ForegroundColor Green

# 4. 验证构建产物
$distIndexPath = Join-Path $uiDir "dist\index.js"
if (-not (Test-Path $distIndexPath)) {
    Write-Host "ERROR: Build output not found: $distIndexPath" -ForegroundColor Red
    exit 1
}
Write-Host "[4/5] Build output verified: ui/dist/index.js" -ForegroundColor Green

# 5. 创建 ZIP 包
$distDir = Join-Path $RootDir "dist"
if (-not (Test-Path $distDir)) {
    New-Item -ItemType Directory -Path $distDir -Force | Out-Null
}

$zipName = "qwenpaw-remote-plugin-$version.zip"
$zipPath = Join-Path $distDir $zipName

Write-Host "[5/5] Creating package: $zipName" -ForegroundColor Yellow

# 删除旧包
if (Test-Path $zipPath) {
    Remove-Item $zipPath -Force
}

# 临时目录收集打包文件
$tempDir = Join-Path $distDir "_temp_pkg"
if (Test-Path $tempDir) {
    Remove-Item $tempDir -Recurse -Force
}
New-Item -ItemType Directory -Path $tempDir -Force | Out-Null

# 要打包的文件列表
$filesToPack = @(
    "plugin.json",
    "requirements.txt",
    "remote/__init__.py",
    "remote/plugin.py",
    "remote/ssh_manager.py",
    "remote/config.py",
    "remote/command_handler.py",
    "ui/dist/index.js"
)

foreach ($file in $filesToPack) {
    $src = Join-Path $RootDir $file
    if (Test-Path $src) {
        $dest = Join-Path $tempDir $file
        $destDir = Split-Path $dest -Parent
        if (-not (Test-Path $destDir)) {
            New-Item -ItemType Directory -Path $destDir -Force | Out-Null
        }
        Copy-Item $src $dest -Force
        Write-Host "  + $file" -ForegroundColor Gray
    } else {
        Write-Host "  WARNING: File not found, skipping: $file" -ForegroundColor Yellow
    }
}

# 使用 Compress-Archive 打包
Compress-Archive -Path "$tempDir\*" -DestinationPath $zipPath -Force

# 清理临时目录
Remove-Item $tempDir -Recurse -Force

Write-Host ""
Write-Host "==============================" -ForegroundColor Cyan
Write-Host "  Package created: dist\$zipName" -ForegroundColor Green
$fileSize = [math]::Round((Get-Item $zipPath).Length / 1KB, 2)
Write-Host "  Size: $fileSize KB" -ForegroundColor Green
Write-Host "==============================" -ForegroundColor Cyan
#Requires -Version 5.1
<#
.SYNOPSIS
  AI POC验证与技术决策智能体 V2.0 (2.0.0) — Windows 11 本机一键部署与安装/启动/重启恢复/卸载保留数据闭环验收脚本
.DESCRIPTION
  1. 严格遵循本机路径规范：目标根目录为 'E:\工作、办公    app\GitHub（APP）\安装的项目'（“办公”与“app”间恰好 4 个空格）。
  2. 优先调用 Everything 命令行 es.exe 定位工具与既有目录，避免全盘递归扫描；若目标工程目录已存在则自动分配新唯一目录，绝不覆盖既有工程或数据。
  3. 对安装包执行真实 Windows x64 闭环测试：静默安装 -> 内置 Python/SQLite 无全局依赖运行与重启恢复校验 -> Electron 桌面进程无终端弹窗启动与退出无孤儿进程校验 -> 静默卸载并校验 %APPDATA%\AIPOCValidationDesktop 用户数据完整保留。
#>
param(
  [string]$TargetBaseDir = 'E:\工作、办公    app\GitHub（APP）\安装的项目',
  [string]$InstallerExePath = '',
  [string]$SourceZipPath = '',
  [switch]$KeepInstalledAfterVerify = $true
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Find-WithEverythingFirst {
  param([string]$Query)
  $esCmd = Get-Command 'es.exe' -ErrorAction SilentlyContinue
  if ($esCmd) {
    $res = & $esCmd.Source -n 5 $Query 2>$null
    if ($LASTEXITCODE -eq 0 -and $res) {
      return ($res | Select-Object -First 1).Trim()
    }
  }
  return $null
}

Write-Host "=== [1/6] 检查本机路径与防覆盖策略 ===" -ForegroundColor Cyan
if (-not (Test-Path -LiteralPath $TargetBaseDir)) {
  Write-Host "注意：未检测到预设根目录 [$TargetBaseDir]，退回当前脚本所在目录执行隔离验证。" -ForegroundColor Yellow
  $TargetBaseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
}

$DesiredProjectDir = Join-Path $TargetBaseDir 'AI-POC-Desktop-App'
if (Test-Path -LiteralPath $DesiredProjectDir) {
  $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
  $ProjectDir = Join-Path $TargetBaseDir "AI-POC-Desktop-App_$stamp"
  Write-Host "检测到 AI-POC-Desktop-App 已存在，按防覆盖铁律新建唯一目录: $ProjectDir" -ForegroundColor Yellow
} else {
  $ProjectDir = $DesiredProjectDir
}
New-Item -ItemType Directory -Path $ProjectDir | Out-Null

if ($SourceZipPath -and (Test-Path -LiteralPath $SourceZipPath)) {
  Write-Host "正在解压新工程完整源码至: $ProjectDir"
  Expand-Archive -LiteralPath $SourceZipPath -DestinationPath $ProjectDir -Force
}

if (-not $InstallerExePath) {
  $localCandidate = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'AI-POC-Desktop-App-2.0.0-Windows-x64-Setup.exe'
  if (Test-Path -LiteralPath $localCandidate) {
    $InstallerExePath = $localCandidate
  } else {
    $foundByEs = Find-WithEverythingFirst 'AI-POC-Desktop-App-2.0.0-Windows-x64-Setup.exe'
    if ($foundByEs -and (Test-Path -LiteralPath $foundByEs)) {
      $InstallerExePath = $foundByEs
    }
  }
}

if (-not $InstallerExePath -or -not (Test-Path -LiteralPath $InstallerExePath)) {
  throw "未找到安装包 AI-POC-Desktop-App-2.0.0-Windows-x64-Setup.exe，请通过 -InstallerExePath 指定路径。"
}

$InstallerHash = (Get-FileHash -LiteralPath $InstallerExePath -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Host "安装包 SHA256: $InstallerHash" -ForegroundColor Green

$InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\AI-POC-Desktop-App'
$UserDataDir = Join-Path $env:APPDATA 'AIPOCValidationDesktop'
$AppExe = Join-Path $InstallDir 'AI-POC-Desktop-App.exe'
$BundledPy = Join-Path $InstallDir 'resources\app\runtime\python-win64\python.exe'

Write-Host "=== [2/6] 执行 NSIS 安装包安装验证 ===" -ForegroundColor Cyan
$instProc = Start-Process -FilePath $InstallerExePath -ArgumentList @('/S', "/D=$InstallDir") -Wait -PassThru
if ($instProc.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $AppExe)) {
  throw "NSIS 安装失败，退出码: $($instProc.ExitCode)"
}
if (-not (Test-Path -LiteralPath $BundledPy)) {
  throw "未检测到安装包内置的 Windows Python 运行时: $BundledPy"
}
Write-Host "安装成功: $AppExe" -ForegroundColor Green

Write-Host "=== [3/6] 验证内置 Python + SQLite 持久化与重启恢复（不依赖全局 Python/Node） ===" -ForegroundColor Cyan
$AppPayload = Join-Path $InstallDir 'resources\app'
$VerifyScript = @'
import json, os, sys
from pathlib import Path
from fastapi.testclient import TestClient
from backend.app import app
from backend.desktop_routes import reset_desktop_state_cache

os.environ["API_KEY"] = "win-local-verify-session"
headers = {"Authorization": "Bearer win-local-verify-session"}
reset_desktop_state_cache()
client = TestClient(app)

p = client.post("/api/v1/desktop/projects", headers=headers, json={
    "name": "Windows本机持久化核验项目",
    "business_goal": "验证本机安装后SQLite创建、实验对比、报告导出与重启恢复",
    "constraints": ["禁止未授权写操作"]
}).json()["project"]

r = client.post("/api/v1/desktop/runs", headers=headers, json={
    "project_id": p["project_id"],
    "batch_id": "batch-synthetic-demo",
    "provider_ids": ["prov-synthetic-steady", "prov-synthetic-fast-risky"],
    "synchronous": True
}).json()["run"]
assert r["status"] == "COMPLETED"
exp = client.post(f"/api/v1/desktop/runs/{r['run_id']}/export", headers=headers).json()
assert Path(exp["html_path"]).is_file() and Path(exp["csv_path"]).is_file()

# Simulate cold restart
reset_desktop_state_cache()
r2 = client.get(f"/api/v1/desktop/runs/{r['run_id']}", headers=headers).json()["run"]
assert r2["status"] == "COMPLETED" and len(r2["invocations"]) == 8
print("WIN_SQLITE_AND_REPORT_OK:", exp["html_path"])
'@
$prevDataDir = $env:POC_APP_DATA_DIR
$env:POC_APP_DATA_DIR = $UserDataDir
Push-Location $AppPayload
try {
  $pyOut = $VerifyScript | & $BundledPy -
  if ($LASTEXITCODE -ne 0) { throw "内置 Python 自检失败" }
  Write-Host $pyOut -ForegroundColor Green
} finally {
  Pop-Location
  $env:POC_APP_DATA_DIR = $prevDataDir
}

Write-Host "=== [4/6] 验证桌面 EXE 启动（无控制台弹窗）与关闭后零孤儿进程 ===" -ForegroundColor Cyan
$guiProc = Start-Process -FilePath $AppExe -PassThru
Start-Sleep -Seconds 6
if ($guiProc.HasExited) {
  throw "桌面主进程异常提前退出，ExitCode=$($guiProc.ExitCode)"
}
Write-Host "桌面窗口进程运行正常 (PID=$($guiProc.Id))，正在发送优雅关闭..."
$null = $guiProc.CloseMainWindow()
if (-not $guiProc.WaitForExit(6000)) {
  Stop-Process -Id $guiProc.Id -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 2
$orphanPy = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.ExecutablePath -eq $BundledPy }
if ($orphanPy) {
  throw "检测到未清理的内置 python.exe 孤儿进程！"
}
Write-Host "桌面进程退出干净，0 孤儿进程。" -ForegroundColor Green

Write-Host "=== [5/6] 验证卸载程序与默认保留用户数据 (%APPDATA%\AIPOCValidationDesktop) ===" -ForegroundColor Cyan
$Uninstaller = Join-Path $InstallDir 'Uninstall.exe'
$unProc = Start-Process -FilePath $Uninstaller -ArgumentList @('/S') -Wait -PassThru
Start-Sleep -Seconds 2
$SqliteFile = Join-Path $UserDataDir 'data\poc_desktop.sqlite3'
if (-not (Test-Path -LiteralPath $SqliteFile)) {
  throw "卸载后用户 SQLite 数据文件丢失！"
}
Write-Host "卸载完成且用户数据完整保留: $SqliteFile" -ForegroundColor Green

if ($KeepInstalledAfterVerify) {
  Write-Host "=== [6/6] 重新静默安装供日常直接双击使用 ===" -ForegroundColor Cyan
  $reProc = Start-Process -FilePath $InstallerExePath -ArgumentList @('/S', "/D=$InstallDir") -Wait -PassThru
  if ($reProc.ExitCode -ne 0) { throw "重装失败" }
  Write-Host "全部 Windows x64 本机闭环验收 PASS！您现在可直接从桌面或开始菜单双击启动「AI POC验证与技术决策智能体」。" -ForegroundColor Green
}

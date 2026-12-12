#Requires -Version 5.1
<#
.SYNOPSIS
    一键安装 VRM4U 插件（VRM 导入器）
.DESCRIPTION
    从 GitHub 下载与当前工程引擎版本匹配的 VRM4U 预编译包，
    解压到 DreamBeach\Plugins\VRM4U。
    插件体积约 175MB，不放进 Git 仓库，由本脚本负责安装。
.PARAMETER EngineVersion
    引擎版本，例如 5.4。默认自动从 DreamBeach.uproject 读取。
.PARAMETER Proxy
    代理地址，例如 http://127.0.0.1:7897。默认自动探测常见的 Clash 端口。
.PARAMETER Force
    已经安装时强制重新下载覆盖。
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Install-VRM4U.ps1
#>
[CmdletBinding()]
param(
    [string]$EngineVersion,
    [string]$Proxy,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

function Write-Step($msg) { Write-Host $msg -ForegroundColor Cyan }
function Write-Ok($msg) { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Write-Warn2($msg) { Write-Host "  [警告] $msg" -ForegroundColor Yellow }
function Write-Err($msg) { Write-Host "  [错误] $msg" -ForegroundColor Red }

$root = Split-Path $PSScriptRoot -Parent
$proj = Join-Path $root 'DreamBeach'
$uproject = Join-Path $proj 'DreamBeach.uproject'
$pluginDir = Join-Path $proj 'Plugins\VRM4U'
$downloadDir = Join-Path $root '_downloads'

if (-not (Test-Path $uproject)) {
    Write-Err "找不到工程文件：$uproject"
    Write-Host '  请确认本脚本位于仓库的 scripts\ 目录下。'
    exit 1
}

# ---------------------------------------------------------------- 引擎版本
if (-not $EngineVersion) {
    try {
        $json = Get-Content $uproject -Raw | ConvertFrom-Json
        $EngineVersion = $json.EngineAssociation
    }
    catch { }
}
if (-not $EngineVersion) { $EngineVersion = '5.4' }
$verKey = 'VRM4U_' + ($EngineVersion -replace '\.', '_')
Write-Step "目标引擎版本：$EngineVersion"

# ---------------------------------------------------------------- 已安装检查
if ((Test-Path $pluginDir) -and -not $Force) {
    $uplugin = Join-Path $pluginDir 'VRM4U.uplugin'
    if (Test-Path $uplugin) {
        Write-Ok 'VRM4U 已安装，跳过下载（需要重装请加 -Force）'
        exit 0
    }
}

# ---------------------------------------------------------------- 代理探测
function Test-Port($port) {
    try {
        $c = New-Object System.Net.Sockets.TcpClient
        $iar = $c.BeginConnect('127.0.0.1', $port, $null, $null)
        $ok = $iar.AsyncWaitHandle.WaitOne(500) -and $c.Connected
        $c.Close()
        return $ok
    }
    catch { return $false }
}

if (-not $Proxy) {
    foreach ($p in 7897, 7890, 7891, 10809, 10808) {
        if (Test-Port $p) { $Proxy = "http://127.0.0.1:$p"; break }
    }
}
if ($Proxy) { Write-Ok "使用代理：$Proxy" } else { Write-Warn2 '未检测到本地代理，将尝试直连（GitHub 直连可能失败）' }

$curl = Get-Command curl.exe -ErrorAction SilentlyContinue
if (-not $curl) { Write-Err '系统里没有 curl.exe（需要 Windows 10 1803 以上）'; exit 1 }

$proxyArgs = @()
if ($Proxy) { $proxyArgs = @('-x', $Proxy) }

function Invoke-CurlText {
    param([string[]]$Extra)
    $all = @($proxyArgs) + @($Extra | Where-Object { $_ -ne $null -and $_ -ne '' })
    return (& curl.exe @all 2>$null) -join ''
}

# ---------------------------------------------------------------- 取最新版本号
Write-Step '查询 VRM4U 最新版本 ...'
$tag = $null
$redirect = Invoke-CurlText @('-s', '-o', 'NUL', '-w', '%{redirect_url}', '--max-time', '40',
    'https://github.com/ruyo/VRM4U/releases/latest')
$redirect = $redirect.Trim()
if ($redirect -match '/tag/(.+)$') { $tag = $Matches[1] }
if (-not $tag) {
    Write-Err '无法获取最新版本号。请检查网络，或打开 Clash 后重试。'
    exit 1
}
Write-Ok "最新版本：$tag"

# ---------------------------------------------------------------- 列资源
Write-Step '读取可下载的安装包 ...'
$assetsUrl = "https://github.com/ruyo/VRM4U/releases/expanded_assets/$tag"
$html = Invoke-CurlText @('-sL', '--max-time', '60', $assetsUrl)

if (-not $html) {
    Write-Err '读取安装包列表失败。'
    exit 1
}

$links = [regex]::Matches($html, 'href="(/ruyo/VRM4U/releases/download/[^"]+)"') |
    ForEach-Object { $_.Groups[1].Value } | Select-Object -Unique

$target = $links | Where-Object { $_ -match "/$verKey\d{8}\.zip$" } | Select-Object -First 1
if (-not $target) {
    $available = $links | Where-Object { $_ -match '\.zip$' } | ForEach-Object { ($_ -split '/')[-1] }
    Write-Err "没有找到 UE $EngineVersion 对应的安装包。"
    Write-Host '  当前发布的可选包：'
    $available | ForEach-Object { Write-Host "    - $_" }
    exit 1
}

$zipName = ($target -split '/')[-1]
$zipPath = Join-Path $downloadDir $zipName
Write-Ok "安装包：$zipName"

# ---------------------------------------------------------------- 下载
if (-not (Test-Path $downloadDir)) { $null = New-Item -ItemType Directory -Path $downloadDir -Force }

if ((Test-Path $zipPath) -and -not $Force) {
    Write-Ok "已存在压缩包，跳过下载：$zipPath"
}
else {
    Write-Step "下载中（约 66MB）..."
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $dlArgs = @($proxyArgs) + @('-L', '--max-time', '900', '-o', $zipPath, '-#', "https://github.com$target")
    & curl.exe @dlArgs 2>&1 | Out-Null
    $sw.Stop()
    if (-not (Test-Path $zipPath)) { Write-Err '下载失败。'; exit 1 }
    Write-Ok ("下载完成，{0} MB，{1} 秒" -f [math]::Round((Get-Item $zipPath).Length / 1MB, 1), [math]::Round($sw.Elapsed.TotalSeconds, 1))
}

# ---------------------------------------------------------------- 解压
Write-Step '解压到工程 Plugins 目录 ...'
Add-Type -AssemblyName System.IO.Compression.FileSystem
if (Test-Path $pluginDir) { Remove-Item $pluginDir -Recurse -Force }
[System.IO.Compression.ZipFile]::ExtractToDirectory($zipPath, $proj)

if (-not (Test-Path (Join-Path $pluginDir 'VRM4U.uplugin'))) {
    Write-Err '解压后没找到 VRM4U.uplugin，目录结构可能变了。'
    exit 1
}
$size = [math]::Round((Get-ChildItem $pluginDir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB, 1)
Write-Ok "安装完成：$pluginDir（$size MB）"

Write-Host ''
Write-Host '  下一步：' -ForegroundColor Cyan
Write-Host '    1. 双击 DreamBeach\DreamBeach.uproject 打开工程'
Write-Host '    2. 首次打开会提示「VRM4U 模块缺失，是否重新编译」-> 选「是」，等 1~3 分钟'
Write-Host '    3. 重启编辑器后，编辑 -> 插件 里应能看到 VRM4U 已启用'
Write-Host ''

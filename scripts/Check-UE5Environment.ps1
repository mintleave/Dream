#Requires -Version 5.1
<#
.SYNOPSIS
    Dream 项目环境自检脚本（UE5 二次元海滩工程）
.DESCRIPTION
    只读检测：不安装、不修改任何系统设置。
    检查项：系统 / 内存 / CPU / 显卡与显存 / 磁盘 / Visual Studio 组件 /
            虚幻引擎版本 / Git 与 Git LFS / Python / VRoid Studio / Blender /
            代理与网络连通性 / 长路径支持。
    结果同时输出到控制台和一份 Markdown 报告。
.PARAMETER OutDir
    报告输出目录。默认：<仓库根>\docs\reports
.PARAMETER SkipNetwork
    跳过联网测试（网络不稳或不想等 30 秒时使用）。
.EXAMPLE
    .\Check-UE5Environment.ps1
    完整自检，生成报告。
.EXAMPLE
    .\Check-UE5Environment.ps1 -SkipNetwork
    不测网络，只查本地环境。
.NOTES
    普通权限即可运行，不需要管理员。
#>
[CmdletBinding()]
param(
    [string]$OutDir,
    [switch]$SkipNetwork
)

$ErrorActionPreference = 'Continue'
$ProgressPreference    = 'SilentlyContinue'
$script:Rows = New-Object System.Collections.ArrayList

function Add-Result {
    param(
        [string]$Category,
        [string]$Item,
        [ValidateSet('OK', 'WARN', 'FAIL', 'INFO')][string]$Status,
        [string]$Detail = '',
        [string]$Advice = ''
    )
    $null = $script:Rows.Add([pscustomobject]@{
            Category = $Category
            Item     = $Item
            Status   = $Status
            Detail   = $Detail
            Advice   = $Advice
        })
    $color = switch ($Status) { 'OK' { 'Green' } 'WARN' { 'Yellow' } 'FAIL' { 'Red' } default { 'Gray' } }
    $tag = switch ($Status) { 'OK' { '[ 正常 ]' } 'WARN' { '[ 警告 ]' } 'FAIL' { '[ 缺失 ]' } default { '[ 信息 ]' } }
    Write-Host ("{0} {1,-8} {2}" -f $tag, $Category, $Item) -ForegroundColor $color -NoNewline
    if ($Detail) { Write-Host ("  ->  " + $Detail) -ForegroundColor DarkGray } else { Write-Host '' }
    if ($Advice) { Write-Host ("          " + $Advice) -ForegroundColor DarkYellow }
}

function Get-CimSafe {
    param([string]$Class)
    try { return @(Get-CimInstance -ClassName $Class -ErrorAction Stop) }
    catch {
        try { return @(Get-WmiObject -Class $Class -ErrorAction Stop) }
        catch { return @() }
    }
}

function Test-UrlHead {
    param([string]$Url, [int]$TimeoutSec = 8)
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $null = Invoke-WebRequest -Uri $Url -Method Head -TimeoutSec $TimeoutSec -UseBasicParsing -ErrorAction Stop
        return [pscustomobject]@{ Url = $Url; Ok = $true; Ms = $sw.ElapsedMilliseconds; Error = '' }
    }
    catch {
        return [pscustomobject]@{ Url = $Url; Ok = $false; Ms = $sw.ElapsedMilliseconds; Error = $_.Exception.Message.Split("`n")[0] }
    }
}

function Test-TcpPort {
    param([string]$HostName, [int]$Port = 443, [int]$TimeoutMs = 5000)
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $iar = $client.BeginConnect($HostName, $Port, $null, $null)
        $done = $iar.AsyncWaitHandle.WaitOne($TimeoutMs)
        $ok = ($done -and $client.Connected)
        $client.Close()
        return [pscustomobject]@{ Ok = $ok; Ms = $sw.ElapsedMilliseconds }
    }
    catch { return [pscustomobject]@{ Ok = $false; Ms = $sw.ElapsedMilliseconds } }
}

Write-Host ''
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host '  Dream 项目 · UE5 环境自检' -ForegroundColor Cyan
Write-Host ("  " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor DarkGray
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host ''

# ---------------------------------------------------------------- 1. 系统
# ----------------------------------------------------------------
$os = (Get-CimSafe 'Win32_OperatingSystem') | Select-Object -First 1
$osVersion = $null
try {
    $cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -ErrorAction Stop
    $osVersion = [version]("{0}.{1}" -f $cv.CurrentMajorVersionNumber, $cv.UBR)
    $osBuild = "{0}.{1}" -f $cv.CurrentBuild, $cv.UBR
    $osName = $cv.ProductName
}
catch {
    $osVersion = [Environment]::OSVersion.Version
    $osBuild = $osVersion.ToString()
    $osName = '未知'
}

if ($osBuild) { Add-Result '系统' 'Windows 版本' 'OK' ("$osName / 内部版本 $osBuild / " + [Environment]::OSVersion.VersionString) }
else { Add-Result '系统' 'Windows 版本' 'WARN' '未能读取版本号' }

if ([Environment]::OSVersion.Version.Major -ge 10) {
    Add-Result '系统' 'Windows 10 及以上' 'OK' 'UE5 要求 Windows 10 1909+，满足'
}
else {
    Add-Result '系统' 'Windows 10 及以上' 'FAIL' '系统版本过低' 'UE5 需要 Windows 10 1909 或更高版本'
}

# 长路径支持（UE 的工程路径很容易超过 260 字符）
try {
    $lp = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name LongPathsEnabled -ErrorAction Stop).LongPathsEnabled
    if ($lp -eq 1) { Add-Result '系统' '长路径支持 (LongPaths)' 'OK' '已启用' }
    else { Add-Result '系统' '长路径支持 (LongPaths)' 'WARN' '未启用，深层目录可能报错' '建议开启：以管理员运行 Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" LongPathsEnabled 1' }
}
catch { Add-Result '系统' '长路径支持 (LongPaths)' 'INFO' '未知（需要管理员权限读取）' }

# ---------------------------------------------------------------- 2. 内存
# ----------------------------------------------------------------
$totalRamGB = 0; $availRamGB = 0; $ramLoad = 0
try {
    if (-not ('MemInfo' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class MemInfo {
  [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Auto)]
  public class MEMORYSTATUSEX {
    public uint dwLength; public uint dwMemoryLoad;
    public ulong ullTotalPhys; public ulong ullAvailPhys;
    public ulong ullTotalPageFile; public ulong ullAvailPageFile;
    public ulong ullTotalVirtual; public ulong ullAvailVirtual;
    public ulong ullAvailExtendedVirtual;
    public MEMORYSTATUSEX() { this.dwLength = (uint)Marshal.SizeOf(typeof(MEMORYSTATUSEX)); }
  }
  [DllImport("kernel32.dll", SetLastError=true)]
  public static extern bool GlobalMemoryStatusEx([In,Out] MEMORYSTATUSEX lpBuffer);
}
'@ -ErrorAction Stop
    }
    $m = New-Object MemInfo+MEMORYSTATUSEX
    [void][MemInfo]::GlobalMemoryStatusEx($m)
    $totalRamGB = [math]::Round($m.ullTotalPhys / 1GB, 2)
    $availRamGB = [math]::Round($m.ullAvailPhys / 1GB, 2)
    $ramLoad = $m.dwMemoryLoad
}
catch { }

if ($totalRamGB -gt 0) {
    $ramText = ("总 {0} GB，当前可用 {1} GB，占用 {2}%" -f $totalRamGB, $availRamGB, $ramLoad)
    if ($totalRamGB -ge 31) { Add-Result '内存' '物理内存' 'OK' $ramText }
    elseif ($totalRamGB -ge 15) { Add-Result '内存' '物理内存' 'WARN' $ramText '16GB 能跑，但打开 UE 编辑器后不要再开 Blender/Chrome 批量标签页。虚拟内存设到 24GB 以上（见 docs\01）' }
    else { Add-Result '内存' '物理内存' 'FAIL' $ramText 'UE5 编辑建议 32GB，最低 16GB' }
}
else { Add-Result '内存' '物理内存' 'INFO' '检测失败' }

# 内存条与插槽（判断能否升级）
$modules = Get-CimSafe 'Win32_PhysicalMemory'
if ($modules.Count -gt 0) {
    $slotInfo = ($modules | ForEach-Object {
            $size = if ($_.Capacity) { [math]::Round($_.Capacity / 1GB, 0) } else { 0 }
            $speed = if ($_.ConfiguredClockSpeed) { $_.ConfiguredClockSpeed } elseif ($_.Speed) { $_.Speed } else { '?' }
            $slot = if ($_.DeviceLocator) { $_.DeviceLocator } else { '?' }
            "$slot=${size}GB@${speed}MHz"
        }) -join ' / '
    Add-Result '内存' '内存条明细' 'INFO' $slotInfo
    if ($modules.Count -eq 1) { Add-Result '内存' '可升级性' 'INFO' '当前只插了 1 条，通常还有 1 个空插槽可加装同规格内存' }
}
else { Add-Result '内存' '内存条明细' 'INFO' '需要管理员权限才能读取' }

# 虚拟内存
$pf = Get-CimSafe 'Win32_PageFileUsage'
if ($pf.Count -gt 0) {
    $pfText = ($pf | ForEach-Object { "$($_.Name) 已分配 $($_.AllocatedBaseSize) MB" }) -join ' / '
    Add-Result '内存' '虚拟内存(页面文件)' 'INFO' $pfText
}

# ---------------------------------------------------------------- 3. CPU
# ----------------------------------------------------------------
$cpu = (Get-CimSafe 'Win32_Processor') | Select-Object -First 1
$cpuName = $null
if ($cpu -and $cpu.Name) { $cpuName = $cpu.Name.Trim() }
if (-not $cpuName) {
    try {
        $cpuName = (Get-ItemProperty 'HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0' -ErrorAction Stop).ProcessorNameString
        if ($cpuName) { $cpuName = $cpuName.Trim() }
    }
    catch { }
}
if (-not $cpuName) { $cpuName = $env:PROCESSOR_IDENTIFIER }

$cores = 0
if ($cpu -and $cpu.NumberOfCores) { $cores = $cpu.NumberOfCores }
$threads = 0
if ($cpu -and $cpu.NumberOfLogicalProcessors) { $threads = $cpu.NumberOfLogicalProcessors }
if (-not $threads) { $threads = [int]$env:NUMBER_OF_PROCESSORS }

if ($cores -gt 0) { $cpuText = "$cpuName / $cores 核 $threads 线程" } else { $cpuText = "$cpuName / $threads 线程" }

if ($threads -ge 16) { Add-Result '处理器' 'CPU' 'OK' ($cpuText + ' / 着色器编译与光照构建都会很快') }
elseif ($threads -ge 8) { Add-Result '处理器' 'CPU' 'OK' $cpuText }
else { Add-Result '处理器' 'CPU' 'WARN' $cpuText '着色器编译和光照构建会比较慢' }

# ---------------------------------------------------------------- 4. 显卡
# ----------------------------------------------------------------
$gpus = @()
$classKey = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
try {
    $gpus = Get-ChildItem $classKey -ErrorAction Stop |
        Where-Object { $_.PSChildName -match '^\d{4}$' } |
        ForEach-Object {
            $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
            if ($p -and $p.DriverDesc) {
                $vram = $p.'HardwareInformation.qwMemorySize'
                if (-not $vram) { $vram = $p.'HardwareInformation.MemorySize' }
                [pscustomobject]@{
                    Name   = $p.DriverDesc
                    VramGB = if ($vram) { [math]::Round([double]$vram / 1GB, 2) } else { $null }
                    Driver = $p.DriverVersion
                    Date   = $p.DriverDate
                }
            }
        }
}
catch { }
if (-not $gpus -or $gpus.Count -eq 0) {
    $gpus = Get-CimSafe 'Win32_VideoController' | ForEach-Object {
        [pscustomobject]@{ Name = $_.Name; VramGB = if ($_.AdapterRAM) { [math]::Round($_.AdapterRAM / 1GB, 2) } else { $null }; Driver = $_.DriverVersion; Date = '' }
    }
}

$bestGpu = $gpus | Sort-Object { if ($_.VramGB) { $_.VramGB } else { 0 } } -Descending | Select-Object -First 1
foreach ($g in $gpus) {
    $vramText = if ($g.VramGB) { "$($g.VramGB) GB 显存" } else { '显存未知' }
    Add-Result '显卡' $g.Name 'INFO' ("$vramText / 驱动 $($g.Driver)")
}

if ($bestGpu) {
    $v = if ($bestGpu.VramGB) { $bestGpu.VramGB } else { 0 }
    if ($v -ge 15) { Add-Result '显卡' 'UE5 可负担画质' 'OK' '16GB 显存：Lumen + Nanite + 2K 纹理都放得开' }
    elseif ($v -ge 11) { Add-Result '显卡' 'UE5 可负担画质' 'OK' '12GB 显存：1440p 卡通渲染绰绰有余' }
    elseif ($v -ge 7) { Add-Result '显卡' 'UE5 可负担画质' 'OK' '8GB 显存：1080p 卡通渲染目标完全够用；不要开高分辨率纹理池和 4K 渲染' }
    elseif ($v -ge 5) { Add-Result '显卡' 'UE5 可负担画质' 'WARN' '6GB 显存：建议 1080p + 关闭 Lumen 反射' }
    else { Add-Result '显卡' 'UE5 可负担画质' 'FAIL' '显存偏低，UE5 编辑器会很吃力' '按 docs\01 的降级清单配置，或只做打包后的运行验证' }
    if ($bestGpu.Name -match 'NVIDIA|GeForce|RTX|GTX') { Add-Result '显卡' '驱动建议' 'INFO' 'NVIDIA 显卡：用 NVIDIA App 更新到 Game Ready 驱动，并在 NVIDIA 控制面板把 UE 编辑器设为"高性能 GPU"' }
    if ($bestGpu.Name -match 'AMD|Radeon') { Add-Result '显卡' '驱动建议' 'INFO' 'AMD 显卡：建议更新 Adrenalin 驱动' }
}

# 分辨率
try {
    Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
    $screens = [System.Windows.Forms.Screen]::AllScreens
    $primary = $screens | Where-Object { $_.Primary } | Select-Object -First 1
    if ($primary) { Add-Result '显示' '主显示器分辨率' 'INFO' ("$($primary.Bounds.Width)x$($primary.Bounds.Height)") }
}
catch { }

# ---------------------------------------------------------------- 5. 磁盘
# ----------------------------------------------------------------
try {
    $drives = [System.IO.DriveInfo]::GetDrives() | Where-Object { $_.IsReady -and $_.DriveType -eq 'Fixed' }
    foreach ($d in $drives) {
        $freeGB = [math]::Round($d.AvailableFreeSpace / 1GB, 1)
        $totalGB = [math]::Round($d.TotalSize / 1GB, 1)
        $detail = ("{0} 总 {1} GB / 可用 {2} GB / {3}" -f $d.Name, $totalGB, $freeGB, $d.DriveFormat)
        if ($freeGB -ge 100) { Add-Result '磁盘' $d.Name 'OK' $detail }
        elseif ($freeGB -ge 50) { Add-Result '磁盘' $d.Name 'WARN' $detail 'UE 工程 + 缓存建议留 100GB 以上' }
        else { Add-Result '磁盘' $d.Name 'FAIL' $detail '空间不足，需要清理或换盘' }
    }
}
catch { Add-Result '磁盘' '磁盘信息' 'INFO' '读取失败' }

# ---------------------------------------------------------------- 6. Visual Studio
# ----------------------------------------------------------------
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (Test-Path $vswhere) {
    Add-Result '开发工具' 'Visual Studio' 'OK' '已安装（vswhere 存在）'
    $workloads = @(
        @{ Name = '使用 C++ 的游戏开发'; Id = 'Microsoft.VisualStudio.Workload.NativeGame'; Must = $true },
        @{ Name = '使用 C++ 的桌面开发'; Id = 'Microsoft.VisualStudio.Workload.NativeDesktop'; Must = $false }
    )
    foreach ($w in $workloads) {
        $paths = & $vswhere -products * -requires $w.Id -property installationPath 2>$null
        if ($paths) {
            Add-Result '开发工具' ("工作负载：" + $w.Name) 'OK' (($paths -join '; '))
        }
        elseif ($w.Must) {
            Add-Result '开发工具' ("工作负载：" + $w.Name) 'FAIL' '未安装' '打开 Visual Studio Installer -> 修改 -> 勾选「使用 C++ 的游戏开发」'
        }
        else {
            Add-Result '开发工具' ("工作负载：" + $w.Name) 'INFO' '未安装（非必需）'
        }
    }
    $sdk = & $vswhere -products * -requires Microsoft.VisualStudio.Component.Windows11SDK.26100 -property installationPath 2>$null
    if ($sdk) { Add-Result '开发工具' 'Windows SDK' 'OK' '已安装（Windows 11 SDK 26100）' }
    else { Add-Result '开发工具' 'Windows SDK' 'WARN' '未检测到 Windows 11 SDK 26100' '如果编译 C++ 报错，在 VS Installer 里补装 Windows 11 SDK' }
}
else {
    Add-Result '开发工具' 'Visual Studio' 'FAIL' '未检测到 Visual Studio' '安装 VS2022 社区版并勾选「使用 C++ 的游戏开发」'
}

# .NET
$dotnet = Get-Command dotnet -ErrorAction SilentlyContinue
if ($dotnet) {
    $sdks = & dotnet --list-sdks 2>$null
    $hasNet8 = $sdks | Where-Object { $_ -match '^8\.' }
    $hasNet8Runtime = (& dotnet --list-runtimes 2>$null) | Where-Object { $_ -match 'Microsoft.NETCore.App 8\.' }
    if ($hasNet8 -or $hasNet8Runtime) { Add-Result '开发工具' '.NET 8' 'OK' '已安装（UE5.4 编译 C++ 需要 .NET 8）' }
    else { Add-Result '开发工具' '.NET 8' 'WARN' '未检测到 .NET 8' '安装 .NET 8 SDK：https://dotnet.microsoft.com/download/dotnet/8.0' }
}

# ---------------------------------------------------------------- 7. 虚幻引擎
# ----------------------------------------------------------------
$ueList = @()
$launcherDat = 'C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat'
if (Test-Path $launcherDat) {
    try {
        $json = Get-Content $launcherDat -Raw -ErrorAction Stop | ConvertFrom-Json
        $ueList = $json.InstallationList | Where-Object { $_.AppName -like 'UE_*' -and $_.AppName -notlike '*Plugin*' }
    }
    catch { }
}
if (-not $ueList -or $ueList.Count -eq 0) {
    $ueList = Get-ChildItem 'HKLM:\SOFTWARE\EpicGames\Unreal Engine' -ErrorAction SilentlyContinue | ForEach-Object {
        $k = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
        if ($k.InstalledDirectory) { [pscustomobject]@{ AppName = $_.PSChildName; InstallLocation = $k.InstalledDirectory } }
    }
}

if ($ueList -and $ueList.Count -gt 0) {
    foreach ($ue in $ueList) {
        $ver = $ue.AppName -replace '^UE_', ''
        $loc = $ue.InstallLocation
        $exists = Test-Path $loc -ErrorAction SilentlyContinue
        Add-Result '虚幻引擎' ("UE " + $ver) 'OK' ("$loc" + $(if ($exists) { '' } else { '（路径暂不可读）' }))
    }
    $has54 = $ueList | Where-Object { $_.AppName -match '^UE_5\.4' }
    if ($has54) { Add-Result '虚幻引擎' '本项目推荐版本' 'OK' 'UE 5.4 已就位，符合本项目选型' }
}
else {
    Add-Result '虚幻引擎' '引擎安装' 'FAIL' '未检测到已安装的 UE 版本' '打开 Epic Games Launcher -> 虚幻引擎 -> 安装 5.4'
}
if (-not (Get-Process -Name 'EpicGamesLauncher' -ErrorAction SilentlyContinue)) {
    Add-Result '虚幻引擎' 'Epic 启动器进程' 'INFO' '当前未运行（下载资产时才需要打开）'
}
else { Add-Result '虚幻引擎' 'Epic 启动器进程' 'OK' '正在运行' }

# ---------------------------------------------------------------- 8. Git
# ----------------------------------------------------------------
$git = Get-Command git -ErrorAction SilentlyContinue
if ($git) {
    $gitVer = (& git --version 2>&1) -join ''
    Add-Result '版本控制' 'Git' 'OK' ("$gitVer  ->  " + $git.Source)
    $userName = (& git config --global user.name 2>$null) -join ''
    $userMail = (& git config --global user.email 2>$null) -join ''
    if ($userName -and $userMail) { Add-Result '版本控制' 'Git 身份' 'OK' ("$userName <$userMail>") }
    else { Add-Result '版本控制' 'Git 身份' 'WARN' '还没配置用户名/邮箱' 'git config --global user.name "你的名字" ; git config --global user.email "你的邮箱"' }
    $lfs = (& git lfs version 2>$null) -join ''
    if ($lfs -match 'git-lfs') { Add-Result '版本控制' 'Git LFS' 'OK' $lfs }
    else { Add-Result '版本控制' 'Git LFS' 'WARN' '未安装（大文件托管用得上）' 'git lfs install 前先装：https://git-lfs.com ；本项目初期可以不开 LFS' }
    $crlf = (& git config --global core.autocrlf 2>$null) -join ''
    if (-not $crlf) { $crlf = '未设置（建议 false，见 .gitattributes）' }
    Add-Result '版本控制' 'core.autocrlf' 'INFO' $crlf
}
else {
    # PATH 里没有，再按注册表安装记录找一次（装过但没进 PATH 的情况）
    $gitReg = Get-ItemProperty @(
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
    ) -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match '^Git( |$)' } | Select-Object -First 1
    if ($gitReg) {
        Add-Result '版本控制' 'Git' 'WARN' ("已安装（" + $gitReg.DisplayName + "，位置 " + $gitReg.InstallLocation + "）但当前终端读不到 git 命令") '关掉终端重开一次；仍不行就把 Git 的 cmd 目录加进 PATH（例：D:\Git\cmd）'
    }
    else {
        Add-Result '版本控制' 'Git' 'FAIL' '未在 PATH 中找到 git，也没有安装记录' '安装 Git for Windows：https://git-scm.com/download/win ；安装后重开终端'
    }
}

# ---------------------------------------------------------------- 9. 创作工具
# ----------------------------------------------------------------
function Find-InstalledApp {
    param([string]$Pattern, [string[]]$ExtraPaths)
    $keys = @(
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
    )
    $hit = Get-ItemProperty $keys -ErrorAction SilentlyContinue |
        Where-Object { $_.DisplayName -and $_.DisplayName -match $Pattern } |
        Select-Object -First 1
    if ($hit) { return $hit.DisplayName }
    foreach ($p in $ExtraPaths) { if (Test-Path $p -ErrorAction SilentlyContinue) { return $p } }
    return $null
}

$vroid = Find-InstalledApp -Pattern 'VRoid' -ExtraPaths @(
    "$env:ProgramFiles\VRoid Studio\VRoidStudio.exe",
    "$env:LOCALAPPDATA\Programs\VRoid Studio\VRoidStudio.exe"
)
if ($vroid) { Add-Result '创作工具' 'VRoid Studio' 'OK' $vroid }
else { Add-Result '创作工具' 'VRoid Studio' 'FAIL' '未安装（本项目角色由它制作）' '免费下载：https://vroid.com/en/studio ；装完在软件里捏人并导出 .vrm' }

$blender = Find-InstalledApp -Pattern '^Blender' -ExtraPaths @(
    "$env:ProgramFiles\Blender Foundation\Blender 4.5\blender.exe",
    "D:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
)
if ($blender) { Add-Result '创作工具' 'Blender' 'OK' $blender }
else { Add-Result '创作工具' 'Blender' 'WARN' '未安装（第一阶段可以不用）' '阶段 M3 之前装即可：https://www.blender.org/download/ ；用于 VRM 微调、动画烘焙、批量导出' }

# ---------------------------------------------------------------- 10. Python
# ----------------------------------------------------------------
$py = Get-Command python -ErrorAction SilentlyContinue
if ($py) {
    $pyVer = (& python --version 2>&1) -join ''
    $majorMinor = [regex]::Match($pyVer, '(\d+)\.(\d+)')
    $detail = "$pyVer  ->  " + $py.Source
    if ($majorMinor.Success -and [int]$majorMinor.Groups[1].Value -eq 3 -and [int]$majorMinor.Groups[2].Value -ge 15) {
        Add-Result '脚本环境' 'Python' 'WARN' $detail '版本太新，部分第三方包的轮子还没跟上。脚本用途够了；如需装 UE 工具链建议再装一个 Python 3.12'
    }
    else { Add-Result '脚本环境' 'Python' 'OK' $detail }
}
else { Add-Result '脚本环境' 'Python' 'WARN' '未安装' '可选。UE 编辑器内置 Python 3.11，工程脚本不依赖系统 Python' }

# ---------------------------------------------------------------- 11. 代理与网络
# ----------------------------------------------------------------
$inet = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' -ErrorAction SilentlyContinue
$proxyServer = $inet.ProxyServer
$proxyEnable = $inet.ProxyEnable
if ($proxyEnable -eq 1 -and $proxyServer) { Add-Result '网络' '系统代理' 'OK' ("已开启  ->  $proxyServer（浏览器/Epic 启动器会走它）") }
else { Add-Result '网络' '系统代理' 'INFO' '未开启' }

foreach ($k in 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY') {
    $val = [Environment]::GetEnvironmentVariable($k, 'Process')
    if ($val) { Add-Result '网络' ("环境变量 " + $k) 'OK' $val }
    else { Add-Result '网络' ("环境变量 " + $k) 'INFO' '未设置（git / pip / npm 不会读系统代理，需要单独设置）' }
}

$proxyCandidates = @(7890, 7891, 7897, 7898, 10808, 10809, 2080)
$openPorts = @()
foreach ($p in $proxyCandidates) {
    $r = Test-TcpPort -HostName '127.0.0.1' -Port $p -TimeoutMs 800
    if ($r.Ok) { $openPorts += $p }
}
if ($openPorts.Count -gt 0) { Add-Result '网络' '本地代理端口' 'OK' ('监听中：' + ($openPorts -join ', ')) }
else { Add-Result '网络' '本地代理端口' 'INFO' '常见 Clash 端口都没有响应（Clash 可能没开，或端口被改过）' }

if (-not $SkipNetwork) {
    Write-Host ''
    Write-Host '  正在测试联网（约 20 秒）...' -ForegroundColor DarkGray
    Add-Result '网络' '检测说明' 'INFO' '以下结果只代表当前这个 PowerShell 窗口；以浏览器能否打开为最终判断'

    $targets = @(
        @{ H = 'github.com'; Url = 'https://github.com'; Note = '代码托管' },
        @{ H = 'api.github.com'; Url = 'https://api.github.com'; Note = 'GitHub API' },
        @{ H = 'pypi.org'; Url = 'https://pypi.org/simple/'; Note = 'Python 包' },
        @{ H = 'www.epicgames.com'; Url = 'https://www.epicgames.com'; Note = 'Epic / 资产下载' }
    )
    foreach ($t in $targets) {
        $tcp = Test-TcpPort -HostName $t.H -Port 443 -TimeoutMs 5000
        if ($tcp.Ok) {
            Add-Result '网络' ("连通 " + $t.H) 'OK' ("TCP 443 通，$($tcp.Ms) ms  (" + $t.Note + ")")
        }
        else {
            Add-Result '网络' ("连通 " + $t.H) 'WARN' ("TCP 443 未通，$($tcp.Ms) ms  (" + $t.Note + ")") '先用浏览器打开这个站点确认：浏览器能开说明只是检测环境受限；浏览器也开不开就开 Clash，并按 docs\02 配代理'
        }
    }

    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $ua = @{ 'User-Agent' = 'Mozilla/5.0 DreamEnvCheck' }
    foreach ($u in 'https://github.com', 'https://pypi.org/simple/') {
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        try {
            $null = Invoke-WebRequest -Uri $u -Method Head -TimeoutSec 8 -UseBasicParsing -Headers $ua -ErrorAction Stop
            Add-Result '网络' ("HTTPS " + $u) 'OK' ("握手正常，$($sw.ElapsedMilliseconds) ms")
        }
        catch {
            Add-Result '网络' ("HTTPS " + $u) 'WARN' ("HTTPS 请求失败，$($sw.ElapsedMilliseconds) ms：" + $_.Exception.Message.Split("`n")[0]) '浏览器能打开该站点的，可以忽略这条；否则在 Clash 里换节点，或检查是否有 TLS 冲突'
        }
    }
}
else {
    Add-Result '网络' '联网测试' 'INFO' '已跳过（-SkipNetwork）'
}

# ---------------------------------------------------------------- 汇总输出
# ----------------------------------------------------------------
$failCount = @($script:Rows | Where-Object { $_.Status -eq 'FAIL' }).Count
$warnCount = @($script:Rows | Where-Object { $_.Status -eq 'WARN' }).Count
$okCount = @($script:Rows | Where-Object { $_.Status -eq 'OK' }).Count

Write-Host ''
Write-Host '============================================================' -ForegroundColor Cyan
if ($failCount -eq 0 -and $warnCount -eq 0) { Write-Host ("  体检结果：全部正常（{0} 项检查通过），可以开工" -f $okCount) -ForegroundColor Green }
elseif ($failCount -eq 0) { Write-Host ("  体检结果：可用（正常 {0} 项），另有 {1} 项建议改善" -f $okCount, $warnCount) -ForegroundColor Yellow }
else { Write-Host ("  体检结果：{0} 项缺失、{1} 项建议改善（正常 {2} 项）" -f $failCount, $warnCount, $okCount) -ForegroundColor Red }
Write-Host '============================================================' -ForegroundColor Cyan

if ($failCount -gt 0) {
    Write-Host ''
    Write-Host '  需要处理：' -ForegroundColor Red
    $script:Rows | Where-Object { $_.Status -eq 'FAIL' } | ForEach-Object {
        Write-Host ("    - " + $_.Category + " / " + $_.Item) -ForegroundColor Red
        if ($_.Advice) { Write-Host ("        " + $_.Advice) -ForegroundColor DarkYellow }
    }
}

# ---------------------------------------------------------------- 写 Markdown 报告
# ----------------------------------------------------------------
if (-not $OutDir) { $OutDir = Join-Path (Split-Path $PSScriptRoot -Parent) 'docs\reports' }
$mdPath = $null
try {
    if (-not (Test-Path $OutDir)) { $null = New-Item -ItemType Directory -Path $OutDir -Force }
    $mdPath = Join-Path $OutDir ("env-check-{0}.md" -f (Get-Date -Format 'yyyyMMdd-HHmmss'))

    $sb = New-Object System.Text.StringBuilder
    $null = $sb.AppendLine('# 环境自检报告')
    $null = $sb.AppendLine('')
    $null = $sb.AppendLine(("- 生成时间：{0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')))
    $null = $sb.AppendLine(("- 计算机：{0}" -f $env:COMPUTERNAME))
    $null = $sb.AppendLine(("- 结果：FAIL {0} 项 / WARN {1} 项 / 共 {2} 项" -f $failCount, $warnCount, $script:Rows.Count))
    $null = $sb.AppendLine('')
    $null = $sb.AppendLine('| 类别 | 项目 | 状态 | 实测 | 建议 |')
    $null = $sb.AppendLine('| --- | --- | --- | --- | --- |')
    foreach ($r in $script:Rows) {
        $badge = switch ($r.Status) { 'OK' { '✅' } 'WARN' { '⚠️' } 'FAIL' { '❌' } default { 'ℹ️' } }
        $detail = ($r.Detail -replace '\|', '\|')
        $advice = ($r.Advice -replace '\|', '\|')
        $null = $sb.AppendLine(("| {0} | {1} | {2} {3} | {4} | {5} |" -f $r.Category, $r.Item, $badge, $r.Status, $detail, $advice))
    }
    $null = $sb.AppendLine('')
    $null = $sb.AppendLine('> 本报告由 scripts\Check-UE5Environment.ps1 生成，可随时重跑对比。')

    [System.IO.File]::WriteAllText($mdPath, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
    Write-Host ''
    Write-Host ("  报告已保存：" + $mdPath) -ForegroundColor Cyan
}
catch {
    Write-Host ''
    Write-Host ("  报告写入失败：" + $_.Exception.Message) -ForegroundColor Red
}

Write-Host ''
Write-Host '  下一步：把这份报告发给我，或者直接说"第 X 项怎么修"' -ForegroundColor DarkGray
Write-Host ''

if ($failCount -gt 0) { exit 1 } else { exit 0 }

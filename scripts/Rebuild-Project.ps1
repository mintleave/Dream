#Requires -Version 5.1
<#
.SYNOPSIS
    从命令行重新编译 DreamBeach 工程
.DESCRIPTION
    绕开编辑器的「重新编译」对话框，直接调用引擎的 Build.bat。
    C++ 工程改了代码、加了插件、或者编辑器报「could not be compiled」时用这个。
    会自动检测编辑器是否还在运行（Live Coding 会锁文件导致编译失败）。
.PARAMETER Force
    检测到编辑器在运行时，直接强制结束它再编译（默认只是提示并退出）。
.PARAMETER Config
    编译配置：Development（默认，日常开发）/ DebugGame / Shipping。
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Rebuild-Project.ps1
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Rebuild-Project.ps1 -Force
#>
[CmdletBinding()]
param(
    [switch]$Force,
    [ValidateSet('Development', 'DebugGame', 'Shipping')]
    [string]$Config = 'Development'
)

$ErrorActionPreference = 'Continue'

function Say($msg, $color = 'Gray') { Write-Host $msg -ForegroundColor $color }

$root = Split-Path $PSScriptRoot -Parent
$proj = Join-Path $root 'DreamBeach\DreamBeach.uproject'

if (-not (Test-Path $proj)) { Say "找不到工程：$proj" 'Red'; exit 1 }

# ---------------------------------------------------------------- 引擎定位
$engineRoot = $null
try {
    $assoc = (Get-Content $proj -Raw | ConvertFrom-Json).EngineAssociation
    if ($assoc -match '^\d+\.\d+$') {
        $key = "HKLM:\SOFTWARE\EpicGames\Unreal Engine\$assoc"
        if (Test-Path $key) { $engineRoot = (Get-ItemProperty $key).InstalledDirectory }
        if (-not $engineRoot) {
            $guess = "D:\Epic Games\UE_$assoc"
            if (Test-Path $guess) { $engineRoot = $guess }
        }
    }
}
catch { }
if (-not $engineRoot) {
    Say '无法定位引擎安装目录。请手动设置 $env:UE_ROOT 指向引擎根目录，例如：' 'Red'
    Say '  $env:UE_ROOT = "D:\Epic Games\UE_5.4"' 'Yellow'
    if ($env:UE_ROOT) { $engineRoot = $env:UE_ROOT } else { exit 1 }
}
Say "引擎：$engineRoot" 'Cyan'

$buildBat = Join-Path $engineRoot 'Engine\Build\BatchFiles\Build.bat'
if (-not (Test-Path $buildBat)) { Say "找不到 Build.bat：$buildBat" 'Red'; exit 1 }

# ---------------------------------------------------------------- 编辑器占用检查
$editor = Get-Process -Name UnrealEditor, UE4Editor -ErrorAction SilentlyContinue
if ($editor) {
    Say ''
    Say "检测到编辑器正在运行（PID: $($editor.Id -join ', ')）。" 'Yellow'
    Say 'Live Coding 会锁住编译文件，直接编译一定失败。' 'Yellow'
    if (-not $Force) {
        Say ''
        Say '请先关闭编辑器，然后重新运行本脚本；或者加 -Force 让脚本强制关闭它：' 'White'
        Say '  ...\Rebuild-Project.ps1 -Force' 'DarkGray'
        Say ''
        Say '（注意：强制关闭不会保存编辑器里未保存的改动）' 'DarkGray'
        exit 2
    }
    Say '按 -Force 要求，正在结束编辑器 ...' 'Yellow'
    $editor | ForEach-Object { $null = $_.CloseMainWindow() }
    Start-Sleep -Seconds 5
    $left = Get-Process -Name UnrealEditor, UE4Editor -ErrorAction SilentlyContinue
    if ($left) { $left | Stop-Process -Force; Start-Sleep -Seconds 3 }
    Say '编辑器已结束。' 'Yellow'
}

# ---------------------------------------------------------------- 编译
Say ''
Say '开始编译（首次或改了大量代码时需要 1~5 分钟）...' 'Cyan'
Say ''
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$arguments = "`"$buildBat`" DreamBeachEditor Win64 $Config -Project=`"$proj`" -WaitMutex"
$output = & cmd.exe /c $arguments 2>&1
$sw.Stop()
$code = $LASTEXITCODE

Say ''
Say ("编译耗时 {0} 秒，退出码 {1}" -f [math]::Round($sw.Elapsed.TotalSeconds, 1), $code) $(if ($code -eq 0) { 'Green' } else { 'Red' })

$errors = $output | Select-String -Pattern 'error C\d|error LNK|fatal error|BuildException|error :'
if ($errors) {
    Say ''
    Say '---------------- 错误摘要 ----------------' 'Red'
    $errors | Select-Object -First 30 | ForEach-Object { Say ("  " + $_.Line) 'Red' }
    Say '------------------------------------------' 'Red'
}
elseif ($code -eq 0) {
    Say ''
    Say '  没有编译错误，可以直接双击 DreamBeach.uproject 打开工程。' 'Green'
}

if ($code -ne 0) {
    Say ''
    Say '完整日志：' 'DarkGray'
    Say "  $env:LOCALAPPDATA\UnrealBuildTool\Log.txt" 'DarkGray'
    Say '把上面「错误摘要」那段发给我，我来定位。' 'DarkGray'
}

exit $code

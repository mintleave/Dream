#Requires -Version 5.1
<#
.SYNOPSIS
    自动运行游戏（-game）并截一张固定机位的 Play 画面。
.DESCRIPTION
    利用 DreamBeachGameMode 的调试开关：
      -DreamView=x,y,z,pitch,yaw[,fov]  固定机位
      -DreamFollow=pitch,yaw            游戏默认第三人称跟随相机（只设朝向；配合 -PlayerAt）
      -DreamShot=delay:name             延迟后截图并退出
    截图输出到 DreamBeach\Saved\Screenshots\Windows\<name>.png
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -View "250,4150,150,-4,-90,90" -Name "play_test"
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -FollowCam "-16,-90" -PlayerAt "250,480" -Name "follow_test"
#>
param(
    [string]$View = '',
    [string]$FollowCam = '',
    [string]$Name = 'play_shot',
    [double]$Delay = 8.0,
    [int]$TimeoutSec = 50,
    [int]$ResX = 1366,
    [int]$ResY = 768,
    [string]$ExecCmds = '',
    [string]$PlayerAt = '',
    [string]$Look = '',
    [switch]$WaterDump,
    [switch]$FpsLog,
    [switch]$KeepGame
)

$ErrorActionPreference = 'Continue'
$root = Split-Path $PSScriptRoot -Parent
$proj = Join-Path $root 'DreamBeach\DreamBeach.uproject'
$ue = 'D:\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$shotRoot = Join-Path $root 'DreamBeach\Saved\Screenshots'
$outFile = Join-Path $shotRoot ('WindowsEditor\' + $Name + '.png')
if (-not (Test-Path (Split-Path $outFile -Parent))) { $outFile = Join-Path $shotRoot ('Windows\' + $Name + '.png') }

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $outFile) { Remove-Item $outFile -Force }

if (-not $View -and -not $FollowCam) { throw '必须给 -View (固定机位) 或 -FollowCam (默认跟随相机)' }

$argList = @(
    "`"$proj`"",
    '-game', '-windowed', "-ResX=$ResX", "-ResY=$ResY", '-nosplash',
    "-DreamShot=$($Delay.ToString([System.Globalization.CultureInfo]::InvariantCulture)):$Name"
)
if ($FollowCam) { $argList += "-DreamFollow=$FollowCam" } else { $argList += "-DreamView=$View" }
if ($ExecCmds) { $argList += "-ExecCmds=$ExecCmds" }
if ($PlayerAt) { $argList += "-DreamPlayerAt=$PlayerAt" }
if ($Look) { $argList += "-DreamLook=$Look" }
if ($WaterDump) { $argList += '-DreamWaterDump' }
if ($FpsLog) { $argList += '-DreamFpsLog' }
Start-Process $ue -ArgumentList $argList | Out-Null

$sw = [Diagnostics.Stopwatch]::StartNew()
while (-not (Test-Path $outFile) -and $sw.Elapsed.TotalSeconds -lt $TimeoutSec) { Start-Sleep -Milliseconds 500 }
Start-Sleep -Milliseconds 1500
if (-not $KeepGame) { Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force }

if (Test-Path $outFile) {
    Write-Host ("OK shot: {0} ({1:0.0}s)" -f $outFile, $sw.Elapsed.TotalSeconds) -ForegroundColor Green
} else {
    Write-Host ("TIMEOUT: no shot after {0}s" -f $TimeoutSec) -ForegroundColor Red
}

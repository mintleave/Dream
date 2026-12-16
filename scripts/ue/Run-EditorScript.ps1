#Requires -Version 5.1
<#
.SYNOPSIS
    启动 UE 编辑器跑一个 Python 脚本（-ExecutePythonScript），等脚本写完成标记后关闭编辑器并打印日志。
.DESCRIPTION
    编辑器脚本在脚本末尾写一个 done 标记文件（见 $DoneFile），本脚本轮询它来判断完成；
    环境变量请在调用前用 $env:XXX = "..." 设置，Start-Process 会继承。
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 `
        -Script scripts\ue\water44_landscape.py -DoneFile _downloads\p93_done.txt
#>
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [Parameter(Mandatory = $true)][string]$DoneFile,
    [int]$TimeoutSec = 360,
    [int]$TailLines = 0,
    [switch]$KeepOpen,
    [switch]$Quiet
)

$ErrorActionPreference = 'Continue'
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$proj = Join-Path $root 'DreamBeach\DreamBeach.uproject'
$ue = 'D:\Epic Games\UE_5.4\Engine\Binaries\Win64\UnrealEditor.exe'
$log = Join-Path $root 'DreamBeach\Saved\Logs\DreamBeach.log'
if (-not [System.IO.Path]::IsPathRooted($Script)) { $Script = Join-Path $root $Script }
if (-not [System.IO.Path]::IsPathRooted($DoneFile)) { $DoneFile = Join-Path $root $DoneFile }
if (-not (Test-Path $Script)) { Write-Host "脚本不存在: $Script" -ForegroundColor Red; exit 1 }

Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 800
if (Test-Path $DoneFile) { Remove-Item $DoneFile -Force }

$argList = @(
    "`"$proj`"",
    "-ExecutePythonScript=`"$Script`"",
    '-unattended', '-nosplash', '-nopause'
)
$p = Start-Process -FilePath $ue -ArgumentList $argList -PassThru
$sw = [Diagnostics.Stopwatch]::StartNew()
$exitedEarly = $false
while ($sw.Elapsed.TotalSeconds -lt $TimeoutSec) {
    if (Test-Path $DoneFile) { break }
    if ($p.HasExited) { $exitedEarly = $true; break }
    Start-Sleep -Milliseconds 500
}
$hasDone = Test-Path $DoneFile
Start-Sleep -Milliseconds 1000
if (-not $KeepOpen) {
    Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
}
$sw.Stop()
if (-not $Quiet) {
    if ($hasDone) { Write-Host ("DONE ({0:0}s): {1}" -f $sw.Elapsed.TotalSeconds, $DoneFile) -ForegroundColor Green }
    elseif ($exitedEarly) { Write-Host ("编辑器提前退出 ({0:0}s)，没有 done 标记" -f $sw.Elapsed.TotalSeconds) -ForegroundColor Red }
    else { Write-Host ("TIMEOUT {0}s，没有 done 标记" -f $TimeoutSec) -ForegroundColor Red }

    if (Test-Path $log) {
        $lines = Get-Content $log
        $marks = @($lines | Where-Object { $_ -match '\[W\d+\]|LogDreamLandscape|Traceback|LogPython: Error|Error: ' })
        Write-Host ''
        Write-Host ("---- 日志匹配 {0} 行 ----" -f $marks.Count)
        $marks | ForEach-Object { Write-Host $_ }
        if ($TailLines -gt 0) {
            Write-Host ''
            Write-Host '---- 日志尾部 ----'
            $lines | Select-Object -Last $TailLines | ForEach-Object { Write-Host $_ }
        }
    }
}
exit $(if ($hasDone) { 0 } else { 1 })

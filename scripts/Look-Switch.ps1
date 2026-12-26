# Look-Switch.ps1 - one-command mood switch for L_Beach (R34)
# Usage (from repo root):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Look-Switch.ps1 -Look day
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Look-Switch.ps1 -Look golden
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Look-Switch.ps1 -Look night
#   ... add -Shot to also take a verification screenshot (r34_<look>.png).
# Looks:
#   day    = R33 default: HDRI kloofendal blue + sky grade/glow/rays/wind + mirror lift .45 (r17 + r22 + r18_mirror)
#   golden = R20 sunset: HDRI kloppenheim_06 + warm sun/fog + mirror lift .30 / gain .52 / alpha .85 (no mirror grade)
#   night  = R30 night+comet: HDRI rogland_clear_night + comet + mask (r30) + mirror lift .30 (no mirror grade change)
#   dusk   = R38 dusk: HDRI qwantani_dusk_2_puresky + tint/grade (r38) + mirror lift .30
param(
  [ValidateSet('day', 'golden', 'night', 'dusk')]
  [string]$Look = 'day',
  [switch]$Shot,
  [string]$Name = '',
  [string]$Delay = '12.59'
)

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Run-UE([string]$script, [string]$done) {
  & powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script $script -DoneFile $done | Out-Null
}

Write-Host "=== Look-Switch: $Look ==="

if ($Look -eq 'day') {
  Run-UE 'scripts\ue\r17_hdri_sky.py' '_downloads\look_r17_done.txt'
  Run-UE 'scripts\ue\r22_sunglow.py' '_downloads\look_r22_done.txt'
  $env:R34_LOOK = 'day'
  Run-UE 'scripts\ue\r34_look_extras.py' '_downloads\r34_done.txt'
  Remove-Item env:R34_LOOK -ErrorAction SilentlyContinue
  Run-UE 'scripts\ue\r18_mirror.py' '_downloads\r18_done.txt'
}
elseif ($Look -eq 'golden') {
  Run-UE 'scripts\ue\r20_sunset_sky.py' '_downloads\look_r20_done.txt'
  $env:R34_LOOK = 'golden'
  Run-UE 'scripts\ue\r34_look_extras.py' '_downloads\r34_done.txt'
  Remove-Item env:R34_LOOK -ErrorAction SilentlyContinue
  $env:R18_SKY_TEX = '/Game/Environment/Sky/T_KloppenheimSky'
  $env:R18_GAIN = '0.52'
  $env:R18_ALPHA = '0.85'
  $env:R18_LIFT = '0.30'
  $env:R18_MSAT = '1.0'
  $env:R18_MGAM = '1.0'
  Run-UE 'scripts\ue\r18_mirror.py' '_downloads\r18_done.txt'
  foreach ($k in 'R18_SKY_TEX', 'R18_GAIN', 'R18_ALPHA', 'R18_LIFT', 'R18_MSAT', 'R18_MGAM') { Remove-Item "env:$k" -ErrorAction SilentlyContinue }
}
elseif ($Look -eq 'night') {
  Run-UE 'scripts\ue\r30_night_sky.py' '_downloads\r30_done.txt'
  $env:R34_LOOK = 'night'
  Run-UE 'scripts\ue\r34_look_extras.py' '_downloads\r34_done.txt'
  Remove-Item env:R34_LOOK -ErrorAction SilentlyContinue
  $env:R18_SKY_TEX = '/Game/Environment/Sky/T_RoglandNightSky'
  $env:R18_LIFT = '0.30'
  Run-UE 'scripts\ue\r18_mirror.py' '_downloads\r18_done.txt'
  foreach ($k in 'R18_SKY_TEX', 'R18_LIFT') { Remove-Item "env:$k" -ErrorAction SilentlyContinue }
}
elseif ($Look -eq 'dusk') {
  # R38: dusk look - r38 sets sky material / sun / skylight / fog / PPV itself (no extras needed)
  Run-UE 'scripts\ue\r38_dusk_sky.py' '_downloads\r38_done.txt'
  $env:R18_SKY_TEX = '/Game/Environment/Sky/T_QwantaniDuskSky'
  $env:R18_LIFT = '0.30'
  Run-UE 'scripts\ue\r18_mirror.py' '_downloads\r18_done.txt'
  foreach ($k in 'R18_SKY_TEX', 'R18_LIFT') { Remove-Item "env:$k" -ErrorAction SilentlyContinue }
}

Write-Host "--- state after switch ---"
Select-String -Path 'DreamBeach\Saved\Logs\DreamBeach.log' -Pattern '\[R17\]|\[R20\]|\[R22\]|\[R30\]|\[R18\]|\[R34\]' |
  ForEach-Object { $_.Line -replace '^.*LogPython: ', '' } |
  Select-String -Pattern 'yaw=|expr=|save_current_level|LOOK=|RESULT|int=' | Select-Object -Last 12 |
  ForEach-Object { $_.Line }

if ($Shot) {
  $cam = if ($Look -eq 'night') { '10,-90' } else { '-16,-90' }
  if ($Name -eq '') { $Name = "r34_$Look" }
  & powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -FollowCam $cam -PlayerAt '250,480' -Name $Name -Delay $Delay
}

Write-Host "=== Look-Switch done: $Look ==="

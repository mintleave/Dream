#Requires -Version 5.1
<#
.SYNOPSIS
    读取 .vrm 文件的结构与许可证信息（不需要安装任何东西）
.DESCRIPTION
    .vrm 本质是 glTF 二进制（GLB）容器，JSON 头可以直接解析。
    本脚本报告：VRM 版本、作者与许可、骨骼数量、表情、材质、纹理尺寸、网格规模、头发物理。
    用于导入 UE 之前先确认：模型是否完整、许可证是否允许开源分发。
.PARAMETER Path
    要检查的 .vrm 文件路径。
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Inspect-VRM.ps1 -Path SourceArt\Character\dream_v1.vrm
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Path
)

$ErrorActionPreference = 'Stop'

function Say($msg, $color = 'Gray') { Write-Host $msg -ForegroundColor $color }

if (-not (Test-Path $Path)) { Say "文件不存在：$Path" 'Red'; exit 1 }
$file = Get-Item $Path

# ---------------------------------------------------------------- 读 GLB 头
$fs = [System.IO.File]::OpenRead($file.FullName)
try {
    $br = New-Object System.IO.BinaryReader($fs)
    $magic = [System.Text.Encoding]::ASCII.GetString($br.ReadBytes(4))
    if ($magic -ne 'glTF') { Say "不是合法的 glTF/GLB 文件（magic=$magic）" 'Red'; exit 1 }
    $glbVersion = $br.ReadUInt32()
    $totalLength = $br.ReadUInt32()

    $chunkLength = $br.ReadUInt32()
    $chunkType = [System.Text.Encoding]::ASCII.GetString($br.ReadBytes(4))
    if ($chunkType -ne 'JSON') { Say "第一个数据块不是 JSON（$chunkType）" 'Red'; exit 1 }

    $jsonBytes = $br.ReadBytes($chunkLength)
    $json = [System.Text.Encoding]::UTF8.GetString($jsonBytes).TrimEnd([char]0x00, [char]0x20)
}
finally { $fs.Dispose() }

$g = $json | ConvertFrom-Json

# ---------------------------------------------------------------- 基本信息
Say ''
Say '================ VRM 文件检查 ================' 'Cyan'
Say ("文件      {0}" -f $file.Name)
Say ("大小      {0} MB" -f [math]::Round($file.Length / 1MB, 2))
Say ("修改时间  {0}" -f $file.LastWriteTime)
Say ("GLB 版本  {0}  /  JSON 块 {1} KB" -f $glbVersion, [math]::Round($chunkLength / 1KB))

$isVrm1 = $false
$isVrm0 = $false
if ($g.extensionsUsed) {
    if ($g.extensionsUsed -contains 'VRMC_vrm') { $isVrm1 = $true }
    if ($g.extensionsUsed -contains 'VRM') { $isVrm0 = $true }
}
if ($isVrm1) { Say "VRM 版本  1.0（VRMC_vrm）" 'Green' }
elseif ($isVrm0) { Say "VRM 版本  0.x（VRM 扩展）" 'Green' }
else { Say "VRM 版本  未检测到 VRM 扩展——这可能只是普通 glTF，不是 VRM 模型" 'Yellow' }

# ---------------------------------------------------------------- 作者与许可
Say ''
Say '---------------- 元数据与许可 ----------------' 'Cyan'

$meta = $null
if ($isVrm0 -and $g.extensions.VRM) { $meta = $g.extensions.VRM.meta }
if ($isVrm1 -and $g.extensions.VRMC_vrm) { $meta = $g.extensions.VRMC_vrm.meta }

if (-not $meta) {
    Say '  没有 meta 信息不能商用判定，建议回 VRoid 重新导出' 'Yellow'
}
else {
    $title = if ($meta.title) { $meta.title } else { $meta.name }
    if ($title) { Say ("  名称      {0}" -f $title) }
    if ($meta.author) { Say ("  作者      {0}" -f $meta.author) }
    if ($meta.version) { Say ("  版本      {0}" -f $meta.version) }

    $risk = @()
    if ($isVrm0) {
        Say ("  允许使用者    {0}" -f $meta.allowedUserName)
        Say ("  商业使用      {0}" -f $meta.commercialUssageName)
        Say ("  暴力表现      {0}" -f $meta.violentUssageName)
        Say ("  性表现        {0}" -f $meta.sexualUssageName)
        if ($meta.licenseName) { Say ("  许可名称      {0}" -f $meta.licenseName) }
        if ($meta.allowedUserName -ne 'Everyone') { $risk += '「允许使用者」不是 Everyone，别人可能无权使用/再分发' }
        if ($meta.commercialUssageName -ne 'Allow') { $risk += '「商业使用」为 Disallow，开源后别人不能商用' }
    }
    else {
        Say ("  头像使用权限  {0}" -f $meta.avatarPermission)
        Say ("  商业使用      {0}" -f $meta.commercialUsage)
        Say ("  允许再分发    {0}" -f $meta.allowRedistribution)
        Say ("  允许修改      {0}" -f $meta.modification)
        Say ("  署名方式      {0}" -f $meta.creditNotation)
        if ($meta.allowRedistribution -ne 'allow' -and $meta.allowRedistribution) { $risk += '「允许再分发」受限，不能把 .vrm 放进开源仓库' }
    }

    Say ''
    if ($risk.Count -gt 0) {
        Say '  ⚠ 开源前需要注意：' 'Yellow'
        $risk | ForEach-Object { Say ("    - " + $_) 'Yellow' }
        Say '    （自制角色一般可以在 VRoid 导出时把权限设为允许；见 docs/03-资产合规清单.md）' 'DarkGray'
    }
    else {
        Say '  ✅ 许可设置看起来允许公开发布' 'Green'
    }
}

# ---------------------------------------------------------------- 骨骼
Say ''
Say '---------------- 骨骼 ----------------' 'Cyan'
$humanBones = $null
if ($isVrm0) {
    # VRM 0.x：humanBones 是 [{bone: "hips", node: 0}, ...] 数组
    $humanBones = $g.extensions.VRM.humanoid.humanBones | ForEach-Object { $_.bone }
}
if ($isVrm1) {
    # VRM 1.0：humanBones 是 { hips: {...}, head: {...} } 对象
    $humanBones = $g.extensions.VRMC_vrm.humanoid.humanBones.PSObject.Properties.Name
}

if ($humanBones -and $humanBones.Count -gt 0) {
    $names = @($humanBones)
    Say ("  人形骨骼数量  {0}" -f $names.Count)
    $required = @('hips', 'spine', 'head', 'leftUpperLeg', 'rightUpperLeg', 'leftFoot', 'rightFoot',
        'leftUpperArm', 'rightUpperArm', 'leftLowerArm', 'rightLowerArm', 'leftHand', 'rightHand')
    $missing = $required | Where-Object { $names -notcontains $_ }
    if ($missing) { Say ("  ⚠ 缺少关键骨骼：{0}" -f ($missing -join ', ')) 'Yellow' }
    else { Say '  ✅ 关键骨骼齐全（可直接做 Mixamo 重定向）' 'Green' }
}
else { Say '  未找到 humanoid 定义' 'Yellow' }

# ---------------------------------------------------------------- 表情
Say ''
Say '---------------- 表情 ----------------' 'Cyan'
$expressions = @()
if ($isVrm0 -and $g.extensions.VRM.blendShapeMaster) {
    $expressions = $g.extensions.VRM.blendShapeMaster.blendShapeGroups | ForEach-Object { $_.presetName }
}
if ($isVrm1 -and $g.extensions.VRMC_vrm.expressions) {
    $expressions = $g.extensions.VRMC_vrm.expressions.PSObject.Properties.Name
}
if ($expressions) { Say ("  {0} 个：{1}" -f $expressions.Count, ($expressions -join ', ')) }
else { Say '  没有表情数据' 'Yellow' }

# ---------------------------------------------------------------- 网格与材质
Say ''
Say '---------------- 网格与材质 ----------------' 'Cyan'
if ($g.meshes) {
    $primCount = 0; $vertTotal = 0
    foreach ($m in $g.meshes) { foreach ($p in $m.primitives) { $primCount++; if ($null -ne $p.attributes.POSITION) { $vertTotal += [int]$g.accessors[[int]$p.attributes.POSITION].count } } }
    Say ("  网格数        {0}（{1} 个子网格）" -f $g.meshes.Count, $primCount)
    Say ("  顶点总数      约 {0:N0}" -f $vertTotal)
}
if ($g.materials) {
    Say ("  材质数        {0}" -f $g.materials.Count)
    $g.materials | ForEach-Object { Say ("    - " + $(if ($_.name) { $_.name } else { '(未命名)' })) 'DarkGray' }
}
if ($g.textures) {
    Say ("  纹理数        {0}" -f $g.textures.Count)
    $i = 0
    foreach ($img in $g.images) {
        $i++
        $sizeKB = 0
        if ($null -ne $img.bufferView) { $sizeKB = [math]::Round($g.bufferViews[[int]$img.bufferView].byteLength / 1KB) }
        Say ("    {0}. {1,-40} {2,6} KB  [{3}]" -f $i, $(if ($img.name) { $img.name } else { 'image' }), $sizeKB, $img.mimeType) 'DarkGray'
    }
}

# ---------------------------------------------------------------- 头发物理
Say ''
Say '---------------- 头发/裙摆物理 ----------------' 'Cyan'
$spring = $null
if ($isVrm0 -and $g.extensions.VRM.secondaryAnimation) { $spring = $g.extensions.VRM.secondaryAnimation.boneGroups }
if ($isVrm1 -and $g.extensions.VRMC_springBone) { $spring = $g.extensions.VRMC_springBone.springs }
if ($spring) { Say ("  {0} 组弹簧骨骼（导入 UE 后会生成物理资产）" -f $spring.Count) 'Green' }
else { Say '  没有物理数据（头发不会自动摆动）' 'Yellow' }

Say ''
Say '==============================================' 'Cyan'
Say ''

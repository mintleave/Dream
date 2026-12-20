# 12 · 素材研究：SoStylized「Stylized Water」（2026-12-20）

> 用户 2026-12-20 从淘宝购入，放在 `D:\BaiduNetdiskDownload\素材\素材\{5.2,5.3,5.4}\SoStylized.7z`；
> 包内安装说明：解压后把 `SoStylized` 文件夹放进工程的 `Content/`。
>
> **结论先说**：这是**高质量「明亮动画风」水体系统**（5 种预设 + 海洋/河流/瀑布/水下/涟漪/岸边泡沫/焦散/闪光 + Sky Lite），
> **不是破浪/卷唇系统**。我把它临时装进 `L_Beach` 试过：能渲染、颜色会自动变粉紫（很搭），但它的海浪会**淹没我们的近水平沙滩**
> （我们干沙只比水面高 10cm，它的海浪按 5m 位移设计），且 4 个预设的海洋材质在 5.4.4 编译失败。
> **建议现在不替换 R11 的水**；可当参考/备选，或以后单开实验。付费素材 → 本地 `Content/SoStylized/` 已 `.gitignore`，**不进开源仓库**。

---

## 12.1 是什么 / 来源

- 产品：**Stylized Water** by **So Stylized**（UE Marketplace / Fab，2024-07-06 首发；官方现列支持 5.2–5.8）。我们拿到的是 **5.4 版**（另有 5.2 / 5.3 的 7z，内容基本一样）。
- 官方定位：风格化水体——位移波、水下后处理（深度渐变/水线过渡）、spline 河流、海洋延伸（ocean extensions）、
  玩家涟漪粒子、RVT-height masking、瀑布、彩虹、近岸浪（shoreline waves）、海沫、幻想自发光。
  **不含**地形/植被/时间/天气；包里的「Sky Lite」只是 demo 版天空（**没有** time of day / weather，要另购 Stylized Sky）。
- 不依赖 Lumen / Nanite；浪是**材质 WPO 位移**（没有浮力/游泳）。
- 预览（官方商品图，本地存 `_downloads/so_shots/preview_*.jpg|png`）：青绿透亮 + 焦散 + 白沫 + 深涌浪；黄昏/时间变化那张是 Stylized Sky 的效果（不在本包）。

## 12.2 包里有什么（5.4 版，310 文件 / 170.5 MB 解压）

资产统计：`CurveLinearColor` 63、`MaterialInstanceConstant` 60、`Texture2D` 45、`StaticMesh` 45、`Blueprint` 19、`Material` 12、
`MaterialFunction` 12、`InputAction` 12、`World` 8、`NiagaraSystem` 3、`NiagaraEmitter` 2、`MaterialParameterCollection` 2、
`RuntimeVirtualTexture` 2、`LandscapeLayerInfoObject` 4、`UserDefinedEnum` 3、`CurveLinearColorAtlas` 3、`TextureCube` 1、`VolumeTexture` 1 等。

- **水体材质**
  - `M_StylizedWater`（核心；BLEND_Masked；约 **170 标量 + 14 向量 + 20 贴图**）、`M_WaterWaves`、`M_Waterfall`、`M_UnderwaterPPv2`、
    `MF_Waterline`、`MF_RiverLines`、`MI_WaterWaves`。
  - **5 套预设**：`Classic` / `Fantasy` / `Lightweight` / `Pirate` / `Retro`——每套有 `MI_Water_*`、`_Ocean`、`_Ocean_Extension`、
    `_Ocean_Particle`、`_Ocean_Stencil`、`_River`、`_Waterfall`、`_Underwater`、`_Particle`、`_Stencil` 等。
  - 网格：`SM_Ocean270` / `SM_OceanCone` / `SM_OceanSemicircle` / `SM_OceanFullCircle`（半径约 792 m）、
    `SM_WaterPlane_01/02/04/08/16/32`、`SM_WaterRiver01..32`、`SM_UnderwaterHat01..32`、`SM_UnderwaterSurface01..32`；
    瀑布 `SM_Waterfall1..8`、`SM_WaterfallSplit1..3`。
  - 蓝图：`BP_StylizedWater`（暴露：Water Height / Max Wave Height / NodeHeight / Ocean Waves Everywhere / Ripple Particles /
    Underwater Depth / Underwater Post Process / Spawn Ripples? …）、`BP_StylizedRiver`、`E_OceanExtensions`、`E_SubdivLevel`，
    以及每套预设的 `BP_*_Ocean` / `BP_*_Water`。`BP_Fantasy_Ocean` 挂着 `Water Material=MI_Water_Fantasy_Ocean`，
    组件有：ISM 海洋瓦片、`SM_OceanExtension`、`SM_UnderwaterHat`、`SM_UnderwaterSurface`、`PostProcess`、`Bounds`、`ParticleOverlapBox`。
  - 特效：`NS_WaterRipple_v2`（玩家涟漪）、`NS_WaterSplashMist` / `NS_WaterSplashParticles`（瀑布水花）。
  - 贴图：`T_WaterAnime`/`T_WaterAnime2`、`T_Water1..4_D/N`、`T_WaterCaustics`、`T_Waterlines`、`T_WaterFantasy`、
    `T_WaterParticle`、`T_RiverFlowLines`、`T_WaterWavesMask`、噪波/遮罩等。
- **天空（Lite）**：`BP_StylizedSky_Lite`、`M_StylizedClouds_Lite`、`M_StylizedSky_Lite`、天空穹顶×2、`T_SkylightReflection_HDR`；
  27 条 Sky/Cloud 曲线（Classic / Dreamy / Cinematic / Tatooine / Alien / Apocalypse / Toxic × Day/Sunset/…）。**没有**时间/天气系统。
- **其它**：`MPC_GlobalEnvironment`（19 标量 + 4 向量：Current Time、Day Cycle Progress、Day Length 500、Night Length 500、
  Day Start Time、Sun Light Direction/Rotation、Wind、Overcast、Rain、3D Fog…）、`MPC_PlayerInfo`、
  4 个 Landscape Layer Info（Dirt/Grass/Rock/Sand）、`RVT_Landscape` / `RVT_LandscapeHeight`、
  `MF_StylizedThreshold` / `MF_SpriteSheetAnimation` / `MF_Lerp_Five_Float1` / `MF_DebugGrid`、Rainbow 网格、3D 噪波 / 渐变 / 遮罩。
- **8 张地图**：`Demonstration_Water_{Fantasy,Classic,Lightweight,Pirate,Retro}`、`Overview_Water`、
  `Tutorial_Rivers`、`Tutorial_ThresholdRendering`。演示场景是很大的峡谷/瀑布/溪流地貌（CineCamera @ (−9885, 7913, 523)、
  yaw −80.8、pitch −6.2、FOV 80.6）；**Fantasy demo 的 `BP_SetStylizedTime.Time Of Day = NIGHT`**（夜景），
  其余 demo 用 `BP_SetStylizedSunDirection`（Sun Direction = (−0.4, −0.4, −1)）。

## 12.3 核心参数（`M_StylizedWater`，按功能挑重点）

| 组 | 代表参数（默认值取 Fantasy Ocean preset） |
| --- | --- |
| 颜色/吸收 | Absorption Color (1,.27,0)、Scattering Color (.11,.03,.25)、Absorption Color2、Water Scattering .25、Water Absorption .5、Scattering Hue Variance |
| 波 | **Ocean Wave Displace Height 500**、Ocean Wave Speed / Scale / Normal Flatness、Ocean Waves Start Depth / Max Depth、**Ocean Waves Everywhere**、Main Wave Displace Height 80、Wave Speed .3、Waves Scale 9000、Wave Normal Flatness .5 |
| 近岸 / 水线 | Distance to Edge 100、Distance to Edge Variance、**Contact Wave Amount / Contact Waves Speed / Contact Wave (Texture, Mask, Threshold, Opacity, Color…)**、Shallow Damping Depth 300、Shallow Damping .6 |
| 泡沫 | Foam Scale 750、Foam Boost .2、Foam Height Min/Max、Foam Threshold、Foam Opacity、Sea Foam Color、Foam Mask* |
| 焦散 | Caustic Scale 800、Caustic Strength 500、Caustic Depth 250、Caustic Speed/Distortion/Tint |
| 海面纹理 | Texture 1/2 Color、Texture Scale / Distance Close·Far / Boost、Texture Distortion、Textured Roughness / Specular |
| 闪光/自发光 | Crest Glow Color (0,.44,.69)、Crest Glow Bottom/Top/Distance、Emissive Texture / Height / Shore / Sparkle / Player* |
| 水下 | `M_UnderwaterPPv2`：Refraction Strength、Distance Maximum/Falloff、WaterDepthColor、(Deep)、Waterline Width、Sun Glow、3D Fog、Overcast… |
| 河流 | River Lines / River Coordinate Scale/Offset、River Threshold、River Lines 1/2 Texture/Speed/Mask… |

5 套预设主要是**颜色 + 波/泡沫参数**不同：Classic（Scattering .02,.12,.63，偏蓝）、Fantasy（.11,.03,.25 紫，Crest Glow 青）、
Lightweight（.02,.12,.35）、Pirate（.04,.07,.15 深）、Retro（.03,.10,.35，Roughness 1 / 色阶感）。

## 12.4 在我们工程里实测

### A. 导入 & 编译

- 解压 → `_downloads/sostylized_54/SoStylized`（170.5 MB / 310 files）→ 复制到 `DreamBeach/Content/SoStylized/`；
  `.gitignore` 加 `DreamBeach/Content/SoStylized/`（付费素材，不进开源仓库）。**原 zip 仍在 `D:\BaiduNetdiskDownload\素材\`。**
- 资产注册 310 个，全部可 `load_asset`；`MaterialEditingLibrary` 能读参数。
- **4 个海洋 MI 编译失败**（加载时日志 Warning，fallback 默认材质）：
  `Presets/Classic/MI_Water_Classic_Ocean`、`Classic/MI_Water_Classic_Ocean_Extension`、`Lightweight/MI_Water_Lightweight_Ocean`、
  `Retro/MI_Water_Retro_Ocean` → 报错 `Function MF_StylizedThreshold: (Node If) If input A must be of type float.`
  **Fantasy、Pirate 的 Ocean 正常**；其它 River/Waterfall/Underwater MI 未逐一验证。
  （这是素材 5.4 包自身的问题/与 5.4.4 的兼容性，不是我们工程设置；没去修 `MF_StylizedThreshold`。要用就先用 Fantasy / Pirate，或对照 5.2/5.3 包修函数。）

### B. 试装：把 Fantasy Ocean 放进 `L_Beach`（临时，已还原）

做法：备份 `L_Beach.umap`（`_downloads/so_backup/`）→ 删我们的 `Ocean`/`WaterZone`/`ShoreFilm`/`CrestFoamOverlay`/`BreakerWall`
→ `spawn_actor_from_class(BP_Fantasy_Ocean, (0,0,−10))` → save → `-DreamView` 拍（`_downloads/so_shot.ps1`）
→ **`git checkout -- L_Beach.umap` 还原** + `verify_r10.py` 复核通过（BreakerWall/ShoreFilm/CrestFoam 都在）。**仓库无残留。**
截图（本地 `DreamBeach/Saved/Screenshots/WindowsEditor/`）：`so_integ_fantasy_50.png`（250,800,165,−8,−90,90）、
`so_integ_fantasy_follow.png`（250,680,145,−16,−90,90）、`so_integ_fantasy_close.png`（250,650,110,−12,−90,85）。

结果：

- **能渲染**：水体在我们的黄昏光下变成**淡紫 / 粉蓝**，和现有色调意外地搭；远处一圈深紫/蓝带 + 海面细波纹/闪光；近岸有淡淡的白色泡沫带（Contact Waves / Foam）。
- 太阳反射柱**过曝成一条白柱**（它的高光/sparkle 配我们的太阳与曝光太亮）。
- **整片沙滩被淹没**：我们的沙滩剖面是「干沙只比水面高 10cm」（沙 z=0、水面 z=−10，y=0→6000cm 才升 10cm）。
  Fantasy preset 的 `Ocean Wave Displace Height = 500`（5 m 级）、`Max Wave Height = 200` → 水面整体抬过沙面，前景全是水。
  它的 `Shallow Damping Depth=300 / Shallow Damping=.6` 没压住（我们深度 <300cm 的范围一直到离岸 ~100m+）。
  → **直接换不行**；要让 `Ocean Wave Displace Height` / `Ocean Waves Start/Max Depth` / `Shallow Damping` 适配我们 10cm 干舷的小尺度
  （或改地形坡度，那是大改），再谈可用性。
- **没有卷唇 / 破浪**：只有 WPO 位移涌浪 + Contact Wave 岸边泡沫；R10 的「浪壁」它不提供。
- 未验证：RVT 是否必需（材质字符串没见 RVT 引用；但 demo 地图里有 `RuntimeVirtualTextureVolume`×2 + `RVT_Landscape`/`RVT_LandscapeHeight`，
  可能 Ocean Extension 用）；`Underwater` 后处理 / 涟漪粒子也没试。

### C. Demo 地图观感

- Fantasy demo（`Demonstration_Water_Fantasy`）在我们 `-DreamView` 下拍出来是**很暗的夜蓝**（`so_fantasy_cine.png`）——
  因为 `BP_SetStylizedTime.Time Of Day = NIGHT`。改它的 `Time Of Day` 为 SUNSET 保存地图后重拍，视觉没变
  （我们的 GameMode 下时间/MPC 逻辑没按预期生效）；已还原地图。**「青绿白天」的观感以官方预览为准**（本地 `_downloads/so_shots/preview_*.png`）。
- `MPC_GlobalEnvironment` 默认 `Current Time = 0.0`、`Day Length/Night Length = 500`；时间/天气整合需要另购 Stylized Sky。

## 12.5 能/不能帮到我们（对 R11）

| 需求 | SoStylized 能给 | 我们现在 |
| --- | --- | --- |
| 卷唇 / 破浪浪壁 | ❌ 没有（位移涌浪 + contact wave 泡沫） | ✅ R10 ribbon + 卷唇 |
| 水色通透 / 焦散 / 闪光 / 水下 | ✅✅ 很强 | 中（SLW + 自建材质） |
| 岸边泡沫 / 水线过渡 | ✅ Contact Waves + Distance to Edge + Foam | ✅ R9 贴地水膜 + 泡沫团 |
| 浅滩 / 深水色 | ✅（浅青 → 深蓝紫，可调） | ✅（SLW + mask 450） |
| 浪的节奏 / 大小 | 参数化（默认大尺度） | ✅ R10/R11 自己可控 |
| 黄昏淡紫调 | 需调色/预设（在 L_Beach 实测自发变淡紫） | ✅ 已调好 |
| 开源可分发 | ❌ 付费素材，不能进仓库 | ✅ 自建 |

**建议**

1. **R11 按原计划用我们自己的水**（8s、卷唇做软、浪沫接岸、飞沫）——SoStylized 没有卷唇，换它不解决你这次的三条反馈。
2. 把它当**参考 + 备选**：
   - 值得参考/我们自己做的点：**浅水焦散**、海面 **sparkle**、水线泡沫、深浅色渐变、玩家涟漪粒子（踩水）——这些能让「清澈见底」更动画化。
   - 如果以后想要「明亮青绿动画水」的整体风格（要连全场景调色/光照一起改），可以单开一轮 A/B：
     用 Fantasy（或 Pirate）预设，调小 `Ocean Wave Displace Height` / `Ocean Waves Start·Max Depth` / `Shallow Damping` 适配我们的 10cm 干舷；
     把 R10 浪壁叠在上面；先对比再决定。注意 4 个预设编译失败 & 付费不可再分发。
3. **合规**：`DreamBeach/Content/SoStylized/` 已 `.gitignore`（本地 170MB 可留作实验）；开源仓库不带。
   若最终 demo 要用它，开源版只能写「自购后放进 Content」的说明（类似 VRM4U 的获取脚本/说明），或者不用。

## 12.6 复现 / 现场文件

- zip：`D:\BaiduNetdiskDownload\素材\素材\5.4\SoStylized.7z`（另有 5.2 / 5.3）；解压 `_downloads/sostylized_54/SoStylized`；
  安装位置 `DreamBeach/Content/SoStylized/`（gitignore）。
- 研究脚本（`_downloads/`，不入库）：`study_sostylized.py`、`study_sostylized_maps.py`、`study_so_view_probe.py`、`study_so_bp.py`、
  `study_so_props.py`、`study_so_times.py`、`study_so_mpc.py`、`so_set_time.py`、`so_integration_test.py`、`so_shot.ps1`、`so_editor_shot.py`。
- 截图：官方预览 `_downloads/so_shots/preview_*.jpg|png`（+ `preview_sheet.png`）；试装图
  `DreamBeach/Saved/Screenshots/WindowsEditor/so_integ_fantasy_*.png`、`so_fantasy_cine.png`（本地，未入库）。
- 还原：`git checkout -- DreamBeach/Content/Maps/L_Beach.umap`；demo 地图备份 `_downloads/so_backup/Demonstration_Water_Fantasy.umap`
  （已还原，SHA256 与解压原件一致）。
- 外部资料：[Gita Assets 商品页（特性/FAQ/图）](https://gitass.com/?product=3610&lang=en)、
  [UE Marketplace](https://www.unrealengine.com/marketplace/en-US/product/stylized-water)、
  [Fab MEGA PACK](https://www.fab.com/listings/f8b6394b-ce09-46b3-94f6-212d95804fff)。（预览图仅本地参考，不入库。）

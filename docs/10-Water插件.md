# 10 · Water 插件调查与现状（2026-12-15）

> 目标：用 UE 官方 **Water + WaterExtras** 插件做「清澈见底、浪从海面滚向岸边、不要太密」的海。
> 结论先说：**插件水体已经能渲染出来**（之前完全看不见的根因找到了），
> 但当前「无 Landscape」的简化方案效果不达标，已把可玩的基线**回退到自建 Sea**；
> 插件资产、材质实例、脚本和自动截图工具都留在仓库里，下一步继续。
>
> **第二轮进展（见第 7 节）**：冰凌状伪影的根因已锁定——
> 水体材质在 `UseWaterInfoTexture=True` 时采样了无效的 WaterInfo（无 Landscape），
> 关掉后水面干净但失去深度色/特色；同时发现之前材质参数没生效是因为 `save_asset` 默认只存脏包。
> 下一步仍是 **Landscape 让 WaterInfo 变有效**。
>
> **第三轮进展（见第 8 节，已解决）**：冰凌伪影的**真正直接原因**是 `WaterBodyOcean` 的 spline
> 定义的是「海洋中间的岛洞」，默认 ±100 m 的洞正好盖住岸边浅水 → 近岸 WaterInfo 里没有水面数据；
> 把洞挪到干沙滩后伪影消失。同时用 C++ 工具建了 2016 m × 2016 m 的 `BeachLandscape`（沙滩+海床），
> WaterInfo 有了真实地形；再靠降低材质 `Scattering` 做出「清澈见底」。**L_Beach 现在已经是
> 插件水 + Landscape 的新基线**（自建 Sea 已删除，可用 `water47_restore_custom.py` 回退）。
>
> **第四轮进展（见第 9 节）**：按反馈把远处水面从「深蓝/靛蓝」调成**淡紫色**。
> 排查发现远水的深色带由 `target_wave_mask_depth`（WaveDepthFalloff）控制，它同时决定浪的衰减与
> 「深水色/不透明度」出现的深度——于是 mask 250 → 900，并把 Gerstner 振幅/波长加大来补偿浪的观感；
> 近岸仍是通透青绿 + 见沙底。新图 16–21；参数已写进 `water44_landscape.py`。
>
> **第五轮进展（见第 10 节）**：① 岸线自然化——C++ 建地形工具加了 `ShoreBend*` 参数，
> 水线从直线变成 `y = 180·sin(2πx/70m+0.6) + 55·sin(2πx/19m+1.1)` 的弧线（±2.35 m）；
> ② 岸线白沫带——内置 `Enable Ocean Foam` 实测只出「浪尖白沫」且染白浅水（已放弃，A/B 见 10.2），
> 改为**自建** `M_ShoreFoam` + `T_FoamMask` + `ShoreFoam` 平面（Unlit/Translucent，世界坐标 UV + swash 进退）；
> ③ 太阳高光带——`Water Specular 0.225→0.65`、`Water Fresnel Specular 0.225→0.55`、`Water Roughness 0.02→0.06`。
> 新图 22–29；`water44_landscape.py` 末尾会自动调用 `water50_shorefoam.py`，一条命令可复现。
>
> **第六轮进展（见第 11 节）**：用户反馈白沫「很生硬、像贴图、不够立体」。
> 白沫材质重做：改用插件自带的泡沫图 `T_WaterFlow_01_Foam_Tiled`（引用不拷贝）+ 我们的遮罩挖孔；
> 透明度从硬溶解改成「厚度」公式 + 半透明水膜；Unlit 假光照（朝太阳方向的高度梯度浮雕 + 高光加成）→
> 有明暗/旋涡/软边，不再是白色剪纸。也试了 Default Lit + 法线（半透明光照偏灰，弃）与「内置浪尖白沫 + 弧形岸线」组合（略奶白，弃）。
> 新图 30–35；`water50_shorefoam.py` 顶部参数已换。
>
> **阅读提示**：本文是**按时间顺序的完整调查日志**（保留了当时被推翻的误判，便于后来者理解过程）。
> 想直接看可复用的结论 → [11-踩坑与经验手册](11-踩坑与经验手册.md) 第 2 节；
> 想按图核对证据 → [reports/water-plugin/README.md](reports/water-plugin/README.md)（01–60 逐图索引）。

---

## 1. 关键发现：为什么之前「完全看不到插件水体」

`WaterZone` / `WaterBodyOcean` 之前放在 `(0, -80000, -20)`、`zone_extent=(100000, 100000)`：

- `zone_extent` 是**全长**，不是半径：Zone 覆盖 `y ∈ [-130000, -30000]`；
- `ocean_extents` 与 zone 同步后，Ocean 实际也只覆盖 `y ∈ [-130000, -30000]`，
  也就是**离岸 300 m 才开始有插件水**；
- 相机/出生点在 `y ≈ +3800`（离水线约 38 m），所以看到的海全是自建 `Sea`（z=-25）；
- 插件 Ocean 只在 300 m 外、地平线附近形成几像素宽的细带，几乎无法察觉；
- 且远处的远海网格被 `FarMeshHeight = SurfaceBaseHeight - MaxWaveHeight` 压到自建 Sea 之下，
  于是「Play 里完全看不到插件水」。

**修正**：`WaterZone` 与 `WaterBodyOcean` 放到 `(0, 0, -10)`、`zone_extent = ocean_extents = (200000, 200000)`
（±1000 m，覆盖岸边和相机），插件水面立刻在 Play 里出现。

同时确认：

- 水体由 `AWaterZone` 的 `UWaterMeshComponent` 绘制；
  `UWaterSubsystem::Tick → AWaterZone::Update → WaterMesh->Update → RebuildWaterMesh`。
- 相关 cvar 默认都开：`r.Water.Enabled=1`、`r.Water.WaterMesh.Enabled=1`、`r.Water.WaterMesh.EnableRendering=1`。
- **SceneCapture2D 拍不到插件水面**：`o_eye/o4_eye` 等 SceneCapture 截图看不到水，不代表 Play 不行；
  验证画面必须用 Play（见第 4 节自动截图）。
- `AWaterZone::BeginPlay` 会 `MarkForRebuild(All)`；`UWaterBodyComponent::OnRegister/OnPostActorCreated`
  负责把 Ocean 注册进 Zone；日志 `LogWater Verbose` 可确认（`MarkForRebuild ... triggered by WaterBodyOcean_0`）。
- **没有 Landscape 也能渲染**：`UpdateWaterInfoTexture` 会走 fallback
  （`GroundZMin = WaterZMin - r.Water.FallbackDepth`，默认 3000 cm），
  但 WaterInfo 里的地形/水深不反映沙地 → 岸边泡沫、浅水衰减、透明度过渡都不会跟沙滩走。
- Zone 的 `WaterInfoTexture` 默认 512×512，覆盖 2 km 时约 4 m/像素；改 `RenderTargetResolution` 可提高。

## 2. 当前插件水的样子与问题

在 `(0,0,-10)` + 2 km zone + 海床（`Seabed`：沙地材质平面，从岸边 z=-40 斜到 400 m 外 z=-450）
+ 轻浪（`GerstnerWaterWaves`/`GerstnerWaterWaveGeneratorSimple`，6 个波、振幅 1.5–12 cm、
波长 180–900 cm、`wind_angle_deg=90` 朝岸）+ `MI_Ocean_Beach` 后：

- 近岸：水几乎完全透明，能直接看到海床沙地 —— **「清澈」有了，但读不出是水**：
  没有可见的反射/高光/浪纹，整片看起来像沙滩一直延伸到远处。
- 中远距离：在「浅水 → 深水」过渡处出现一条几十像素高的**破碎冰凌状伪影带**
  （白色/青色竖条纹、深蓝缝隙），非常显眼；
- 更远处：水面呈均匀浅紫（反射天空），尚可。

已排除/无效的方向（都做了对照截图）：

| 尝试 | 结果 |
| --- | --- |
| 关远海网格（`far_distance_material=None`） | 无变化，伪影仍在 |
| 换默认 `Water_Material_Ocean` / `Water_Material_Lake` / 新建 `MI_Ocean_Beach` | 伪影都在；`InvisibleWater` 才消失 → 确认是水体材质画出来的 |
| 关 `Enable Ocean Foam`、`UseWaterInfoTexture=False`、`UseFixedWaterDepth=True`、`Water Opacity Mask Offset=-5000`、`Depth for Min Refraction=200`、改吸收/散射 | 画面基本无变化 |
| 自定义轻浪 vs 默认 `GerstnerWaves_Ocean`（叠加振幅可达数米） | 伪影都在；默认浪更大更乱 |
| 开 SSR（`r.ReflectionMethod=2`） | 无实质改善（已回退为 0） |
| 开 `r.GenerateMeshDistanceFields=True` | 伪影带略收窄，但仍在（已回退为 False） |
| 隐藏海床 / 保留海床 | 伪影始终在，位置随水深/透明度过渡移动 |

**推测**：伪影与「无 Landscape / WaterInfo 无效」或插件 SLW 在当前项目基线
（关闭 Lumen/SSR/Mesh Distance Fields、TSR、CSM）下的兼容性有关；
材质参数层面已基本排完，继续盲调收益很低。

> 注意：`MEL.set_material_instance_*` 返回值是 `False`（别被误导），但读回是生效的；
> 必须 `save_asset` 后再 `load_asset` 校验，之前有一次修改没落盘（`UseWaterInfoTexture` 等）。
> 另外测试对比时**删掉自建 Sea** 比 `set_actor_hidden_in_game` 可靠。

## 3. 现在的场景 / 资产状态

- `L_Beach`：**已恢复自建 `Sea`**（Plane，scale 60000，位置 `(0,-300000,-25)`，`M_Sea_Gradient`），
  即之前用户接受的版本；`Ocean` / `WaterZone` / `Seabed` 已删除。
- 保留的插件相关资产：
  - `/Game/Environment/Water/MI_Ocean_Beach`（父 `/Water/Materials/WaterSurface/Water_Material_Ocean`），
    当前覆盖：`Enable Ocean Foam=False`、`Water Roughness=0.05`、`Water Specular=0.35`、
    `UseWaterInfoTexture=False`、`Water Opacity Mask Offset=-5000`、`Depth for Min Refraction=200`、
    `Absorption=(16,90,120,8)`、`Scattering=(0.55,1.15,1.35,0.6)`。
  - 轻浪参数保存在 map 里的 `WaterBodyOcean_0.BeachWaves`（重建 Ocean 后需重设，见 `scripts/ue/water20_setup.py`、`water21_beach_water.py`）。
- 配置：`DefaultEngine.ini` 保留 `WaterBodyCollision` 碰撞描述文件（必须，否则加载报错）；
  `r.ReflectionMethod=0`、`r.GenerateMeshDistanceFields=False` 保持基线未动。
- 探索脚本：`scripts/ue/water11_*.py` ~ `water35_*.py`（按编号即调查顺序，可回看具体参数与对照实验）。

## 4. 自动截图工具（后续调画面必备）

新增两项（已入库）：

- `ADreamBeachGameMode`（`DreamBeachGameMode.cpp`）读取命令行：
  - `-DreamView=x,y,z,pitch,yaw[,fov]`：生成一个固定机位 `ACameraActor` 并 `SetViewTarget`，避免鼠标转镜头导致构图不一致；
  - `-DreamShot=<延迟秒:文件名>`：延迟后 `FScreenshotRequest::RequestScreenshot` 截图并退出。
  - 两个开关都不带时游戏行为完全不变（纯开发用）。
- `scripts/Shot-Play.ps1`：一键「`-game` 启动 → 固定机位 → 截图 → 退出」：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 `
  -View "250,4150,150,-4,-90,90" -Name "play_eye" -Delay 8
# 输出：DreamBeach\Saved\Screenshots\WindowsEditor\play_eye.png
```

常用机位：
- 玩家视角：`250,4150,150,-4,-90,90`
- 海滩全景：`0,7000,600,-8,-90,75`
- 贴水低机位：`0,1000,300,-8,-90,85`

踩坑记录：
- `GameMode::BeginPlay` 时 PlayerController 还没创建 → 延时 0.6 s 再设机位；
- `FParse::Value` 遇到逗号会截断，`-DreamView` 用手写解析到空格为止；
- `FScreenshotRequest` 的默认目录取自 `FPaths::ScreenShotDir()`，`-game` 下是 `Saved/Screenshots/WindowsEditor/`；
- `-ExecCmds` 带空格的参数会被拆词，别用它传 cvar，直接改 `DefaultEngine.ini` 做实验。

## 5. 下一步（继续 A 方案）

1. **给沙滩加 Landscape**（Water 插件正式工作流依赖它）：WaterInfo 才能反映地形/水深，
   浅水透明度、岸边泡沫、浪衰减才会跟着沙滩走；可先参考插件示例关卡
   `/Water/FluidSimulation/Fluidsim_Terrain`（WaterZone + WaterBodyLake + Landscape）。
2. 之后再评估伪影是否来自「无 Landscape / WaterInfo 无效」。若仍存在，再对比示例关卡的
   `WaterZone`（`RenderTargetResolution`、`WaterInfo` 设置）与材质实例。
3. 视觉目标（调材质/浪/灯光）：
   - 近岸：浅青绿、半透明见沙、细小浪线朝岸（波纹不要太密）；
   - 中远：蓝紫渐变 + 太阳高光带，和黄昏紫色天空协调；
   - 无泡沫碎片、无冰凌状伪影。
4. 可选：`WaterBodyLake` + 样条线替代 Ocean（示例关卡路线），或先做 Water 插件的角色入水
   （FluidSim：`BP_FluidSim_01` + 骨骼 sockets + `FluidForceDynamicSettings`，教程第 4 节）。
5. 若 Landscape 路线成本过高、或插件效果始终达不到二次元清澈感：回退到自建海方案继续打磨
   （已有的法线贴图/渐变材质都在仓库里，可做「近岸假清澈」）。

## 6. 参考源码位置

- `Engine/Plugins/Experimental/Water/Source/Runtime/Private/WaterZoneActor.cpp`：Zone 重建、WaterInfo、`UpdateWaterInfoTexture`（fallback depth 在 560–568 行附近）
- `.../WaterMeshComponent.cpp`：`GetExtentInTiles`（211）、`RebuildWaterMesh`（253）、`Update`（813）
- `.../WaterBodyComponent.cpp`：`UpdateWaterZones`（383）、`OnRegister`（808）、`UpdateAll`（~1440）
- `.../WaterBodyOceanComponent.cpp`：`FillWaterZoneWithOcean`（100）、`OnPostActorCreated`（500）
- `.../GerstnerWaterWaves.cpp`：`RecomputeWaves`（199）、`GenerateGerstnerWaves_Implementation`（232）
- `.../WaterInfoRendering.cpp`、`WaterViewExtension.cpp`

---

## 7. 第二轮：伪影根因锁定 + 材质调参的坑（2026-12-15 深夜）

### 7.1 冰凌状伪影 = `UseWaterInfoTexture=True` 采样了无效的 WaterInfo

做了严格的 A/B 对照（材质参数确认真正落盘后）：

| 配置 | 结果 |
| --- | --- |
| `UseWaterInfoTexture=True`（默认）+ 无 Landscape | 浅水→深水过渡处出现**冰凌状伪影带**（白/青竖条 + 深蓝缝隙），即之前反复看到的「冰崖」 |
| `UseWaterInfoTexture=False` | **伪影完全消失**，水面干净通透，沙底可见；但只剩很淡的反射/雾感，**没有深度色、浪纹也不明显** |

其他变量（波浪开关、固定水深、泡沫、吸收散射、SSR、距离场、海床长度）都**不是**伪影的决定因素：
伪影带的位置永远跟着「水变深/变不透明」的过渡走（改海床长度，伪影带跟着海床边缘移動）。

对比图（`docs/reports/water-plugin/`）：
- `01-waterinfo-on-artifact.png`：WaterInfo 开 → 冰凌伪影
- `02-waterinfo-off-clean.png` / `03-waterinfo-off-wide.png`：WaterInfo 关 → 干净但发空

**结论**：Water 插件这套材质的「深度色/浅水过渡/岸边表现」都依赖 **WaterInfoTexture**；
没有 Landscape 时 `UpdateWaterInfoTexture` 走 fallback（`GroundZMin = WaterZMin - 3000`，
日志确认 `groundZMin=-5010`，RT 内容基本是均匀常量），材质按它算深度 → 在真水深过渡处对不上 → 炸成冰凌。
**给沙滩加 Landscape（让 WaterInfo 反映真实地形/水深）是继续 A 方案的前提。**

> ⚠️ **第三轮修正（见第 8 节）**：上面「无 Landscape → WaterInfo 无效 → 冰凌」只是链条的一半。
> 加上 Landscape 后冰凌**仍在**；继续查 WaterInfo 数值才发现真正直接原因是 **Ocean spline 默认 ±100 m
> 的「岛洞」盖住了岸边**，WaterInfo 近岸根本没有水面数据（B=0 → 材质解出 `waterZ = groundZ - 256`）。
> 把 spline 洞挪到干沙滩后冰凌立刻消失。Landscape 仍然必需——它让沙底可见、水深/浅水过渡真实，
> 否则整片沙滩会被当成 5 m 深海淹没（A/B 见第 8.1 节）。

### 7.2 重要坑：`EditorAssetLibrary.save_asset` 默认只存「脏」包 → 材质参数白改

- `MEL.set_material_instance_*` 改完，**同一进程里读回是生效的**、`save_asset(path)` 也返回 True，
  但**默认 `only_if_is_dirty=True`，包没被标脏就不会写盘**——下次启动读到的还是旧值；
- 正确写法：`mic.modify()` + `unreal.EditorAssetLibrary.save_asset(path, False)`；
- **必须另起一个编辑器进程读回验证**（同进程 `load_asset` 拿到的是缓存对象，验证无效）。
- 之前整整一轮「材质/浪/固定水深/WaterInfo 都没变化」的实验全部因此失效（只有最早创建资产时写入的
  `Enable Ocean Foam=False / Water Roughness=0.05 / Water Specular=0.35` 生效了）。

顺带确认：`Water_Material_Ocean` 继承链是 `MI_Ocean_Beach → Water_Material_Ocean → Water_Material_Inst → Water_Material`，
运行时水体绘制用的 MID `WaterMID_x` 的 parent 确实是 `MI_Ocean_Beach`，参数能传到；
`MEL.get_material_instance_*` 返回值是 False 不代表失败，读回为准。

### 7.3 新增运行时调试：`-DreamWaterDump`

`Shot-Play.ps1 -WaterDump`（或给游戏加 `-DreamWaterDump`）会在截图前约 1 秒：
- 打印 `AWaterZone`：`WaterZoneIndex`、`center/extent`、`groundZMin`、`WaterHeightExtents`、`WaterInfoTexture`；
- 把 `WaterInfoTexture` 导出成 `Saved/WaterDump/waterinfo.png`
  （实测 1024×1024；无 Landscape 时内容基本均匀，说明没有真实地形深度）；
- 打印 `UWaterMeshComponent::GetUsedMaterialsSet()`（确认实际绘制用的材质/父材质）；
- 打印水体 MID 的关键参数（`WaterBodyIndex/WaterZoneIndex/Roughness/Specular/FixedWaterDepth/Absorption/Scattering`），
  用来验证材质参数是否真的传到了渲染端。

`DreamBeach.Build.cs` 因此加了 `"Water"` 依赖（运行时模块可直接读 Water 插件状态）。

### 7.4 当前状态（第二轮结束）

- `L_Beach`：**仍为自建 `Sea` 基线**（`Ocean`/`WaterZone`/`Seabed` 已移除），Play 效果与之前一致；
- `/Game/Environment/Water/MI_Ocean_Beach`：已重置为「默认值 + `UseWaterInfoTexture=False` + `Enable Ocean Foam=False`」
  的干净基线（用 `save_asset(path, False)` 确认落盘）；
- 探索脚本：`water40_setup_test.py`（重建插件水场景+轻浪+海床）、`water41_seabed.py`（海床长度）、
  `water43_mic.py`（按 `DREAM_MIC="sw:Name=0;sc:Name=1.5;vec:Name=r,g,b,a"` 改材质并落盘校验）；
- 场景重建步骤（下一轮继续时用）：
  1. `DREAM_TEST=waves_on DREAM_SEABED=long` 跑 `water40_setup_test.py` + `water41_seabed.py`（或手动）
  2. `Shot-Play.ps1 -View "0,7000,600,-8,-90,75" -Name "xxx" -Delay 10 -WaterDump` 对比
  3. 要回退：`water35_restore_custom.py`

### 7.5 下一步

1. **加 Landscape**：让 `UpdateWaterInfoTexture` 收集到真正的 ground（目前只能收集 `ALandscapeProxy` 的
   `ULandscapeComponent`），WaterInfo 的深度/高度才有意义。难点：Python 没有 Landscape 创建 API
   （编辑器「New Landscape」是 EdMode 的 UI 流程）；可选路线：
   - 在编辑器里手工建一块平地 Landscape（Landscape 模式 → New → 填平 → Import heightmap 或 Flat），
     然后把沙地材质/海床逻辑迁到 Landscape 上；
   - 或写编辑器 C++ 工具做 Landscape 导入（`ALandscape` 导入流程/`FLandscapeImportHelper`），下轮评估；
   - 或者把沙地材质赋给 Landscape，海床用 Landscape 的地形起伏（岸线自然化）。
2. Landscape 到位后重测 `UseWaterInfoTexture=True`：伪影应消失，再调
   Absorption/Scattering（浅水青绿→远处蓝紫）、泡沫、浪高/波长（朝岸、别太密）、太阳高光带。
3. 若 Landscape 路线成本过高：退回自建海做「假清澈」（近岸浅青渐变 + 透沙），
   插件材质则用 `UseWaterInfoTexture=False` 的干净水面做反射/高光层叠加——两条路都可行，按效果择优。

---

## 8. 第三轮：Landscape + Ocean spline 的「岛洞」= 冰凌真凶；水面调清

> 结果：冰凌伪影消失；`L_Beach` 换成 **BeachLandscape（沙滩+海床）+ 插件 Ocean** 的新基线；
> 水面做到「近岸清澈见底（能看见沙底纹理）、浪从海面往岸边滚、远处蓝紫」。
> 对比图在 `docs/reports/water-plugin/` 的 09–15。

### 8.1 真正根因：`WaterBodyOcean` 的 spline 定义的是「海洋中间的岛洞」

给沙滩加上 Landscape 后，`UseWaterInfoTexture=True` 的冰凌带**还在**——说明「无 Landscape」不是直接原因。
于是给 `-DreamWaterDump` 加了**数值采样**（`ReadFloat16Pixels` 读回 WaterInfo RT，把
R,G=速度编码 / B=归一化水面 Z / A=归一化地面 Z 反解成世界 Z），结果一目了然：

| 采样点（x=0） | 反解 groundZ | 反解 waterZ | 说明 |
| --- | --- | --- | --- |
| y = -900 m … -30 m | 与剖面一致（-593 … -436） | -10（正常） | 正常水面：R=G=0.5, B=0.5 |
| y = -10 m … +30 m（岸边浅水/沙滩） | 与剖面一致（-274 … 0） | **-530 … -256（离谱）** | R=G=0, **B=0** → 该处根本没有水面数据 |
| x = ±50 m, y = -5 m | -162 | -10（正常） | 说明洞在 **x∈[-100,100]** 范围内 |

同时 dump 出 `spline pts=4: (10000,-10000,-10) (10000,10000,-10) (-10000,10000,-10) (-10000,-10000,-10)`
——**Ocean 的 spline 是 ±100 m 的方块**。查 `UWaterBodyOceanComponent::GenerateWaterBodyMesh`：
spline 多边形被当作 **island（海洋网格中间挖掉的洞）**，所以 `|x|<100 m、y∈[-100,100] m` 这块
**根本没有 Ocean 网格**；WaterInfo 的 Color/Depth pass 只画 WaterBody 的 info mesh → 近岸 B=0；
merge shader 对 `B<=0` 的像素走 `DecodeWaterInfoZHeight` 的 `WaterZ = GroundZ - 256`，
材质拿到远低于海底的「水面高度」→ 深水色/泡沫/折射全乱 → 冰凌状伪影。改海床长度时洞的边界没变，
所以之前观察到的「伪影位置随水深过渡移动」其实是它跟着「洞边界 + 岸线」走。

**修法**：把 spline 4 个点挪到干沙滩下面（`y=100..120 m`，那里本来就没可见水面）：
```python
spline = ocean.get_water_spline()
spline.set_location_at_spline_point(i, unreal.Vector(±10000, 10000..12000, -10), WORLD, True)
comp.on_water_body_changed(True, False, True)   # 重建 WaterInfoMesh（否则读到的还是旧洞位置）
```
冰凌立刻消失。

**A/B 对照（spline 已修好）**：
- 有 Landscape + `UseWaterInfoTexture=True`：干净、深度色正确（`09`~`13`）；
- **删掉 Landscape**（`water45_nolandscape.py`）：**没有冰凌**，但整片沙滩被当成 5 m 深海淹没
  （WaterInfo fallback `groundZMin=-5010`、depth=5000 cm → 水面全不透明，看不见沙底，`14-ab-nolandscape-flooded.png`）。
- 所以两件事各自的作用要分清：**spline 洞 = 冰凌；Landscape = 沙底/水深/透明度真实**。两者都需要。

### 8.2 Landscape：C++ 工具 `UDreamLandscapeBuilder::CreateLandscapeFromYProfile`

Python 没有创建 Landscape 的 API（编辑器「New Landscape」是 EdMode 的 UI 流程），
而 `ALandscapeProxy::Import`（`Runtime/Landscape`，和编辑器 New Landscape 走同一条路径）
本身是公开的 C++ API。于是在游戏模块加了一个 BlueprintCallable 工具，Python 直接调：

- `Source/DreamBeach/DreamLandscapeBuilder.h/.cpp`；`DreamBeach.Build.cs` 加 `"Landscape"` 依赖。
- 输入一条**一维 Y 剖面**（每个顶点世界高度 cm，X 方向等高）；内部 `SpawnActor<ALandscape>` +
  `Import(..., 0, 0, SizeX-1, SizeY-1, SectionsPerComponent, QuadsPerSection, ...)`。
- `water44_landscape.py` 里建 **32×32 组件 × 63 quads/组件、XY=100 cm/顶点、Z=100**
  → 2016 m × 2016 m，中心 `(0,-200m)`：
  - y=+808 m 沙滩 z=0（道具/出生点都在 z≈0 的平地）；
  - y=0 水线 z=-10（与 Ocean 水位一致）；
  - y=-1208 m 海床 z=-620（水深 0→6 m 渐变；`CTRL` 表在脚本里，改它就能调岸线坡度）。
- `L_Beach.umap` 体积几乎没涨（115 KB）：高度场是 1D 等高的，压缩后很小。
- 原来场景里的 `Sea`、`Seabed`、`Ground_Sand` 全部删掉：**Landscape 就是沙滩+海床**；
  道具/角色碰撞都直接落在 Landscape 上（已验证角色正常站在沙滩上、影子和原来一致）。
- `M_Sand_Final` 改成**世界坐标 UV**：`WorldPosition → ComponentMask(RG) → ×(1/363.6)`，
  与原来平面 `tiling 110 / 400 m` 等价（3.64 m 一个贴图周期）；基色（0.97,0.92,0.88、权重 88%）、
  法线 20%（与 `sand2_clean.py` 一致）、粗糙度 0.93、高光 0.10 全部沿用。
  这样同一份材质平地/平面都能用，`water47_restore_custom.py` 回退时平面也正常。
- 新增脚本：`water44_landscape.py`（重建整套水+地形）、`water45_nolandscape.py`（A/B 删 Landscape）、
  `water46_tune.py`（改 MIC / 浪 / 衰减，支持 `DREAM_MIC2`/`DREAM_WAVES`/`DREAM_MASK_DEPTH`）、
  `water47_restore_custom.py`（回退到自建海基线）；以及 `scripts/ue/Run-EditorScript.ps1`
  （启动编辑器跑 `-ExecutePythonScript`、轮询 done 文件、结束后杀编辑器并打印 `[Wxx]` 日志）。

### 8.3 调参：为什么之前水「不透明、不透底」——关键是 Scattering

- 材质是 `MSM_SingleLayerWater`（`Water_Material` → `WaterAttributes` 层 → SingleLayerWater 输出）。
  真正控制「浑浊度/透不透」的是 **`Scattering`**，`Absorption` 更多决定深水色调：
  - 默认 `Scattering=(1,1,1,0.5)`：水深 30 cm 就完全不透明（俯视只看到蓝，看不到沙底）；
  - 只把 `Absorption` 降到 (2,25,60) 几乎没变化；
  - 把 `Scattering` 降到 0（`15-ab-scattering-zero-water-clear.png`）：**从水面上方俯视立刻清澈见底**，
    沙纹 + 浪面高光都在；
  - 最终取 `Scattering=(0.02,0.035,0.055,0.5)`（留一点蓝色散射/体色），`Absorption` 保持默认 (10,150,350,8)；
    `Water Opacity Mask Offset` 调 -24 / -100 看不出可见差别（保持默认）。
  - 说明：`Scattering` 和 `Absorption` 在材质里不是直接当 SingleLayerWater 系数用的（数值量级被材质重新映射过），
    上面的数值是**实测**结论，不是公式推出来的。
- **浪往岸边滚**：`Ocean` 的 `target_wave_mask_depth` 默认 2000 cm，材质里
  `ComputeWaveDepthAttenuationFactorNew = 1 - exp(-depth / (mask/2))` → 2 m 以浅的浪几乎被衰减光；
  降到 **250** 后浪能进到浅水。Gerstner 参数（`GerstnerWaterWaveGeneratorSimple`）：
  5 个波、波长 320–1500 cm、振幅 6–24 cm、`seed=7`、`randomness=0.5`、`wind_angle_deg=90`（朝岸）、
  `direction_angular_spread_deg=20`、`small/large_wave_steepness=0.25/0.2`。
- `Enable Ocean Foam=True` + 默认泡沫参数：截图里没看出明显泡沫（已关，列为待办）；
  泡沫参数（`Foam Distance`、`FoamContrast`、`Front Foam Scale`、`Foam Boost`、`Foam Opacity`…）还没调。

**最终效果图**（1366×768；`Shot-Play.ps1` 固定机位；第三轮版本，远水偏蓝，第四轮已调淡——见第 9 节）：
- `09-landscape-sea-player.png`：玩家视角 `250,4150,150,-4,-90,90`
- `10-landscape-sea-eye.png`：岸边平视 `250,1500,165,-3,-90,85`
- `11-landscape-sea-close.png`：贴近水线 `250,650,110,-12,-90,85`
- `12-landscape-sea-wide.png`：高机位全景 `0,7000,600,-8,-90,75`
- `13-landscape-sea-lookdown-clear.png`：水面上方俯视（**清澈见底**，能看见沙底纹理）`250,-1000,250,-30,-90,80`

### 8.4 当前状态（第三轮结束）

- `L_Beach`：`BeachLandscape` + `Ocean`/`WaterZone`（(0,0,-10)，zone 2000 m，WaterInfo RT 2048²）
  + 原有道具/角色/光照/雾；自建 `Sea`/`Ground_Sand`/`Seabed` 已删除。
- `/Game/Environment/Water/MI_Ocean_Beach`：**未改动**（仍是「默认 + WaterInfo 关 + 泡沫关」干净基线）；
  新资产 **`MI_Ocean_Beach_Landscape`**：WaterInfo 开、Waves 开、Foam 关、Scattering=(0.02,0.035,0.055)、
  Absorption 默认、其余默认。
- `M_Sand_Final`：世界坐标 UV（材质外观与之前一致）。
- 复现：
  ```
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water44_landscape.py -DoneFile _downloads\p93_done.txt
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -View "250,4150,150,-4,-90,90" -Name "check" -Delay 12
  ```
- 回退到第三轮之前的自建海：`Run-EditorScript.ps1 -Script scripts\ue\water47_restore_custom.py -DoneFile _downloads\p96_done.txt`
  （或 `git checkout` 地图/材质/删掉 Landscape 相关资产与源码依赖）。
- 调试：`-DreamWaterDump` 现在会：打印 Zone 中心/范围/groundZMin/height extents、RT 尺寸、导出 RT PNG、
  **逐点打印 WaterInfo 反解出来的 groundZ/waterZ/depth**、打印 Ocean spline 点、各 PrimitiveComponent 的包围盒、
  WaterMesh 实际材质、MID 关键参数。

### 8.5 下一步

1. **泡沫/岸线**：开 `Enable Ocean Foam` 调泡沫参数（或 `BeachFoam` 层），做浪拍岸的白色泡沫线；
   也可以给 Landscape 加 `WaterBrush` / 岸线湿沙变深。
2. **太阳高光带**：调 `Water Roughness/Specular`、`Water Fresnel Specular/Roughness`、`Water Distant Normal*`，
   让夕阳在水面拉出更明显的高光路径（参考之前自建海的 M6 金色反光带）。
3. **岸线自然化**：目前剖面 X 方向等高（直岸线）；可以给 C++ 工具加 X 方向起伏/弯曲岸线
   （或 2D 高度场 + 噪声），浪拍岸会更自然。
4. **浅水区宽度/沙底色调**：改 `water44_landscape.py` 的 `CTRL` 剖面（岸坡更缓 → 浅水通透带更宽）
   或微调 `Absorption`（(5,75,175) 之类，让近岸沙底更接近原色）。
5. **性能**：2 km² / 32×32 组件、WaterInfo 2048² 每次重建；5070 目前无压力，发布前可评估减配。
6. 场景一致性：道具/角色/交互落点还在 `z=0` 平地；若再改剖面要一起挪。

---

## 9. 第四轮：远水调成「淡紫色」——`WaveDepthFalloff` 是隐藏总开关

> 用户反馈（角色站在水边的截图）：「远处的颜色有点怪，有点太浓了，我喜欢淡紫色」。
> 结果：远水从「深蓝 + 暗靛蓝浪带」变成**淡紫/长春花蓝**（和天空/雾的紫粉统一），近岸仍是通透青绿 + 见沙底，
> 浪保留（加大振幅补偿）。新图 **16–21**；参数已写进 `water44_landscape.py`。

### 9.1 排查：这些参数**都不是**远水深色带的原因

固定机位 `250,-150,170,-8,-90,90`（水面上方 1.7m 低机位，和用户截图构图接近）逐项 A/B：

| 改动 | 结果 |
| --- | --- |
| `Absorption` 调成淡紫 (140,100,200) | 近岸也变粉紫（青绿没了）；远水暗带**还是暗**（只是偏紫） |
| `Scattering` 加大到 (0.05~0.08, 0.03~0.055, 0.09~0.13) | 远水略偏紫，暗带不变 |
| `Water Fresnel Specular=0` / `Water Specular=0` | 暗带仍在 |
| 关掉远海裙边（`FarDistanceMeshExtent=0`） | 没变化（远海裙边只在 ±1000 m 外，屏幕上是 1px 线） |
| 改 `Water Albedo`、两层法线强度设 0、`Water Opacity Mask Offset=-300` | 都没用（法线设 0 只让近处变光滑） |
| `SkyLight.lower_hemisphere_is_black=False` | 没变化 |
| Gerstner 振幅改 0.5~2cm / steepness 改 0.06 | 暗带形状都不变 |
| **`Enable Waves=False`** | **暗带消失**，远水变淡紫（但大浪没了） |
| **`target_wave_mask_depth=5000`** | **暗带消失**，全程淡色（浪被衰减得几乎看不见） |
| **`target_wave_mask_depth` 800 / 900 / 1200** | 暗带明显变淡、远水淡紫；800~1200 差别不大 |

**结论**：远水那条深色带来自 **`WaveDepthFalloff`（`target_wave_mask_depth`）**。
从实验看，这个衰减系数不只是乘在浪高/法线上，还控制水体「深水色/不透明度」出现的深度
（材质函数 `WaveDepthFalloff` 会改材质属性，具体公式没逐行读；行为是实测的）：

- `mask = 250`（第三轮）：`1-exp(-depth/(mask/2))` 在水深 1m 处 ≈0.55、2m 处 ≈0.80、5m 处 ≈0.98
  → 30~100m 就进入「深水色」→ 一条深蓝带（用户觉得太浓）；
- `mask = 5000`：整个 0~6m 水深范围系数只有 0.04~0.21 → 永远到不了深水色 → 全海淡紫，但浪也几乎被抹平；
- `mask = 900`（采用）：1m≈0.20、2m≈0.36、3m≈0.49、5m≈0.67 → 30~100m 保持通透淡紫，只有最远处（深水）略微加深。
  因为浪也被衰减到 0.2~0.5，于是把 Gerstner 振幅从 6~24cm 加到 **10~40cm**、波长 4~18m 来补偿观感
  （更大的涌浪也更符合「不要太密」）。

调法：想更淡/更紫 → mask 再大（1200~2000）；觉得浪太弱 → mask 调小（600~700，会换回一点远水颜色）；
想更偏紫而不是蓝可把 `Absorption` 的 R 提高（代价是近岸青绿变淡，当前没动）。

### 9.2 最终参数（第四轮）

- `Ocean.target_wave_mask_depth = 900`
- Gerstner：`num_waves=5, seed=7, randomness=0.5, min_wavelength=400, max_wavelength=1800,
  wavelength_falloff=1.4, min_amplitude=10, max_amplitude=40, amplitude_falloff=1.25,
  wind_angle_deg=90, direction_angular_spread_deg=20, small/large_wave_steepness=0.25/0.22`
- MIC 同第 8 节（WaterInfo 开、Waves 开、Foam 关、Absorption 默认、Scattering=(0.02,0.035,0.055)），
  其余被实验改过的参数（Water Albedo / Fresnel Specular / Water Specular / Roughness / Opacity Mask Offset /
  Near-Distant Normal Strength）在 `water44_landscape.py` 里显式恢复默认，保证可复现。
- 新增调试/调参入口：
  - `water46_tune.py`：`DREAM_FAR_EXTENT`（关远海裙边）、`DREAM_FAR_MAT`（换远海材质）、
    `DREAM_SKY_PROPS`（改 SkyLight 属性，如 `lower_hemisphere_is_black=False;intensity=1.5`）、`DREAM_SKYLOG=1`；
  - `Shot-Play.ps1 -PlayerAt "250,500"`（→ `-DreamPlayerAt=x,y`）：截图前把角色传送到指定坐标，
    用来拍「角色站在水边、机位在身后」这种玩家视角构图（`16` 即如此）；
  - `water48_inspect_mat.py`：尝试沿材质属性连线 dump Water 材质节点（目前 MaterialAttributes 入口没走通，留作工具）。

### 9.3 新图（第四轮，淡紫远水）

- `16-far-lavender-user.png`：水边低机位 + 角色（机位 `250,800,165,-8,-90,90`，角色在 `250,500`）——对应用户截图构图
- `17-far-lavender-eye.png`：`250,1500,165,-3,-90,85`
- `18-far-lavender-close.png`：`250,650,110,-12,-90,85`
- `19-far-lavender-wide.png`：`0,7000,600,-8,-90,75`
- `20-far-lavender-lookdown.png`：`250,-1000,250,-30,-90,80`（俯视见沙底）
- `21-far-lavender-player.png`：`250,4150,150,-4,-90,90`

### 9.4 下一步

1. 按反馈微调：远水浓淡 = `target_wave_mask_depth` 一个旋钮（见 9.1 调法）；浪强 = 振幅/波长 + mask。
2. 泡沫/白沫线、太阳高光带、岸线自然化、浅水带加宽（见 8.5）→ **第五轮已完成前三项，见第 10 节**。
3. 拍更多「玩家视角」构图对比（`-PlayerAt` 已可用）。

---

## 10. 第五轮：弧形岸线 + 岸线白沫带 + 太阳高光带（2026-12-17）

> 第五轮目标（承接 8.5 的待办）：**岸线自然化**、**浪拍岸的白沫线**、**太阳高光带**。
> 结果：三件都落地。新图 22–29；新脚本 `water50_shorefoam.py` + `gen_foam_mask.py`；
> `water44_landscape.py` 末尾会自动调用 `water50`，一条命令重建全部。
> 本轮没有改浪/水色（mask 900、Scattering、Absorption 都保持第四轮的值）。

### 10.1 一览

| 项 | 做法 | 文件 |
| --- | --- | --- |
| 岸线自然化 | C++ 地形工具加 `ShoreBend*`：水线 `y = 180·sin(2πx/70m + 0.6) + 55·sin(2πx/19m + 1.1)`（±2.35 m），地形高度 `z(x,y)=profile(y-bend(x))` | `DreamBeach/Source/DreamBeach/DreamLandscapeBuilder.*`、`water44_landscape.py` 的 `SHORE_BEND` |
| 岸线白沫带 | **自建**：`T_FoamMask`（可平铺蕾丝遮罩）+ `M_ShoreFoam`（Unlit/Translucent，世界坐标 UV + swash）+ `ShoreFoam` 平面（z=-9.75） | `scripts/gen_foam_mask.py`、`scripts/ue/water50_shorefoam.py` |
| 太阳高光带 | MIC：`Water Specular 0.225→0.65`、`Water Fresnel Specular 0.225→0.55`、`Water Roughness 0.02→0.06` | `water44_landscape.py` |
| 内置 Ocean Foam | **放弃**（只出浪尖白沫、染白浅水）→ `Enable Ocean Foam=False`、`r.GenerateMeshDistanceFields=False` 保持 | 本节 10.2 的 A/B |

### 10.2 内置 `Enable Ocean Foam` 的 A/B（结论：不用它）

第 8 节写「默认参数下没看出泡沫」，这轮把原因补齐了：

- **内置海沫的着色器要查 global distance field** → 我们的渲染基线 `r.GenerateMeshDistanceFields=False` 时它根本不出东西。
  把它临时改成 `True`（改了 `DefaultEngine.ini`）后，泡沫只在 **`Height Bias` 接近 1** 时才出现（默认 -1）：

| `Height Bias`（其余默认，Ocean Foam 开、DF 开） | 画面 |
| --- | --- |
| -1（默认）/ 0.4 / 0.6 | 基本看不到泡沫（和关掉没区别） |
| **0.8** | **大片白色浪尖白沫**：开阔水面一片奶白，青绿浅水被冲淡；**不是**沿岸的蕾丝白沫带（图 `23-builtin-ocean-foam-crest.png`） |

- 也试过在 `Height Bias=-1` 下把 DF 泡沫相关参数拉大（`Depth for DF Foam=300` / `Foam Distance=2000` /
  `Foam Boost=5` / `FoamContrast=2` / `Foam Dpeth Min=10`）：**仍看不到泡沫**，没找到「岸线泡沫带」的调法。
- 所以：内置海沫 = 浪尖白沫（whitecaps），不是我们要的「浪拍岸白沫线」；而且它把浅水染白，和第四轮调好的
  青绿/淡紫冲突 → **放弃内置海沫**，保持 `Enable Ocean Foam=False`。
- **DF 开关已改回 `False`**（`DefaultEngine.ini` 只留一行注释说明试过）。改回前后同机位截图对比：
  平均像素差 0.69 / 768 级、仅 0.17% 像素差 >8（是白沫 swash 的相位差），**画面无差别** → 不开 DF 不增加构建/显存成本。
- 顺带修正第 8 节的说法：当时「默认泡沫没效果」不全是参数问题，**DF 没开 + Height Bias 默认**两个条件一起才让它完全没显示。
- 新素材：`23-builtin-ocean-foam-crest.png`（Height Bias=0.8 的浪尖白沫）；对照 `16`（关泡沫的第四轮）。

### 10.3 岸线自然化：`ShoreBend*`（C++，向后兼容）

`UDreamLandscapeBuilder::CreateLandscapeFromYProfile` 新增 6 个带默认值的参数（全 0 = 旧行为）：

```cpp
float ShoreBendAmplitudeCm = 0.f,  float ShoreBendWavelengthCm = 7000.f,  float ShoreBendPhaseRad = 0.f,
float ShoreBendAmplitude2Cm = 0.f, float ShoreBendWavelength2Cm = 2300.f, float ShoreBendPhase2Rad = 0.f
```

- 高度采样：`Z(x,y) = profile(y − bend(x))`，`bend(x)=A1·sin(2πx/L1+P1)+A2·sin(2πx/L2+P2)`（cm）。
  于是水线（z=-10 等高线）就是 `y = bend(x)`；地形仍是 1 m 一个顶点，按 `YProfileZ` 线性插值采样（`ProfileAt`）。
- 采用值（`water44_landscape.py` 的 `SHORE_BEND`）：**A1=180 cm, L1=70 m, P1=0.6；A2=55 cm, L2=19 m, P2=1.1**
  → `max|bend| = 235 cm`（日志 `LogDreamLandscape: ... max |bend| = 235.0 cm`）。
- 70 m 波长让大岸线有「湾」，19 m 波长在玩家机位（视野 ±8 m）里也能看出岸线不是直的。
- 地形/WaterInfo/浪都自动跟着新岸线走（WaterInfo 从 Landscape 高度重算）；道具都在 y≥3 m 的干沙上（bend 最大 2.35 m），没挪任何东西。
- 验证：`22-curved-shore-no-foam-wide.png`（弯曲岸线、无白沫）对比 `19`（旧直岸线同机位）。
- ★ **白沫带材质 `M_ShoreFoam` 里用的是同一组 A1/L1/P1/A2/L2/P2**（写在 `water50_shorefoam.py` 的 `BEND`）。
  改岸线弯曲必须同步改两处，否则白沫带会和岸线错位。

### 10.4 岸线白沫带：自建 `M_ShoreFoam` + `ShoreFoam` 平面

**为什么自建**：见 10.2——内置海沫做不出岸线蕾丝带。所以用一个贴在水面上的半透明平面 + 程序化材质：

1. **`T_FoamMask`**（`scripts/gen_foam_mask.py`，1024²，8bit 灰度，`SourceArt/Environment/Generated/T_FoamMask.png`）
   - 用 FFT 周期噪声（`spectral_noise`，天然四边无缝）：中频噪声（β=2.2，波数 3~30）阈值化成**密集泡沫网**
     （`smoothstep(0.46,0.56,f)`，白多黑少），再用更细的噪声（波数 8~55）挖**孔洞**（`hmix=0.8`）。
   - 平均亮度 0.448。**第一版是「大块泡沫团 + 大片空档」（mean 0.25）→ 画面是零散的白色雪块；
     换成密集蕾丝网后才有「白沫片」的感觉**（这是本轮最主要的迭代）。
   - 导入设置：`srgb=False`、`compression_settings=TC_MASKS`（导入后 set + save）。
2. **`M_ShoreFoam`**（`/Game/Materials/M_ShoreFoam`，Unlit + Translucent + TwoSided，87 个节点，`water50_shorefoam.py` 建）
   - 世界坐标：`x=WP.R`、`y=WP.G`；`bend(x)` 同地形；`d = y − bend(x)`（d>0 = 沙滩方向）。
   - **swash 前缘**：`edge = 10 + 35·sin(2πt/5.5)` cm（±35 cm，5.5 s 一个来回）。
   - **覆盖度**：`u = edge − d`；`cov = saturate(u/55) · saturate(1 − (u−130)/135)`
     （前缘向海 55 cm 内迅速变密，130 cm 内满，265 cm 处消失）。
   - **两层纹理**（世界 UV + 时间漂移，朝岸方向）：
     A：平铺 200 cm，pan `(0.010, −0.045)`；B：平铺 70 cm，pan `(0.021, −0.060)`；
     `tex = saturate(0.72·A + 0.50·B)`。
   - **溶解**：`alpha = saturate((cov + tex − 1) · 1.5) · Foam Opacity`（`Foam Opacity`=0.92 是**标量参数**，可在 MIC 里调）
     → cov=1 时是「带孔洞的泡沫片」，cov 小的地方只剩细丝 → 前缘是破碎蕾丝边而不是硬线。
   - **颜色**：`Emissive = (0.93,0.90,0.98) · (0.82 + 0.22·tex) · Foam Brightness`（`Foam Brightness` 也是标量参数）。
   - 节点小抄：`MaterialExpressionSaturate` 直接可用（不用 Clamp）；单输入节点的引脚名是 `''`（探针会显示 `'None'`）；
     `AppendVector` 接 TextureSample 的 `UVs`。可跑 `water49_matprobe.py` 查引脚名。
3. **`ShoreFoam` Actor**：`/Engine/BasicShapes/Plane`，scale `(1600, 14, 1)` = **1600 m × 14 m**，
   位置 `(0, −100, −9.75)`（水面 −10 上方 2.5 cm；覆盖 y∈[-800, 600] cm 足够罩住 bend ±235 + 白沫带 265）；
   `cast_shadow=False`。
   - 为什么敢放在固定 z：近岸浪被 `target_wave_mask_depth=900` 衰减得很小——白沫带最远到 `d≈−265 cm`，
     水深约 7 cm，衰减系数 ≈0.02 → 浪高 ≤2 cm，低于平面抬高量 2.5 cm；平面若落到沙滩下方会被不透明沙地深度测试挡住，不会漏到沙上。
   - 代价：几乎为零（一个 2 三角形平面 + 一个 unlit 透明材质；贴图 1024²）。
4. **调参**：`Foam Opacity` / `Foam Brightness` 可直接改 MIC（`MI_ShoreFoam` 或直接对 `M_ShoreFoam` 的实例化）；
   其余（swash 幅度/周期、平铺、权重、溶解系数、颜色）在 `water50_shorefoam.py` 顶部常量里，改完重跑 water50。
5. **对照与迭代**：`22`（无白沫）vs `27`（白沫，同机位）；`16` vs `24`（水边玩家机位前后）。
   迭代顺序：稀疏大块（丑）→ 密集蕾丝 + 溶解（`foamline_b/c`）→ `SOLVE_GAIN 2.0→1.5` 边缘柔化、纹理加明暗（`c`）
   → `TILE 320/110→200/70` 更细碎的泡沫（`d`，采用）。
6. 已知/未做：泡沫是贴在「标称水面」上的平面，不随浪起伏；swash 是单一正弦；
   白色偏「雪白」不是带光的泡沫；没做湿沙变深/第二道浪线。需要的话下一轮可加。

### 10.5 太阳高光带（只动 3 个标量）

| 组 | `Water Specular` | `Water Fresnel Specular` | `Water Roughness` | 画面 |
| --- | --- | --- | --- | --- |
| 第四轮基线 | 0.225 | 0.225 | 0.02 | 反光细碎、偏窄（`16`/`22`） |
| S1 | 0.50 | 0.45 | 0.045 | 光路变宽变亮、出现暖金色（测试图，未入库） |
| **S2（采用）** | **0.65** | **0.55** | **0.06** | 光路更宽更亮，从地平线一路铺到近岸（`24`/`25`/`28`） |

- 验证：`24`（水边玩家）、`25`（贴近水线）、`28`（俯视：光路 + 清澈见底仍成立）、`27`（全景）。
- 记得第四轮的结论：这几个参数**不影响**远水那条深色带（那条只归 `target_wave_mask_depth`）——本轮也没动 mask。
- A/B 工具：`water46_tune.py` 的 `DREAM_MIC2="sw:...;sc:...;vec:..."`（例：`sc:Water Specular=0.65;sc:Water Fresnel Specular=0.55;sc:Water Roughness=0.06`）。

### 10.6 第五轮最终参数（`water44_landscape.py` / `water50_shorefoam.py` 为准）

| 对象 | 值 |
| --- | --- |
| `BeachLandscape` | 2016 m×2016 m，32×32 组件×63 quad，`M_Sand_Final`；**岸线 bend：A1=180,L1=7000,P1=0.6; A2=55,L2=1900,P2=1.1** |
| `Ocean` / `WaterZone` | (0,0,-10)，extents 200000，RT 2048²；spline 岛洞仍在干沙滩下 (±10000, 10000..12000)；`target_wave_mask_depth=900`；Gerstner 同第四轮 |
| `MI_Ocean_Beach_Landscape` | WIT=True、Waves=True、Foam=False；Absorption (10,150,350,8)；Scattering (0.02,0.035,0.055,0.5)；**Water Specular 0.65 / Water Fresnel Specular 0.55 / Water Roughness 0.06**；其余默认 |
| `M_ShoreFoam` | Unlit/Translucent/TwoSided，87 节点；参数 `Foam Opacity=0.92`、`Foam Brightness=1.0`；常量见 10.4 |
| `ShoreFoam` | Plane 1600 m×14 m @ (0,−100,−9.75)，无阴影，材质 `M_ShoreFoam` |
| 新增资产 | `/Game/Environment/Textures/T_FoamMask`、`/Game/Materials/M_ShoreFoam`；`SourceArt/Environment/Generated/T_FoamMask.png` |
| 渲染基线 | `r.GenerateMeshDistanceFields=False`（试过 True，只为内置海沫；已改回） |

### 10.7 复现 & 新踩的坑

```powershell
# 0) 本轮改了 C++（DreamLandscapeBuilder）→ 先编译
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Rebuild-Project.ps1 -Force
# 1) 全套重建（地形+水+材质 → 末尾自动 exec water50 建白沫）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water44_landscape.py -DoneFile _downloads\p93_done.txt
# 2) 只重建白沫（改白沫常量/贴图后；改贴图先 python scripts\gen_foam_mask.py）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water50_shorefoam.py -DoneFile _downloads\p99_done.txt
```

- **`.py` 不要用 PowerShell `Set-Content -Encoding UTF8` 保存**：本机会写成带 BOM → 被 `exec(compile(...))` 时报
  `SyntaxError: invalid non-printable character U+FEFF`（本轮 water44 自动调用 water50 失败一次）。
  用 `edit`/`write` 工具或 Python 写；`.ps1` 反过来必须 UTF-8 **带** BOM。
- **材质节点引脚名别猜**：`MaterialEditingLibrary.get_material_expression_input_names(e)` 能拿到（单输入引脚显示 `'None'`，
  但 `connect_material_expressions` 要用 `''`）；`MaterialExpressionSaturate` 可用；`AppendVector(A,B)` 输出 float2 接 `UVs`。
  探针脚本 `water49_matprobe.py`（会临时建 `/Game/__Probe/M_Probe`）——注意别在探针里 `delete_asset` 正在使用的材质，会触发 ensure。
- **改完 `DefaultEngine.ini` 的 CVar 要重启**（`Shot-Play.ps1` 每次起新进程，天然满足）。
- **白沫带和岸线的 bend 必须同参数**（见 10.3 ★）。
- 白沫动画/相位依赖材质 Time，不同次截图 foam 形状会略有不同（同机位对比时别被这一点误导）。

### 10.8 下一步

1. 等用户看第五轮效果（白沫带/高光/弧线岸线）再定浓淡：白沫太大/太亮 → `Foam Opacity` 或 `SOLVE_GAIN`；
   岸线弯得太厉害 → 改 `SHORE_BEND`（同时改 `water50` 的 `BEND`）。
2. 可选增强：湿沙变深带、第二道远一点的浪线、泡沫随浪起伏（WPO）。
3. 第五轮之前的待办仍在：浅水带加宽 / 沙底色调、动作气质、描边、帽子、音效、打包、VRM 许可证、LFS 决策（见 `TODO.md`）。
4. 第五轮效果被反馈「白沫像贴图、不立体」→ 见第 11 节（第六轮）。

---

## 11. 第六轮：白沫「立体化」（2026-12-17 晚，反馈驱动）

> 用户反馈（附了一张侧视截图，白沫是一大片带孔的白斑）：
> **「浪花的效果很生硬，像贴图，不够立体」**；并给了官方文档
> [Simulating Waves Using the Water Waves Asset](https://dev.epicgames.com/documentation/unreal-engine/simulating-waves-using-the-water-waves-asset-in-unreal-engine?application_version=5.5&lang=zh-CN)。
> 处理：白沫材质重做（`water50_shorefoam.py` v2）。**没动岸线弯曲、高光、水色、浪参数**。

### 11.1 先回答那篇官方文档：它讲的是「浪的模型」，不是泡沫

文档讲的是 **Water Waves 资产**（`UGerstnerWaterWaves` + `UGerstnerWaterWaveGeneratorBase`）：
- 参数含义（Num Waves / Seed / Randomness / 波长/振幅/衰减 / 风向角与角展度 / 陡度）——和我们在用的
  `GerstnerWaterWaves` + `GerstnerWaterWaveGeneratorSimple` 是同一套东西（`water44_landscape.py` 里用 Python 建的对象，
  见第 10.6 节参数表）。**没有泡沫/白沫相关的内容**。
- 有价值的扩展点：可以继承 `UGerstnerWaterWaveGeneratorBase` 写**自定义波浪生成器**（C++ 或蓝图），
  输出任意 `FGerstnerWave` 数组——以后想做「越靠岸越陡的涌浪/碎浪（shoaling & breaking）」可以走这条路；
  或者把水波保存成 `.uasset`（WaterWaves 资产）方便美术调。
- 结论：文档**对「白沫立体感」没有直接帮助**，但确认了浪这块我们已经在正确的路上；白沫问题在材质/表现层，下面单独解决。

### 11.2 问题拆解：为什么上一版像贴图

第五轮的白沫是「Unlit 纯白常量色 + 硬溶解 alpha + 平面」：
1. **纯白无明暗**：所有像素同一个颜色 → 没有受光面/背光面，看起来像一张白纸剪出来的；
2. **硬边**：`alpha = saturate((cov + tex - 1)·1.5)` 阈值很锐，孔洞/边缘像剪纸；
3. **图案太「蕾丝」**：`T_FoamMask` 是均匀噪声网，缺少真实泡沫那种「大团带漩涡 + 厚薄不均」；
4. **没有厚度概念**：不是厚白、薄透，而是全有全无。

### 11.3 这轮换成了什么（`M_ShoreFoam` v2，154 节点）

| 维度 | 第五轮 v1 | 第六轮 v2（当前） |
| --- | --- | --- |
| 泡沫纹理 | 自造 `T_FoamMask`（均匀蕾丝网） | **插件 `T_WaterFlow_01_Foam_Tiled`**（2048² 泡沫漩涡图，**引用 `/Water/...` 不拷贝**）；`T_FoamMask` 退为「孔洞/腐蚀」层 |
| 纹理组合 | — | `fA/fB` 两层（tile 380/170 cm，各自拉对比）→ `fcomb = 0.82·fA + 0.45·fB` → `tex = saturate(fcomb·(0.55+0.55·mask))` |
| alpha | `saturate((cov + tex − 1)·1.5)·0.92`（硬溶解） | **厚度 + 水膜**：`body = cov·saturate((tex·1.4 − (1 − cov·0.8))·2.2)`；`wash = cov·0.18`；`alpha = saturate(max(body, wash))·0.95`（数值模拟：cov=1→α≈0.9，0.7→0.47，0.4→0.18） |
| 颜色/光照 | Unlit 纯白 `(0.93,0.90,0.98)` | **Unlit + 假光照浮雕**（见下）：`emis = col · (shade·(0.85+0.20·tex))` |
| 边缘 | 溶解硬边 | 水膜 + 厚度渐变 → 软边、薄处透蓝 |

**假光照浮雕**（Unlit 下自己算，因为 Default Lit 半透明在低角度夕阳下偏灰、几乎没方向光——见 11.4）：
- 太阳方向 ≈ **−Y（海那边，仰角 14°）**；把高度纹理沿 **+Y 偏 13.3 cm** 再采一次：`dh = h(y+13cm) − h(y)`；
- `t = saturate(0.5 + dh·2.1)`；`glint = saturate(dh·3)·0.28`；`shade = 0.76 + 0.46·t + glint` → 0.76（背光淡紫灰）.. ~1.5（迎光高光）；
- 再乘 `(0.85 + 0.20·tex)`（厚处更亮）→ 泡沫有「鼓起来」的明暗，迎光面发亮、背面是淡紫灰而不是脏黑。

新图：`30`（水边玩家）、`31`（贴近水线）、`32`（**与你截图同构图的侧视**：`-View "-150,500,140,-10,0,60" -PlayerAt "250,500"`）、
`33`（全景）、`34`（俯视）、`35`（出生点）。对比上一轮 `24–29` 看白沫质感的变化。
`water50_shorefoam.py` 顶部常量（`TILE_P/TILE_P2/TILE_M`、`W_P/W_P2`、`MASK_MIX`、`TEX_GAIN/COV_BIAS/SOLVE_GAIN/WASH`、
`SHADE_*`、`GLINT`、`FOAM_COLOR`）都改成新公式对应的；`Foam Opacity`/`Foam Brightness` 仍是 MIC 标量参数。

### 11.4 试过但没采用 / 踩到的坑

| 尝试 | 结果 | 结论 |
| --- | --- | --- |
| 用插件泡沫图后照旧阈值（`(R−0.45)·2`） | 泡沫**几乎消失** | **坑：插件泡沫图是 sRGB**，材质里采出的是线性值（均值≈0.478、σ≈0.207，不是 0.69）→ 阈值/对比度必须按**线性**统计来（`(R−0.20)·1.9`） |
| **Default Lit** 半透明 + `_N` 法线贴图（v2_b/c/d） | 泡沫发灰/发淡，法线的方向光表现很弱（半透明光照走体积近似）；把 Emissive 提到 0.45 也只是变亮、没立体感 | 弃用；改用 **Unlit + 高度梯度假光照** |
| 浮雕直接 `saturate(0.5+dh·2.6)` 不设下限（v2_e） | 背光面被截到 ~0 → 泡沫里出现**脏紫色斑块** | 改成 `0.76 + 0.46·t`（下限 0.76）+ 高光加成 → 背光只剩淡紫灰 |
| 初始 `COV_THR` 0.9 / `SOLVE_GAIN` 4（v2_f/g） | cov 稍低就只剩水膜 → 整条白沫偏淡 | 用 numpy 模拟 alpha 分布重新标定：`tex·1.4 − (1−cov·0.8)`，增益 2.2 |
| 内置 `Enable Ocean Foam`（`Height Bias=0.75` + DF 开）+ 新白沫带 | 浪尖有一点点白沫，但整体偏奶白、远水淡紫被冲淡一些；收益不明显 | 仍不用；DF 已改回 `False`、Foam 回 `False`、`Height Bias=-1` |
| 纯程序噪声 `T_FoamMask` | 太均匀，像蕾丝/剪纸 | 留作孔洞层；主纹理换插件泡沫图 |

### 11.5 还没做到的（下一步可选）

- 白沫仍是一个**水平平面**（z=-9.75），不随浪起伏、没有 WPO；浪拍岸的「涌起」还是单正弦 swash + 纹理漂移，没有真正的碎浪 Crest 几何。
- 想更进一步可做：① 白沫平面加 WPO（跟随 Gerstner 波或至少 `swash` 起伏）；② 自定义 Gerstner generator 做近岸涌浪（官方文档那条路）；
  ③ Niagara 浪花粒子/白沫飞溅；④ 湿沙变深带（泡沫退去后的湿痕）。
- 参数在 `water50_shorefoam.py` 顶部（改完重跑 water50，约 25 s）；`Foam Opacity`/`Foam Brightness` 可在 MIC 直接调。
- 本轮 `M_ShoreFoam.uasset` 72 KB → 126 KB（节点变多，纹理是引用的不增加包体）；`T_FoamMask` 仍 384 KB。

---

## 12. 第七轮（进行中）：白沫动画 v3 + 「替换平面海浪」探索

### 12.1 用户反馈与诊断

> 用户（附侧视截图）：「这一版的泡沫静态看还行，动态看的话，动画不太好，还是像跳动的插图，消失动画太生硬，直接就是黑一片。
> 下一轮目标是替换平面海浪，尽量做得好看，有美感，不显假。」

诊断（对着时间序列截图：同一机位 11 / 12.5 / 14 / 15.5 s 四相位）：
1. **「像跳动的插图」**：动画 = 一张几乎固定的泡沫贴图 + 一条来回滑的覆盖窗口（`edge = 10 + 35·sin(2πt/5.5)`）。
   贴图不跟着动、窗口滑过去 → 视觉上就是贴纸在滑，不是水在动。
2. **「消失生硬」**：alpha 是硬饱和阈值 `saturate((tex·1.4 − (1 − cov·0.8))·2.2)`；cov 稍降，alpha 就从 ~0.9 直接掉到 wash 级别（0.18）
   → 整片像被一下擦掉。没有「泡沫寿命 / 残沫」的概念。
3. **「黑一片」= 截断感**（用户后来补充：「指波动从后推到海岸时，经过泡沫会有严重的『截断感』」——不是颜色发黑）：
   浪从海向岸推进、穿过白沫带时，泡沫像被一条硬边一下切掉。来源有叠在一起的三个：
   - `cov` 的尾部是线性截止 `saturate(1 − (u−130)/135)` → 到 265cm 处还有非零斜率，留一条看得见的「切线」；
   - alpha 的硬饱和阈值 `saturate((tex·1.4 − (1 − cov·0.8))·2.2)`：cov 扫过时泡沫整片突然出现/消失；
   - 更根本的：**白沫是贴在标称水面上的平面**，不随真实浪起伏 → 波峰从后面推过来「穿过」白沫带，平面被水线切断。
   → v3 的「纹理跟浪头 + 残沫渐隐」只是缓解；根治要**让泡沫长在真实浪面上**（下一轮内置 Ocean Foam 路线）。
   （另外顺手修了薄泡沫发灰：明暗下限 0.76→0.82 等，属于旧的误读，一并保留。）

### 12.2 白沫动画 v3（已改，等实测）

| 改动 | 做法 |
| --- | --- |
| **非对称 swash** | `ph=frac(t/T)`；`up=sin(π/2·sat(ph/R))`；`down=cos(π/2·sat((ph−R)/(1−R)))`；`wave=up·down` → **34% 时间快涨、66% 慢退**；T 5.5→6.5 s；`edge ∈ [−20, +60] cm` |
| **花纹跟浪头** | 泡沫纹理 UV 的 v 由世界 `y` 改成 `d − edge` → 纹理绑在浪前缘上，随涨退一起走（不再是固定贴图 + 滑动窗口）；孔洞遮罩 `T_FoamMask` 仍用世界坐标 |
| **残沫** | `u<0`（前缘以上的沙滩）70 cm 内、强度 0.65 的残沫：`res = saturate(1+u/70)·saturate(−u/10)`，随前缘退去渐隐（约 3.7 s）→ 不再「啪」一下整片消失 |
| **不发灰** | 明暗下限 0.76→**0.82**、厚度系数 `0.85+0.20tex`→`0.88+0.14tex`、GLINT 0.28→0.22 → 薄处淡出时不再偏灰发黑 |

新图：`36-shore-foam-v3-phases.png`（4 相位：11 / 12.5 / 14 / 15.5 s，同机位裁剪 2×2）、
`37-shore-foam-v3-user.png`、`38-shore-foam-v3-side.png`（同用户截图构图）、`39-shore-foam-v3-close.png`。
**注**：动画好坏要实际跑起来看（截图只能看相位），v3 是否解决「跳动/生硬」待用户实机确认。

### 12.3 「替换平面海浪」预实验（W1–W3，未定稿；场景已还原到 `020737b`）

| 组 | 改动 | 结果 |
| --- | --- | --- |
| W1 | Gerstner 7 波、波长 6–26 m、振幅 25–80 cm、spread 28°、陡度 0.28/0.30；mask 仍 900 | 远海波列更明显，但近岸被 mask 衰减得还是平 → 「还是平」 |
| W2 | W1 + `target_wave_mask_depth` 900→**420** | 浪明显推进浅水、能看见波脊；代价：远水变深（淡紫被削弱） |
| W3 | W2 + `r.GenerateMeshDistanceFields=True` + `Enable Ocean Foam=True` + `Height Bias=0.8` | 浪尖出现白沫，**跟着真实浪面起伏**（这才是「立体」的正路）；但量偏多、整片偏奶白 |

- 结论：插件参数能把浪做「活」一点，但离「好看、不假」还差美术定制 → 下一轮需要「涌浪结构（自定义 Gerstner 生成器，官方 Water Waves 文档那条路）
  + 克制的浪尖白沫 + 保留淡紫远水」的组合；不是再调一两个数就完事。
- 插件自带 `/Water/Waves/GerstnerWaves_Ocean`（WaterWavesAsset，内部是 GerstnerWaterWaveGeneratorSimple 预设）：
  `water_waves` 属性是 private，Python `get_editor_property('water_waves')` 报找不到 → 抄不到预设值。
- W1–W3 的截图在 `Saved/Screenshots/WindowsEditor/w1..w3_*.png`（本机，未入库）；实验后已 `water44` 重建 + `git checkout` 还原到 `020737b`。

### 12.4 下一轮主目标：「替换平面海浪」怎么做

1. **浪本身**：优先「Water 插件 + 有节奏的朝岸涌浪」——写自定义 `UGerstnerWaterWaveGeneratorBase`（C++ 或蓝图，官方文档路线）输出成组的
   长涌浪（大波长 + 陡度渐变），配 `target_wave_mask_depth` 折中（~500–650）让浪推进浅水，同时保住远水淡紫。
   若插件表面怎么调都不够「有体积」→ 再考虑自建带位移的海面 mesh + 材质（成本高，最后手段）。
2. **浪尖白沫**：用内置 `Enable Ocean Foam`（DF 开，Height Bias 调到只出现在浪尖/近岸），它长在真实浪面上、会随浪起伏；
   岸线白沫带降级/并入，不再当主角。
3. **动画**：v3 先实测；若仍不够，再上 WPO（白沫随浪起伏）+ Niagara 飞沫 + 湿沙变深。
4. **审美目标**：清晰青绿浅水带 → 一排排柔和长涌浪 → 细白浪线 + 金色光路 → 淡紫远水。

- 待确认：「替换平面海浪」= (a) 海面要真有体积的浪，还是 (b) 换掉白沫平面、让泡沫长在真浪上？两种方案都准备了，倾向 a+b 一起。
- **用户已确认（2026-12-17 晚）**：「下一轮按你的想法来」→ 按 **a+b**：自定义 Gerstner 朝岸长涌浪 + 内置浪尖白沫（长在真实浪面）+ 保留淡紫远水；v3 动画继续实测/迭代。

### 12.5 收尾状态（2026-12-17 深夜）

- 本地与 origin 同步：`020737b`（第六轮白沫立体化 v2）→ `d684cee`（第七轮动画 v3 + W1–W3 预实验记录）。
- 场景 = `d684cee`：浪/mask/水体材质维持第四、五轮值（mask 900、Gerstner 5 波、Ocean Foam 关、DF 关）；只有白沫材质动画 v3 在生效。
- 下一轮开工清单：① 自定义 `UGerstnerWaterWaveGeneratorBase` 涌浪生成器（C++，先看 `GerstnerWaterWaves.h` 的 `FGerstnerWave` 字段）；
  ② `target_wave_mask_depth` 500–650 折中 A/B；③ DF 开 + `Enable Ocean Foam` + `Height Bias` 调「只冒浪尖」；
  ④ 白沫带降级/并入；⑤ 动画彻底化（WPO / 残沫 / 若泡沫上真实浪则平面白沫可撤）。
- 用户原话留档：「『黑一片』是指波动从后推到海岸时，经过泡沫会有严重的『截断感』」；「下一轮按你的想法来」；「今天先到这里吧，整理一下，然后晚安了」。

---

## 13. 第八轮（2026-12-18）：「替换平面海浪」—— 朝岸长涌浪 + 浪尖白沫覆盖层 + 湿沙带

> 第八轮目标（用户 12-17 深夜确认「下一轮按你的想法来」）：**替换平面海浪，尽量做得好看、有美感、不显假**。
> 做法 = **a + b**：
> **(a)** 自定义 Gerstner 生成器做「成组的朝岸长涌浪」+ `target_wave_mask_depth` 900→**450**；
> **(b)** 自建「浪尖白沫覆盖层」`M_CrestFoam`：用**与 Ocean 同源**的 Gerstner 波算浪高 + **WPO 跟着真实浪面起伏** + 只在浪峰冒白；
> 附加：**湿沙带**（`M_Sand_Final` 里按 `d=y−bend(x)` 做暗/滑带）+ **swash 与主涌浪同周期**（4.1s / 相位对齐）。
> 新图 **40–45**；新 C++ `DreamShoreWaves.*`（`UDreamShoreWaveGenerator`）、`DreamMaterialTools.*`；
> 新脚本 `water51_swell.py` / `water52_crestfoam.py` / `gen_foam_grid_obj.py`；
> 新资产 `/Game/Materials/M_CrestFoam`、`/Game/Environment/Meshes/SM_CrestFoamGrid`。

### 13.1 结论先行

1. **内置 `Enable Ocean Foam` 这条路上这轮走不通（不是调参问题）**：把插件的 `/Water/Materials/Layers/BeachFoam` 材质层导出成 T3D 逐节点读过后
   （§13.3）：所谓 `Height Bias` 只是加在**一张 tiled 泡沫纹理**上的偏移，真正的「浪高」输入来自 FluidSim 的 `FoamRT`（WaveFoam 仿真）；
   不开 FluidSim 时 `TransitionPhase=0` → 泡沫 ≈ `saturate(贴图 + HeightBias − 1) · saturate(depth/64) · FoamOpacity`（**静态泡沫白纱**，与浪高无关）。
   A/B：Height Bias 0.60/0.72/0.85/0.92/0.97/1.0 + Foam Opacity 0.15/0.45/1.0 → 只能调「白纱浓淡」，调不出浪尖白沫。**结论：内置海沫放弃；DF 关回 False。**
2. **自定义 Gerstner 生成器 + mask 450 有效**：主涌浪 26m/±60cm（+ 拍频长浪 35m/36cm 等 6 个 + 3 个细碎波纹），
   浅水出现**成排的长涌浪波脊**（图 40–44 海面上一条条横向波带、近岸能看到浪的起伏）；远水仍淡紫。
3. **自建浪尖白沫覆盖层可行**：`SM_CrestFoamGrid`（600m×96m、2m 一格、OBJ 导入）+ `M_CrestFoam`（Unlit/Translucent/two-sided）；
   材质里用与 Ocean **同源的 9 个波**（`water52` 直接从 Ocean 的 `water_waves.gerstner_waves` 读，含 ripple）算浪高 + 深度衰减，
   **WPO 把白沫顶点抬到真实浪面**；`crest = saturate((hn − bias)/width)`，`hn = ΣA cos(φ) / ΣA` → 只在浪峰冒白（图 40 / 45）。
   **不再是平面贴纸**：白沫跟着浪面起伏。
4. **湿沙带**：`M_Sand_Final` 用 `d=y−bend(x)` 做 `wet = saturate(d/25)·saturate((115−d)/85)` → 基色 ×0.74、roughness 0.93→0.42、specular 0.10→0.32
   → 水线往岸 1m 左右一条更深的湿沙 + 夕阳反光。
5. **swash 同步**：`M_ShoreFoam` 的 swash 周期 6.5→**4.1s**（= 主涌浪 L=26m 的周期 `√(2πL/g)=4.08s`）；`ph=frac(t/T+0.255)` → 白沫涨到最高比波峰到岸晚约 0.35s。
6. 没做到的（诚实记录）：内置「泡沫长在真浪上」这条路没走通（要 FluidSim）；自建覆盖层只在近岸 90m 内；波峰白沫偏「细碎白丝」不是大团白浪；
   wave 与 swash 的严格同相只做了理论对齐（见 §13.6 注意）；没有飞沫/碎浪翻卷（Niagara）。

### 13.2 自定义「朝岸涌浪」生成器 `UDreamShoreWaveGenerator`

文件：`DreamBeach/Source/DreamBeach/DreamShoreWaves.h/.cpp`（`UCLASS(EditInlineNew, BlueprintType, NotBlueprintable)`，继承 `UGerstnerWaterWaveGeneratorBase`）。
`GenerateGerstnerWaves_Implementation(TArray<FGerstnerWave>&)` 按「比例配方」输出 6 个涌浪 + `RippleCount` 个细碎波纹。

| 参数（Python `gen.set_editor_property`） | 值 | 说明 |
| --- | --- | --- |
| `swell_wavelength` | 2600 | 主涌浪波长 26m |
| `swell_amplitude` | 60 | 主涌浪振幅 60cm（ΣA≈166cm 含 ripple） |
| `swell_steepness` | 0.32 | 主涌浪陡度（整组陡度之和≈1；>1 波峰会自交打结） |
| `wind_angle_deg` | 90 | 朝 +Y = 朝岸（`Direction=(cos,sin)`）|
| `direction_spread_scale` | 1.0 | 预设方向扩散（±3°~±16°）倍率 |
| `ripple_count` / `ripple_amplitude` / `ripple_steepness` | 3 / 5 / 0.12 | 3 个细碎波纹（λ 420–950cm，方向 ±30°，seed 17）|
| `seed` | 17 | ripple 随机种子 |

固定配方（相对主涌浪）：`(L比, A比, S比, 角度偏移°) = (1.00,1.00,1.00,0) / (0.68,0.50,0.62,+6) / (0.42,0.26,0.45,−9) / (1.35,0.60,0.60,−3) / (0.26,0.12,0.30,+14) / (0.18,0.06,0.20,−16)`。
- 1.35× 长涌浪（35.1m）与主涌浪拍频 → 振幅包络 ~100m：「一组大、一组小」的 set → 不是均匀涟漪，而是**成排的涌浪**；
- 0.68× / 0.42× 斜 6°/−9° → 波脊不是完美直线；0.26×/0.18× 短浪 → 打散纯正弦感。
- **`FGerstnerWave::PhaseOffset` 是摆设**：`WaterViewExtension.cpp:115-131` 的 `FGerstnerWaveData` 只打包 Direction/WaveLength/Amplitude/Steepness → 相位传不到 GPU（别指望用它错峰）。
- GPU 公式（`GerstnerWaveFunctions.ush:104-135`）：`dispersion=2π/L`；`wavespeed=√(dispersion·980)`；`h=A·cos(k·p − ωt)`；水平位移 `−Steepness/k·sin·dir`；衰减 `1−exp(−depth/(mask/2))`。

**mask A/B**（同一套 6+3 波）：
| mask | 观感 |
| --- | --- |
| 900（上一轮）| 近岸几乎平（30m 处衰减因子只有 ~0.20）→ 长涌浪看不出来 |
| 600 | 浪开始推进浅水，但青绿浅水带偏淡、远水发「奶」；amp 40 时浅水浪头仍弱 |
| **450（采用）** | 近岸能看见波脊；`amp 60` 后波带更明显；远水仍淡紫 |
| 420（W2 试过）+ 更大 amp | 更明显，但远水更深 |

振幅 A/B：`swell_amplitude` 40（`r8_o`）vs 60（`r8_p` → 采用）→ 60 的波带更像「涌浪」。
60cm 主涌浪：30m 处（depth≈1m，atten 0.36）≈22cm；8m 处（depth≈24cm，atten 0.10）≈6cm。

### 13.3 内置 Ocean Foam 的真相（导出材质层 T3D 逐节点读）

**方法（可复用）**：`unreal.AssetToolsHelpers.get_asset_tools().export_assets(["/Water/Materials/Layers/BeachFoam"], outdir)` → `BeachFoam.T3D`
（130KB 文本；节点属性 + 连线都在）。`_downloads/t3d_parse.py` 可解析——注意工具导出的 `Class=` / `Name=` 是**两组 block**（一组空壳 + 一组带属性）要按 name 合并；
Blueprint 的 T3D 是 **UTF-16**。同样方法导出了 `HeightLerp`、`WaveDepthFalloff`、`WaterOpacityMaskFromDepth`：
`WaveDepthFalloff` 的 description 原文是 "This function fades out wave intensity near the shoeline…" → **它只管衰减浪，不改颜色**（旧结论「它同时管深水色」只是相关性，不改结论）。

**BeachFoam 层的泡沫公式**（没有 FluidSim 时）：
```
FoamOpacity    = saturate( Alpha · saturate(depth/64) ) · FoamOpacity参数
Alpha          = CheapContrast( clamp( (HeightTexture − 1) + 2·TransitionPhase ), FoamContrast )
HeightTexture  = lerp( T_WaterFlow_01_Foam_Tiled(world/1536) + HeightBias ,  volnoise(world/654)² + FrontHeightBias , blendA )
TransitionPhase = mask · (FoamRT.R)^FoamPowr(0.2) · FoamBoost
blendA          = saturate((FoamRT.R − FoamTextureBlendMin) / FoamTextureBlendWidth)
FoamRT          = /Water/FluidSimulation/WaveFoam/FoamRT  （FluidSim 的 WaveFoam 仿真输出；要在关卡里放 BP_FluidSim_01）
```
→ **没开 FluidSim 时 FoamRT=0**：TransitionPhase=0、blendA=0、HeightTexture = tiled foam + HeightBias →
`FoamOpacity ≈ saturate(TS2 + HeightBias − 1) · saturate(depth/64) · FoamOpacity` —— 一张 15.36m tile 的静态泡沫图 + 偏移 + 水深 gate，**跟浪高没有关系**。
所以 Height Bias 从 0.85 调到 1.0 都只是「白纱越来越浓」，0.60 几乎看不到——正是实测（`r8_b..r8_m`）。

| 组 | 改动 | 结果 |
| --- | --- | --- |
| HF1 | DF=True、Ocean Foam=True、Height Bias 0.85、mask 600 | 整片「奶白/粉白」薄纱，青绿浅水被冲淡；没有浪尖白沫 |
| HF2 | Height Bias 0.92 / 0.97 / 1.0 | 与 0.85 几乎一样（一直偏白）|
| HF3 | Foam Opacity 0.15 / 0.45 | 0.15 → 白纱基本没了（水恢复青绿）；0.45 → 还是发白 |
| HF4 | Height Bias −1 + Foam Opacity 1 | 无白纱 → 证明白纱是 Height Bias 那一路的 |
| HF5 | FoamContrast 4 / Foam Distance 0 / Depth for DF Foam 0 / Foam Dpeth Min 0 | 无本质变化 |
| HF6 | swell_amplitude 12（浪变小）| 白纱照旧 → 与浪高无关（坐实上式）|

顺带：`MPC_Water` 的标量参数有 `Time` / `PrevTime` → `WaterSubsystem::SetMPCTime()` 每帧写入的是**水体时间**（`NonSmoothedWorldTimeSeconds`），
与 `MaterialExpressionTime`（世界时间）是两个时钟（见 §13.4 / §13.6）。

### 13.4 自建「浪尖白沫覆盖层」（M_CrestFoam / SM_CrestFoamGrid / CrestFoamOverlay）

`scripts/ue/water52_crestfoam.py` 一条命令建/重建（`water44` 末尾会自动 exec 它）：
1. **网格**：`scripts/gen_foam_grid_obj.py` → `SourceArt/Environment/Generated/SM_CrestFoamGrid.obj`（X ±300m、Y −90m…+0.6m、2m 一格 → 14749 顶点 / 14400 quads）
   → `AssetImportTask` 导入为 `/Game/Environment/Meshes/SM_CrestFoamGrid`。
   - ★ **UE 的 OBJ 导入会把 Y 取反**（实测 bounds 从 [-9000,600] 变成 [-600,9000]）→ 生成脚本里把 Y 写成反号（导入后才是 y∈[-9000,600]）。
   - ★ 不能用 `/Engine/BasicShapes/Plane`：只有 1 个四边形 → WPO 只有 4 个顶点；必须细分网格才能逐顶点抬到浪面。
2. **材质 `M_CrestFoam`**（Unlit + Translucent + TwoSided，39 节点）：
   - `Custom`（HLSL）**HeightWPO** → `float3(hx, hy, h + 1.5)`；`Custom` **Crest** → `float saturate((hn − bias)/width) · saturate(depth/30)`。
     两段共用 `hls_common()`：世界 XY → `bend(x)` → 分段线性 `gz(y)`（与 water44 的 CTRL 剖面同）→ `depth=max(0,−10−gz)` →
     `att=1−exp(−depth/225)`（mask 450/2）→ **9 个波求和**（`water52` 直接读 Ocean 的 `gerstner_waves`：`wave_length/amplitude/steepness/direction`，含 ripple）；
     `hn = w/ΣA`（ΣA≈166）。
   - 阈值：`bias = 0.33 − 0.20·saturate(1−depth/120)`（近岸更容易冒）；`width=0.26`；`depth<30cm 不出`（水线边浪太小）。
     **0.55 时只有 2~3% 面积冒白 → 肉眼看不出；0.33 才够看见**（numpy 模拟 `_downloads/crest_stats2.py` + 截图）。
   - 泡沫纹理 `T_WaterFlow_01_Foam_Tiled`（世界 UV / 380cm + 时间漂移）→ `fA=saturate((R−0.20)·1.9)`；`alpha = crest·(0.30+0.70·fA)·0.9`；
     emissive = 淡紫白 × (0.82+0.18·fA)。
   - **WPO 连接**：`EMaterialProperty::MP_WorldPositionOffset` 是 `UMETA(Hidden)` → Python 的 `unreal.MaterialProperty` 枚举里**没有**
     `MP_WORLD_POSITION_OFFSET`（值 = 12；`cast(12)` / 传整数都报错）→ 写了 C++ helper
     `UDreamMaterialTools::ConnectWorldPositionOffset(UMaterial*, UMaterialExpression*, int32)`（`DreamMaterialTools.cpp`：
     直接 `Material->GetExpressionInputForProperty(MP_WorldPositionOffset)->Connect(OutputIndex, Expression)`）。
3. **Actor**：`CrestFoamOverlay`（StaticMeshActor @ (0,0,−10)，SM_CrestFoamGrid，M_CrestFoam，Movable，无阴影）。

**调试过程（给后来者省时间）**：
- 第一版覆盖层完全看不见 → 逐级排查：crest 换成常量 0.8 + WPO 抬高 60cm → 看到了（网格/材质/材质槽 OK）；
  保留 crest 公式但 WPO 固定 40cm → 仍看不见；crest 换成 `hn·0.5+0.5` → 一大片白（WP/T 输入有值）；`p.x/15000+0.5` → 有左右梯度（WP 正常）。
  → 公式没问题，**是阈值 0.55 太严**（hn 分布 σ≈0.33，>0.55 只占 2~3% 且只在个别带）→ 0.40、0.33 后可见。
- **WPO 要包含 ripple**：只算 6 个涌浪时，近岸白沫被水面盖住（3 个 ripple ±5cm，加起来 ±12cm 的高度误差 > +1.5cm 余量）；
  改成从 Ocean 读全部 9 个波（`water52` 动态读 `gerstner_waves`）后，Z_OFFSET=1.5cm 即可稳定露出。
- 材质里 `WorldPosition` 同时接两个 Custom（多个 consumer 允许）；`MPC_Water.Time` 的 `ParameterId` 是 protected、Python 设不了 → 用 `MaterialExpressionTime`
  + 一个 `Time Offset` 标量参数（默认 0）留着以后对齐相位。

**已知不足**：泡沫偏「细碎白丝」不是白浪团；只在近岸 90m 覆盖；`Time Offset` 参数留给以后对齐相位；没有飞沫 / 碎浪翻卷（Niagara）。

### 13.5 湿沙带（M_Sand_Final，第八轮）

`water44_landscape.py::build_sand_world_uv()` 里加了一个 Custom 节点（输入 WorldPosition）：
```
d = y − bend(x)                                   # 与岸线同一组 SHORE_BEND
wet = saturate(d/25) · saturate((115 − d)/85)     # d∈[0,25] 全湿 → d≥115 干沙
```
- 基色 ×(1 → 0.74)（`lerp(1.0, 0.74, wet)` 乘在原 base color 上）
- roughness `lerp(0.93, 0.42, wet)`；specular `lerp(0.10, 0.32, wet)` → 湿沙更深、更亮滑（夕阳下一条细长反光带）
- ★ **坑：wet 不能对水下（d<0）生效**。第一版 wet 没乘 `saturate(d/25)` → 水下沙也变湿 → 水下沙的 GGX 高光通过 SLW 折射透出来
  → 水面中间出现一大片白亮反光（`r8_u_user`）。加 `saturate(d/25)` 把湿限制在岸上（d>0）后正常（`r8_v_user`）。
- 带宽：全湿 25cm + 渐变 85cm = 110cm，与 swash 前缘最大 +60cm 匹配（白沫退下去时露出的沙是湿的）。

### 13.6 swash 与涌浪同周期（`M_ShoreFoam`，第八轮）

- `SWASH_PERIOD 6.5 → 4.1`：主涌浪 L=26m 的周期 `T=√(2πL/g)=4.08s` → 白沫涨落和涌浪同一节奏。
- `SWASH_PHASE=0.255`；`ph = frac(t/T + SWASH_PHASE)` → 白沫涨到最高（`ph=RISE_FRAC=0.34`）发生在 `t=(0.34−0.255)·4.1≈0.35s`
  → 比「波峰到岸（t=0）」晚 ~0.35s。（波相位 `k·y−ωt`：所有波在 t=0 时波峰都在 y≈0，即岸线。）
- **注意**：`MaterialExpressionTime`（世界时间）与水体时间（WaterSubsystem 从 0 累加的 `NonSmoothedWorldTimeSeconds`）是两个时钟，
  这里按「都从世界开始计时」做了同相假设，还没做严格核对；如观感错位，可微调 `SWASH_PHASE`（每 0.025 ≈ 0.1s）。
  同理 `M_CrestFoam` 的 `Time Offset` 可用来对齐白沫与真实浪面。
- 另：衰减 `1−exp(−depth/(mask/2))` 在水线（depth=0）正好是 0 → **浪不会把水线推上沙滩**（水线仍钉在 y=bend(x)）；
  swash 只是白沫 + 湿沙的「视觉洗岸」——这是插件衰减公式的固有特性，记下来。

### 13.7 最终状态（第八轮结束）

| 项 | 值 |
| --- | --- |
| Ocean | `target_wave_mask_depth=450`；`UDreamShoreWaveGenerator`（L=2600/A=60/S=0.32 + 3 ripple，seed 17）→ 9 个缓存波 |
| MI_Ocean_Beach_Landscape | Enable Ocean Foam=False；Height Bias=−1；其余同第五轮（Water Specular 0.65 / Fresnel 0.55 / Roughness 0.06；Absorption / Scattering 同前）|
| DefaultEngine.ini | `r.GenerateMeshDistanceFields=False`（本轮开过试内置泡沫 → §13.3 结论 → 关回）|
| 岸线白沫带 | `M_ShoreFoam`（v3 + swash 4.1s / 相位 0.255）；`ShoreFoam` 平面同前 |
| 浪尖白沫 | `M_CrestFoam` + `SM_CrestFoamGrid` + `CrestFoamOverlay`（@(0,0,−10)；网格 600m×96m）；opacity 0.9；bias 0.33 |
| 湿沙 | `M_Sand_Final`：`wet=saturate(d/25)·saturate((115−d)/85)`；基色×0.74；rough 0.42；spec 0.32 |
| 新代码 | `DreamShoreWaves.h/.cpp`（UDreamShoreWaveGenerator）、`DreamMaterialTools.h/.cpp`（ConnectWorldPositionOffset）|
| 新脚本 | `water51_swell.py`（浪/mask/MIC 单步调参器，env 驱动）、`water52_crestfoam.py`、`gen_foam_grid_obj.py` |
| 新资产 | `/Game/Materials/M_CrestFoam`、`/Game/Environment/Meshes/SM_CrestFoamGrid`（源 OBJ 在 SourceArt/Environment/Generated）|
| 复现 | `Rebuild-Project.ps1 -Force` → `Run-EditorScript.ps1 -Script scripts\ue\water44_landscape.py -DoneFile _downloads\p93_done.txt`（末尾自动 water50 + water52）|

### 13.8 新图（第八轮，40–45）

见 `docs/reports/water-plugin/README.md`：40 user / 41 side / 42 eye / 43 wide / 44 close / 45 phases（4 相位 2×2，11/12/13/14s）。
对照：`37`（上一轮 user）→ `40`（本轮 user）；`38`（上一轮 side）→ `41`。

### 13.9 下一步（留给下一轮）

- 浪尖白沫再「实」一点：更大的 crest 阈值/宽度的整形（现在偏细碎），或叠一层柔的「浪花雾」；可以调 `M_CrestFoam` 的 `Time Offset` 做严格同相对齐。
- 远水淡紫 vs 浪强的取舍：mask 450 下远水比 900 时略深；若用户觉得远水不够淡，可试 500–550 + 更大 amplitude。
- 湿沙反光是否过强：`M_Sand_Final` 里 `wet` 的 spec 0.32 / rough 0.42 可调。
- 浪尖白沫只覆盖近岸 90m；更远的海面没有白沫（可以扩网格或降低阈值带）。
- 飞沫/浪花（Niagara）、碎浪的翻卷几何、泡沫随水深变浅更密等。

---

## 14. 第九轮（2026-12-19）：把「水线」做真——水膜 + 泡沫团 + 湿沙镜面 + 浪冠白线

> 状态：**方案 12-19 凌晨与用户确认（「就按这个来」），当晚实施并完成**（R9-1/R9-2/R9-3/R9-4 落地；「压暗浪前脸」未做；
> 翻卷浪壁按约定留 R10）。结果见 14.5–14.10；计划（14.1–14.4）保留原样作记录。
> 用户 12-19 反馈（附 3 张参考 + 3 张划线截图）：**「岸边的海浪视觉上依旧是平面的；你看一下我画线的部分，截断的边缘很平滑，很突兀」**；
> 「按你的意思来」。
> 用户参考图（**不入库**，存 `_downloads/user_r9/`：`ref1-blue-illustration.jpg` / `ref2-sunset-anime.jpg` / `ref3-sunset-photo.jpg`；
> 划线截图 `cut1/2/3.png`，放大 `cut*_zoom.png`）。

### 14.1 红线是什么：Ocean 平面 ∩ 沙面的几何交线被露出来了

放大 `cut2/cut3` 看：红线以上是水、以下是沙，**中间没有任何过渡**。这条线 = `z=−10` 水面与地形求交的 `y=bend(x)`：

1. **为什么平滑**：近岸 WPO 衰减到 0（`1−exp(−depth/225)`，depth=0 → 0）→ 水面在岸边严格平；交线是一条解析曲线
   （`SHORE_BEND` 只有 70m / 19m 两个正弦，没有 1m 以下的起伏）→ 天然无限光滑。
2. **为什么突兀**：Single Layer Water 在 depth=0 处是硬边，没有「薄水膜」过渡；本该起过渡作用的湿沙带
   （rough 0.42 / spec 0.32）在画面里几乎看不出（`cut2_zoom` 只有一条极淡的紫带）。
3. **为什么会被看到**：`M_ShoreFoam` 只在 `cov` 窗口有泡沫；swash 低相位（`edge=10+35·sin` 为负）时泡沫整体退到靠海一侧，
   **泡沫没盖到的水线就露出裸交线**。划线三张正是「泡沫退了、线露出来」的那段。放大 `cut1` 还能看到泡沫边缘是阈值切出来的硬边/折线感。
4. **水线不动**：depth=0 处波幅为 0 + 水线钉在 `y=bend(x)` → 每次退潮这条线就露一次 = 用户说的「截断」。
   → 前几轮一直在「往上面加泡沫」，**从没替换过这条边**。

### 14.2 三张参考的共性（要照着做的视觉语言）

| # | 参考 | 读到的要点 |
| --- | --- | --- |
| 1 | 蓝调插画 | 水边 = 湿沙 → 薄透明水膜 → **团块状白沫**（菜花团/蕾丝边/残沫），**没有一条光溜溜的水沙交界**；海面是深浅青蓝的色带 + 零星白沫 |
| 2 | 动漫风夕阳 | 海面 **2–4 道平行于岸的浪冠白线**（浪面暗、浪冠亮）→ 才有「一排排涌来」；**湿沙是镜子**（整片反夕阳）；白沫被夕阳染暖 |
| 3 | 写实夕阳 | 同上：碎浪白冠 + 薄水膜冲滩 + 湿沙反光；可作为物理合理性的对照 |

### 14.3 第九轮计划（用户已确认「就按这个来」）

**一句话：把水线藏进一层「会动的浅水膜 + 泡沫」里——让可见的水边由我们的不规则前缘决定，而不是地形交线。**

| 子项 | 做法 | 治什么 |
| --- | --- | --- |
| **R9-1 水膜条带（核心）** | 新的近岸条带**贴地形走**（沿 bend(x)，每 0.5–1m 一格，z 跟沙面 +2.5cm，水下段可 clamp 在水面之上），**取代现在 z=−9.75 的白沫平面**。材质三层：① 半透明浅水膜（青绿染色 + 菲涅尔/高光，从海里一直盖过交线）；② 前缘 = 不规则、会进退的边（4.1s，爬滩 60–90cm；米级舌瓣 + 几十厘米缺口 + 厘米级蕾丝 3 个尺度噪声）；③ 前缘白沫团 + 残沫。**只要 `d=0` 处膜的 alpha 足够实，几何切线就永远看不见** | 红线「截断」、水线不动 |
| **R9-2 泡沫团** | 新做菜花团泡沫（程序生成团块贴图，3 个尺度；软边、有厚度、零星小泡）；残沫留沙上渐隐；不再用阈值切硬边 | 泡沫像剪纸/细丝 |
| **R9-3 湿沙镜面** | wet 带 rough 0.42→~0.14、spec 0.32→~0.5；边界随涌浪最大爬高 + 不规则；潮线最亮最湿、向岸 1m 渐干 | 过渡「突兀」；参考 2/3 的镜面反光 |
| **R9-4 浪冠白线**（有余力） | `M_CrestFoam` 从零散白点 → 15–50m 内 2–3 道**成排的团块状浪冠白线**（连续但有缺口、近岸更宽更密），跟波峰朝岸推；压暗浪前脸 | 海面的「平面横纹」感 |

**验收标准**（用用户截图那个机位 = 游戏默认第三人称跟随相机；一个 4.1s 周期取 6 帧）：
- 任何一帧都看不到连续、光滑、裸露的水/沙交线；
- 水边是花边（米级舌瓣 + 几十厘米缺口 + 厘米级泡沫），前缘真的在爬在退（≥40–60cm）；
- 泡沫是团、不是丝；无折线切边；
- 湿沙有镜面反光；浪冠 2–3 道白线推进；
- 现有光路、青绿浅水、淡紫远海**保持不变**。

**边界**：R9 只做水边 + 浪冠白线，**不做 ref2/3 那种真正翻卷的浪壁**（另一个「浪壁」层，R10 看情况）。
**不改** mask/振幅/现有 Ocean 参数；不引入付费插件。

### 14.4 开工前待办 / 细节

- `Shot-Play.ps1` 加「默认跟随相机」拍照模式（目前 `-View` 必填；用户截图是游戏默认第三人称相机：`CameraBoom` arm 320 / SocketOffset (0,40,40)）。
- 验收机位 = 用户划线的默认相机（需确认，但先按默认做）；另保留固定机位对照。
- 待用户确认（不阻塞）：① ref1「温柔浅滩」vs ref2/3「有浪冠/碎浪」谁优先 → 默认先用 ref1 的水边语言 + ref2 的浪冠白线；
  ② 颜色维持现在的淡紫黄昏，只在光/泡沫上略加暖，不整体改金橙夕阳；③ 有屏录更好（无则多相位截图代替）。
- 旧资产：`ShoreFoam` 平面（`/Engine/BasicShapes/Plane`）与 `M_ShoreFoam` v3 → R9-1 上线后退役（保留脚本可回退）。
- 新资产/脚本预计：`gen_shore_strip_obj.py`（或直接程序化 mesh）、`water53_shorefilm.py`、新泡沫团贴图（`gen_foam_clump.py` 之类）。
- 参考图不入库（来源/许可不明；已存 `_downloads/user_r9/`，`.gitignore` 已忽略 `_downloads/`）。

### 14.5 实施结果（2026-12-19 晚完成）

**新增 / 修改的文件**

| 文件 | 作用 |
| --- | --- |
| `scripts/gen_foam_clump.py` → `SourceArt/Environment/Generated/T_FoamClump.png`（1024² RGBA，可平铺） | **菜花团泡沫场**：R=mass（9/18/36 格三尺度 worley 团 + fbm）、G=lace（孔洞/腐蚀）、B=bubbles（稀疏细泡）；固定 seed 20261219；`_downloads/foam_lab/final_preview.png` 有示意 |
| `scripts/gen_shore_noise.py` → `T_ShoreNoise.png`（512×8 RGBA） | **前缘 1D 噪声**：R 舌瓣 ~280cm / G 缺口 ~100cm / B 蕾丝 ~35cm / A 疏密 ~350cm（带限随机 Fourier → 秩归一到均匀 0..1；tile=1400cm；8 行相同） |
| `scripts/gen_shore_strip_obj.py` → `SM_ShoreFilmStrip.obj`（11556 顶点 / 11200 quads） | **贴地近岸条带**：x∈[−400m,400m] 每 2.5m；d=y−bend(x)∈[−170,+180] 每 10cm；`z=max(profile(d),−10)+2.5cm`（水下段 clamp 在水面之上，沙上段贴沙面）；OBJ Y 取反 |
| `scripts/ue/water53_shorefilm.py` → `/Game/Materials/M_ShoreFilm`、`/Game/Environment/Meshes/SM_ShoreFilmStrip`、actor `ShoreFilm` @ (0,0,0) | **核心**（约 50 节点）：导入 T_FoamClump/T_ShoreNoise + 网格，建材质，删除旧 `ShoreFoam` actor；
| `scripts/ue/water52_crestfoam.py`（改） | M_CrestFoam 换 T_FoamClump 团块白沫（14.7） |
| `DreamBeachGameMode.cpp` + `Shot-Play.ps1` | **`-DreamFollow=pitch,yaw` / `-FollowCam "pitch,yaw"`**：不设固定机位，用默认第三人称 SpringArm 相机（只 `SetControlRotation`）；`-View` 改可选（二选一）。`Shot-Play.ps1` 另加 `.EXAMPLE` |
| `water44_landscape.py`（改） | 湿沙改「镜面湿沙」（14.8）；末尾自动调用 water53（不再 water50；water50/M_ShoreFoam 保留作回退） |

**M_ShoreFilm（Unlit / Translucent / TwoSided；一个主 Custom 返回 float4 = rgb + alpha）**

- **前缘 e(x,t)**：`ph=frac((T+0.32·sin(x/640+0.7))/4.1+0.255)`（同旧 swash：4.1s / 0.34 快涨 / 0.255 相位；加 x 向 0.32s 到达差）；
  `wave=up·down`；`e = 34 + 66·wave + ((N.r−.5)·36 + (N.g−.5)·16 + (N.b−.5)·6)·(0.55+0.45·wave)`
  → 最小 ≈18cm、最大 ≈129cm：**低潮时也 > 前缘淡出宽度 16cm → d=0 的几何切线永远被水膜盖住**。
- **水膜 film**：`filmSea=saturate((d+60)/30)`（海侧渐入）·`filmEdge=saturate((e−d)/16)`（前缘 16cm 淡出）·`lerp(1, 0.34, saturate((d−6)/30))`（沙上变薄，THIN=0.34）；
  `filmCol = AQUA_(0.26,0.34,0.45) × (0.94+0.12·N.g)`（淡紫青——接近浅水边缘色，见 14.6）。
- **泡沫团**：`u=e−d`；`covFront=saturate((u+26)/24)·saturate(1−(u−8)/34)`（浓带，u=8..42）；`covTrail=0.50·saturate(1−(u−34)/85)·saturate(u/18)`（向海拖尾斑块）；
  `res=0.55·saturate(1+u/48)·saturate(−u/8)`（前缘以上残沫）；`cov=max(...)·(0.70+0.60·NA)`（沿岸疏密）；
  `thr=1−cov·0.98`；`clump=smooth((C.r−thr)/0.16)`；`holes=0.28+1.45·C2.g`；`bub=C.b+0.55·C2.b`；
  `foam=min(sat(clump·(0.50+0.50·holes) + bub·(0.25+0.75·cov)·0.85)·0.95,1)`；
  UV 的 v 用 **`d−e`**（纹理随前缘走，不滑动）；3 个采样：C（tile 340cm）/ CS（v+0.045 假光照）/ C2（tile 132cm 细层）。
- **合成**：`a=1−(1−filmA)(1−foam)`；`col=(filmCol·filmA·(1−foam)+foamCol·foam)/max(a,0.001)`；foamCol = 淡紫白 × 浮雕 shade。
- 可调：标量 `Time Offset`；环境变量 `DREAM_FILM_*`（AQUA / THIN / FOAM_OPACITY / FOAM_THR / EDGE_MIN / EDGE_SPAN / FOAM / DEBUG）只用于 A/B，最终值写回常量。

### 14.6 迭代 A/B：为什么水膜是「淡紫青」不是「青」

| 版 | AQUA（线性） | THIN | 泡沫拖尾 | 观感（同机位） |
| --- | --- | --- | --- | --- |
| v1 | (0.35,0.55,0.68) | 0.24 | 78cm | 过亮 + 整条**奶白带**（拖尾泡沫把水膜糊满）→ 还是平 |
| v2 | (0.20,0.43,0.56) | 0.10 | 30+残沫 | 变成一条**饱和青带**（比周边浅水青太多），且与泡沫之间**断档**（青带→湿沙→泡沫） |
| **v3（采用）** | **(0.26,0.34,0.45)** | 0.42→**0.34** | 34 + trail 0.50 | 水膜变淡紫青、连续铺到泡沫前缘；泡沫带变密（FOAM_THR 0.92→0.98） |

**为什么不能照抄「青」**：用 `DREAM_FILM_DEBUG=3`（把 d 画成灰度）标定屏幕上的 d 分布（pitch −8 / PlayerAt 250,360，x=250 一列）：
- d=0 在屏幕 y≈504；d=+100 ≈ y≈630；d=−100 ≈ y≈480（d<−100 灰度=0 的黑带顶边在 y≈452 → d≈−170 的条带起点）。
- **Ocean 在 d∈[−100, 0] 的浅水区是淡紫/近沙色**（depth 0–2cm → SLW 几乎透明，露出沙色），青色只在更远（d≲−130）才出现。
  → 水膜若按「青色」画，就会在淡紫的浅水边缘上多出一条青带（v2 实测）。所以 AQUA 向浅水边缘色靠（淡紫青），
  让「水」的观感来自**前缘泡沫团 + 渐隐 + 湿沙**，而不是一条色带。
- 拖尾：v1 的 78cm 拖尾让整条带变奶白；v2 收太短（30cm）又断成两截 → v3 折中（浓带 34cm + 0.50 低覆盖拖尾斑块）。

**新坑（也写进 `docs/11` §0）**：
1. **UE 的 Custom 节点代码被插进函数体，不能定义辅助函数** → `function definition is not allowed here`（hash/vn 都不行）。→ 噪声改成采样 `T_ShoreNoise` 小贴图（更便宜）。
2. **Custom 输入接 TextureSample 的默认输出是 float3**（写 `.a` 报 `vector swizzle 'a' is out of bounds`）→ A 通道要用
   `MEL.connect_material_expressions(ts, "A", custom, "NA")` 单独连成一个标量输入。
3. `blueprint_get_size_x()` 在**导入同一进程**里读到 32×32（缓存未刷新）；**另起进程**读回才是 1024×1024 / 512×8（`_downloads/verify_r9.py`）。
4. 调试开关 `DREAM_FILM_DEBUG`：0 全关（基线对照）/ 1 只水膜 / 2 只泡沫 / 3 d 灰度图 / 4 e 灰度图。d 灰度受 tonemap 压缩（灰度不能精确反算），
   用「0 值黑带边界 + 粗略灰度」定位 d=0 已足够。
5. 另：`DREAM_FILM_*` 在 `water53` 里是 import 时读环境变量 → 运行 `Run-EditorScript.ps1`（新进程）时在调用前 `$env:DREAM_FILM_DEBUG="3"` 即可；测完要**不带 env 重跑**一次把材质还原。

### 14.7 R9-4 浪冠白线（M_CrestFoam 改）

- 旧：插件细丝泡沫图 + `crest=saturate((hn−0.33)/0.26)` → 零散小点（`40/45` 里几乎看不出「一排排」）。
- 新：`T_FoamClump` 三采样（tile 420 / 160 / 假光照偏移 v+0.045）+ `crest_foam_code()` 一个 Custom(float4)：
  `cov=CREST`；`thr=1−cov·0.95`；`clump=smooth((CR−thr)/0.16)`；`holes=0.25+1.5·CL`；
  `foam=min(sat(clump·(0.45+0.55·holes)+bub·(0.25+0.75·cov)·0.8)·0.92,1)`；`shade=0.85+0.35·sh+0.22·glint`（同岸线浮雕）。
- 参数：`CREST_BIAS 0.33→0.26`、`CREST_WIDTH 0.26→0.30`、`NEAR_BONUS 0.20→0.22`、`DEPTH_GATE 30→25`、`OPACITY 0.90→0.92`。
- 结果：中近距离出现 1–2 道成排的白色团块浪冠（`47/48/50/51`），跟着波峰走；仍偏「连续白带」，没有「浪壁变暗 / 卷唇」。
- 未做：**压暗浪前脸**（要改 Ocean 着色或加半透明暗带，风险高，留 R10）。

### 14.8 湿沙镜面（M_Sand_Final，R9-3）

- `wet_code`：`edge=128 + 16·sin(x·2π/510+1.0) + 7·sin(x·2π/113+2.2)`；`wet=saturate((d+10)/12)·saturate((edge−d)/75)`（d<−10 强制 0 —— 保持上一轮「水下不湿」的坑）。
- 数值：基色 ×0.66；rough 0.42→**0.10**；spec 0.32→**0.60**（A/B 过 0.16/0.55 与 0.06/0.60，差别不大；最终取 0.10/0.60）。
- 效果：湿带可见（比干沙深/偏粉）+ 夕阳高光斑（`47` 中心下方）；**没有达到 ref2/3 的「整片镜面」**——SkyLight 的反射在本场景偏弱，
  主要靠太阳高光；而且湿带一部分被水膜（alpha 0.34–1.0）盖住。→ 下一步可做（给 film 加假反射 / 调 SkyLight / 夜间）。

### 14.9 验收（`_downloads/verify_r9.py`，新进程读回）

```
[VR9] has ShoreFoam(old)=False  ShoreFilm(new)=True
[VR9] ShoreFilm loc=(0,0,0) mesh=SM_ShoreFilmStrip mat=M_ShoreFilm move=STATIC shadow=False
[VR9]   mesh bounds origin=(0.0,5.6,-6.90) extent=(40000.0,408.0,0.60)   → x±400m, y −402..413, z −7.5..−6.3
[VR9] T_FoamClump srgb=False TC_MASKS size=1024x1024
[VR9] T_ShoreNoise srgb=False TC_MASKS size=512x8
[VR9] Ocean mask_depth=450.0 waves=9 gen=DreamShoreWaveGenerator
[VR9] CrestFoamOverlay loc=(0,0,-10) mat=M_CrestFoam mesh=SM_CrestFoamGrid
```
（`MaterialEditingLibrary.get_material_statistics` 在本版 Python 不存在 → 看编译日志：最新编译没有 Failed；`M_Sand_Final` 等 3 个材质 blend/shading 属性读回正常。）
另：`46`（before）→ `47`（after）同机位对比；`48` 低机位；`49` 六相位（8.0 / 8.7 / 9.4 / 10.1 / 10.8 / 11.5s，2×3 裁剪 rows 390–605）；
`50` 固定机位（与 `40` 对比）；`51` 全景（与 `43` 对比）；`52` 特写。**新图 46–52 已入库**（`docs/reports/water-plugin/`，README 已索引）。
验收口径（`47`/`48`）：看不到裸露的光滑水线；水边 = 水膜渐隐 + 浪花前缘团块 + 湿沙过渡；`49` 里前缘泡沫带在爬/退（≈25–30px 行程）且舌瓣在变。

### 14.10 不足 / 下一步

- 水膜是 Unlit 半透明色块，**没有真实反射**（反射不了夕阳/云）；目前靠颜色 + 泡沫 + 湿沙高光。下一步可采样 SceneColor / 假天空反射（或并入水材质）。
- 湿沙镜面偏弱（14.8）。
- 浪冠白线偏连续、没有「浪壁压暗 / 卷唇」；**翻卷浪壁（ref2/3 那种）仍是 R10 候选**（要额外浪壁层/白色水墙 + 飞沫）。
- 水膜只覆盖 x∈±400m；残沫仍以贴图为主，无模拟。
- 待用户实机看动态（前缘爬退节奏、泡沫团大小、湿沙反光强弱）→ 再决定下一轮。

---

## 15. 第十轮（2026-12-19 深夜）：近岸「浪壁」——会卷的破浪

### 15.1 起点：用户说「直接上浪壁吧」

- 第九轮后我给的 R10 计划是「先小步」：P1 浪面明暗 → P2 碎浪白水带 → P3 水膜反射 → P4 飞沫；
  用户回：**「直接上浪壁吧」** → 跳过小步，直接做**真正的近岸破浪（会卷的浪壁）**。
- 为什么近岸「平」：Ocean 的 9 个浪在浅水被 `att = 1 − exp(−depth/225)` 衰减——
  `y=−4m` 处只剩约 4% 振幅，**0–26m 基本是一条平带**；远处浪冠白线（`M_CrestFoam`）只在
  `hn` 峰值（≈60m 外）出现，近岸 0–26m 是空窗。→ 不是白沫不够，是**近岸根本没有浪**。
- 目标（本轮）：一道从海上朝岸（+Y）推进的破浪——**暗青浪面 + 向前探出并向下卷的浪唇（overhang）
  + 唇顶团块白沫 + 唇下洒下的白水 + 到近岸碎成白水脊冲到水线**，接上第九轮的水膜前缘/泡沫带；
  **4.1s 一个循环**（与主涌浪同周期，节奏和远处浪冠一致）；机位 A（`-16,-90 / 250,480`）与
  B（`-8,-90 / 250,360`）都要好看。

### 15.2 为什么必须是「ribbon + WPO」：高度场做不出卷唇

- 高度场 `z=f(x,y)` 是单值的 → 唇不能「向前探出、悬在浪面之上」。需要的截面是：
  后坡 → 峰顶 → 唇顶 → 唇尖（前探 E、下卷 DROP）→ 浪面回脚（`WF < LF+E` ⇒ overhang）。
- **`SM_BreakerRibbon`**（`scripts/gen_breaker_ribbon_obj.py` → `SourceArt/Environment/Generated/SM_BreakerRibbon.obj`）：
  x∈[−250m, +250m] 每 1.25m（401 列）× 33 行 `u∈[0,1]`（后坡 6 / 唇顶 5 / 卷唇 8 / 浪面 13 段加密）
  ≈13.2k 顶点、12.8k quads。**u 写进 UV.y**（`vt i/nx, u`）；顶点本身只是一张斜板底稿
  （`y=−3200+3600u`、`z=−1000+2000u`），只为给包围盒一个覆盖目标的范围；**真正的世界位置全由 WPO 算**。
- **`M_BreakerWall`**（`scripts/ue/water54_breaker.py`）：Unlit / Translucent / TwoSided。
  两个 Custom：**WPO(float3)** 与 **主着色(float4)=rgb+alpha**，**各内联同一份 `shape_code()`**
  （同参数 → 顶点与像素逐位一致）。输入只有 `WP`（取 `WP.x`）、`T`（Time + `Time Offset` 参数）、
  `U`（TexCoord.y = u）。WPO：`wpo.x=0; wpo.y=(yc+ylocal)−WP.y; wpo.z=(−10+zrel)−WP.z`。
- **u 只能从 UV 插值里拿**（像素阶段的 WP 是 WPO 之后的，`y,z` 已经变了；x 没动 → x 用 `WP.x`）。
  UE 对 OBJ 的 UV V 翻转**无害**：`u' = 1−u` 只是同一条曲线的重参数化（点集不变；顶点和像素读同一份 UV）。
- Actor `BreakerWall`：StaticMeshActor @ (0,0,0)，MOVABLE、`cast_shadow=False`、`bounds_scale=2`、
  `translucency_sort_priority=5`；材质实例无（直接挂 M_BreakerWall），自带 `Time Offset` 标量参数（默认 0）。

### 15.3 最终几何/时间公式（`water54_breaker.py` 顶部常量；x=250 时 envx≈0.996）

| 常量 | 值 | 含义 |
| --- | --- | --- |
| `PERIOD` / `T0` | 4.1 / 0.02 | `sw=frac((T+T0)/4.1 + peel(x))`；与主涌浪同周期 |
| `HMAX` / `H_START` / `SHOAL1` | 112 / .32 / .30 | 峰高（z=0 起算，账面值，见 15.6 #1）；s=0 时 32% → s=.30 长满 |
| `BRK0` / `BRK1` | .795 / .905 | `brk=smoothstep(BRK0,BRK1,sw)`（白水铺开/唇收） |
| `HFALL0` / `HFALL1` / `BREAK_DROP` | .845 / .965 / .66 | `hfall`：**H 晚掉**（与 brk 解耦）；碎后 H 剩 34% |
| `EMAX` / `E0` / `E1` / `E_COLLAPSE` | 170 / .06 / .76 / .50 | 唇前探（v4：170；碎时只收 50%） |
| `E_THROW` / `EC2_0` / `EC2_1` / `E_COLLAPSE2` | 18 / .90 / .975 / .55 | brk 中段唇再前抛 18cm；尾段再收 55% |
| `LF0` / `LF1` | 34 / 16 | 峰顶→唇顶前探（`34+16·smoothstep(.45,.86,sw)`） |
| `WB` / `WB_BREAK` | 430 / 90 | 后坡宽；碎后收 90 |
| `WF` / `WF_BREAK` | 86 / 46 | 浪脚前探（< LF+E → overhang）；碎后 `86+46·brk^1.5` → 132（白水摊开） |
| `LIPTOP` | 14 | 唇顶再比峰高 14cm |
| `DROP_BASE` / `DROP_AMP` / `DROP_BRK` | .08 / .19 / .38 | `dropfac=.08+.19·ss(.40,.82,sw)+.38·brk`；`DROP=min(dropfac·(H+LIPTOP), H+LIPTOP−4)` |
| `UBACK` / `UTOP` / `ULIP` | .26 / .40 / .58 | 截面四段的分界 u |
| `SKIRT` / `SKIRT_RELIEF` | 32 / 10 | 整条截面下移 32cm（脚没入水）；碎后回抬 10 → `skirt=32−10·brk` |
| `DC0` / `DCSPAN` | −2612 / 2612 | `yc=bend(x)+(DC0+DCSPAN·sw)+waviness` → 6.37m/s（=主涌浪相速度） |
| `WAV1/WAVL1, WAV2/WAVL2` | 42/760, 18/250 | 峰线弯曲（±60cm） |
| `PEEL1/PEEL_L1, PEEL2/PEEL_L2` | .035/880, .018/290 | 沿 x 的相位差（±0.05 周期 ≈ ±0.2s → 不是整条同时碎） |
| `ENV_BASE/A1/L1/A2/L2` | .70/.26/2300/.10/640 | `envx`（一组组 set），clamp .30–1.08；`Hmax=112·envx` |
| `XHALF` / `XFADE` | 25000 / 3500 | x 两端各 35m 淡出 |

```
sw   = frac((T+0.02)/4.1 + 0.035·sin(x/880+0.4) + 0.018·sin(x/290+1.7))
yc   = bend(x) + (−2612 + 2612·sw) + 42·sin(x/760+1.2) + 18·sin(x/250+0.3)
envx = clamp(0.70 + 0.26·sin(x/2300+1.0) + 0.10·sin(x/640+0.3), 0.30, 1.08)
shoal= smoothstep(0,.30,sw); hfall=smoothstep(.845,.965,sw); brk=smoothstep(.795,.905,sw)
brkFoam = smoothstep(.745,.855,sw)
H = 112·envx·(.32+.68·shoal)·(1−.66·hfall)
E = 170·smoothstep(.06,.76,sw)·(1−.50·brk) + 18·envx·sin(π·brk)^1.2;  E *= 1−.55·smoothstep(.90,.975,sw)
LF = 34+16·smoothstep(.45,.86,sw);  WF = 86+46·brk^1.5;  WB = 430−90·brk;  skirt = 32−10·brk
dropfac = .08 + .19·smoothstep(.40,.82,sw) + .38·brk;  DROP = min(dropfac·(H+14), H+14−4);  lipZ = H+14−DROP

截面（q 为各段 0..1）：
  u<.26 : ylocal = −WB·(1−q);            z = H·q^1.5                   (后坡)
  u<.40 : ylocal = LF·q;                 z = H + 14·q²                 (峰顶→唇顶)
  u<.58 : ylocal = LF + E·q^1.25;        z = H + 14 − DROP·q³          (卷唇：先平抛，最后 30% 才下卷)
  else  : ylocal = (LF+E)(1−q) + WF·q;   z = lipZ·(1−q)^1.12           (浪面：从唇尖回到脚)
  zrel = z − skirt;  世界位置 = (x, yc + ylocal, −10 + zrel)
```

**相位表（x=250，envx≈0.996；「可见」= 扣掉 skirt；overhang 可见 = 唇尖到浪面与水面交点的水平距离）：**

| sw | brk | H | E | WF | 可见峰高 | 唇尖可见高 | 可见 overhang | 画面 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.45 | 0 | 111.6 | 99.5 | 86 | 93.6 | 82.6 | 32 | 远处小浪涌起（d≈−14m） |
| 0.58 | 0 | 111.6 | 142.1 | 86 | 93.6 | 74.2 | 62 | 浪壁抬起来、唇开始前探 |
| 0.66 | 0 | 111.6 | 160.6 | 86 | 93.6 | 67.4 | 74 | 白帽变厚、卷唇成立 |
| 0.74 | 0 | 111.6 | 169.6 | 86 | 93.6 | 62.0 | 81 | 纯卷唇（图 54 的机位 B 在 .78） |
| 0.80 | .01 | 111.6 | 169.6 | 86 | 93.7 | 59.6 | 81 | **纯卷唇（图 53）**·唇甩到最远（`r10_fin_A80`） |
| 0.84 | .37 | 111.6 | 155.0 | 96.1 | 97.3 | 45.9 | 63 | 唇下砸中、白水铺开 |
| 0.88 | .87 | 96.5 | 102.2 | 123.2 | 87.1 | 20.9 | 13 | 白水墙（图 57） |
| 0.90 | .99 | 79.4 | 85.7 | 131.6 | 71.3 | 10.8 | 1 | 整面白水、唇已砸进水里 |
| 0.94 | 1 | 46.2 | 59.3 | 132.0 | 38.2 | −0.9 | — | 低白水脊（图 58） |
| 0.96 | 1 | 38.3 | 43.1 | 132.0 | 30.3 | −3.7 | — | 白水脊冲到水线 |
| 0.98 | 1 | 37.9 | 38.2 | 132.0 | 29.9 | −3.8 | — | 淡出（FADE0=.975→1） |

**时间对齐（x=250，T 为世界秒 mod 4.1）**：sw=0（d=−26m）在 T≈−0.15；break 开始 T≈−0.99、结束 T≈−0.54；
`hfall` T≈−0.79..−0.30；白水到岸 sw .94–.98 在 T≈−0.43..−0.27；淡出 T≈−0.25..−0.15。
第九轮水膜前缘（x=250 含 `0.32·sin(x/640+0.7)=0.284` 的相位）在 **T≈−1.33 起涨、T≈0.06 最高**：
浪恰好在「前缘上涨」时碎，白水脊冲到水线（d≈0）时前缘已涨到 e≈95–100cm，水膜的 foam trail 接上白水。

### 15.4 迭代 A/B：四次修订（v1→v4）

- **v1（首版）**：`EMAX=125 WF=125 DROP_AMP=.55 BRK .77–.86 BREAK_DROP=.80 FADE0=.958`。
  `sw=.65`（`r10_p3.png`）= 一道带白帽的圆润涌浪（像浪，但不像「卷」）；`.82` 白水丘；
  **`.86` 碎后 H=22 → 可见峰高≈2cm → `sw≥.90` 白水完全消失**（白水到不了岸）。
- **v2**：`BREAK_DROP=.58 E=135 WF=112 碎后 DROP×.3 FADE0=.982` → 白水能撑到 `.92`
  （`r10_v2_A84/A88/A92`），但**卷唇仍读不出**。根因见 15.6 #1：**SKIRT 32 把整条截面下移** →
  账面 H=112 只露 92；唇尖可见高 = `H+14−DROP−32`，`sw≈.82` 后沉到水下；可见 overhang 只有 ~10–30cm。
- **离线形状实验室**（子代理 `breaker-shape`，产物 `_downloads/breaker_lab/`，**不入库**）：用
  numpy/PIL 透视预览 + 相机校准（`PARAMS.md`，含 ue0 / c1 / c2 / final 四组参数与相位表），
  给出两个候选并指出 SKIRT 口径问题。采纳的「候选 2」：`hfall` 晚掉、`DROP_AMP .19` 让唇尖留在
  水面以上、`E=170 + WF=86` 把唇甩出去、碎后 `WF→132/WB→340/skirt 回抬 10` → 白水脊 30–40cm 到岸。
- **v3**：采用候选 2（`r10_v3_*`）：卷唇出来了（`.78` 唇尖可见 +60cm、可见 overhang 81cm；
  `.84→.90` 唇尖 +46→+11 自己砸下；`.94` 可见峰高 38 到岸）；但泡沫偏「白毯」、暗面/唇下不够暗。
- **v4（最终）**：只改着色：`lipGlow` 只留唇顶（u .37–.54）、`under` 把唇尖/上浪面压暗 46%、
  `gloss` 挪到下脸、加 `spill` 白水舌 → 暗腔/卷唇更立体（`r10_fin_*`、图 53–60）。**几何参数未再改**。

### 15.5 着色与泡沫（M_BreakerWall 主 Custom）

- **体色**：`BODY_DEEP=(0.030,0.115,0.165)` → `BODY_TOP=(0.085,0.300,0.360)`（按 `topn=zrel/(H+14)` 混）；
  唇顶提亮到 `LIP=(0.36,0.62,0.60)`（`lipGlow`：u .37–.54）；**`under` 把 u .50–.68 压暗 ×0.54**（唇下暗腔）；
  `gloss`（u .68–1.0）给下脸一点反光；`body *= 0.86+0.28·C.b`（细泡纹）；`*= 0.80+0.38·N.g`（竖条）；
  `*= saturate(0.60+0.55·topn)`。`OPACITY=.86`。
- **泡沫**（与第九轮同一套菜花团配方）：`thr=1−cov·0.97; clump=smoothstep((C.r−thr)/0.16);`
  `holes=sat(0.25+1.5·C2.g); foam=clump·(0.50+0.50·holes)+bub·(0.20+0.80·cov)·0.85·sat(cov·4)`
  （×`FOAM_OP=.96`）。覆盖：`crestFoam=smoothstep(.42,.70,sw)`；
  `lipM`=u .24–.76 唇带；`covLip=lipM·(0.38+0.62·crestFoam)·(0.52+0.72·na)`；
  `covFace=brkFoam·faceM·(0.62+0.55·na)`（`brkFoam` 提前到 .745–.855 → 唇还在下砸白水就铺开；
  `faceM`=u .55–.90）；碎后 `brkFoam·lipM·(0.75+0.35·na)`；
  **`spill`** = u .59–.72 的白水舌 `·(0.20+0.55·N.g)·(0.55+0.45·na)`（N.g 沿 x 的 100cm 噪声 → 竖向条纹）。
- **假光照**：同 R9：`CS` = v 偏 `SHIFT_V=.045×tile` 再采 C 的 R → `dh=CS.r−C.r`；
  `shade=0.82+0.36·sat(.5+dh·2.6)+0.20·sat(dh·3.4)`，`×0.88+0.16·holes`；`FOAM=(0.95,0.93,0.99)`。
- **透明度**：`fadeEnd=1−smoothstep(.975,1,sw)`、`wrapFade=smoothstep(0,.03,sw)`；
  `bodyA=.86·sat((zrel+skirt−5)/24)·smoothstep(0,.07,u)·fadeEnd·wrapFade`；`foamA=foam·fadeEnd·wrapFade`；
  `a=1−(1−bodyA)(1−foamA)`；`col=(body·bodyA(1−foamA)+foamCol·foamA)/max(a,.001)`；`a*=xfade`。
- **纹理 UV**：主层 `u=x/300+0.010T, v=u·2.4+0.022T+0.11`；`CS`：v+.045；细层 `u=x/120+0.020T,
  v=u·5.2+0.038T+0.53`（T_FoamClump）；`T_ShoreNoise`：`u=x/1400+0.006T, v=0.31` → N；A 通道另连标量 NA。
- **为什么「暗面」还在**：唇尖前探 ~81cm 时，低于唇尖高度的脸被挡住，但**上浪面（u≈.58–.72）仍高于唇尖**
  → 相机看到的暗青带就是这一段 + 唇下暗腔；这是「卷」的几何表现（15.6 #4）。

### 15.6 坑（都踩过）

1. **`SKIRT` 口径**：`zrel=z−32`（整条截面下移），世界水面 z=0 对应 zrel=0 → 截面在水面处 z=32。
   **可见峰高 = H+LIPTOP−skirt；唇尖可见高 = lipZ−skirt**；用账面 H 算 overhang 会差 32cm。
   v1 就是这样「账面唇已卷、实际唇尖 sw≥.82 已在水下」。→ 以后要么用可见口径，要么只给底部加裙边。
2. **Custom 输入名 `NA` 重名**：输入叫 `NA`，代码里又写 `float NA=…` → `redefinition of 'NA'`；
   同时 `N.a`（TextureSample 默认输出是 float3）报 `vector swizzle 'a' is out of bounds`。
   → 输入仍叫 `NA`（从 tsN 的 A 通道单独连），本地变量改 `na`；**永远不要 `N.a`**。
3. **u 只能走 UV**：像素阶段 WP 已过 WPO（y,z 变了）→ x 用 `WP.x`，u 用 TexCoord.y；
   UV 被 UE 翻转无害（u'=1−u 重参数化）；`gen_breaker_ribbon_obj.py` 的 `U_SEGS` 只影响截面行密度，
   与材质里的 `UBACK/UTOP/ULIP`（u 的几何分段）互不依赖。
4. **「卷唇看不见」不是几何没做**：是口径（#1）+ 光照——v1–v3 唇顶/唇下都亮青 → 读成圆帽；
   v4 让唇顶亮、唇下暗（`under` ×0.54）+ `lipGlow` 只留唇顶，才有暗腔。
   另外**从机位 A 俯视 16° 时卷唇/暗腔不如机位 B 低机位明显**（镜头越低越像「墙」）。
5. **白水「缩水」到不了岸**：H 随 brk 同步掉 → H 掉太早太狠 + DROP 随 H 缩 + 唇尖沉水下。
   → `hfall` 晚掉、`BREAK_DROP=.66`、`DROP_BRK` 提前下砸、`skirt` 回抬、`FADE0=.975`、`wrapFade`。
6. **wrap 拉伸面**：`peel±.053` 让 x 列在 sw≈.96–1 跨周期，相邻列 yc 差 26m（一条 y≈bend、一条 y≈bend−26m）
   → 用 `wrapFade=smoothstep(0,.03,sw)` 把两端 alpha 归零；`r10_fin_A98`（sw≈.98）实测没闪。
7. **`StaticMeshEditorSubsystem.set_material` 在本版 Python 不存在**（water52/53 也这样）→
   `smc.set_material(0, mat)`（component override）；日志里那行 `set_material via subsystem fail` 可忽略。
8. **相位可复现**：`DreamBeachGameMode.cpp` 的截图 lambda 现在多打一行 `(WorldTime=%.2f)`；
   实测 `WorldTime ≈ Delay + 0.61`（每次 ±0.01）→ `sw = (WorldTime+0.02)/4.1 + 0.0322 (mod 1)`；
   反解 `Delay ≈ 4.1·sw + 7.438`。本轮 22 张验收图全按此公式拍，实测 sw 记在 `_downloads/r10_final_times.txt`。
9. **`DREAM_BRK_FREEZE=<秒>`** 可把 Time 节点烘成固定时间（做「固定相位」A/B，不用猜 delay）；
   `DREAM_BRK_DEBUG=1..8`（u/sw/z 灰度、只要水体、隐藏、只要泡沫、H 灰度、灰模）、`HMAX/EMAX/WF/DROP/T0…`
   可临时 A/B；**测完必须不带 env 重跑还原**（默认值都在 `water54_breaker.py` 顶部）。

### 15.7 验收（`_downloads/verify_r10.py`，新进程读回；图 53–60）

- 图（`docs/reports/water-plugin/`，README 已索引）：
  **53** R10 最终·机位A·卷唇（sw≈.80）；**54** 机位B·卷唇（sw≈.78）；**55** 机位A 8 相位；
  **56** 机位B 8 相位；**57** 白水墙 A（sw≈.88）；**58** 白水到岸 A（sw≈.94）；
  **59** 动图 GIF（B 机位 13 帧×0.246s≈4.1s 一轮）；**60** 前后对比（47 R9 ↔ 53 R10 同机位）。
- `water44_landscape.py` 末尾现在自动调 `water53 → water52 → water54`；单独改浪壁跑
  `water54_breaker.py`（网格先跑 `gen_breaker_ribbon_obj.py`）。
- 中间迭代截图（`r10_p*` / `r10_v2_*` / `r10_v3_*` / `r10_v4_*` / `r10_fin_*`）只在本地
  `DreamBeach/Saved/Screenshots/WindowsEditor/`，**未入库**（`Saved/` 被忽略）；入库的是最终 53–60。
  实测相位见 `_downloads/r10_final_times.txt`（不入库）。
- 验收口径：53/54 一眼是「一排涌来的浪」而非平带（白帽 / 暗青浪面 / 亮青过渡三层）；
  55/56 能看到「远处小浪 → 长大 → 卷唇 → 下砸白水 → 白水脊到岸」；59 能看动态；
  60 与 47 同机位对照（47 的近岸是平的）。
- 不足 / 下一步：无飞沫/水雾粒子（Niagara）；白水是贴图不是流体模拟；只有一道主浪（没有第二道/卷唇喷嘴飞沫）；
  水膜仍无真实反射、湿沙镜面偏弱；从机位 A 俯视时卷唇/暗腔不如机位 B 明显；浪壁是 Unlit 假光（与整体粉彩风一致）；
  无角色/岸上物件交互。**等用户实机看动态**（卷唇读不读得出？白水到岸顺不顺？浪是不是太高/太少？）。

### 15.8 R11 方案确认（2026-12-20 凌晨；**已完成 → 见 §16**）

**用户对 R10 的实机反馈（12-20 00:02）**：
1. 有卷唇，但**很生硬**——「唇像雕刻的石像」；**塌得太急**；**白沫边缘太硬**。
2. **节奏太快**：速度和频率都快。
3. **到岸不太行**：浪和沫**完全分离**。

**用户拍板**：周期 **~8s**；**飞沫/水雾做**；远处 Ocean 主涌浪**按我的建议先不动**（只改近岸浪壁 + 水膜前缘）。

**R11 已确认方向（计划原文；完成后见 §16。其中「白水基面随沙面上抬 / 被沙埋」是误判，已在 §16.1 修正）**
- **A 节奏/相位**：`PERIOD` 4.1 → **8.0s**；`yc` 改非线性 `−2612·(1−sw)^p`（p≈1.15）→ 远处 ~4.5 m/s、近岸 ~3.5、碎后 2–3 m/s（**靠岸减速**）；
  `brk`/`hfall` 窗口 ~0.45s → **~0.9–1.2s**（先挂住再塌）；`peel` 放大（±0.2s → ±0.35–0.45s，从一侧卷到另一侧）；
  `water53` 的 `SWASH_PERIOD` 同步 **8.0s**、重定时前缘（白水到水线时 e≈35cm → 约 1.1s 涨到 ~100cm → 回落约 6s）。
- **B 做软（石像感 / 塌太急 / 边硬）**：唇形加**沿 x 的小尺度噪声**（前探 E、下卷 Drop、峰高 H 各抖 ±20–40cm，波长 1–3m）
  → 唇缘高低/前后不齐、局部撕开；**唇尖圆钝 + 内卷加厚**（不再是薄片一刀切）；碎裂拉长、先挂后塌；
  泡沫更碎（缺口更多、阈值过渡更宽、白水舌更长）；**轻量飞沫/水雾带**（随唇、同源 WPO + 噪声 alpha，纯材质；不好看就撤）。
- **C 接岸合一**：白水基面**随沙面上抬**（d>0 时 base=沙面 → 白水能冲上滩 0.5–1m，不再被沙埋）；⚠ 计划原文，后修正：白水没被埋，见 §16.1
  水膜前缘 e **重定时**（浪到才涨）；浓泡沫带向海加宽（`FOAM_EDGE_AHEAD` −26 → −55cm）+ 拖尾加长；
  白水淡出点与 e 对齐 → **卷唇 → 下砸 → 白水 → 爬滩 → 前缘泡沫带 → 退潮** 一条链。
- **D 不动**：Ocean 9 波配方（仍 4.1s）、`M_CrestFoam`、远景、水膜颜色/材质配方、调色。
  若实机仍觉得远处浪冠节奏快，再另做「Ocean 放慢（波长加长）」的 A/B。
- **E 验收**：机位 B 一整轮 GIF（8s ≈ 24 帧）、机位 A 相位条带、岸线衔接特写 3–4 帧、R10↔R11 同机位对比；
  `verify_r11`；文档 + commit + push。预计一个晚上 2–3h。

---

## 16. 第十一轮（R11）：浪壁做软 + 放慢到 8s + 接岸合一（2026-12-20 深夜）

> 用户 12-20 23:14「原计划R11吧」→ 按 §15.8 确认方案开工。**Ocean 9 波（4.1s）/ `M_CrestFoam` / 远景 / 水膜配色 / 调色都没动。**
> 代码：`scripts/ue/water54_breaker.py`（R11 常量 + 唇形噪声 + 泡沫软化）、`scripts/ue/water53_shorefilm.py`（前缘重定时 + 泡沫带加宽）、
> `scripts/gen_breaker_ribbon_obj.py`（网格加密）；新增 `scripts/gen_breaker_spray_obj.py`（飞沫带网格，**默认不建**，见 §16.5）。
> 交付图 **61–68**；`_downloads/verify_r11.py`；实际相位 `_downloads/r11_final_times.txt`（都不入库）。

### 16.1 先修正一个误判：「白水被沙埋」是错的

§15.8 当时写「白水基面随沙面上抬（d>0 时 base=沙面 → 不再被沙埋）」——**这个判断错了**：
- 冲滩区沙面只比水面高一点点（地形 profile：d 0→300cm 只升 2cm；d=+100 才高 ~0.7cm），
  而 R10 白水的可见峰高在 sw .92–.95 还有 30–40cm → 一直高于沙面。R10 末帧 `r10_fin_A98` 也能看到白水脊已压在岸上泡沫带上方。
- 「浪和沫分离」的真因是**时序**：R10 是 4.1s 周期、`SWASH_RISE=.34` → 前缘 e 在 T≈−1.3 就开始涨、到浪还没碎就到了 58–90cm
  （4.1s 里刚过 1/4），泡沫带（e−42..e+55）**跑在白水前面 50–90cm**；白水到水线时（sw≈.94）泡沫带已经涨到 ~90 并继续往滩上走，
  白水 `.975` 就淡出 → 两者只在边缘擦一下 → 看起来「完全分离」。
- R11 改法：**不动白水基面/几何**，把水膜前缘 e **重定时到「白水过水线之后才涨」** + 泡沫带向海加宽 55cm + 白水淡出延后到 1.0
  → 白水自己撞进泡沫带、再带着泡沫带一起爬滩（§16.4）。教训写进 `docs/11` §0 #36 / §2.8。

### 16.2 节奏（A）

- `PERIOD=8.0`（env `DREAM_BRK_PERIOD`）、`T0=0.0`。`sw=frac(T/8 + peel(x))`；x=250 时 peel=0.0362
  → T 轴：sw=.76→5.79s、.88→6.75、.95→7.31、1.0→7.71（接着 wrap 到 sw≈0 的远浪）。
- `yc = bend + DC0·(1−sw)^1.15`（`DC0=−2612`，`YC_POW=1.15`）→ 速度从 3.75 m/s（远）→ 3.0（浪壁）→ 2.5（碎后，近岸）
  （+ x 向 waviness ±60cm）；R10 是 6.37 m/s 匀速。**靠岸减速**。
- `brk` 窗 `.76–.88`（0.96s，R10 .45s）；`hfall` `.82–.95`（1.04s，R10 .49s）→ 先挂住再塌；
  `peel` ±(.040+.020) → 8s 下 **±0.48s**（R10 ±0.21s）→ 从一侧卷到另一侧更慢。`FADE0=.96`（淡出 0.32s，R10 .10s）→ 白水爬滩时慢慢化进泡沫带。
- 其余几何量（`HMAX=112`、`EMAX=170`、`LF 34→16`、`WF 86→132`、`DROP_BASE .08 / DROP_AMP .19 / DROP_BRK .38`、`SKIRT 32→22`）**不变**，只重定时。

相位表（x=250，取平均噪声；d=相对水线 y−bend，cm；「可见峰高/唇尖可见高」已扣 SKIRT）：

| sw | T(s) | 峰线 d | 白水前沿 d | H | E | WF | 可见峰高 | 唇尖可见高 |
|---|---|---|---|---|---|---|---|---|
| 0.45 | 3.31 | −1254 | −1168 | 112 | 100 | 86 | 94 | 83 |
| 0.58 | 4.35 | −904 | −818 | 112 | 142 | 86 | 94 | 74 |
| 0.70 | 5.31 | −595 | −509 | 112 | 166 | 86 | 94 | 64 |
| 0.74 | 5.63 | −496 | −410 | 112 | 170 | 86 | 94 | 62 |
| 0.78 | 5.95 | −399 | −312 | 112 | 167 | 87 | 94 | 58 |
| 0.80 | 6.11 | −351 | −259 | 112 | 160 | 92 | 96 | 50 |
| 0.84 | 6.43 | −258 | −143 | 107 | 119 | 115 | 96 | 30 |
| 0.88 | 6.75 | −169 | −37 | 79 | 85 | 132 | 71 | 11 |
| 0.90 | 6.91 | −126 | +6 | 62 | 85 | 132 | 54 | 5 |
| 0.92 | 7.07 | −84 | +48 | 48 | 77 | 132 | 40 | 0 |
| 0.95 | 7.31 | −24 | +108 | 38 | 50 | 132 | 30 | −4 |
| 0.97 | 7.51 | +22 | +154 | 38 | 38 | 132 | 30 | −4 |
| 1.00 | 7.71 | +59 | +191 | 38 | 38 | 132 | 30 | −4 |

→ 碎浪窗口 ~1.0s（sw .76→.90，T 5.8→6.9），白水从水线冲到 +190cm（T 6.9→7.7，0.8s），然后淡出、前缘泡沫带还在继续爬。
截图相位：`WorldTime=Delay+0.61`、`sw=frac(WorldTime/8+.0362)` → **`Delay≈8.0·sw+7.39`**（旧 R10 的 4.1 公式作废）。

### 16.3 做软（B）

- **x 向小尺度噪声**（`water54_breaker.py` shape_code）：
  `nx1=sin(x/137+1.9)+.65 sin(x/61+.4)`、`nx2=sin(x/233+.7)+.70 sin(x/97+2.2)`、`nx3=sin(x/389+2.6)+.50 sin(x/151+.9)`；
  `E *= 1+.13·nx1`、`dropfac *= 1+.22·nx2`、`H *= 1+.055·nx3`、`LF *= 1+.10·nx3`
  → 唇前探 / 唇尖下卷 / 峰高 / 唇顶前探沿 x **各自**起伏（±20–35cm / ±10cm 级），唇缘不再是一条整齐弧线的平移；白帽/白水边缘也随 nx2 有疏密。
- **网格加密**：`gen_breaker_ribbon_obj.py` x 1.25m→**0.5m**（401→1001 列）、u 33→**40 行**（唇/浪面更细）→ **40,040 顶点 / 39,000 quad**
  （`SM_BreakerRibbon.obj` 约 1.3→3.8MB）；不加密装不下 0.6–1.4m 的噪声。
- **泡沫软化**：`clump` 阈值过渡 `.16→.22`；`covLip × (.88+.20·nx2)`（唇缘泡沫断续）；`spill` `(0.24+0.60·N.g)`（白水舌更宽）；`holes` 不变。
  泡沫团仍用 `T_FoamClump` 3 采样 + `T_ShoreNoise`；没有换贴图/配色。
- **没做**：唇尖几何「圆钝 + 内卷加厚」（截面曲线没改，只做了噪声/慢塌/泡沫软/淡出延后）；**飞沫/水雾**（试了，见 §16.5）。

### 16.4 接岸合一（C）

`water53_shorefilm.py`：

| 常量 | R10 | R11 | 为什么 |
|---|---|---|---|
| `SWASH_PERIOD` | 4.1 | **8.0** | 跟浪壁同周期 |
| `SWASH_RISE` | .34（涨 1.4s） | **.1375（涨 1.1s）** | 白水到岸时才开始涨；之后 6.9s 慢退 |
| `SWASH_PHASE` | .255 | **.0431** | 让 e 的峰值落在 T≈8.4（x=250，含 xshift） |
| `EDGE_XSHIFT` | .32 | **.40** | 沿 x 的到达差 ±0.40s |
| `EDGE_MIN / EDGE_SPAN` | 34 / 66（→100） | **34 / 76（→110）** | 前缘最高再往滩上 10cm，接白水最大爬高 |
| `FOAM_EDGE_AHEAD / RAMP` | 26 / 24 | **55 / 40** | 浓泡沫带向海加宽；白水到水线时能「接住」它 |

时序（x=250）：T≈7.3 e 起涨（此时白水前缘≈+90cm，e+55=89 → 正好接住）→ T≈8.0 e≈98 → **T≈8.4 e=110**（泡沫带前沿≈165cm ≈ 白水最大爬高）
→ 之后 6.9s 慢慢退回 34。白水：T≈6.9 过水线、T 7.3 到 +108、7.7 到 +191 并淡尽（`.96–1.0`）。
旧 R10：e 在 T≈−1.3 就起涨（浪还没碎）→ 泡沫带一直在白水前面。新顺序：
**卷唇 → 下砸 → 白水铺开 → 白水过水线（撞进泡沫带）→ 白水低脊带着泡沫带一起爬滩 → 白水淡出、泡沫带到最高 → 慢退**。
（泡沫带与白水重叠的那 2–3 帧见 61/62/63 的 .92–.98。）

没动：`M_CrestFoam`、Ocean 9 波、远景、`AQUA`/调色、湿沙 `edge`（128±…，e 峰值 110 仍在内）、`THIN`、`FOAM_TAIL/TRAIL`。

### 16.5 飞沫 / 水雾（试过 → **本轮不交付**）

- 设计：第二个 actor `BreakerSpray` + `SM_BreakerSpray`（`gen_breaker_spray_obj.py`：x±250m 每 1m、10 行 v∈[0,1]）+ `M_BreakerSpray`
  （Unlit / Translucent / TwoSided）：WPO 复用 `shape_code()` 的整套相位，从唇尖 `(yc+LF+E, −10+lipZ−skirt)` 向上喷 `h≈10–72cm`、
  向岸 `24·brk`、加沿 x 的飘动；alpha 用 `T_FoamClump`（UV 用 x 与世界 z）+ `T_ShoreNoise` 的疏密，按 **世界 z 相对唇尖高度**淡入淡出
  （故意不用 v 做着色 → UV 被翻也不影响）。`SP_*` env 可调；`DREAM_BRK_SPRAY=1` 才建（默认清理旧 actor）。
- **现象**：只要这个 actor 在场，整屏被一张**巨大白幕**盖住（只留 BreakerSpray、删掉 BreakerWall/CrestFoamOverlay/ShoreFilm 也复现；
  把它的材质换成 `M_BreakerWall` 也复现；去掉 `translucency_sort_priority=6` 也复现）。**删掉它 / 不建它 → 画面立刻正常**。
- 已排除：不是 BreakerWall 自己坏（删它白幕仍在；删 spray 后 breaker 正常）；不是 sort priority；不是材质（换 M_BreakerWall 也白）。
  spray 的 test 版（绿常量 + 固定小带 WPO）在右上角能看到正常的小绿带 → 该 mesh 的 WPO 至少部分生效，白幕来源未定位。
  `set_actor_hidden_in_game(True)` 隐藏**不生效**（不能用来隔离，只能 destroy）。
- 结论：R11 **不做飞沫交付**；代码/网格保留（默认关），原因写入 `docs/11` §0 #38。下一步可试：**把飞沫带并进同一个 ribbon 网格**（追加 u>1 的行，
  用 `u<0 / u>1` 兼容 UV 翻转），或改用 Niagara / billboard sprite；或先查「第二个半透明 WPO actor」为何白幕（怀疑与网格导入/WPO 变体有关）。

### 16.6 验收（图 61–68；`_downloads/verify_r11.py`）

- **61** `r11-breaker-phases-A.png`：机位 A、10 相位（sw .45/.58/.70/.78/.84/.88/.92/.95/.98/.99），2×5 裁剪 rows 225–450；
  **62** `r11-breaker-phases-B.png`：机位 B、10 相位（sw .62/.70/.78/.84/.88/.91/.93/.95/.97/.98），2×5 裁剪 rows 280–560；
  **63** `r11-shore-merge-closeup.png`：A 机位岸线特写 4 相位（.92/.95/.98/.99，rows 270–480）→ 看白水如何撞进泡沫带；
  **64** `r11-motion-low.gif`：机位 B、**21 帧 ≈ 8.0s 循环**（approach .05→.68 每 ~.07 一帧 + build/break .74→.988 每 .02–.03 一帧；按实测 Δsw×8.0s 设帧时长）；
  **65** `r11-before-after.png`：R10 ↔ R11 同机位 A 对比（上：卷唇/碎浪；下：白水到岸）；
  **66** `r11-curl-follow.png`（A .78 全图）、**67** `r11-curl-low.png`（B .78 全图）、**68** `r11-whitewater-follow.png`（A .88 全图）。
- `_downloads/verify_r11.py`（新进程读回）：BreakerWall/ShoreFilm/CrestFoamOverlay/Ocean/WaterZone 在；**无 BreakerSpray**；
  mesh bounds x extent 25000；材质 Unlit/Translucent/TwoSided；`SM_BreakerSpray`/`M_BreakerSpray` 存在（备用）。
- 相机/参数：`Shot-Play.ps1 -FollowCam "-16,-90" -PlayerAt "250,480"`（A）/ `"-8,-90" -PlayerAt "250,360"`（B）；`_downloads/r11_final.ps1` 逐张拍，
  `_downloads/r11_compose.py` 拼图/对比/GIF。实际 sw 见 `_downloads/r11_final_times.txt`。
- 重拍：改完脚本跑 `water53_shorefilm.py`（只改前缘/泡沫带）或 `water54_breaker.py`（只改浪壁；网格先 `python scripts\gen_breaker_ribbon_obj.py`），再按上面相位拍。
- **画面结论**：A/B 相位条带里「卷唇 → 碎 → 白水 → 爬滩 → 泡沫带 → 退」现在是一条连续的链（.92 白水冲上滩后与泡沫带重叠，.95–.99 合成一条宽带）；
  8s 周期下远浪到卷唇前有 ~3s 的涌起铺垫（不再 4.1s 急吼吼）；唇缘高低/前后不齐、白帽有缺口（不再是整齐弧线）。
  **待用户实机验收动态**（8s 会不会太慢/太静？白水接岸顺不顺？石像感还剩下多少？）。

### 16.7 不足 / 下一步

- **飞沫/水雾没交付**（§16.5）；**唇尖圆钝/内卷加厚没做**（只做了噪声 + 慢塌 + 泡沫软 + 淡出延后）。
- Ocean 9 波仍 4.1s（按用户确认没动）→ **远处浪冠白线 4.1s 一轮，与近岸 8s 浪壁不同步**；如果实机觉得远浪「吵/抢戏」，
  下一轮可把 Ocean 放慢（波长加长 / 周期到 ~8s）做 A/B——这会影响整片海，需单独一轮。
- 白水仍是贴图不是流体；水膜无真实反射、湿沙镜面偏弱；无角色交互；从机位 A 俯视卷唇仍不如 B 明显。
- 试验残留：`SM_BreakerSpray` / `M_BreakerSpray` 资产与 `gen_breaker_spray_obj.py` 保留（本地，默认不会被 `water44` 建）；
  地图里**没有** BreakerSpray actor。

---

## 17. 第十二轮（R12）：平静海面（2026-12-21 夜）

> 用户 12-21 22:52 看图反馈：「先别做那种大波浪了，就做那种很平静的海，那种没有浪花的小波纹，海水在岸边慢慢起伏」；
> 贴了编辑器视口截图：红线以上（远海）还行；中间像**粘液**；黄圈白沫**不会消失**；「先保留这一思路」（大浪方案）。
> 次日逐项拍板：**Q1 A 远海原样保留 / Q2 B《轻呼吸》细纹+缓波 8–12cm / Q3 b 潮前缘薄软蕾丝边、退潮消失 / Q4 12s / Q5 A 素材只当参考自研 / Q6 保留 R11**。
> 需求确认稿：[`13-第十二轮需求-平静海面.md`](13-第十二轮需求-平静海面.md)。**R11 的脚本/网格/图 61–68 全部保留**（`water54` 默认关，`DREAM_BRK_ENABLE=1` 切回）。

### 17.1 先拆病根：三个症状各对应什么

| 用户看到 | 是什么 | 处理 |
|---|---|---|
| 红线上方「还行」 | 远海 Ocean 6 个涌浪（2600cm/60cm/.32）+ `M_CrestFoam` 浪冠白线 | **原样保留**（Q1 A）：swell 6 波、`M_CrestFoam`、mask 450 全不动 |
| 中间「像粘液」 | **R11 的浪壁** `M_BreakerWall`（Unlit/Translucent 一整条暗青+亮边、硬轮廓）压在大涌浪宽带上 | `water54` 默认关 → `BreakerWall` 从 `L_Beach` 移除（脚本/资产留） |
| 黄圈白沫「不会消失」 | `M_ShoreFilm` 的两个**常驻**项：`RESIDUAL=.55`（前缘前残沫）、`FOAM_TRAIL_GAIN=.50`（前缘后拖尾）→ 不管前缘怎么动，岸上永远有白斑 | 两项**归零** + 泡沫乘「潮汐活跃度」`act`（`e<~33cm` → 0）→ 退潮泡沫消失 |

### 17.2 改动（最终值）

**A. 浪壁撤下（`water54_breaker.py`）**
- 顶部 `DREAM_BRK_ENABLE` 默认 `"0"`：不建材质/网格，只把 `BreakerWall` / `BreakerSpray` 从 `L_Beach` 删掉并保存（`R11 breaker DISABLED ... removed actors: 1`）。
- `DREAM_BRK_ENABLE=1` → 走原 R11 流程（重建 `SM_BreakerRibbon`/`M_BreakerWall`/`BreakerWall`）。**注意**：R12 改了 `water53` 的 8s→12s 时序，单开 `DREAM_BRK_ENABLE=1` 只恢复浪壁、水膜仍是 12s；**完整 R11** = 提交 `d78f95b`（或 `git checkout d78f95b -- scripts/` 后重跑）。脚本/网格/材质/图 61–68 都在仓库。
- `water44` 末尾仍会调用 `water54` → 重建后默认保持「无浪壁」。

**B. 水膜 12s 慢涨慢退（`water53_shorefilm.py`）**

| 常量 | R11 | R12 | 说明 |
|---|---|---|---|
| `SWASH_PERIOD` | 8.0 | **12.0** | 12s 一轮 |
| `SWASH_RISE` | .1375（涨 1.1s） | **.21（涨 2.52s）** | 涨得慢、退 9.48s |
| `SWASH_PHASE` | .0431 | **.0657** | x=250：低潮 T≈10.68、峰值 T≈13.2（=T 1.2 mod 12） |
| `EDGE_XSHIFT` | .40 | **.60** | 沿 x 到达差 ±0.6s |
| `EDGE_MIN / EDGE_SPAN` | 34 / 76（→110） | **30 / 45（→75）** | 爬滩浅一点（R11 是 110cm） |
| `EDGE_AMP1/2/3` | 36/16/6 | **32/14/5** | 舌瓣/缺口/蕾丝略收 |
| `FOAM_EDGE_AHEAD / RAMP` | 55 / 40 | **24 / 26** | 泡沫只在前缘一条窄带 |
| `FOAM_TAIL / START` | 34 / 8 | **20 / 8** | 向海侧浓带收窄 |
| `FOAM_THR / SOFT` | .98 / .16 | **.93 / .20** | 更稀、更软（蕾丝感） |
| `FOAM_OPACITY` | .95 | **.82** | 薄一点 |
| `FOAM_TRAIL_GAIN` | .50 | **0** | 关掉拖尾残沫 |
| `RESIDUAL` | .55 | **0** | 关掉前缘前残沫 |

**潮汐活跃度包络**（main_code 新增）：
`act = smoothstep(0.06, 0.45, (E − EDGE_MIN) / EDGE_SPAN)` → `covFront *= act`、`foam *= act`。
`act=0` 当 e≤32.2cm（低潮 e=30）；`act=1` 当 e≥50.25（wave≥.445）。→ 只有高潮前后才看得到泡沫，退到低处**完全消失**（`RESIDUAL/TRAIL` 已 0，连 `bub` 的小泡也被 `foam *= act` 关掉）。

相位表（x=250，忽略噪声；`T` 为世界/材质时间约值；`e` cm；`act` 0..1）：

| T(s) | ph | wave | e | act | 画面 |
|---|---|---|---|---|---|
| 10.68 | .000 | .000 | 30.0 | 0.00 | **低潮**：只有水膜边 + 湿沙，**无泡沫** |
| 11.40 | .060 | .434 | 49.5 | 1.00 | 起涨，泡沫出现（薄蕾丝边） |
| 12.00 | .110 | .733 | 63.0 | 1.00 | 涨潮中 |
| 12.60 | .160 | .931 | 71.9 | 1.00 | 接近高潮 |
| 13.20 | .210 | 1.000 | 75.0 | 1.00 | **高潮**（泡沫带最宽，随前缘） |
| 14.40 | .310 | .980 | 74.1 | 1.00 | 退潮开始 |
| 16.00 | .443 | .894 | 70.2 | 1.00 | 退 |
| 18.20 | .627 | .676 | 60.4 | 1.00 | 退潮后段 |
| 20.50 | .818 | .353 | 45.9 | 0.85 | 快回到低处、泡沫变淡 |
| 21.80 | .927 | .145 | 36.5 | 0.12 | 只剩零星 |
| 22.68 | .000 | .000 | 30.0 | 0.00 | 下一轮低潮（≡10.68） |

**C. Ocean 细纹（`water44_landscape.py` / 临时 `DREAM_SWELL`）**
- 涟漪：`ripple_count 3→6`、`ripple_min/max_wavelength 420/950→150/520`、`ripple_amplitude 5→3.0`、`ripple_steepness .12→.08`、`ripple_direction_spread_deg 30→40`；`seed=17` 不变。
- **主涌浪不动**：`swell_wavelength 2600 / swell_amplitude 60 / swell_steepness .32 / wind 90 / spread 1`；`target_wave_mask_depth 450` 不动。→ 远海（红线上方）与 R11 同一条海；中近景受浅水衰减只剩很缓的波（≈8–15cm 级）+ 细涟漪。
- 改完必须跑 `water52_crestfoam.py`（它从 Ocean 读 12 条波重写 `M_CrestFoam` 的 HLSL）。**注意**：涟漪幅度不能大——见 §17.3。

**D. 近景法线 → 细碎小波纹 + 微光（MIC `MI_Ocean_Beach_Landscape`，写进 `water44`）**
- `Default Near Normal Strength 0.25→0.60`、`Default Near Water Scale 512→380`（近区法线更强更细）；`Default Distant Normal Strength = 0.30`、`...StrengthB = 0.25` 保持默认（远区基本不变）。
- 其他不动：`Water Roughness .06`、`Water Specular .65`、`Water Fresnel Specular .55`、`Absorption/Scattering`、`WIT on / Waves on / Foam off`、`Height Bias -1`。

**不动**：`AQUA`、`THIN`、湿沙 `M_Sand_Final`、粉紫调色/曝光/太阳/雾、`M_CrestFoam` 的参数（只重跑了它读波列）。

### 17.3 A/B 记录（为什么是这组数）

| 尝试 | 改了什么 | 结果 |
|---|---|---|
| s1（基线） | 撤浪壁 + R12 水膜（12s、泡沫窄带 + act）；涟漪仍 3 条 5cm / 原法线 | 已明显安静；低潮**无泡沫**、峰值薄蕾丝边；中近景偏「玻璃」，细纹少 |
| s2 | 涟漪 6 条、**8cm**、λ160–560、steep .10、spread 38 | **远海浪冠白线满屏**（`M_CrestFoam` 也吃涟漪）→ 太吵，否 |
| s3 | 涟漪 6 条、**3.0cm**、λ150–520、steep .08、spread 40 | 远带≈s1（仍 2 条白线）；中近景多出细碎微光 ✓ |
| s4 | 涟漪 6 条、**4.5cm**、steep .09 | 远带开始变碎、白点变多 → 不如 s3 稳 |
| n1 | 法线：Near .60 / NearScale 380 + Distant .50/.40 | 中近景小波纹/微光明显 ✓；远带也略变 |
| **n2（最终）** | **Near .60 / NearScale 380，Distant 回默认 .30/.25** | 与 s3 比：远带平均差 ~5、中景 ~17 → **改的主要是近处**；远海≈原样 ✓ |

→ 最终 = **s3 涟漪 + n2 法线**（落盘值见 §17.2；`verify_r12` 已核）。

### 17.4 验收（图 69–78；`_downloads/verify_r12.py`）

- **69** `r12-calm-phases-A.png`：机位 A、10 相位（T=10.68/11.4/12.0/12.6/13.2/14.4/16.0/18.2/20.5/21.8），2×5 裁剪 rows 190–450；
- **70** `r12-calm-phases-B.png`：机位 B、8 相位（T=10.8/11.8/12.8/13.3/14.3/15.8/18.3/20.3），2×4 裁剪 rows 280–590；
- **71** `r12-shore-slow-phases.png`：A 机位岸线特写 8 相位（T=11.4→20.5，rows 300–520）→ 看慢涨慢退 + 泡沫出现→淡→消失；
- **72** `r12-motion-low.gif`：机位 B、**25 帧 = 12.0s 循环**（T=10.3→22.3 每 0.5s 一帧；按实测 WorldTime 差设帧时长）；
- **73** `r12-before-after.png`：R11→R12 同机位 A 两行对比（上：大浪 vs 平静；下：白水到岸 vs 低潮干净水线）；
- **74** `r12-calm-peak-A.png`（A 高潮全图）、**75** `r12-calm-low-A.png`（A 低潮全图）、**76** `r12-calm-peak-B.png`（B 高潮全图）、**77** `r12-calm-high-view.png`（高机位 `-View 250,800,165,-8,-90,90`，近似用户截图构图）、**78** `r12-calm-low-B.png`（B 低潮全图）。
- `_downloads/verify_r12.py`（新进程读回）：`BreakerWall=False`、`BreakerSpray=False`、`ShoreFilm/CrestFoamOverlay/Ocean/WaterZone=True`；
  `mask 450`；generator = `DreamShoreWaveGenerator`（swell 2600/60/.32；ripple 6/150/520/3.0/.08/40；seed 17）；
  MIC NearNormal .60 / NearScale 380 / Distant .30/.25；`M_BreakerWall`/`SM_BreakerRibbon` 资产仍在（保留）。
- 相位拍法：**`Delay = T − 0.61`**（`WorldTime≈Delay+0.61`；T 为 12s 周期里的小数秒，可取 10.68..22.68，脚本里 `<6` 会 +12）。
  `_downloads/r12_final.ps1` 拍 → `_downloads/r12_compose.py` 拼图/对比/GIF。实际 WorldTime 见 `_downloads/r12_final_times.txt`。
- 重拍：`water53_shorefilm.py`（只改水膜）→ `r12_final.ps1` → `r12_compose.py`；改涟漪用 `water51_swell.py`（`DREAM_SWELL`）→ 再跑 `water52_crestfoam.py`；改法线用 `water51_swell.py`（`DREAM_MIC2`，只传 MIC 参数时不重建波）。

### 17.5 结论 / 不足 / 下一步

- **症状对应**：中间粘液→撤浪壁；白沫不消失→`RESIDUAL/TRAIL=0` + `act` 包络；远海保留→Ocean swell & `M_CrestFoam` 不动；细碎小波纹→细涟漪 + 近景法线；慢涨退→12s 水膜（30→75cm）。
- **不足**：① 中近景的「细纹」目前主要是法线微光 + 3cm 细涟漪，没有真正的细波纹位移（再大就会顶出浪冠白线）；② 没做 SoStylized 那种焦散/浅水微光（Q5 A 只借观感，未引入）；③ 涌浪仍 60cm（为了保远海）→ 中景还有缓波带，如果觉得还不够平，下一步可试 `swell_amplitude 60→40` 或 `mask 450→600` 的 A/B（会动远海，要先看）；④ 水膜无真实反射；湿沙镜面仍偏弱；⑤ 泡沫「蕾丝边」的密度可按实机再调（`FOAM_THR/OPACITY/AHEAD`）。
- **R11 保留**：`water54_breaker.py`/`SM_BreakerRibbon`/`M_BreakerWall`/图 61–68 都在；`DREAM_BRK_ENABLE=1` 可把浪壁放回（完整 R11 = 提交 `d78f95b`）。

---

## 18. 第十三轮（R13）：泡沫「时有时无」+ 浅水区更平静/更清澈（2026-12-22 夜）

> 用户看完 R12 的五条反馈（原文）：「1. 现在挺合适 2. 某些时候干脆没有吧 3. 目前先这样 4. 目前先这样 5. 浅水区再平静一点，清澈一点」。
> 需求稿：[`14-第十三轮需求-泡沫时有时无与浅水更清澈.md`](14-第十三轮需求-泡沫时有时无与浅水更清澈.md)。
> **只在 R12 上小步微调**：节奏/幅度、细纹、远海、Ocean 涌浪全部不动。

### 18.1 改了什么（最终值）

**A. 泡沫 36s 慢门 —— 「某些时候干脆没有」**（`water53_shorefilm.py`）
- 新增常量：`FOAM_GATE_PERIOD=36.0`、`FOAM_GATE_PHASE=0.9`、`FOAM_GATE_X=2400.0`（env `DREAM_FILM_*` 可调）。
- main_code 在 `act` 后加：`float gate = smoothstep(0.30, 0.62, 0.5 + 0.5*sin(6.2831853*T/36.0 + 0.9 + WP.x/2400.0));` → `act *= gate;`
  （`act` 同时乘在 `covFront` 与 `foam` 上 → gate=0 时**一点泡沫都不剩**）。
- x=250 实测：**T≈13.2 高潮 → gate≈0.30（只有零星）；T≈25.2 高潮 → gate=0（完全没有）；T≈37.2 高潮 → gate=1（满量薄蕾丝边）**；36s = 3 个 12s 周期循环，沿 x ±0.6s 相位差。
  低潮仍 `act=0`（无泡沫，R12 行为不变）。

**B. 浅水更平静：`target_wave_mask_depth 450→650`**（Ocean 组件；同时是「浪强+深水色深度」旋钮）
- 浅水/中景的浪更早被深度衰减 → 浅水波更小；水色出现得更靠外 → 浅水更浅亮。
- A/B（A 机位 T≈13.2，R12 base vs mask650）：天空 0.2、远带 **6.9**、中景 **9.5**、浅带 1.4（平均绝对差）→ 远海基本保持（白线仍在）、中景/浅水更浅；主涌浪 2600/60/.32、`M_CrestFoam`、涟漪参数不动。

**C. 浅水更清澈**
- `Scattering` `(0.02,0.035,0.055,0.5)` → **`(0.011,0.019,0.030,0.5)`**（×0.55；Scattering=浑浊度）。实测对当前浅水像素影响很小（与 ×0.55 前差 <1 灰阶），但方向对、无害。
- `M_ShoreFilm` 水侧水膜 alpha：新常量 `FILM_SEA_OP=0.55`（`filmA = filmSea*filmEdge*lerp(FILM_SEA_OP, THIN, saturate((d-THIN_START)/THIN_LEN))`，R12 是 `lerp(1.0, THIN, …)`）→ 水线上方 60cm 不再被不透明 AQUA 水膜盖住 → 露出真水面/沙底，浅水带更透、更干净（**肉眼可见的主要清澈来源**）。
- `Water Fresnel Specular .55 / Water Specular .65 / Water Roughness .06` 恢复 R12（A/B 试过 `.35/.45`、`.15/.45`、Fresnel `.35`：画面差异很小 → 不做无谓改动）。
- 其它不动：近景法线 `.60/380`、涟漪 6/150–520/3.0/.08/40、`AQUA`、`THIN=.34`、湿沙、调色、曝光、Ocean 涌浪、`M_CrestFoam`。

### 18.2 验收（图 79–86；`_downloads/verify_r13.py`）

- **79** `r13-foam-sometimes-A.png`：A 机位 2×2 —— T≈13.2 半量（gate .30）/ **T≈25.2 无泡沫**（gate 0）/ T≈37.2 满量 / T≈34.68 低潮（无泡沫）→ 36s 慢门「时有时无」一眼看完。
- **80** `r13-shallow-before-after.png`：A 机位高潮同潮位 上 R12（图 74）vs 下 R13（T≈37.2），裁剪 rows 290–520 → 水膜更透、可见沙底、浅水波更小更清亮。
- **81–86**：81 A 高潮满量；82 A 高潮无泡沫；83 A 低潮；84 B 高潮满量；85 B 高潮无泡沫；86 B 低潮（全图）。
- `_downloads/verify_r13.py`（新进程读回，**RESULT: OK**）：`BreakerWall=False`；**mask 650**；generator swell 2600/60/.32、ripple 6/150/520/3.0/.08；MIC `Scattering=(0.011,0.019,0.030,0.5)`、`Near .60/380`、`Specular .65`、`Fresnel .55`、`Roughness .06`、`Absorption` 不变；`M_BreakerWall/SM_BreakerRibbon` 仍保留。
- 拍法：`_downloads/r12_sweep.ps1 -Cam A|B -Times "<T,...>" -Tag r13`（`Delay=T−0.61`；T=25.2→Delay 24.6，T=37.2→Delay 36.6，截图耗时会变长）；`_downloads/r13_compose.py` 拼 79/80 与 81–86。
- **本轮没拍新 GIF**：两处新变化是「36s 慢门」和「浅水通透」——静态 79/80 + 实机看更合适；R12 的 12s GIF（图 72）仍是水膜节奏参考（泡沫按 R12 满量）。

### 18.3 结论 / 不足

- 用户 5 条反馈的落地：1→不动；2→36s 慢门（半量/没有/满量轮转）；3→不动；4→不动；5→mask 650 + Scattering×.55 + 水侧水膜 α .55。
- 「时有时无」是**确定性慢门**（不是随机）：`T mod 36` 决定，可复现；想更频繁/更随机调 `FOAM_GATE_PERIOD/PHASE/X`。
- 浅水「清澈」主要是**水膜更透 + 浅水浪更小**；Scattering 改动的画面贡献很小。没引入真正焦散/浅水微光（Q5 A）。
- mask 650 让远海略浅亮一点（远带差 ~7，白线仍在）；若觉得远海变了可试 550。
- 未做仍同 R12：水膜真实反射、湿沙强镜面、焦散；「细纹」主要靠法线 + 3cm 细涟漪；主涌浪仍 60cm（保远海）。

---

## 19. 第十四轮（R14）：把乳白色泡沫「暂时先全都去掉」（2026-12-26 夜）

> 用户 12-26 22:48 发来一张截图：人走到及膝深的水里，水面一大片乳白团块泡沫 + 岸边一条白泡沫边 → **「这种乳白色的效果暂时先全都去掉吧，还有岸边的那部分」**。
> 需求稿：[`15-第十四轮需求-去掉乳白泡沫.md`](15-第十四轮需求-去掉乳白泡沫.md)。**只做减法**：关掉浪冠白沫 + 岸边泡沫；水色/水膜/湿沙/节奏/调色不动；**可恢复**。

### 19.1 诊断：截图里的乳白是什么

- **水面上大片乳白团块 = `M_CrestFoam` + `CrestFoamOverlay`**（第九轮的浪冠白沫覆盖层，600m×96m，2m 一格）。
  从岸边 A 机位看只是**远处几条白线**；走到水里 / 低角度看就铺成一整片乳白团块（复现：`-FollowCam "-16,-90" -PlayerAt "250,-1500"` → 图 87 上半；R13 用 `DREAM_CREST_ENABLE=1` 重开 `water52` 复现，再关回）。
- **岸边那一条白泡沫边 = `M_ShoreFilm` 的泡沫**（R13 的前缘薄蕾丝边 + 随 `act`/`gate` 的零散泡沫）。
- 远海的几条浪冠白线也是同一个 `M_CrestFoam` → 随「全都去掉」一并关掉。

### 19.2 改动（两个默认关的开关）

| 文件 | 开关 | 默认行为 | 恢复 |
|---|---|---|---|
| `water52_crestfoam.py` | `DREAM_CREST_ENABLE`（默认 `"0"`） | 加载地图 → **删 `CrestFoamOverlay` actor** → 保存；不重建材质/网格；日志 `R14 crest foam DISABLED ... removed actors: 1` | `$env:DREAM_CREST_ENABLE="1"` 跑 `water52_crestfoam.py` → 重读 12 波、重建 `M_CrestFoam`/`SM_CrestFoamGrid`/`CrestFoamOverlay` |
| `water53_shorefilm.py` | `SHORE_FOAM_ENABLE = 1.0 if DREAM_SHORE_FOAM=="1" else 0.0` | main_code 里 `act *= %.1f`（=0）→ `covFront`/`foam` 全 0 → 前缘蕾丝边 / 残沫 / 小泡都不画；**水膜 AQUA / 前缘 e(t) / THIN / FILM_SEA_OP / 湿沙全保留** | `$env:DREAM_SHORE_FOAM="1"` 跑 `water53_shorefilm.py` → R13 的 36s 慢门泡沫回来 |

**不动**：`MI_Ocean_Beach_Landscape`（mask 650 / Scattering .011,.019,.030 / Near .60/380 / Spec .65 / Fresnel .55 / Roughness .06）、Ocean 涌浪 2600/60/.32 + 涟漪 6/150–520/3.0/.08/40、`M_BreakerWall/SM_BreakerRibbon` 仍隐藏（`DREAM_BRK_ENABLE` 默认 0）、调色/曝光/湿沙/水膜。

### 19.3 验收（图 87–93；`_downloads/verify_r14.py`）

- **87** `r14-before-after-deep.png`：**深水同机位**（`-FollowCam "-16,-90" -PlayerAt "250,-1500"`，T≈13.2）上 R13（浪冠白沫 → 一大片乳白团块，正是用户截图那种）vs 下 R14（撤掉 → 干净青绿水 + 细纹）。
- **88** `r14-before-after-A.png`：机位 A 高潮 上 R13（图 81：岸边蕾丝泡沫 + 远海白线）vs 下 R14（岸线只剩淡蓝水膜 + 湿沙；远海白线也没了）。
- **89–93**：89 A 高潮无泡沫 / 90 A 低潮 / 91 B 高潮 / 92 高机位 H / 93 浅水近景（`PlayerAt 250,-160`）全图。
- `_downloads/verify_r14.py`（新进程读回，**RESULT: OK**）：`CrestFoamOverlay=False`、`BreakerWall=False`、`ShoreFilm/Ocean/WaterZone=True`；`M_CrestFoam`/`SM_CrestFoamGrid`/`M_ShoreFilm`/`SM_ShoreFilmStrip`/`M_BreakerWall`/`SM_BreakerRibbon` 资产都在。
- 拍法：`$env:DREAM_CREST_ENABLE="1"`→`water52`（拍 before）→ `water52` 默认（撤）→ `Shot-Play.ps1 -FollowCam "-16,-90" -PlayerAt "250,-1500" -Name r14_post_deep -Delay 12.59`；其余 `r12_sweep.ps1 -Cam A/B/H -Times "13.2" -Tag r14`；`_downloads/r14_compose.py` 拼 87/88 + 复制 89–93。**本轮未拍新 GIF**（去掉类变化，前后对比静帧更直观）。

### 19.4 备注 / 可选下一步

- 现在**所有白泡沫都没有了**（浪冠白沫 + 岸边泡沫）；水膜（淡蓝）、湿沙、细纹、12s 慢涨退、浅水通透都还在。
- 如果之后觉得「水线太干净、少点水感」：可只开 `DREAM_SHORE_FOAM=1` 恢复**很轻的岸边泡沫**（并把 `FOAM_OPACITY/THR` 再调淡），别开浪冠白沫。
- 「乳白团块」的根因是浪冠白沫从低角度/水里看覆盖整片；以后若想「只在远海出现」可给 `M_CrestFoam` 加距离/深度 gate，而不是整片开关——这次按「暂时先全都去掉」处理。

---

## 20. 第十五轮（R15）：画风转向新海诚三部曲 · 第一版「清新蓝 + 云」原型（2026-12-27 凌晨）

> 2026-12-26 23:31 用户宣布画风转向：往新海诚《你的名字。》《天气之子》《铃芽之旅》偏，目标 1:1 复刻，慢慢来。
> 23:56 用户给了 6 张参考帧 + notes（`art-reference/shinkai/`，本地）：**喜欢「蓝色的清新感」配色**、**喜欢 01/04 的水（=镜面反射）**、**「具体的事物以后再说」**。
> 需求/配方/审计/路线：`docs/16`（§16.8–16.9 = 参考帧解读 + 本轮）；图：`docs/reports/shinkai/01–03`；脚本 `scripts/ue/r15_shinkai_sky.py`。
> **本轮只动天/光/雾/PPV/云**；水、岸线、湿沙、角色、道具、材质（除新云 MIC）都没动。

### 20.1 起点（R14 实测，`_downloads/probe_scene_look.py`）

- 74 actors；Sun pitch −14/yaw 95/int 4.1 暖白；SkyLight 1.5 冷；Fog .005 粉紫 (.70,.50,.64)；GlobalPPL：Bloom .8/thr .1、contrast .96（降对比）、sat (1.04,.98,1.10)、gain (1.03,.95,1.13)、WhiteTemp 5800、DOF 5.6@550、vignette .3；**无 VolumetricCloud / 无 grain / 无 lens flare / 无 scene fringe** → 天空只有 SkyAtmosphere 纯渐变。

### 20.2 实验记录（同一机位 A：`r12_sweep.ps1 -Cam A -Times "13.2"`；截图 `r12_r15*_A1320.png`）

| 次 | 配置（要点） | 结果 |
|---|---|---|
| r15 | 黄昏：Sun −7°/6.0/4000K；clay MIC ext .075、weather .00022、层 2.2–7.2km；PPV flare 2.0、fringe .55、grain .16、bloom 1.7、contrast 1.14 | 过曝发粉；**lens flare 大光斑太夸张**；**无云** |
| r15b | 诊断：ext .5、sun 3.0/−12/4200、flare 0、exposure .4 | 仍然**无云**（不是亮度问题） |
| r15c | **引擎默认 MIC**（`m_SimpleVolumetricCloud_Inst`）+ 默认层 5–10km；sun 3.0/−12/4200 | **有云了**：左上细丝状薄云（太弱）；蓝已退 |
| r15d | 自建 MIC：ext .15、weather 恢复 **.00035**、层 3–8km | 有细丝云（同 c 档）→ 之前「无云」是 weather .00022 把采样挪到空白区 |
| r15e/f | **Volumetrics 插件** `M_VolumetricCloud_03_Profiles_Billowy`（建 MIC / 直接指定） | **不渲染**（无云）；e 那次意外截到俯视机位（瞬态） |
| r15g/h | 晴日蓝：Sun −30/5.0/6000K + 插件 `CF_Midday` 材质直接指定 | 蓝天+青绿海水出来了（清新蓝方向 ✅），**云仍不渲染** |
| r15i | 切回自建 simple 云：ext **.6**、层 2–8km、sun −30/6000K | 云铺满 → 发灰发暗像阴天（太厚） |
| r15j | 插件 `M_VolumetricCloud_02_Profiles_PaintClouds_Morning`（示例地图同款）直接指定 | 仍**不渲染** → 放弃插件云材质，回退插件 |
| **r15k / r15m** | **现选**：simple 云 ext **.30** / weather **.0005** / 层 **2.5–7.5km**；Sun **−25°/5.5/5600K**；Rayleigh **.045**、Mie **.0025**；Fog .0025 淡蓝；PPV 见下 | **蓝天 + 云 + 青绿海水 + 暖金沙**（现选） |
| r15l | 在 k 基础上再调（rayleigh .048 等） | **截图失败**（`-game` 启动后未截到图 / 或有中断）→ 放弃；重跑 k 得到 r15m ✅ |

### 20.3 现选值（= `r15_shinkai_sky.py` 默认；`verify_r15.py` → OK）

- **Cloud**：actor `ShinkaiCloud`（`VolumetricCloud`）；`layer_bottom_altitude=2.5`、`layer_height=5.0`（层 2.5–7.5km）；材质 `/Game/Environment/Sky/MI_ShinkaiCloud` ← 父 `m_SimpleVolumetricCloud`：`ExtinctionScale .30`、`WeatherUVScale .0005`、`BaseNoiseScale .05`、`ErosionStength .20`、`ErosionNoiseScale .00001`、`NoiseHeightExp 3.0`、`NoiseHeightRange 2.5`、`BeerPowder 20`、`PhaseBlend .2`、`MultiScatteringContribution 1.0`、`Albedo (1,1,1)`。
- **Sun**：pitch **−25.0** / yaw 95 / intensity **5.5** / `use_temperature=True` / **5600 K**。
- **FillLight**：0.18 / 冷蓝 (140,170,220)；**SkyLight**：1.2 / (200,215,255)。
- **Fog**：density **0.0025** / height falloff .06 / inscattering **(0.50,0.66,0.88)**。
- **SkyAtmosphere**：`rayleigh_scattering_scale .045`、`mie_scattering_scale .0025`、`mie_anisotropy .8`（其余默认）。
- **GlobalPPL**：Bloom 1.0 / threshold .6；contrast **(1.10,1.09,1.08)**；saturation **(1.22,1.15,1.18)**；gain **(1.00,.99,1.03)**；gain_shadows (.90,.94,1.14) / gain_highlights (1.10,1.04,.94)（沿用脚本默认）；WhiteTemp 6000；Exposure bias **.35**；film slope .92 / toe .50 / shoulder .30；grain **.06**；scene fringe（色差）**.30**；lens flare **.30** / bokeh 3.0；vignette .25；DOF f4.0 @550；AO .5。
- **没动**：Ocean 涌浪+涟漪、`MI_Ocean_Beach_Landscape`（mask 650 / Scattering .011,.019,.030 / Near .60/380 / Spec .65 / Fresnel .55）、`M_ShoreFilm`（水膜/前缘/无沫）、湿沙、`M_Sand_Final`、角色、47 个道具、R14 已关的浪冠白沫（`CrestFoamOverlay` 仍不在）、R11 隐藏浪壁。

### 20.4 结论 / 坑（详见 `docs/11` §2.17）

- **Volumetrics 插件示例云材质在工程里不渲染**（Billowy / PaintClouds_Morning / CF_Midday 都试过；直接 Material 或 MIC 都不行；无报错）；已把插件从 `DreamBeach.uproject` 撤掉、删了 `MI_ShinkaiCloud_billowy`。→ **只有引擎自带 `m_SimpleVolumetricCloud` 系列是确定可用的**。
- `WeatherUVScale` 是「整个云图采样位置」：改了它可能整片天空落进空白区 → 看着像没云；**固定 .00035–.0005**，要调覆盖先动 `ExtinctionScale` 和层高。
- `ExtinctionScale`：.075–.15 只有细丝；**.30** 有云也有蓝天；.6 变阴天灰。
- 云层高度：5–10km 时云在画面高处只露细丝；**2.5–7.5km**（bottom 2.5/height 5）才铺到画面上部。
- `r12_sweep.ps1`（固定验收机位）与直接 `Shot-Play -FollowCam ...` 的机位/曝光结果不一样（直接调那次拿到更近/过曝的构图）→ **验收统一用 `r12_sweep.ps1`**。
- 晚点再试：HDRI（`/Game/Environment/Sky/belfast_sunset_puresky_2k` 还在）、2D 云穹顶、`r.VolumetricRenderTarget.Mode` 等没试。

### 20.5 下一步

1. **云型**：现在的云还是「软/灰白大片」，不像参考 01/05 的**亮白蓬松积云**→ 试 2D 云穹顶/手绘积云贴图、或调 simple 云的 noise/erosion/phase、或 CC0 HDRI 晴空。
2. **镜面反射水**（用户点名 01/04）：降 `Water Roughness` / SSR / PlanarReflection / 湿沙倒影——R16 主目标。
3. 之后：金色逆光/光束/光晕（03/04）、暮色/夜/彗星（02/06）、环境细节（「以后再说」）。

---

## 21. 第十六轮（R16）：镜面反射水调研 —— 5 种办法都拿不到「天空/云的倒影」（2026-12-27 凌晨）

> 用户参考 01/04 的「水」= **镜面反射**（01：浅水倒映天空/云/门/人；04：湿站台倒映电车/云）→ R16 主目标。
> 本轮**没有改成功看得到的画面**（试验全部回退；仓库状态仍 = R15 `917730d`）；只新增调研记录与图 `docs/reports/shinkai/04`。**负结果也是结果**，记下来避免下轮再踩。

### 21.1 出发点 / 项目配置

- R15 状态：SkyAtmosphere + `ShinkaiCloud`（simple 云）+ 水=Water 插件 **SingleLayerWater**（`MI_Ocean_Beach_Landscape`：`Water Roughness .06`、`Water Specular .65`、`Water Fresnel Specular .55`、`Water Fresnel  Exponenth 5.0`、`Water Fresnel Roughness .10`、`Critical Angle Dot .225`、`Critical Angle Width .01`）。
- 项目配置（`DefaultEngine.ini`）：**`r.ReflectionMethod=0`（None）**、`r.DynamicGlobalIlluminationMethod=0`（None）、`r.RayTracing=False`、`r.AllowGlobalClipPlane=False`、`r.ReflectionCaptureResolution=128`、Lumen 全关（当初为赛璐璐省显存）。
- `_downloads/probe_watermat_r16.py`：列出 MIC 的 92 个 scalar / 6 个 vector；`probe_scene_look` 级别。PPV 里 `reflection_method` 只是默认值（没 override）。

### 21.2 试验（同一机位 A · T≈13.2；图 `docs/reports/shinkai/04`；数字 = 与 R15 `r12_r15m` 的逐像素平均绝对差）

| # | 做法 | 结果 | 回退 |
|---|---|---|---|
| ① | `r.ReflectionMethod=2`（**SSR**） | `r12_r16a`：全图差 2.88、**水区差 8.87**（水略变蓝一点），但**没有云/环境倒影**——只是多了一点天空蓝色 | 改回 0 |
| ② | **PlanarReflection**（`r.AllowGlobalClipPlane=True` + actor `MirrorWater` @ z=−10；normal_distortion 0、prefilter .02、screen 100） | `r12_r16b`：**水没变镜面**；**云被裁没了**（天空变纯渐变，天空区差 9.9）；→ 单层水不吃 Planar，还会破坏云 | 删 actor、clip plane 回 False |
| ③ | 水材质「玻璃化」：`DREAM_MIC2` → Roughness **.012** / Spec **1.0** / Fresnel Specular **1.0** / Fresnel Expon **3.0** | `r12_r16c`：差 1.04（水区 2.28）——**基本没差**，无云倒影 | 恢复原值 |
| ④ | **SphereReflectionCapture**（influence 8000、brightness 1，放 (250,0,−10)） | `r12_r16d`：差 0.95 —— 无变化 | 删 actor |
| ⑤ | 极端：Roughness 0 / Spec 1.0 / Fresnel Specular 1.5 / Expon 2.0 / `Critical Angle Dot 0` / Width .5 / Fresnel Roughness 0 | `r12_r16e`：差 1.95（水区 4.17）——只是水更亮/反光一点，**仍无云倒影** | 恢复原值 |

### 21.3 结论

- 在本工程（`ReflectionMethod=None`、Lumen 关、GI=None）里，**SingleLayerWater 的水面反射只能拿到低清的天光/天空色**（SkyLight 实时捕获给的那点蓝色）；**体积云不进水面反射**；粗糙度/菲涅尔/临界角怎么压，也只是「更像蓝天的蓝」，不会出现 01 那种云/物体倒影。
- PlanarReflection 对 SingleLayerWater **无效**且会裁掉云（因为全局 clip plane 影响云渲染）。
- → **要 01/04 的镜像水，得换路线**（不是调水材质参数能解决的）。

### 21.4 回退确认

- 已 `git checkout -- L_Beach.umap MI_Ocean_Beach_Landscape.uasset`（恢复 R15 状态）；`DefaultEngine.ini` 无 diff；删除 `scripts/ue/r16_mirror.py`；`_downloads/r16_refcap.py` 在 ignored 目录。
- 回退后截图 `r12_r16_final_A1320.png` 与 R15 `r12_r15m` 差 **0.79**（噪声级）= R15 状态确认。**本轮 commit 只有文档 + 图 `04`**。

### 21.5 R17 候选路线（按可行性）

- **A. HDRI / 贴图天空 + 反射**：把天空（连云）换成 **HDRI**（Poly Haven CC0 晴空积云，或自己画的天空贴图），SkyLight 用该 cubemap/实时捕获 → 水面通过 SkyLight specular 就有可能反出云（待验证）；同时云的形态也更像 01/05。**风险**：旧记录说过 HDRI 天空球在 SceneCapture 下不显示（现在是 `-game` 视口截图，可能可用；且 `/Game/Environment/Sky/belfast_sunset_puresky_2k` 资产还在）。
- **B. 浅水「镜面层」**（可控）：做一个自己的 unlit 半透明片（像 `M_ShoreFilm` 那样贴地/贴水），用 **屏幕空间镜像**（SceneColor 按水平线翻转）或 **SceneCapture2D 镜像相机 RT** 采样 → 覆盖浅水带/湿沙，可做 01/04 那种真倒影感。工作量中。
- **C. 湿沙镜面**：把 `M_Sand_Final` 湿带做成高光/反射面（仍受反射内容限制，B 更可控）。
- **D. 换掉 SingleLayerWater 的水材质**：风险大，暂不。
- 其它待办：亮白蓬松积云（跟 A 一起解决？）、金色逆光/光晕、暮色/夜/彗星。

---

## 22. 第十七轮（R17）：路线 A —— HDRI 天空替换体积云 → 蓝天 + 亮白积云（2026-12-27 凌晨）

> R16 证明调水材质拿不到镜面水 → R17 走路线 A：**HDRI 天空**（同时想解决「云型」和「反射」）。
> 结果：**云型大进步**（蓝天 + 一朵朵亮白积云，近参考 01/05）；**水倒影还是没有**（→ R18 走 B 自建浅水镜面层）。
> 图：`docs/reports/shinkai/05`（R15→R17 前后）、`06`（HDRI 迭代 6 格）、`07`（R17 全图）；脚本 `scripts/ue/r17_hdri_sky.py`；`_downloads/verify_r17.py` → OK。

### 22.1 HDRI 选型

- 来源：**Poly Haven** `kloofendal_48d_partly_cloudy_puresky`（4K HDR，**CC0**；作者 Greg Zaal（Original）+ Jarod Guest（Sky edits））→ 文件 `_downloads/shinkai_hdri/kloofendal_48d_partly_cloudy_puresky_4k.hdr`（20.7 MB）。
- 选它因为：明亮蓝天 + 一朵朵白积云（跟参考 01/05 的「清新蓝」最接近）；其他候选（kloppenheim 01–07、qwantani、kloofendal 38d/43d）都看过 `_downloads/shinkai_hdri/_sheet.png`。
- 自写 Radiance 解码（`_downloads/shinkai_hdri/analyze_hdr.py`）：4096×2048；**太阳 elev≈48.5°、u≈0.596（方位≈214.5°）**；上方 mean rgb≈(0.50,0.55,0.70)、整上半天（含云）≈(1.85,1.91,1.98)；预览 `_preview_hdr.png`（确认云形）。
- 导入：**UE 把 .hdr 导成 `TextureCube`**（不是 Texture2D！）→ `/Game/Environment/Sky/T_KloofendalSky`（srgb=False, TC_HDR_COMPRESSED）。

### 22.2 迭代（图 `06`；同一机位 A · T≈13.2）

| 步 | 做法 | 结果 |
|---|---|---|
| ① r17a | `/Engine/BasicShapes/Sphere` ×100000（100km）+ IsSky 材质 | 报 **「skydome ... does not cover that part of the screen」**，画面糊成一片蓝白 |
| ② r17d | `SM_SkySphere` ×8000（≈4km）**非 IsSky** | 被 SkyAtmosphere 盖住 → 看不到 HDRI；但球有碰撞把玩家顶飞（见③坑）→ 画面只剩 HDRI 下半球 + 角色在半空 |
| ③ r17f | `/Engine/EngineSky/SM_SkySphere` + IsSky + `TextureCoordinate → TextureSample` | 警告没了，但天空只是渐变 → **发现 HDR 是 TextureCube，2D UV 采样不对**；`SkyAtmosphere` 还在盖着 |
| ④ r17i | 改成 **`WorldPosition` 当方向喂 `TextureSample(UVs)`**（立方体采样） | **HDRI 的蓝天白云出来了！**（过曝；此时 SkyAtmosphere 已撤） |
| ⑤ r17k | Sun 对齐 HDRI：**pitch −48.5 / yaw 35**；曝光 bias −0.35；SkyGain .42 | 阴影方向与云光照一致；云更清楚；接近参考 01/05 |
| ⑥ `r17_final` | 曝光 bias **−0.45**、SkyGain **.45** | 定稿（图 07） |

### 22.3 最终配置（`r17_hdri_sky.py` 默认；`verify_r17.py` 读回 OK）

- 新资产：`T_KloofendalSky`（TextureCube）；`M_Sky_ShinkaiHDRI`（**Unlit + TwoSided + IsSky**；`WorldPosition → TextureSample(T_KloofendalSky) → ×0.45 → Emissive`）；`SkyDomeHDRI`（StaticMeshActor：`/Engine/EngineSky/SM_SkySphere`，**scale 10000**（半径≈409km），loc (0,0,0)，**NoCollision**、cast_shadow False，material M_Sky_ShinkaiHDRI）。
- **撤掉 `SkyAtmosphere` 与 `ShinkaiCloud`**（SkyAtmosphere 会盖住 IsSky 穹顶；体积云会和 HDRI 云打架）。`ShinkaiCloud` 重建：`r15_shinkai_sky.py`（但 SkyAtmosphere 得另重建/回退）。
- Sun：**pitch −48.5° / yaw 35° / 4.0 / 5600 K**；SkyLight 1.0（realtime）；FillLight 0.18（R15 保留）。
- PPV：**exposure bias −0.45、WhiteTemp 6500**；R15 的 contrast (1.10,1.09,1.08)、sat (1.22,1.15,1.18)、gain (1.00,.99,1.03)、Bloom 1.0/.6、flare .30、fringe .30、grain .06、vignette .25 都保留。
- **水/岸线/湿沙/角色/道具不动**：`MI_Ocean_Beach_Landscape` 的 Water Roughness .06 / Specular .65 / Fresnel .55 已恢复 R15（`verify_r17` 读回）。R16 的 `MirrorCapture` / `MirrorWater` 都不在。

### 22.4 坑（重要）

- **`.hdr` → TextureCube**：直接 `TextureCoordinate→TextureSample` 只会得到一个渐变；要用 **`MaterialExpressionWorldPosition` 当方向** 喂给 TextureSample 的 UVs（穹顶以原点为中心，世界位置≈方向；若穹顶偏离原点需要减中心）。
- **IsSky 穹顶要用 `/Engine/EngineSky/SM_SkySphere` + scale 10000 + loc 0,0,0**（半径 4096×10000）；BasicShapes Sphere 的 100km/1km 都会「不够覆盖」或糊。
- **穹顶球有碰撞会顶飞玩家**（`-DreamPlayerAt` 的地面定位/角色被影响 → 角色悬空、画面只剩 HDRI 下半球）→ `set_collision_enabled(NO_COLLISION)`。
- **SkyAtmosphere 会盖住 IsSky 穹顶** → HDRI 模式撤 SkyAtmosphere（雾/空气感就只剩 HeightFog；天光靠 SkyLight 实时捕获 HDRI）。
- **Sun 要对齐 HDRI 太阳**：elev≈48.5° / az≈214.5° → yaw≈35°（R15 是 95°）；否则阴影/云的光照方向看起来别扭。
- **HDRI 亮度**（天空 ~1–2，太阳 7000+）：SkyGain .45 + 曝光 bias −0.45 才不过曝、沙不发白；还要继续调。
- 试过给 `SkyLight realtime capture` 下加 `SphereReflectionCapture`、把水 Fresnel 拉满（`Water Fresnel Specular 1.5 / Expon 2 / CriticalAngleDot 0`）→ **水面仍无云倒影**（水只是更亮青绿）。→ 水倒影得走 B。

### 22.5 不足 / 下一步（R18）

- 云是 **HDRI 静态贴图**：不会动、没有体积光/光束、不能遮太阳；以后要动态 → 2D 云层 shader/视差（或再回体积云 + 更好的云材质）。
- 画面整体还偏白偏淡（沙近白、天空中等蓝），不到参考 01 的「超饱和清新」→ 下一轮可配 调色（对比/饱和/蓝调）+ 曝光分层（天空/地面分开调）。
- **水面倒影仍缺** → **R18 走 B：自建浅水镜面层**（屏幕空间 SceneColor 镜像 / SceneCapture2D 镜像相机 RT；浅水带/湿沙）。
- 金色逆光/光晕（03/04）、暮色/夜/彗星（02/06）未做。
- **回退**：R15 状态在 commit `917730d` 的 `L_Beach.umap`；`git checkout 917730d -- DreamBeach/Content/Maps/L_Beach.umap` + 删新资产即可（或直接 `git revert` 本次 commit）。
- 许可：Poly Haven CC0 → 已在 `docs/03` 记 credit（`T_KloofendalSky`）；本地 `_downloads/shinkai_hdri/` 有 HDR 原文件与缩略图（ignored，不入库）。

---

## 23. 第十八轮（R18）：路线 B —— 自建「浅水镜面层」，天空/云的倒影进水里（2026-12-27 凌晨）

> R16 证明水材质调不出倒影；R17 换了 HDRI 天空后，这轮用**自己的 unlit 半透明平面**把 HDRI 天空「镜像」进水里（参考 01 的镜面浅水）。**这是画出来的假反射**（只反天空/云，不反人/岸/道具），不是引擎的真实反射。
> 图：`docs/reports/shinkai/08`（R17→R18 前后）、`09`（迭代 6 格）、`10–12`（A/B/H 全图）；脚本 `scripts/ue/r18_mirror.py`；`_downloads/verify_r18.py` → OK。

### 23.1 做法

- **新材质 `M_ShallowMirror`**（`/Game/Materials`；**Unlit + Translucent + TwoSided**）：
  - 反射方向：`V = WorldPosition − CameraPositionWS` → `normalize` → `R = (V.x, V.y, −V.z)`（关于水平面镜像）。
  - **加一点「抬升」**：`R = normalize(R + (0,0,LIFT))`（LIFT 默认 **0.30**）→ 把反射方向抬到更高的天空（否则掠射角下只能反到地平线附近的雾白，看不到云）。属**美术作弊**：倒影里的云位置不完全对得上天空。
  - 轻微波纹扰动：`R += (0.025·sin(WP.y·0.06+WP.x·0.02), 0.025·sin(WP.x·0.05), 0)` → 倒影略有水波感。
  - 采样：`MaterialExpressionTextureSample(T_KloofendalSky, UVs=R)` → ×`MirrorGain`（默认 **0.52**）→ Emissive。
  - Alpha：`Custom(WP, A)`：`bend(x)=180·sin(2πx/7000+0.6)+55·sin(2πx/1900+1.1)`；`d=WP.y−bend`；`mask=saturate((5−d)/30)`（只在水侧）；`shallow=saturate((−d−20)/130)`；`fade=0.15+0.85·shallow`（近岸 0.15→1.5m 外 1.0）→ `mask·MirrorAlpha(0.85)·fade`。
- **新 actor `MirrorSheet`**：StaticMeshActor，`/Engine/BasicShapes/Plane`，loc (250, −29900, −9.7)（`z=−9.7`，水面 z=−10 上方 0.3cm），scale (600, 602, 1) → 覆盖 x±300m、y +2…−600m 的水面；**NoCollision**、cast_shadow False、**translucency_sort_priority 10**（画在 Ocean 之后）。
- **调色**（R18 小试；写进 `r17_hdri_sky.py`）：PPV contrast **(1.16,1.14,1.12)**（原 1.10/1.09/1.08）、sat **(1.32,1.22,1.26)**（原 1.22/1.15/1.18）、gain **(1.02,0.99,1.02)**（原 1.00,.99,1.03）；exposure −0.45 / WhiteTemp 6500 不变。
- 其余保持 R17：HDRI 天空、Sun −48.5°/yaw35/4.0/5600K、SkyLight 1.0、无 SkyAtmosphere/ShinkaiCloud、水材质参数不变（.06/.65/.55）。

### 23.2 迭代（图 `09`；同一机位 A · T≈13.2；与 R17 像素差：mean 6.1 / 水区 18.4）

| 步 | 参数 | 结果 |
|---|---|---|
| R18a | alpha .55 / gain .45 / **lift 0**（真镜像） | 只有淡淡白雾——掠射角反到地平线雾白，**看不清云**（差小） |
| R18b | **lift .35**（抬反射）+ alpha .7 / gain .5 | **白云倒影出来了**；但近岸一大片发白像雾 |
| R18c | 近岸渐隐（0.35→1）+ 波纹扰动 + lift .30 / alpha .65 | 更自然（近岸水色回来） |
| R18d | 近岸渐隐改 0.15→1 | 近岸更清 |
| R18e | **alpha .85 / gain .52 / lift .33** | 倒影更明显（选它） |
| **R18_final** | e + 调色 | 最终（图 10–12） |

### 23.3 验证（`_downloads/verify_r18.py` → OK）

- actors：`MirrorSheet=True`、`SkyDomeHDRI=True`、`SkyAtmosphere=False`、`ShinkaiCloud=False`、`ShoreFilm/Ocean=True`、`CrestFoamOverlay=False`（共 75 actors）。
- `MirrorSheet`: mesh Plane / mat M_ShallowMirror / loc (250,−29900,−9.7) / scale (600,602,1) / collision NoCollision / cast_shadow False / sort priority 10。
- `M_ShallowMirror`: BLEND_TRANSLUCENT / MSM_UNLIT / two_sided True；默认 `MirrorAlpha .85`、`MirrorGain .52`、`MirrorLift .30`（读回）。
- PPV：contrast (1.16,1.14,1.12)、sat (1.32,1.22,1.26)、gain (1.02,.99,1.02)、exposure −0.45、white 6500；Sun −48.5/35/4.0；MIC .06/.65/.55。
- 三机位：`10`（A）/`11`（B）/`12`（H 高机位）都能看到倒影（材质用 CameraPositionWS，所以换机位正确）。

### 23.4 不足 / 下一步

- **是假反射**：只反 HDRI 天空/云；**不反人/岸/道具**（参考 01 里有门/人的倒影；以后可做 SceneCapture2D 镜像相机 RT 方案补）。
- 云的倒影位置靠 LIFT「抬高」作弊 → 与天空云的几何位置对不上（要更真可改用真实镜像采样 + 2D 云层）。
- 倒影偏「白雾/云絮」；离 01 那种「清晰镜面」还有距离：alpha/抬升/噪声还可在调；近岸一圈仍略白。
- **性能**：全屏半透明平面 600×602m；未测帧率（要量）。
- 调色只是小试（对比/饱和 + 一点）；离「超饱和清新」还有空间。
- 之后：金色逆光/光束/光晕（03/04）、暮色/夜/彗星（02/06）、场景物件「以后再说」。
- **回退**：删 `MirrorSheet` + `M_ShallowMirror`（`R18_MIRROR=0` 跑 `r18_mirror.py` 删 actor）+ `git checkout 7cc9e02 -- ...`；或回 R17（commit `7cc9e02`）。

---

## 24. 第十九轮（R19）：镜面反射抬升（LIFT）三档对比 + 调色 v2（2026-12-27 凌晨）

> 目标：打磨 R18 的浅水镜面层 —— ①「倒影里的云怎么才最像样」；② 画面再鲜一点（接近 01/05 的「超饱和清新蓝」）。
> 图：`docs/reports/shinkai/13`（R18→R19 调色对比）、`14`（lift 0/.30/.45 三档）、`15–17`（R19 最终 A/B/H）；`_downloads/verify_r19.py` → OK。

### 24.1 反射抬升 LIFT 三档（图 `14`；同一机位 A）

| LIFT | 结果 |
|---|---|
| **0（真镜像）** | 按物理，水面只能反到地平线附近 0–15° 的天空（雾白）→ **只剩白亮带，看不到云**（r19a = 白雾感）→ 证实 R18 必须抬 |
| **.30（现选）** | 水面中部反出白云倒影（r18_final / r19_final） |
| .45 | 反射方向被抬到更高天空 → 云倒影跑到远处/右边，水面中部反而没云了 → 不如 .30 |

→ 保留 **LIFT .30 / MirrorAlpha .85 / MirrorGain .52**（与 R18 相同；`verify_r19` 读回）。

### 24.2 调色 v2（图 `13`）

- PPV **contrast (1.22,1.20,1.18)**（v1 1.16/1.14/1.12）、**sat (1.42,1.32,1.36)**（v1 1.32/1.22/1.26）、**gain (1.03,1.00,1.03)**（v1 1.02,.99,1.02）；exposure −0.45 / WhiteTemp 6500 / 其它不变。
- 效果：天更深、海更鲜、云更亮 —— 比 v1 更接近参考 01/05 的「超饱和清新蓝」。（写进 `r17_hdri_sky.py`）

### 24.3 试过/没做的

- 试过把反射改成「屏幕空间 SceneColor 翻转镜像」：需要每机位一个 horizon 参数（A 0.247 / B 0.38），没做（现方案用 CameraPositionWS 自动适配机位）。
- 试过「镜像相机 RT（SceneCapture2D）」让倒影含人/岸/道具：镜像是从水面下看世界，地形/背面剔除/全局 clip plane 一堆问题（R16 已见 PlanarReflection 会把云裁没）；本轮没做，留 R20 评估。
- 湿沙带也做倒影（04 的湿地面感）—— 没做；可把 alpha 遮罩放宽到 d∈[0,80] 试。
- 倒影波纹加 `Time` 动画 —— 没做（静帧看不出；以后可加）。

### 24.4 结论

- R19 = 镜面层参数定型（LIFT .30 三档验证过）+ 调色 v2；`verify_r19.py` → OK（MirrorSheet / M_ShallowMirror / Alpha .85 / Gain .52 / Lift .30 / PPV 1.22/1.42/1.03 / Sun −48.5/35/4.0）。
- 仍不足：假反射（只反天空/云）；倒影偏白絮；不到 01 的清晰镜面；近岸略白；性能未测。
- 下一轮候选：镜像相机 RT（含人/岸）或湿沙倒影；金色逆光/光束/光晕；暮色/夜/彗星。

---

## 25. 第二十轮（R20）：金色黄昏 / 暮色备选 —— HDRI 换 `kloppenheim_06_puresky` + 暖阳 + 暖雾（2026-12-27 凌晨）

> 参考 03/04/06 有**金色逆光/暮色**；R19 的蓝天是用户说喜欢的「蓝色清新感」→ 这轮做**金色黄昏备选**（不改默认！默认仍 = R19 蓝天版）。
> 图：`docs/reports/shinkai/18`（R19 蓝天 vs R20 金色 对比）、`19/20`（R20 金色 A/B 全图）；脚本 `scripts/ue/r20_sunset_sky.py`；`verify_r19.py`（回退蓝天后）→ OK。

### 25.1 HDRI

- Poly Haven **CC0** `kloppenheim_06_puresky` 4K（Greg Zaal（Original）、Jarod Guest（Sky edits））→ `T_KloppenheimSky`（**TextureCube**）。
- 自写解码（`_downloads/shinkai_hdri/analyze_hdr.py`）：**太阳 elev≈7.7°**、u≈0.607（az≈218.7°）；max lum 46（太阳在云后，不算晃眼）；上半天 mean rgb≈(0.33,0.47,0.74)、地平线≈(0.98,0.87,0.81)（暖白）。
- 观感：低太阳 + 金色云边 + 亮雾（"金色黄昏"）。

### 25.2 改了啥（R20 脚本）

- `M_Sky_ShinkaiSunset`（与 R17 的 HDRI 材质同一 graph；`WorldPosition→TextureSample(T_KloppenheimSky)×1.1→Emissive`；Unlit/TwoSided/IsSky）→ `SkyDomeHDRI` 材质换成它。
- **倒影也换采新天空**：`R18_SKY_TEX=/Game/Environment/Sky/T_KloppenheimSky` 跑 `r18_mirror.py` → `M_ShallowMirror` 采样 T_KloppenheimSky（默认参数不变：Alpha .85 / Gain .52 / Lift .30）。
- **Sun**：pitch **−14°**（HDRI 太阳 7.7°，但纯 7.7° 掠射下沙几乎没直射光→发紫；抬到 14° 折中）、yaw **39**、int **10.0**、**3000 K**。
- SkyLight **0.55**（压低环境光，让暖阳当主光）；**exposure bias −0.35**；**Fog 暖 (0.80,0.62,0.52) / density .003**；调色 v2（contrast 1.22 / sat 1.42）保留。

### 25.3 迭代

| 次 | 参数 | 结果 |
|---|---|---|
| r20a | Sun −7.7°/5.0/3800K；SkyLight 1.0；exposure −.15；gain 1.1 | 金色云出来；**沙面发淡紫**（低太阳掠射直射少，冷天光主导） |
| r20b | Sun −14°/7.0/3400K；SkyLight .7；exposure −.3 | 沙暖成粉色；水镜反金色云 |
| **r20c** | Sun −14°/10/3000K；SkyLight .55；exposure −.35 | **天金、沙暖金、水反金色云/光**（选它，= 19/20 图） |

### 25.4 决定：默认保留 R19 蓝天

- 用户明确说喜欢「**这种蓝色的清新感**」→ **默认地图/材质状态仍 = R19 蓝天**：用 `git checkout -- DreamBeach/Content/Maps/L_Beach.umap DreamBeach/Content/Materials/M_ShallowMirror.uasset` 回退，并跑 `verify_r19.py` → **OK**（Sun −48.5/35/4.0、exposure −0.45、contrast 1.22、MirrorSheet 等）。
- **金色版保留为备选**：素材 `T_KloppenheimSky` / `M_Sky_ShinkaiSunset` + 脚本 `r20_sunset_sky.py` 已入库；复现：跑 `r20_sunset_sky.py`（默认 = r20c 调好的值）→ `$env:R18_SKY_TEX="/Game/Environment/Sky/T_KloppenheimSky"` 跑 `r18_mirror.py`。回蓝天：再跑 `r17_hdri_sky.py` + `r18_mirror.py`（默认）即可（或 git checkout）。
- 说明：R20 金色只是「色调/天空/光」的备选；没做专门的**光束/丁达尔/光晕**（太阳在云后，lens flare 仍 .3 没看出明显）；倒影仍假反射；未测性能。
- **待用户选**：默认要蓝天（现选）还是金色黄昏？或两个都要（可做白天/黄昏切换）。

---

## 26. 第二十一轮（R21）：湿沙带也做镜面反射 —— 贴地条带 WetMirrorStrip（04 的湿地面倒影）（2026-12-27 凌晨）

> 目标：参考 04 的「湿地面反天空/电车」；R19 只有水面（MirrorSheet 平面）有云倒影，**湿沙带还是哑光**。
> 图：`docs/reports/shinkai/21`（R19→R21 前后）、`22`（特写）、`23–25`（A/B/H）；脚本 `scripts/ue/r21_wetmirror.py`（+ `r18_mirror.py` 改 alpha/平面）；`_downloads/verify_r21.py` → OK；默认仍 = R19 蓝天。

### 26.1 试错：为什么直接放宽 alpha 没用

- 先把 `M_ShallowMirror` 的 alpha 加 wet 遮罩、`MirrorSheet` 的 y 覆盖加长（loc −29750 / scale 605 → y +5m…−600m）→ 截图 **湿沙带仍无变化**（diff 0.7 = 噪声）。
- **原因**：`MirrorSheet` 是一张 z=−9.7 的大平面；**湿沙比它高**（z 从 −10 往上）→ 在湿沙处平面被沙面深度挡住，画不出来。
- → 湿沙这层要**贴地的网格**：复用岸线水膜的地形条带 `SM_ShoreFilmStrip`（`d∈[−170,180]`，贴 profile+2.5）当 actor，材质用 `M_ShallowMirror`。

### 26.2 做法

- 新 actor **`WetMirrorStrip`**（`scripts/ue/r21_wetmirror.py`；可 `R21_WET=0` 删）：StaticMeshActor，mesh `SM_ShoreFilmStrip`，material `M_ShallowMirror`，loc (0,0,0)，NoCollision、cast_shadow False、**translucency_sort_priority 11**（画在 `MirrorSheet` 之后）。
- `M_ShallowMirror` 的 alpha（`r18_mirror.py` 的 ALPHA_CODE）加 wet 遮罩：
  `wet = saturate((110−d)/20) · saturate((d+5)/15)`；`return A · (mask·fade + wet·0.55)` → 水侧照旧、湿沙带 d∈[5..110] 有 0~0.47 的镜面反射（渐隐）。
- `MirrorSheet` 加长到覆盖 y +5m（loc −29750 / scale 605）——只为 alpha 计算连续，实际湿沙由条带负责。
- 其余 = R19 蓝天版（Sun −48.5/35/4.0/5600、PPV v2、Mirror alpha/gain/lift .85/.52/.30）。

### 26.3 结果 / 验证

- 湿沙带出现**反天空/云的镜面光**（像 04 的湿地面）；水面近岸带因两层叠加（MirrorSheet + 条带）反射更强一点。B 机位看更明显（图 24）。
- 对比：R19 vs R21 water/shore 区域差分明显（图 21/22 可见）；`_downloads/verify_r21.py` → OK（76 actors；WetMirrorStrip mesh/mat/sort 11；MirrorSheet loc/scale；Alpha .85/Gain .52/Lift .30；PPV/Sun 同 R19）。
- 不足：仍是**假反射**（只反 HDRI 天空/云；不反人/岸）；条带两端（d 110→180）用 alpha 渐隐，但靠近沙面处可能有一点硬边/白纹（图 22 左右）；湿沙反射强度 0.55 还可调；性能未测。
- 回退：`R21_WET=0` 删 WetMirrorStrip；或 `git checkout 55cd4ef --`（R19 状态）。
- 下一步：光束/光晕；镜像相机 RT（含人/岸）；湿沙条带边缘再修；Time 波纹；性能。

---

## 27. 第二十二轮（R22）：「光感」pass —— 太阳光晕 + Bloom/镜头光晕（2026-12-27 凌晨）

> 参考 01/05 的晴空眩光/光晕感。HDRI 的太阳在实际 48.5° 高处、入不了画 → **在画面上方偏左的**世界方向上**加一团「太阳光晕」**（材质里算），并把 Bloom/镜头光晕推高。
> 图：`docs/reports/shinkai/26`（R21→R22 前后）、`27–29`（A/B/H 全图）；脚本 `scripts/ue/r22_sunglow.py`；`_downloads/verify_r22.py` → OK。

### 27.1 做法（`r22_sunglow.py`，重建 `M_Sky_ShinkaiHDRI`）

- 天空材质（Unlit/TwoSided/IsSky）在原来的 `WorldPosition→TextureSample(T_KloofendalSky)×0.45 → Emissive` 基础上加 **Custom float3 glow**：
  `d=normalize(WP)`（穹顶中心=原点 → d 就是世界方向）；`S` = 世界方向 `yaw −123° / elev 10°`（≈画面左上 ~x180,y60 处）；
  `g = pow(saturate(dot(d,S)), 250)*5.0 + pow(...,16)*0.8`；返回暖白 `(g*1.00, g*0.96, g*0.86)`；`Add` 进 Emissive。
  → 一个核（P=250 ≈ 4° 半径）+ 大晕（P=16 ≈ 18°）。
- **PPV**：bloom_intensity **1.0 → 1.5**、bloom_threshold **.6 → .5**、lens_flare_intensity **.3 → 1.2**（其余 grain .06 / fringe .30 / vignette .25 不变）。
- 方向：相机朝 −Y 时左 = −X；左上角 = yaw −123（相对视轴左 ~33°）、elev 10°。和角色影子（往右下）方向一致 → 看起来像真的左上方太阳。

### 27.2 迭代

| 次 | 参数 | 结果 |
|---|---|---|
| r22a | yaw −140 / elev 10 / I1 4 P1 300 / I2 .6 P2 24 + bloom 1.5 / thr .5 / flare 1.2 | 左上角一团柔光（一部分出画）→ 太靠边 |
| **r22b** | **yaw −123 / elev 10 / I1 5 P1 250 / I2 .8 P2 16** | 光晕入画（左上 x≈180,y≈60），有大晕+暖白核；B 机位也明显（图 28）→ **选它** |

### 27.3 验证 / 不足

- `_downloads/verify_r22.py` → OK：`M_Sky_ShinkaiHDRI` Unlit/TwoSided/IsSky、9 个表达式（=原 5 + Custom + Add 等）；PPV contrast 1.22 / sat 1.42 / exposure −0.45 / **bloom 1.50 / thr .50 / flare 1.20** / grain .06 / fringe .30 / vignette .25；MirrorAlpha .85/Gain .52/Lift .30；WetMirrorStrip / MirrorSheet / SkyDomeHDRI 都在（76 actors）；Sun −48.5/35/4.0。
- 不足：**是假光晕**（画在天空上的 glow，不是真的太阳/体积光/丁达尔）；光晕不参与水面倒影（倒影采样 cube 纹理，没 glow）；HDRI 里真实太阳在 48.5°（画外）→ 严格说光源方向与光晕位置不完全一致（只求观感）；光晕强度/大小可调；B 机位有点“白爆”；性能未测。
- 可回退：`R22_GLOW=0` 跑 `r22_sunglow.py`（去掉 glow；但 bloom/flare 仍是 1.5/1.2 → 需要一起调回）；或 git checkout（回 R21：`94dfe05`）。
- 下一步：**光束/丁达尔**（真体积光？）、**镜像相机 RT（含人/岸）**、湿沙边缘修、**Time 波纹**、测帧率；等用户选默认（蓝天/金色/切换）。

---

## 28. 第二十三轮（R23）：倒影波纹加 Time 动画 —— 云倒影「流动」起来（2026-12-27 凌晨）

> 之前 `M_ShallowMirror` 的反射波纹是**静态**的（只有 WP.x/WP.y），水面倒影是定格；这轮加 `Time` → 倒影随水波缓慢流动（配合 Ocean/水膜自身的动画）。
> 图：`docs/reports/shinkai/30`（GIF 8 帧，y 180–470 裁切）、`31`（4 帧静态对比）、`32`（A 全图）；脚本 `scripts/ue/r18_mirror.py`（改）；`_downloads/verify_r23.py` → OK。

### 28.1 改动（`r18_mirror.py`）

- 反射 Custom 的 `REFLECT_CODE` 加 `T`：
  `r = normalize(r + float3(0.028*sin(WP.y*0.06 + WP.x*0.02 + T*1.1), 0.028*sin(WP.x*0.05 + T*1.5), 0))`（幅度 .025→**.028**；两个时间相位 **1.1 / 1.5 rad/s** → 周期 ~5.7s / ~4.2s）。
- 新增 **`MaterialExpressionTime` → Custom 输入 `T`**（env：`R18_RIPPLE` 幅度默认 .028、`R18_TSPD1` 1.1、`R18_TSPD2` 1.5）。
- 其余不变（Alpha .85 / Gain .52 / Lift .30；wet 遮罩；Kloofendal 天空；调色 v2 / bloom 1.5 / flare 1.2 / 光晕）。

### 28.2 验证（同机位 A）

- 动画：`r12_sweep.ps1 -Cam A -Times "12.6,12.8,...,14.0" -Tag r23`（T=WorldTime；8 帧，步 .2s）→ GIF `30`（140ms/帧，裁 y 180–470）、静态 4 帧 `31`。
- 差分（同机位）：**T13.2→14.0：全图 mean 8.0 / 水区 27.9 / 湿沙带 6.2 / 天空 0.6 / 沙 0.7** → 只有水（+湿沙带）在动；`r22_final`（静态）→ `r23@13.2`：全图 1.63 / 水区 4.24（静态波纹相位换成 T 后的差别）。
- `_downloads/verify_r23.py` → OK：`M_ShallowMirror` 19 表达式、Alpha .85/Gain .52/Lift .30；`M_Sky_ShinkaiHDRI` 9 表达式 is_sky=True；PPV contrast 1.22 / sat 1.42 / exposure −.45 / bloom 1.50 / thr .50 / flare 1.20；Sun −48.5/35/4.0；actors 同 R22。

### 28.3 不足 / 下一步

- 只是让**倒影波纹**动起来（没有加波光 sparkle、没有真反射）；GIF 里同时有 R12 的潮位/水膜变化（T 变了）。
- 波纹幅度/速度（R18_RIPPLE/TSPD1/TSPD2）还可调；静态截图看不出动态 → 以 GIF 为准。
- 下一步：光束/丁达尔；湿沙条带边缘；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。

---

## 29. 第二十四轮（R24）：「波光」sparkle —— 水面/湿沙上的细碎亮点（2026-12-27 凌晨）

> 参考 01 水面上的反光碎光。在 `M_ShallowMirror` 的自发光里加一层 **twinkle 亮点**（世界网格 hash + Time 闪烁）；alpha 遮罩自然只留在水/湿沙。
> 图：`docs/reports/shinkai/33`（R23→R24 前后）、`34`（特写）、`35–37`（A/B/H）；`_downloads/verify_r24.py` → OK；默认仍蓝天。

### 29.1 做法（`r18_mirror.py`）

- 新 Custom float3 `SPARK_CODE`（输入 WP, T）：
  `p=WP.xy*(0.09,0.13)`（格 ~11×8cm）；`h=hash(floor(p))`；`tw=0.5+0.5·sin(T*2.2*(1+1.7h)+h*2π)`；
  `s = step(0.96, h) · pow(tw,6) · smoothstep(0.45,0,|frac(p)−0.5|) · near`（`near=saturate((WP.y+900)/700)` → 只近景 y>−900cm）；
  `g=s*3.2` → 暖白 `(g, .98g, .90g)`；`Add` 到 Emissive（在 `mul` 之后）。
- env：`R18_SPKX/SPKY` 格大小、`R18_SPKTHR` 密度阈值、`R18_SPKI` 强度、`R18_SPKSPD` 闪烁速度（默认 .09/.13/.96/3.2/2.2）。
- 其余 = R23（Time 波纹、wet 遮罩、Alpha .85/Gain .52/Lift .30、天空光晕/bloom/flare）。

### 29.2 迭代 / 结果

| 次 | 参数 | 结果 |
|---|---|---|
| r24a | 格 .07/.11，thr .93，I 2.5 | 亮点偏多（有点“沙粒/尘”感）|
| **r24b** | **格 .09/.13，thr .96，I 3.2** | 稀疏一些、更亮 → 选它（图 33–37）|

- `_downloads/verify_r24.py` → OK：`M_ShallowMirror` 23 表达式（+spark 两节点）、Alpha .85 / Gain .52 / Lift .30；`M_Sky_ShinkaiHDRI` 9 表达式；PPV contrast 1.22 / sat 1.42 / exposure −.45 / bloom 1.50 / thr .50 / flare 1.20；Sun −48.5/35/4.0；actors 同 R22（76）。
- 观感：水/湿沙带出现细碎亮点，随 Time 闪烁（GIF 才能看出闪）；B 机位也明显（图 36）。

### 29.3 不足 / 下一步

- **不物理**：纯程序亮点（不是按太阳/法线算的高光），密度较均匀 → 有点像“撒亮的沙”；可再按菲涅尔/太阳方向调制。
- 在亮青色浅水区对比度低（主要在湿沙/深色水面可见）；dry sand 不闪（near 限制在 y>−900）；只影响 `M_ShallowMirror` 的两个 actor（MirrorSheet / WetMirrorStrip）。
- 参数可调（`R18_SPK*`）；不参与 Ocean 本体高光（Ocean 自有 specular 仍在）。
- 下一步：光束/丁达尔；湿沙条带边缘；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。
## 30. 第二十五轮（R25）：「太阳光芒」—— 光晕里加放射状射线（2026-12-27 凌晨）

> 参考 05/03 太阳周围的放射状光芒。R22 的 glow 只有团状光晕 → 这轮在同一个 Custom 里加 **rays**（绕太阳方向的极角 × cos(N·ang)）。
> 图：`docs/reports/shinkai/38`（R24→R25 前后）、`39–41`（A/B/H）；`_downloads/verify_r25.py` → OK；默认仍蓝天。

### 30.1 做法（`r22_sunglow.py` 的 glow Custom 加 rays）

- 在 glow code 里加：
  ```
  rt = normalize(cross(S, (0,0,1))); up2 = cross(rt, S);
  ang = atan2(dot(d, up2), dot(d, rt));          // 绕太阳方向的极角
  rays = pow(c,6.0) * pow(saturate(0.5 + 0.5*cos(ang*N + 0.7)), P) * I;
  g += rays;
  ```
  默认 **N=9**（9 条光芒）、**P=6**（锐度）、**I=0.6**（强度）；env `R22_RAYS_N / R22_RAYS_I / R22_RAYS_P`。
- 其余不变：glow I1 5/P1 250、I2 .8/P2 16；bloom 1.5 / thr .5 / flare 1.2；天空其他 = R17。

### 30.2 结果 / 验证

- 太阳（左上）周围出现**放射状光芒**：A 机位向右下扇开（图 38 下）；B 机位更明显（图 40，像 05 的太阳）。
- `_downloads/verify_r25.py` → OK：`M_Sky_ShinkaiHDRI` 10 表达式（glow Custom 里含 rays）、`M_ShallowMirror` 23 表达式；Alpha .85/Gain .52/Lift .30；PPV contrast 1.22 / sat 1.42 / exposure −.45 / bloom 1.50 / thr .50 / flare 1.20；Sun −48.5/35/4.0；actors 76 同前。
- 与 R24 的差只在天空（rays 在天空材质里，不影响倒影 — 倒影采样 cube 纹理）。

### 30.3 不足 / 下一步

- 仍是**假光芒**：长在天空穹顶材质上的 2D 图案（不是体积光/丁达尔），不会随遮挡/云变化；条纹固定 9 条、不旋转。
- 只在太阳周围；太阳本身也是假方向（HDRI 真太阳 48.5° 画外）。
- 下一步：湿沙条带边缘修；sparkle 按太阳/菲涅尔调制；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。

---

## 31. 第二十六轮（R26）：「更蓝更深」调色 v3 —— 天空材质 grade + PPV 饱和 + 镜面加深（2026-12-27 凌晨）

> 拿 R25 的图跟参考 01 并排看：我们的天偏灰蓝（sky 右半 mean RGB 136/155/182）、水偏绿浅；参考 01 是**深天蓝**（mean 83/169/231）+ **深蓝镜面水**。这轮往「更蓝更深」推。
> 图：`docs/reports/shinkai/42`（R25→R26 前后）、`43–45`（A/B/H）；`_downloads/verify_r26.py` → OK。

### 31.1 改动（4 个旋钮一起；都已写回脚本默认）

1. **天空材质加 sky grade**（`r22_sunglow.py` 的 `build_material`）：采样×gain 之后插一个 Custom：`lum=dot(c,.299,.587,.114)`；`c=lerp(lum,c,SAT)`；`c=pow(c,GAMMA)`。默认 **SKY_SAT 1.5 / SKY_GAMMA 1.18**（env `R22_SKY_SAT / R22_SKY_GAMMA`）→ 天更蓝更深、云更亮。
2. **光晕收敛**（同一脚本）：glow I1 5→**4.0**、I2 .8→**.65**、rays I .6→**.5**（太阳别把天洗白）。
3. **PPV 调色 v3**（`r17_hdri_sky.py`）：contrast 1.22→**1.24/1.22/1.20**；sat 1.42→**1.60/1.46/1.52**；gain 1.03/1.00/1.03 不变。
4. **镜面加深**（`r18_mirror.py`）：`MirrorGain` .52→**.65**、`MirrorAlpha` .85→**.90**（倒影更实 → 水更深蓝）。

### 31.2 迭代

| 次 | 改动 | 结果 |
|---|---|---|
| r26a | 只动镜面 Gain .65 / Alpha .90 | 水只亮一点（水区 diff 5.77）→ 单靠镜面不够 |
| r26b | + PPV 调色 v3（contrast 1.24 / sat 1.60） | 天/水略深（sky 136→132） |
| r26c | + 天空材质 grade 1.35 / 1.08 | 天明显更蓝（sky 122/153/187） |
| **r26d/final** | **grade 1.5 / 1.18 + glow 4.0/.65 + rays .5** | 天更深（**skyR 112/149/187**）、云更亮、远水更鲜（**44/167/212**）；沙略偏粉白 → 选它 |

### 31.3 验证 / 不足

- `_downloads/verify_r26.py` → OK：`M_ShallowMirror` alpha .90 / gain .65 / lift .30、`M_Sky_ShinkaiHDRI` 11 表达式（多了 sky grade Custom）；PPV contrast 1.24 / sat 1.60 / exposure −.45 / bloom 1.50 / thr .50 / flare 1.20；Sun −48.5/35/4.0；actors 76。
- 与 R25 差：全图 mean **12.2**（sky 10.7 / water 11.2 / wet 11.7 / sand 14.1）。
- 不足：离参考 01 的深天蓝（83/169/231）还有距离（我们的天空有一半被太阳光晕+云+雾洗亮）；水还是亮青绿底（镜面只覆 90%）；沙被 sat 1.60 带得更粉白；参考 01 的深蓝「镜面映天」需要水本身更深色（Ocean 色）——未动水材质参数。
- 下一步：湿沙条带边缘；sparkle 调制；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。

---

## 32. 第二十七轮（R27）：倒影也做 sky grade —— 水的蓝更深（更近参考 01 的深蓝镜面）（2026-12-27 凌晨）

> R26 给天空材质加了 grade（SAT 1.5/gamma 1.18），但**倒影采样的是未调色的 cube 纹理** → 倒影比真天淡、水偏浅。这轮给倒影也加同样的 grade。
> 图：`docs/reports/shinkai/46`（R26→R27 前后）、`47–49`（A/B/H）；`_downloads/verify_r27.py` → OK。

### 32.1 做法（`r18_mirror.py`）

- 在 `[TextureSample(T_KloofendalSky, R) × MirrorGain]` 之后插 **mirror grade** Custom：
  `lum=dot(c,(.299,.587,.114))`；`c=lerp(lum,c,MSAT)`；`c=pow(c,MGAM)`。默认 **MSAT 1.5 / MGAM 1.18**（与天空 sky grade 同一组，env `R18_MSAT / R18_MGAM`）。
- 之后照旧 → Add sparkle → Emissive。其它 = R26。

### 32.2 结果 / 验证

- 水色（同机位 A，水区 y 290–340 mean）：R26 **106/174/203** → R27 **80/170/209**（参考 01 水 mid 约 **91/149/204**：更接近）；远水 44/167/212→**31/164/215**；湿沙带 163/164/186→157/162/190；天空/沙不变（diff sky .63 / sand .47）。
- 与 R26 差：全图 mean 3.41 / 水区 9.56 / 湿沙带 4.36。
- 试过更强（r27b：MSAT 1.65/MGAM 1.22 → waterMid 75/168/210）只是略深 → 没选；保留与天空同 grade 的 **1.5/1.18**。
- `_downloads/verify_r27.py` → OK：`M_ShallowMirror` 26 表达式、alpha .90 / gain .65 / lift .30；`M_Sky_ShinkaiHDRI` 11 表达式；PPV contrast 1.24 / sat 1.60 / exposure −.45 / bloom 1.50 / thr .50 / flare 1.20；Sun −48.5/35/4.0；actors 76。

### 32.3 不足 / 下一步

- 水更蓝了，但**离 01 的深蓝镜面还差**：近岸浅水还是亮青绿（Ocean 的散射/吸收没动）；`mirror grade` 是 2D 调色，不是真的水色。
- 下一步：湿沙条带边缘修；sparkle 按太阳/菲涅尔调制；测帧率；动 Ocean 水色（Scattering/Absorption）或深蓝滤镜；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。

---

## 33. 第二十八轮（R28）：「风线」—— 天空上的细白弧线（2026-12-27 凌晨）

> 参考 01/06 里天上飘着的**细白弧线（风线）**——新海诚空镜的情绪符号。在天空材质的 glow Custom 里按世界方向加两条细线。
> 图：`docs/reports/shinkai/50`（R27→R28 前后）、`51–53`（A/B/H）；`_downloads/verify_r28.py` → OK。

### 33.1 做法（`r22_sunglow.py` 的 glow Custom 里加 wind）

- `d = normalize(WP)`；两条「世界方向上的曲线」：
  `f1 = d.z − (0.125 + 0.055·sin(d.x*4.5+0.6) + 0.025·sin((d.x+d.y)*7.0))`
  `f2 = d.z − (0.070 + 0.035·sin(d.x*3.0+2.1) + 0.02·sin(d.y*6.0+1.0))`
  `w1 = exp(−(f1/0.0045)²)`、`w2 = exp(−(f2/0.0035)²)`；`wind = (w1 + 0.7·w2)·smoothstep(0.02, 0.12, d.z)·WIND_I`
  → `g += wind`（暖白，进 Emissive；会被 bloom 微微放大）。
- 默认 **WIND_I 0.45**；env `R22_WIND`（0=关）、`R22_WIND_I`。曲线在 **elev 4–10°**（画面 y≈60–150）→ 刚好在天空中部（第一版放到 9–17° 被画面顶裁掉 → 挪低）。
- 其余 = R27（sky grade / glow / rays / PPV v3 / 倒影 grade / sparkle / 波纹 / 湿沙）。

### 33.2 迭代 / 结果

| 次 | 参数 | 结果 |
|---|---|---|
| r28a | 线在 elev 9–17°，I .35 | 线在画面顶被裁掉（只在 y<40 出现） |
| r28b | 线挪到 elev 4–10°，粗 .008/.006，I .5 | 两条白色粗带——太粗太亮 |
| **r28c/final** | 细 .0045/.0035，I **.45** | 两条细白弧线横过天空（A 图 50 下、B 图 52 好看）；选它 |

### 33.3 验证 / 不足

- `_downloads/verify_r28.py` → OK：`M_Sky_ShinkaiHDRI` 12 表达式、`M_ShallowMirror` 26 表达式；alpha .90/gain .65/lift .30；PPV contrast 1.24/sat 1.60/exposure −.45/bloom 1.50/thr .50/flare 1.20；Sun −48.5/35/4.0；76 actors。
- 不足：风线是天空材质里的**2D 图案**（世界方向曲线）——只在天上，**不映进水里**、不随云遮挡；线型固定（2 条、不飘动、不旋转）；A 机位一条线略靠上边缘。
- 下一步：湿沙条带边缘修；sparkle 按太阳/菲涅尔调制；测帧率；动 Ocean 水色；真·光束/丁达尔；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。

---

## 34. 第三十轮（R30）：夜 / 彗星备选（参考 02《你的名字》）（2026-12-27 凌晨）

> 参考 02 的**星空 + 彗星**。做了第三个 mood 备选：夜 HDRI（Poly Haven CC0 `rogland_clear_night`）+ 程序化彗星；**默认仍是白天蓝天**（已回退，`verify_r28` OK）。
> 图：`docs/reports/shinkai/57`（白天 vs 夜对比）、`58`（夜 pitch 10，主图）、`59`（夜 pitch 6）；脚本 `scripts/ue/r30_night_sky.py`；新资产 `T_RoglandNightSky` / `M_Sky_ShinkaiNight`。

### 34.1 做法

- **夜 HDRI**：`rogland_clear_night` 4K（CC0，Greg Zaal；银河拱 + 满天星）→ `T_RoglandNightSky`（TextureCube）。
- **新材质 `M_Sky_ShinkaiNight`**（Unlit/TwoSided/IsSky）：
  - 采样方向：`normalize(WP)`，z 钳到 ≥0.02（避免看到 HDRI 下半的地面）；`× gain .55` → grade（`lerp(lum,c,1.25)` → `pow 1.0` → `× tint (0.62,0.78,1.18)` 偏蓝）。
  - **低空遮罩**：`smoothstep(0.10, 0.42, d.z)` 把 elev <5.7°→24° 的天空渐隐到深蓝 `(0.010,0.017,0.040)` → 盖掉 HDRI 的岩石/地形剪影。
  - **程序化彗星**（Custom）：头 `H=(yaw −118°, elev 16°)`，尾朝 `T=(yaw −55°, elev 34°)`；在 H→T 的大圆上：`u=atan2(dot(d,Tdir),dot(d,H))`（沿尾）、`side=dot(d,N)`（离大圆）；尾 `exp(−(side/(0.005+0.035u))²)·exp(−u/0.22)`，颜色 **紫→蓝**渐变；头 `exp(−(u²+side²)/3e-5)×4` 亮白；Add 进 Emissive。
  - （没有 glow / rays / wind / sky grade —— 那些是白天材质的，夜材质另建。）
- **环境**：Sun pitch −40°/yaw35/**0.2**/7200K（冷月光）；SkyLight **.45**；exposure **−1.5**；lens flare **.4**；PPV contrast 1.10 / sat 1.28 / gain (1,1,1)；Fog (0.03,0.05,0.11)/.0025；`SkyDomeHDRI` 材质→ `M_Sky_ShinkaiNight`，yaw **−144°**（把银河转到正前方）；倒影：`R18_SKY_TEX=/Game/Environment/Sky/T_RoglandNightSky` 跑 `r18_mirror.py`（mirror 其它默认）。
- **机位**：夜用 `-FollowCam "10,-90" -PlayerAt "250,480"`（pitch +10 看更多天）→ `58`；另 `pitch 6` → `59`。

### 34.2 迭代（踩的坑）

| 次 | 结果 |
|---|---|
| r30a（默认 exposure −.15 / SkyLight 1.6 / zmin .035） | 像「蓝调白天」；**HDRI 的远山/树剪影**横在海上（rogland 的岩石升到 ~20°）|
| r30b（exp −1.2 / sky .7 / sun .3 / **zmin .10**）| 变暗了，但**剪影还在**（岩石高于 5.7°）|
| r30c（**zmin .35**）| 剪影没了，但**星星被拉成一条条竖纹**：把 z 钳到常数后，所有低空方向都采到同一圈 elev 20° 的天空 → 竖直拉伸 |
| r30d（**低空 mask .22–.40** + 机位 pitch 6 + 彗星抬到 elev 16）| 遮罩+机位切掉剪影；星空/银河/彗星出来了；但 flare 光斑明显（flare 1.2）|
| r30e（mask .10–.42、exp −1.5、sky .45、sun .2、**flare .4**）| 过渡更柔、更暗一点 → 可（pitch 6 图 59）|
| **r30f（pitch 10）** | 天更多、彗星完整（紫→蓝长尾）→ **主图 58 / 对比 57** |

### 34.3 决定 / 复现 / 不足

- **默认不改**：`git checkout -- DreamBeach/Content/Maps/L_Beach.umap DreamBeach/Content/Materials/M_ShallowMirror.uasset` 回退；`verify_r28` → **OK**（白天蓝天状态原样）。夜素材/脚本入库当备选。
- 复现：跑 `r30_night_sky.py`（默认 = 选定的夜参数，含 mask/彗星/曝光）→ `R18_SKY_TEX=/Game/Environment/Sky/T_RoglandNightSky` 跑 `r18_mirror.py` → `Shot-Play.ps1 -FollowCam "10,-90" -PlayerAt "250,480" -Delay 12.59`。回白天：`git checkout` 或跑 `r17`+`r22`+`r18_mirror` 默认。
- 不足：低空那条**深蓝暗带**看得出（遮罩的副作用，没有真云/雾过渡）；HDRI 的地形只能靠遮罩盖；无夜云；彗星是程序化直线尾（不是 02 那种分叉大彗星）；夜海几乎看不到倒影（夜 HDRI 暗）；星空/彗星静止；残留一点 flare 光斑。

---

## 35. 第三十一轮（R31）：水色调研（负结果）—— 动 Ocean Scattering / 近岸 alpha 都几乎没变化（2026-12-27 凌晨）

> 目标：想让近岸浅水更深蓝（参考 01）。试了「改 Ocean 水色」与「抬高近岸镜面 alpha」——**都没什么效果**；记下来免得以后再试。
> 图：`docs/reports/shinkai/60`（水区裁切 3 行对比）；`_downloads/verify_r31.py` → OK（已还原）。

### 35.1 试了什么

| 次 | 改动（单变量） | 结果 |
|---|---|---|
| r31a | `DREAM_MIC2="vec:Scattering=0.007,0.012,0.020,0.5"`（R13 的 .011/.019/.030 ×.64）→ `water46_tune.py` | 全图 diff **0.79** / 水区 **1.42**；水 mid 80/169/209（原来 80/170/209）→ **几乎没变** |
| r31b | `M_ShallowMirror` 的 `fade` 底 `FADE0` .15→**.40**（`r18_mirror.py` 新 env `R18_FADE0`，`fade=FADE0+(1−FADE0)·shallow`） | 近岸区 diff **2.38** / 全图 1.29；近岸带 167/202/214（原 168/203/214）→ **几乎没变** |

### 35.2 为什么（结论）

- 水面被 `M_ShallowMirror`（Alpha **.90**）盖住 → **Ocean 自己的颜色只透出 ~10%** → 调 Ocean 的 Scattering 等参数在画面上几乎看不出来（≥ R18 之后就是这样）。
- 近岸「亮青」带主要来自 **`M_ShoreFilm`（AQUA 水膜）+ 浅水/湿沙反光**（film 在 mirror 下面）；单抬 mirror 近岸 alpha 底也没用（本来就 0.15→0.9 渐升，抬 .25 只影响最贴水线的一窄条）。
- → **想改水的深浅蓝，要动的是**：`M_ShallowMirror` 的 mirror grade / gain / alpha（已调）、`M_ShoreFilm` 的 AQUA 色、或 `M_Sand_Final` 湿沙底色；**不是 Ocean 水色**。

### 35.3 状态

- **已全部还原**：Scattering 回 `(0.011,0.019,0.030,0.5)`、Absorption (10,150,350,8)、FADE0 回 .15（`r18_mirror.py` 的 `R18_FADE0` 参数保留，默认 .15 = 原行为）；`verify_r31` → OK（MIC Scattering/Absorption 读回正确；Mirror alpha .90/gain .65/lift .30）；`verify_r28` → OK。画面 = R28/R29 状态。
- 顺带：docs/10 的 §29–§34 顺序整理回 29→34（之前按锚点 append 串了）。
- 下一步：真·光束/丁达尔；湿沙边缘/sparkle 调制；暮色 06；测帧率；等用户选（3 个 mood）。

---

## 37. 第三十三轮（R33）：细节修 —— 波光「成片闪」+ 湿沙带外缘噪声（2026-12-27 凌晨）

> 两个小 polish：① 波光不再均匀撒点，用低频 patch 调制成片闪；② 湿沙带外缘（d≈110 的 wet 渐隐）加 x 噪声 → 不再是沿 bend(x) 的规则直边。
> 图：`docs/reports/shinkai/65`（R32→R33 前后）、`66–68`（A/B/H）；`verify_r31` 读回 → OK。

### 37.1 改动（`r18_mirror.py`，只改 Custom 代码字符串）

- **波光 patch**：`SPARK_CODE` 里 `s *= patch`，`patch = 0.30 + 0.70·saturate(0.5 + 0.5·sin(WP.x·0.018 + 1.3)·sin(WP.y·0.031 + 0.4))`（~30–80m 尺度的「起风区」）→ 亮点成片，有的水面碎光多、有的少。
- **湿沙外缘 wob**：`ALPHA_CODE` 的 wet：`saturate((110.0 − d + wob)/22.0)`，`wob = 9·sin(WP.x·0.047+0.8) + 4·sin(WP.x·0.11+2.0)`（±13cm）→ 外缘起伏。
- 其它 = R32（LIFT .45 / Alpha .90 / Gain .65 / mirror grade / wet / sparkle thr .96 等）。

### 37.2 结果 / 验证

- 与 R32 差：mean **0.95**（水 1.65 / 湿沙 1.43）→ 小改动、不伤画面；近看波光成片、湿沙外缘有起伏（图 65）。
- `verify_r31` → OK：`M_ShallowMirror` 26 表达式、alpha .90 / gain .65 / lift .45；MIC Scattering (.011,.019,.030,.5) / Absorption (10,150,350,8)。

### 37.3 不足 / 下一步

- 波光 patch 是低频 sin（不随 T 变）；湿沙 wob 只是 x 方向 1D 噪声；都很轻。
- 下一步：真·光束/丁达尔；暮色 06；测帧率；mood 切换；等用户选（3 个 mood）。

---

## 38. 第三十四轮（R34）：三风格一键切换 `Look-Switch.ps1`（2026-12-27 凌晨）

> 三个 mood（蓝天默认 / 金色黄昏 R20 / 夜·彗星 R30）之前只能按文档手动跑脚本。现在 **一条命令切换并复原所有相关参数**：
> `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Look-Switch.ps1 -Look day|golden|night [-Shot]`
> 图：`docs/reports/shinkai/69`（三风格对比）、`70–72`（day / golden / night）。

### 38.1 三个 look 由哪些组成

| look | 天空/光（脚本）| PPV / 雾 / 穹顶（`r34_look_extras.py`）| 倒影（`r18_mirror.py`）|
|---|---|---|---|
| **day** | `r17_hdri_sky.py` → `r22_sunglow.py`（Kloofendal；grade/glow/rays/wind；Sun −48.5/35/4/5600；SkyLight 1.0；exposure −.45；contrast 1.24 / sat 1.60）| bloom 1.5 / thr .5 / flare 1.2；Fog (.50,.66,.88)/.0025；dome yaw 0 | 默认：T_KloofendalSky / gain .65 / alpha .90 / lift **.45** / mirror grade 1.5·1.18 |
| **golden** | `r20_sunset_sky.py`（Kloppenheim；Sun −14/39/10/3000；SkyLight .55；exposure −.35；contrast 1.22 / sat 1.42；Fog 暖 (.80,.62,.52)/.003；dome → M_Sky_ShinkaiSunset）| bloom **1.0** / thr **.6** / flare **.3**；dome yaw 0 | env：T_KloppenheimSky / gain **.52** / alpha **.85** / lift **.30** / MSAT **1.0** / MGAM **1.0** |
| **night** | `r30_night_sky.py`（Rogland+彗星+低空 mask；Sun −40/35/.2/7200；SkyLight .45；exposure −1.5；flare .4；contrast 1.10 / sat 1.28；Fog (.03,.05,.11)/.0025；dome yaw −144）| bloom 1.5 / thr .5（flare 由 r30 设 .4）| env：T_RoglandNightSky / lift **.30**（gain .65 / alpha .90 / mirror grade 1.5·1.18 默认）|

### 38.2 实测（`-Shot` 自带截图）

- **day**：r34_day vs R33 图差 **0.81**（风线/光晕/水色都在）→ ✅ 复原默认状态。
- **golden**：r34_golden vs R20 图差 **3.36**（新基线多了 sparkle、波纹 Time、湿沙 wob 等细节；整体是 R20 的金色黄昏）→ ✅。
- **night**：r34_night vs R30 图差 **0.42** → ✅（night 机位自带 pitch +10）。
- 切换后回 day：`verify_r31` → OK（`M_ShallowMirror` alpha .90 / gain .65 / lift .45；MIC Scattering (.011,.019,.030,.5)）。**注意**：`verify_r28.py` 里写的 lift 期望是旧的 .30 → 对 day 会报 FAIL，别理它；以 `verify_r31` 为准。
- 小坑：在同一个编辑器行里换材质之后立刻另起进程读回，可能读到上一版数值（`M_ShallowMirror` gain .52 旧值）→ 单独再跑一次 `r18_mirror.py` 后读回 .65/.45 正确（旧已知怪癖，画面本身是对的）。

### 38.3 备注

- `Look-Switch.ps1` 是 ASCII-only（PS 5.1 不依赖 BOM）；`r34_look_extras.py` 只负责 PPV bloom/thr/flare、day 的雾、day/golden 的 dome yaw。
- golden / night 现在是「R20 / R30 的配置在新基线上重放」——会比当初的原图多一点点后期（sparkle、波纹、湿沙 wob），差 3.36 / 0.42。
- 还缺：UI/按键切换（现在是命令行）；三套都要求默认是 day。

---

## 39. 第三十五轮（R35）：性能实测 —— `-DreamFpsLog`（2026-12-27 凌晨）

> 之前 `-ExecCmds "stat fps"` 的 overlay 不进截图 → FPS 一直没量成。这轮在 GameMode 里加了**日志式 FPS 采样**（`-DreamFpsLog`，默认完全不变）。
> 图：`docs/reports/shinkai/73-r35-fps-windows.png`；日志（不入库）`_downloads/r35_fps_*.log`；`_downloads/r35_stats.py`。

### 39.1 做了什么

- `DreamBeach/Source/DreamBeach/DreamBeachGameMode.cpp/.h`：重写 `Tick()`；`-DreamFpsLog` 才开；**跳过前 3 秒**（加载/编译着色器）；之后每 **60 帧**打一行：
  `[DreamFps] t=.. win=60 | avg=.. fps | slowest=.. fps (.. ms) | overall avg=.. fps`（窗口 avg、该窗口最慢一帧、从 3s 起的累计 avg）。
  **坑：`AGameModeBase` 默认不 Tick** → 构造函数里 `PrimaryActorTick.bCanEverTick = true; bStartWithTickEnabled = true;`（否则一行都不打）。
- `scripts/Shot-Play.ps1` 加 `-FpsLog` 开关（→ 追加 `-DreamFpsLog`）。

### 39.2 实测（1366×768 窗口 / RTX 5070 Laptop 8GB / 16GB RAM；A 机位，T=13.2；每次跑到 `-DreamShot` 后退出）

| 场景 | overall avg（3s 起）| 普通窗口 avg（min / 中位 / max）| 稳态（最后 5 窗口）| 最慢一帧（除截图）|
|---|---|---|---|---|
| **day**（默认蓝天）| **129.7 fps** | 110.2 / 132.0 / 157.9 | 140.8 | 66.3 fps（15.1 ms）|
| golden（金色黄昏）| **126.1 fps** | （日志被轮转覆盖，只留 overall）| — | — |
| **night**（pitch +10）| **141.6 fps** | 123.6 / 145.3 / 170.2 | 151.4 | 62.8 fps（15.9 ms）|
| day + `-ResX 1920 -ResY 1080` | 131.1 fps | 112.9 / 135.7 / 160.8 | 144.3 | 61.7 fps（16.2 ms）|

- 图 `73`：day 与 night 的窗口 avg 曲线 —— 前 2–3 秒从 ~110 爬到 ~150（**着色器预热**），t≈13.5 的凹口 = **截图卡顿**（那个窗口 slowest 5.0 fps / 203ms，avg 107）→ 不算也正常。
- **`-ResX 1920 -ResY 1080` 不生效**：截图仍 1280×720、FPS 与 1366×768 的 129.7 基本一样（131.1）→ 本机 -game 窗口上限约 1366×768（之前 R29 也见 1920 → 1280×720）。想量 1080p 得另想办法。
- 结论：当前默认画面 **~130 fps 整体 / 稳态 ~140–150 fps**（1366×768，含预热）→ 流畅；夜景反而更快（141.6；光晕/光芒少）。**没测**：真实游玩（移动/转视角）、更高分辨率、更弱显卡。

### 39.3 注意

- 这是**含预热**的「跑 15 秒」平均；更稳的稳态值看「最后 5 窗口」。
- `_downloads/r35_fps_*.log` 只是本地留档（不入库）；复现：`Shot-Play.ps1 -FollowCam "-16,-90" -PlayerAt "250,480" -Name fps -Delay 12.59 -FpsLog`，然后 `Select-String DreamBeach\Saved\Logs\DreamBeach.log -Pattern '\[DreamFps\]'`。

---

## 40. 第三十六轮（R36）：真·光束（后处理 god rays）尝试 · 负结果；1920 分辨率尝试 · 失败（2026-12-27 凌晨）

> 想给太阳光晕加「屏幕空间 god rays」（后处理材质），以及想拍 1920×1080 hero。**两件都没成**，已清理还原；记下探到的 API 与失败点。
> 图：`docs/reports/shinkai/74`（失败图 vs 基准）；测试脚本在 `_downloads/`（不入库：`r36_godrays.py`、`r36_pp_direct.py`、`r36_cleanup.py`）。

### 40.1 后处理 god rays（负结果）

探到的 API（UE 5.4 Python）：
- `pp.settings.weighted_blendables` → `WeightedBlendables`，`array` 里是 `WeightedBlendable{weight, object}`（原本为 **0 个**）；改完 `set_editor_property("weighted_blendables", wb)` 再 `pp.set_editor_property("settings", st)` → 落盘 OK（读回列表里有 M_PP_GodRays）。
- `unreal.MaterialDomain.MD_POST_PROCESS`、`unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING`、`unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0` 都可用；`MaterialExpressionSceneTexture` 存在。

做法：新建 `M_PP_GodRays`（MD_POST_PROCESS / AfterTonemapping）：`TextureCoordinate → SceneTexture(PPI0)`，Custom(UV, SC) 里 24 次 `SceneTextureLookup(clamp(p),14,true)` 沿「当前像素→太阳 UV (0.095,0.045)」径向采样、按亮度 `smoothstep(.55,1.1,lum)` 与 `(1−i/24)` 加权、近太阳 fade，输出 Add Emissive。

- 结果：**`Failed to compile Material for platform PCD3D_SM6, Default Material will be used in game`** → 游戏里用了默认后处理材质 → 画面边界发灰/糊（图 74 下；mean rgb 142/158/172 vs 基准 158/179/202，差 23.6）。
- 连最简「`return SC;`」的 Custom 版也编译失败（原因没查到；日志只有那一行 Warning，没有具体 error）。
- 对照：`M_PP_Test`（**不用 Custom**：TextureCoordinate → SceneTexture(PPI0) → 直接 Emissive）能编译（无失败日志）→ 但渲染**全黑**（mean 0）→ 说明 PostProcess 里 `SceneTexture` 接 `TextureCoordinate` 的采样不对（可能是 ViewportUV vs BufferUV 的问题，没继续查）。
- `THR0/THR1/I/LEN` 调参都无效果（因为实际用的是失败的默认材质）。
- **已清理**：清空 `weighted_blendables`、删除 `M_PP_GodRays`/`M_PP_Test`、保存；`r36_clean` vs `r34_day` 差 **0.82** → 画面回到 R34/R35 状态；`verify_r31` → OK。

要再试的方向：post material 用 `ViewportUV`/`SceneTextureUV` 正确取法（或 `ScreenPosition`）；或绕开 PPV——比如在后处理 Volume 的 Bloom/Lens Flare 上做、或用屏幕空间条带网格（translucent）近似。

### 40.2 1920×1080（失败）

- `Shot-Play -ResX 1920 -ResY 1080` → 截图仍 1280×720；加 `-ExecCmds "r.SetRes 1920x1080w"` → 仍 1280×720；直接 `-RenderOffscreen -ResX 1920 -ResY 1080` → 截图 **888×500**（反而更小）。
- 本机桌面分辨率 **1463×914**（`System.Windows.Forms.Screen`）→ 窗口开不了 1920；`-ResX 1920` 被压。→ **本机 -game 出图最大 1366×768**；要 1080p 得另想（改桌面分辨率 / DPI / 别的渲染路径），暂缓。

### 40.3 状态

- 回到 R34/R35 day 状态（`verify_r31` OK）；`L_Beach.umap` 只有 blendables 增删的痕迹（已清空）。
- 下一步：暮色 06；UI/按键切换；或 god rays 换路子；等用户选风格。

---

## 41. 第三十八轮（R38）：第四套 look「dusk 暮色」（参考 06）（2026-12-27 凌晨）

> 参考 06（《你的名字》黄昏/蓝紫暮色）。用 Poly Haven **CC0** `qwantani_dusk_2_puresky`（粉紫暮色 + 低太阳 12°）做第四套 look：`dusk`。
> 图：`78-r38-look-switch-4looks.png`（4 风格 2×2）、`76`（dusk A）、`77`（dusk B）；脚本 `scripts/ue/r38_dusk_sky.py`。

### 41.1 做法（`r38_dusk_sky.py`，默认=选定值）

- HDRI `qwantani_dusk_2_puresky` 4K（CC0）→ `T_QwantaniDuskSky`（TextureCube）。
- 新材质 **`M_Sky_ShinkaiDusk`**（Unlit/TwoSided/IsSky）：方向采样 × **gain .55** → grade（`lerp(lum,c,1.28)` → `pow 1.12` → `× tint (0.70,0.74,1.15)` 偏蓝紫）→ Emissive。**无 glow/rays/wind**（dusk 材质是简单的）、无彗星。
- `SkyDomeHDRI` 材质 → 新材质，**yaw −126°**（把 HDRI 的橙光/低太阳转到画面右侧）；**Sun pitch −12°/yaw −89°/int 1.6/3600K**（与旋转后的 HDRI 太阳方向对齐）；`SkyLight .8`；`Fog (.46,.40,.56)/.003`；`exposure −.65`；PPV contrast 1.18 / sat 1.44 / gain 1 / **bloom 1.4 / thr .5 / flare .8**。
- 倒影：`R18_SKY_TEX=/Game/Environment/Sky/T_QwantaniDuskSky` 跑 `r18_mirror.py` + `R18_LIFT=.30`（gain .65 / alpha .90 / mirror grade 1.5·1.18 默认）。
- **`Look-Switch.ps1` 增加 `-Look dusk`**（`r38_dusk_sky.py` → env → `r18_mirror.py`；不需要 extras）。

### 41.2 迭代 / 结果

| 次 | 调整 | 观感 |
|---|---|---|
| r38a | tint (.82,.80,1.12) / sat 1.3 / gamma 1.08 / exp −.6 | 粉紫很艳、沙偏紫、天顶偏洋红 |
| **r38b（选）** | tint **(0.70,0.74,1.15)** / sat 1.28 / gamma 1.12 / exp −.65 | 蓝紫多一点；夕阳橙在右侧；水面反射粉紫；沙暗紫；逆光剪影感 → **76 / 77** |
| `-Look dusk -Shot` | 走 Look-Switch | r34_dusk vs r38b 差 **0.92** ✓；4 风格 2×2 图 `78` |

### 41.3 不足 / 状态

- 06 参考是「深蓝→紫→橙的层次 + 大积云塔 + 城市灯 + 湖面倒影 + 流星」；我们只是**一张暮色 HDRI + tint/grade**：有粉紫晚霞/橙边/水面反色，但没有云塔、城市灯、彗尾；云是 HDRI 静态；没有 glow/rays/wind；人物是逆光暗剪影。当「第四套 mood」够，但离 06「1:1」很远。
- 已切回 day 并 `verify_r31` → **OK**（alpha .90/gain .65/lift .45；MIC R13 值）；`Look-Switch` 现在支持 **day|golden|night|dusk**。
- 下一步：UI/按键切换；暮色深化（云塔/灯/流星）；或等用户选。

---

## 42. 第三十九轮（R39）：四风格一键切换的回归验证（QA）（2026-12-27 凌晨）

> 四套 look（day/golden/night/dusk）都能用 `Look-Switch.ps1` 切了之后，做一次**逐风格读回 + 截图对照**的回归，确认 4 套之间的参数没有串。
> 新增 `scripts/ue/verify_looks.py`（读回：dome 材质/yaw、Sun、SkyLight、Fog、PPV、镜面 alpha/gain/lift、MIC Scattering、actors；日志前缀 `[V39]`）。**当前状态 = day（`verify_r31` OK）**。

### 42.1 读回结果（Look-Switch 切完 → `verify_looks.py`）

| look | dome 材质 / yaw | Sun (pitch/yaw/int/temp) | SkyLight | Fog rgb / density | PPV exp / contrast / sat / bloom / thr / flare | 镜面 α / gain / lift |
|---|---|---|---|---|---|---|
| **day** | M_Sky_ShinkaiHDRI / 0 | −48.5 / 35 / 4.0 / 5600 | 1.00 | (.50,.66,.88) / .0025 | −.45 / 1.24 / 1.60 / 1.5 / .5 / 1.2 | **.90 / .65 / .45** |
| **golden** | M_Sky_ShinkaiSunset / 0 | −14 / 39 / 10.0 / 3000 | 0.55 | (.80,.62,.52) / .0030 | −.35 / 1.22 / 1.42 / 1.0 / .6 / .3 | **.85 / .52 / .30** |
| **night** | M_Sky_ShinkaiNight / −144 | −40 / 35 / 0.20 / 7200 | 0.45 | (.03,.05,.11) / .0025 | −1.50 / 1.10 / 1.28 / 1.5 / .5 / .4 | **.90 / (.65 见下) / .30** |
| **dusk** | M_Sky_ShinkaiDusk / −126 | −12 / −89 / 1.60 / 3600 | 0.80 | (.46,.40,.56) / .0030 | −.65 / 1.18 / 1.44 / 1.4 / .5 / .8 | **.90 / (.65 见下) / .30** |

MIC `Scattering=(.011,.019,.030)` 四套都未变；actors：MirrorSheet / WetMirrorStrip / ShoreFilm 在、SkyAtmosphere 不在 ✓。

### 42.2 两个读回怪癖（**画面本身是对的**）

1. **`MirrorGain` 读回会滞后一拍**：night/dusk 读回显示 gain=.52（上一个 golden 的值），但它们的镜面实际用的是 .65 —— 截图对照：**night 切换后 vs R30 参考图 58 差 0.41**；**dusk 切换后 vs 76 差 0.88**（若 gain 真错到 .52，差会大得多）。day/golden 在「再跑一次 r18_mirror」后读回正确（.65/.45、.52/.30）。
   → 结论：这是 `get_material_default_scalar_parameter_value` 的**读回缓存怪癖**（不是切换没生效）；**以 `-Shot` 截图与参考图差为准**。
2. `verify_r28.py` 的 lift .30 期望是老值 → day 会 FAIL；用 `verify_r31.py` / `verify_looks.py`。

### 42.3 截图对照（`-Shot`）

- golden：R34 时 vs R20 差 3.36（R20 后新增 sparkle/Time 波纹/湿沙 wob）；
- night：vs 58 差 **0.41**；dusk：vs 76 差 **0.88**；day：vs 66 差 0.81（R34 记录）。
- → 4 套切换后渲染都对得上各自参考图。

### 42.4 状态 / 待办

- 当前 = **day**（`verify_r31` OK：α .90 / gain .65 / lift .45；MIC R13）。
- 回归脚本 `scripts/ue/verify_looks.py`（以后改 look 后可跑）；`Look-Switch.ps1 -Look day|golden|night|dusk [-Shot]`。
- 下一步：UI/按键切换（4 风格）；暮色深化；god rays 换路子；等用户选。

---

## 43. 第四十一轮（R41）：暮色深化 —— dusk 加「低太阳暖光晕 + 两条风线」（2026-12-27 凌晨）

> R38 的 dusk 只有 HDRI + grade。这轮在 `r38_dusk_sky.py` 的 grade Custom 里追加 **低太阳暖光晕** 与 **两条风线**（跟 day 的风线同一套公式）——有夕阳辉光 + 新海诚式细弧线，更像 06 的「夕阳余晖」。
> 图：`81`（R38 原版 vs R41 前后）、`79`（dusk v2 A）、`80`（dusk v2 B）。**当前状态 = day（`verify_r31` OK）**。

### 43.1 改了什么（`r38_dusk_sky.py` 的 grade Custom，新增输入 WP）

- **glow**：`d=normalize(WP)`；`S` = 太阳方向（yaw −89° / elev = −SUN_PITCH = 12°）→ `cd=saturate(dot(d,S))`；`g = pow(cd,250)*2.0 + pow(cd,16)*0.5`；`c += float3(g, g*0.84, g*0.62)`（暖白）→ 太阳附近一团柔光（bloom 会再放大）。
- **wind**：同 day 的公式（`f1/f2` 略有不同常量：`0.115/0.05/0.02`、`0.060/0.03/0.02`；宽 .0045/.0035）；`wind=(w1+.7w2)*smoothstep(.02,.12,d.z)*.35`；`c += float3(wind, wind*.95, wind*.90)`。
- 可调 env：`R38_GLOW_I1`（2.0）/ `GLOW_P1` 250 / `GLOW_I2`（0.5）/ `GLOW_P2` 16 / `R38_WIND_I`（.35）/ `R38_WIND`（1）。其它 = R38（tint (.70,.74,1.15) / sat 1.28 / gamma 1.12 / dome −126 / Sun −12/−89/1.6/3600K / exposure −.65 / bloom 1.4 / flare .8 / 镜面 t_qwantani + LIFT .30）。

### 43.2 结果

- R41 vs R38 差 **3.53**（只动了 dusk 的天空材质）；图 `81`：上 R38 原版（无光晕、无风线）→ 下 R41（太阳处暖光晕 + 两条细弧线横过天空）。
- `Look-Switch -Look dusk -Shot` 走通（r38 → env → r18 → shot）；B 机位 `80`；切回 day + 重跑 r18 → `verify_r31` → **OK**（α .90 / gain .65 / lift .45；MIC R13）。
- day/golden/night 三套不受影响（都各自用另一份材质；`r38_dusk_sky.py` 只重建 `M_Sky_ShinkaiDusk`）。

### 43.3 不足

- glow 是假的（2D 方向光斑）、不进倒影（镜面采的是 HDRI 立方体贴图，不采材质）；风线也是 2D 图案。
- 仍没有 06 的云塔/城市灯/流星；dusk 的「深蓝→紫→橙」层次是 HDRI 自带的。

---

## 44. 第四十二轮（R42）：新机位「仰望太阳」—— 05 式的太阳/光/云 hero（不改资产）

> R15–R41 一直是 A 机位（pitch −16，看海平线）。这轮把镜头抬起来（pitch 18–24）并朝太阳方向（yaw −112 / −125）—— 让**太阳光晕 + 9 光芒 + 风线 + 积云**成为主角，人物成逆光剪影；dusk 也拍了一张仰望（暖光晕 + 风线）。**纯机位，没有改任何参数**。
> 图：`82`（day 仰望 A：pitch 18 / yaw −112）、`83`（day 仰望 B：pitch 24 / yaw −125）、`84`（dusk 仰望：pitch 16 / yaw −102）。

### 44.1 机位与命令

```
Shot-Play.ps1 -FollowCam "18,-112" -PlayerAt "250,480" -Name r42_a -Delay 12.59   → 82
Shot-Play.ps1 -FollowCam "24,-125" -PlayerAt "250,480" -Name r42_b -Delay 12.59   → 83
（先 Look-Switch -Look dusk）Shot-Play.ps1 -FollowCam "16,-102" -PlayerAt "250,480" -Delay 12.59 → 84
```

### 44.2 观感

- **82（day A）**：太阳光晕在人物左后方 → 一圈放射光 + 两条风线横过；头顶积云、深蓝高天；沙滩只占底部一条。最像 05 的「太阳 + 云 + 光芒」。
- **83（day B）**：更侧更近（pitch 24 / yaw −125）→ 人物侧逆光、太阳在腰后；天更大、云更多（左/右都有云团）。
- **84（dusk 仰望）**：粉紫天 + 太阳柔光 + 风线；很梦幻（比 A 机位的 dusk 更「天空感」）。
- 两张 day 都**没改参数**——证明 R22/R25/R28 的 glow/rays/wind 从低仰角看也成立（之前只在 A/B/H 看过）。

### 44.3 备注 / 不足

- 光晕/光芒/风线仍是 2D 图案，不随云遮挡、不进倒影；人物在 82 里有点被太阳光晕「吃掉」（光斑在裙边）——可接受（逆光）。
- 这些是「05 式氛围」的近似，不是 05 的 1:1（05 是天穹+云海仰视，无海滩/人物）。
- 切回 day + 重跑 r18 → `verify_r31` **OK**（α .90 / gain .65 / lift .45）；day 状态未变。

---

## 45. 第四十三轮（R43）：夜/彗星深化 —— 加「流星群」（6 条短尾小流星）（2026-12-27 凌晨）

> 参考 02 的夜空里除了大彗星，还满是**短短的流星**。这轮在 `r30_night_sky.py` 的彗星 Custom 里再加 6 条小流星（短尾 + 小头，蓝白/粉白交替）。
> 图：`85`（pitch 10，原机位）、`86`（pitch 24 / yaw −100 仰望夜空）。**当前状态 = day（`verify_r31` OK）**。

### 45.1 做法

- 在 `r30_night_sky.py` 的 `ccode`（已输入 `d=normalize(WP)`）的 `return` 前加 `float3 met = 0;` + 6 段（每段一个流星，生成时按 `dirv(yaw,elev)` 算 `H`（头）、`T`（尾向）、`Td`、`N`）。
- 每颗流星（方向空间）：
  ```
  mh=dot(d,H); mt=dot(d,Td); mn=dot(d,N);
  mw=0.0012+0.0025*max(mt,0);
  mta = exp(-(mn*mn)/(mw*mw)) * exp(-(1-mh)/0.00060) * smoothstep(0,0.003,mt);   // 尾：沿大圆、宽 .0012+.0025u、衰减 u≈.035 rad
  mhe = exp(-((1-mh)/0.000004 + (mn*mn)/0.000010));                              // 头：亮白小点
  met += (col*mta + (1,.97,.95)*mhe*1.4) * I;                                   // I = R30_METEOR_I 0.8
  ```
- 6 个位置（yaw,elev → 尾向 yaw,elev）：(−128,26→−112,36) / (−104,31→−90,38.5) / (−72,24→−58,33) / (−58,12→−46,19) / (−140,11→−128,16) / (−95,6→−86,11)；颜色蓝白/粉白交替。
- env：`R30_METEORS`（默认 1；0 关）、`R30_METEOR_I`（默认 0.8）。

### 45.2 踩的坑：第一版公式出了「右边灰色竖带」

- 第一版流星用 `u=atan2(mb,ma)` + `pow(side/w,2)` 的写法（和彗星一样）→ 画面**右侧出现一条灰色竖带**（x≈1290–1366、y 0–470，像素 ~91/95/111；正常是 27/40/75）。关掉流星（`R30_METEORS=0`）→ 恢复；说明是流星 HLSL 引起（怀疑某个 `pow`/`atan2` 边界出 NaN）。
- 改成**只用 dot + exp**（上面公式，没有 atan2、没有 pow）→ 干净无带。
- 验证：`R30_METEORS=0` 时 x=1330,y=200 = (27,40,75)（正常）；新公式 meteors on 时 = (27,40,76) ✓。

### 45.3 结果 / 备注

- `85` vs `58`（R30 原版）差 **9.8**（多了 6 条短流星；天空其余一样）；`86` 是仰望（pitch 24 / yaw −100）→ 银河 + 大彗星 + 6 流星同框，最像 02 的夜空。
- 仍是 2D 方向图案：不进倒影、不随 T 动、不遮挡星空；流星是「固定位置」的（不像 02 那样划落）。

---

## 46. 第四十四轮（R44）：流星「动起来」—— 亮段沿尾滑动（Time）（2026-12-27 凌晨）

> R43 的流星是静止的。这轮给彗星/流星 Custom 加 `T`（`MaterialExpressionTime`）→ 每颗流星有一条亮段沿它的 u 轴（头→尾）循环滑动。
> 图：`87`（同一位置裁切放大 3×：上 T=13.2 / 下 T=13.9）。**当前状态 = day（`verify_r31` OK）**。

### 46.1 改法（`r30_night_sky.py`）

- 加 `tm = MaterialExpressionTime` → 连到 comet Custom 的新输入 `T`（inputs: `d`, `T`）。
- 每颗流星（R43 的 dot+exp 基础上）：
  ```
  mu  = sqrt(max(2*(1-mh),0));                 // 角距近似 u（不用 atan2）
  uh  = frac(T*(0.45+0.11*i) + 0.37*i)*0.035;  // 亮段位置沿 u 轴循环（周期 1/(.45+.11i) 秒级）
  mseg= exp(-(mu-uh)^2 / 0.02^2);
  mta *= (0.22 + 1.15*mseg);                    // 底 0.22 + 亮段 1.15
  ```
- env：`R30_METEOR_ANIM`（默认 1；0 → 退回 R43 静态）、`R30_METEOR_SPD`（默认 1，乘进速度）。

### 46.2 调参 / 结果

- 第一版：`uh ∈ [0,.055]`、`mta *= (0.18+0.82*mseg)` → 在 T=13.2 这一帧亮段已经滑到尾端（尾部本就衰减）→ 流星整体偏暗（几乎看不见）。改成 `uh ∈ [0,.035]`（只在亮尾段里滑）+ `(0.22+1.15*mseg)` → 流星亮度回到 R43 水平，同时亮段在滑。
- **动效很轻**（这是实话）：T=13.2 vs T=13.9，4 个流星区域的像素差 mean **0.88 / 0.85 / 0.90 / 0.71**（max 27–53）；空白天空 mean 0.47（自动曝光的抖动）→ 只有 0.3–0.4 的净变化。肉眼在 1366×768 上不明显，放大 3× 才看得出尾端变亮/亮段移动（图 87）。
- 想让动效更明显：加大亮段（1.15 → 2+）或拉长滑程/脉冲；但会有闪烁感风险，先保守。

### 46.3 备注

- 只改 night 的材质；day/golden/dusk 不受影响。`R30_METEOR_ANIM=0` 可回 R43。
- 切回 day + 重跑 r18 → `verify_r31` **OK**。

---

## 47. 第四十六轮（R46）：golden 的「仰望」机位 + 沙滩侧机位（补全四套 look 的 sun-hero 2×2）

> R42 只有 day/dusk 的仰望、R43 有 night 的仰望——这轮给 **golden** 补了两张仰望（朝落日侧）与一张「沙滩侧」；再拼成四套 look 的仰望 2×2。
> 图：`89`（golden 仰望 A：pitch 16 / yaw −90）、`90`（golden 仰望 B：pitch 22 / yaw −100）、`91`（golden 沙滩侧：pitch 16 / yaw 45）、`92`（四 look 仰望 2×2）。**不改参数**。

### 47.1 机位

```
（Look-Switch -Look golden）
Shot-Play.ps1 -FollowCam "16,-90"  -PlayerAt "250,480" -Name r46_golden_up2 -Delay 12.59  → 89
Shot-Play.ps1 -FollowCam "22,-100" -PlayerAt "250,480" -Name r46_golden_up3 -Delay 12.59  → 90
Shot-Play.ps1 -FollowCam "16,45"   -PlayerAt "250,480" -Name r46_golden_up  -Delay 12.59  → 91
```

### 47.2 观感

- **89（golden 仰望 A）**：落日侧（yaw −90）→ 满天大朵暖白积云 + 右下方金色日光，棕榈色沙滩、青色近岸水线；最像 03/04 的「黄昏大云」。
- **90（golden 仰望 B，pitch 22）**：云更多更大、天更高，左下有夕阳边缘的橙 → 「天气之子」式的云海感。
- **91（golden 沙滩侧，yaw 45）**：背向海 → 看见沙滩上的**棕榈树 ×2、太阳伞、躺椅、橙色岩石**（之前从没在 golden 里拍到过这些道具）；天空是 HDRI 的蓝色一侧 + 暖沙。
- **92**：day（82）/ golden（89）/ night（86）/ dusk（84）的仰望四格。

### 47.3 备注

- golden 的 HDRI（kloppenheim_06）西侧（yaw −90）是落日暖云、东侧（yaw 45）还是蓝天；**没有** glow/rays/wind（那是 day/dusk 的材质才有）——golden 的太阳/云是 HDRI 自带的。
- 切回 day：第一次 `r18_mirror` 后 `verify_r31` 读回 gain=.52（**老怪癖又出现**，见 `docs/11` §2.39/§2.44）→ 再跑一次 r18 → 读回 `.65`，`RESULT: OK`。

---

## 48. 第四十七轮（R47）：运行时切 look —— `-DreamLook=` 启动参数 + 游戏内 1–4 键（2026-12-27 凌晨）

> 之前四套 look 只能回编辑器跑 `Look-Switch.ps1`（离线改地图）。这轮让 **同一份 L_Beach 运行时切**：C++ 改材质引用 + 灯光/雾/PPV 数值，不跑任何编辑器脚本。
> 图：`93-r47-runtime-look-switch-4looks.png`（四套 `-DreamLook=` 截图 2×2，全部与参考对齐）。**当前保存状态 = day（`verify_r31` / `verify_looks` OK）**。

### 48.1 做法

1. **镜面材质变体**：`r18_mirror.py` 支持 `R18_MATNAME`（默认 `M_ShallowMirror`）→ 用 `Look-Switch` 同款 env 预生成 3 份：
   - `M_ShallowMirror_Golden`（T_KloppenheimSky / GAIN .52 / ALPHA .85 / LIFT .30 / MSAT 1 / MGAM 1）
   - `M_ShallowMirror_Night`（T_RoglandNightSky / LIFT .30）
   - `M_ShallowMirror_Dusk`（T_QwantaniDuskSky / LIFT .30）
   每份把**各自的天空 cube + 参数**烤在材质里（~19KB）；`M_ShallowMirror` 仍是 day。地图里 actor 默认仍引用 `M_ShallowMirror`。
2. **C++**（`DreamBeachGameMode.cpp`）：`GLookDefs[4]` 数值表（来自 R39 读回）→ `ApplyLook(0..3)`：
   - `SkyDomeHDRI`：`SetMaterial(0, 天空材质)` + 设 yaw；
   - `MirrorSheet` + `WetMirrorStrip`：`SetMaterial(0, 镜面变体)`；
   - `Sun`：rotation + `SetIntensity` + `SetUseTemperature(true)` + `SetTemperature`；
   - `SkyLight`：`SetIntensity` + `RecaptureSky()`；
   - `HeightFog`：`SetFogDensity` + `SetFogInscatteringColor`；
   - `GlobalPPL`：`Settings` 的 exposure / contrast / saturation / gain / bloom / bloomThreshold / lensFlareIntensity（+ bOverride）。
   - 用 `GetActorLabel()` 找 actor（editor binary `-game` 下可用）。
3. **触发**：`-DreamLook=day|golden|night|dusk`（启动 0.6s 后，测试/快捷方式用）；`Tick` 里 `WasInputKeyJustPressed(EKeys::One..Four)` → 1=day / 2=golden / 3=night / 4=dusk；HUD 左上显示「风格 [1-4]: xxx」3.5 秒（`DreamBeachHUD.cpp` 读 GameMode 的 `CurrentLookIndex` / `LookHintTime`）。
4. `Shot-Play.ps1` 加 `-Look` 参数（透传 `-DreamLook=`）。

### 48.2 验证（`-DreamLook=` 路径，✅）

| 启动 | 图 | vs 参考 | 结果 |
|---|---|---|---|
| 无 `-DreamLook` | `r47_day` | 70 差 **0.77** | day ✓ |
| `-DreamLook=golden` | `r47_golden` | 71 差 **0.84** | golden ✓ |
| `-DreamLook=night`（pitch 10 机位）| `r47_night` | 72 差 **0.45** | night ✓ |
| `-DreamLook=dusk` | `r47_dusk` | 79（R41 版）差 **0.96** | dusk ✓ |

- 日志：`[DreamLook] applied golden (touched=7)` / night / dusk（touched=7：dome + 2 镜面 + sun + skylight + fog + PPV）。
- 图 `93` = 四格 2×2；均未跑编辑器脚本（同一份 `L_Beach` 只改了运行时状态）。
- 运行时切换**不写回地图**：重启后回到保存的 day；要改默认还是用 `Look-Switch.ps1`。

### 48.3 按键路径：**未验证成功**（需实机确认）

- 用 `WScript.Shell.AppActivate` + `SendKeys('2')` 试按（`-DreamShot=22` 整段跑完）：**没有 `[DreamLook]` 日志、截图仍是 day**（vs 同机位 `r47_day` 天空 0.63 / 沙 0.53 一致，只有水区 39.9 —— 那是 T=22.6 vs 13.2 的波浪相位差）→ 按键没触发。
- 不确定是 SendKeys 没送进游戏窗口，还是 `WasInputKeyJustPressed` 在 `-game` 下不响应数字键 → **1–4 键要你实机按一下确认**；不管按键如何，`-DreamLook=` 启动参数是已验证可用的。

### 48.4 数值表（`GLookDefs`，与 Look-Switch 离线状态一致）

| look | sky mat / mirror mat | dome yaw | Sun (p/y/int/temp) | SkyLight | Fog rgb / dens | PPV exp / contrast / sat / gain / bloom / thr / flare |
|---|---|---|---|---|---|---|
| day | M_Sky_ShinkaiHDRI / M_ShallowMirror | 0 | −48.5/35/4.0/5600 | 1.00 | (.50,.66,.88)/.0025 | −.45 / 1.24·1.22·1.20 / 1.60·1.46·1.52 / 1.03·1.00·1.03 / 1.5 / .5 / 1.2 |
| golden | M_Sky_ShinkaiSunset / ..._Golden | 0 | −14/39/10/3000 | 0.55 | (.80,.62,.52)/.003 | −.35 / 1.22·1.20·1.18 / 1.42·1.32·1.36 / 1.03·1.00·1.03 / 1.0 / .6 / .3 |
| night | M_Sky_ShinkaiNight / ..._Night | −144 | −40/35/.2/7200 | 0.45 | (.03,.05,.11)/.0025 | −1.50 / 1.10 / 1.28 / 1.0 / 1.5 / .5 / .4 |
| dusk | M_Sky_ShinkaiDusk / ..._Dusk | −126 | −12/−89/1.6/3600 | 0.80 | (.46,.40,.56)/.003 | −.65 / 1.18 / 1.44 / 1.0 / 1.4 / .5 / .8 |

### 48.5 备注

- 所有 `GetActorLabel()` 依赖 editor binary（`UnrealEditor.exe -game`）；打包发布版里 label 不保证有 → 要发布得换成按类/组件找（未做）。
- 运行时切 look 后 `verify_r31`/`verify_looks` 读的是**保存的**地图状态 → 仍是 day（它们跑编辑器进程，不跑游戏）。要验运行时效果看 `-DreamLook=` 截图。
- 资产变化：+3 个镜面变体（`M_ShallowMirror_Golden/Night/Dusk`）；`M_ShallowMirror.uasset` 与 `L_Beach.umap` 重新保存（day 状态不变，verify OK）。

---

## 49. 第四十八轮（R48）：「01 关键帧」v1 —— 浅水镜面上立一扇白门 + 残垣（2026-12-27 晚）

> 用户：「按你的建议来吧，1-4 键有效果」→ 默认保持 day；开始做 **01 的构图近似**（用户最喜欢 01/04 的蓝色 + 镜面水）。
> 参考 01（《铃芽之旅》海报，本地 `art-reference/shinkai/01_玲芽之旅.jpg`，不入库）：蓝天大片积云 + 镜面水（映云/星云）+ 一扇**白色门**（带藤蔓）立在水中偏左 + 灰黑**残垣** + 少女站右侧。
> 图：`95`（01 近似 v1）、`96`（R47 空沙滩 vs R48）；**状态仍 = day**（`verify_r31` OK）。

### 49.1 做法（`scripts/ue/r48_door.py`，全部 Cube 拼，28 个 actor）

- 材质（**Unlit** 纯色，emissive=颜色）：`M_Ruin_Door` (.70,.73,.72) / `M_Ruin_DoorPanel` (.82,.84,.82) / `M_Ruin_DoorFrame` (.96,.97,.94) / `M_Ruin_Concrete` (.055,.065,.085) / `M_Ruin_Vine` (.045,.16,.045) / `M_Ruin_Handle` (.04,.04,.045)。
- **门**（中心 `(DX=10, DY=30)`，底 `z=−9.7`=镜面水面）：门框左右柱（8×12×216）+ 门楣（112×12×10）+ 门板（86×5×207）+ **6 个门芯**（2 列 ×3 行，凸出 3.8cm）+ 把手/底板 2 块 + **藤蔓 5 块**（左上/顶部/垂挂/下部/右上）。
- **残垣 11 块**（相对门中心）：(0,−120,120×70×86) / (70,−150,90×60×54) / (−120,−190,70×60×120) / (20,−230,180×70×40) / (160,−260,110×70×70) / (−170,−270,90×60×50) / (260,−340,130×70×115) / (420,−420,160×70×70) / (230,−520,200×80×90) / (−250,−420,120×70×60) + 脚边 `Rock` (−62,10,44×30×22)。
- 全用 `EditorActorSubsystem.spawn_actor_from_class(StaticMeshActor)`（`/Engine/BasicShapes/Cube`，scale=size/100）、label 前缀 `Ruin`；重跑先清 `Ruin*`（`R48_ON=0` 只清不建）；`R48_DX/DY` 可改门位置。
- 机位：`Shot-Play.ps1 -FollowCam "-8,-90" -PlayerAt "250,430"`（比 A 机位平一点、水占更多；**新机位**）。

### 49.2 踩的坑

1. **Lit 材质 → 门/残垣全黑**：day 的 Sun 在 pitch −48.5 / yaw 35，光从**海侧**（−X,−Y）来；朝镜头的 +Y 面是背光 → 只剩很暗的环境光 → 门变成深蓝黑块。→ 改 **Unlit 纯色**（平涂亮白门 + 深色剪影残垣），反而更像手绘色块。
2. 门放 `DX=150` 时和少女（x=250）**重叠**（挡脸）→ 移到 `DX=10`（画面左 1/3）。
3. 6 个门芯和门板同色 → Unlit 下没有明暗、看不出来 → 门芯单独用稍亮材质 `M_Ruin_DoorPanel`（.82 vs .70），门框再亮一档（.96）。

### 49.3 结果 / 不足

- `95`：day look（−8/−90、PlayerAt 250,430）—— 白门 + 绿藤 + 6 格门芯 + 把手，左 1/3；身后 11 块深色残垣一直排到远处；少女在右；左上太阳光晕/光芒 + 右上积云 + 青色镜面水。**构图和 01 对上了**（门-少女-残垣-蓝天）。
- `96`：上 R47 空沙滩 / 下 R48。
- **不足**：门/残垣是方块拼的（无门板线脚/石质纹理/破损）；**没有倒影**（门不入镜面 —— 镜面只采 HDRI 天/云）；无草、无星云/彗星；水面没云倒影铺满；少女是 VRM 原样（写实 PBR）。→ 1:1 还早，但「有门、有废墟、有少女、有镜面蓝天」的框架有了。
- 顺带：A 机位（−16,−90 / 250,480）现在也会看到门（画面左中），旧图 66–70 已不是当前画面；R48 后的新基线是 `95`。
- 切回 day + 重跑 r18 → `verify_r31` **OK**。

---

## 36. 第三十二轮（R32）：LIFT .45 复测（新 grade 下）+ 近岸亮带成因普查（2026-12-27 凌晨）

> R31 之后继续追「近岸亮青带到底是什么」：试了 ShoreFilm AQUA、FADE0 上下限 → 都不是；最后确认**亮带 = 低空镜面反射**（那片本来就几乎全被镜面层盖着）。顺手在新 grade 下复测 **LIFT .45** → 比 .30 更深蓝、云倒影更大 → **改用 .45**。
> 图：`docs/reports/shinkai/61`（R28→R32 前后）、`62–64`（A/B/H）；`verify_r31`（读回）→ OK。

### 36.1 近岸亮带普查（A 机位，行 330–360 mean RGB）

| 试 | 改动 | 近岸带结果 |
|---|---|---|
| r32a | `DREAM_FILM_AQUA` (0.26,0.34,0.45)→**(0.10,0.20,0.40)**（水膜更蓝）→ `water53_shorefilm.py` | 全图 diff 1.03 / 近岸 1.12 / wet 2.74 → **几乎没变**（已还原）|
| r32b | FADE0 **.05**（近岸镜面更弱）| 近岸 diff 1.30 → 没变 |
| r32c | FADE0 **.90**（近岸几乎全镜面）| 近岸 diff 6.64 但只在 **y 370–400**（近水线，25–35）；**亮带 y 330–360 完全没变** |
| 原因 | — | y 330–360 处 `shallow≈1` → `fade` 本来就 ≈.9–1 → alpha 已 ~0.81–.9：**亮带 = 镜面层反射的低空亮天**（不是 Ocean，也不是 ShoreFilm）|

→ 近岸亮青 = **低空（elev 10–20°）天空的反射**（被 sky/mirror grade 推成青白）。想更深蓝就抬高 LIFT（让倒影采更高、更蓝的天）。

### 36.2 LIFT .45 复测（新 grade 下）

- R19 当时选 .30（.45 会让云倒影跑远/跑偏）——那是 sky grade / mirror grade / sparkle 之前的事。现在重试：**.45 → 中景水 mid 57/157/206 → 44/151/206**（更深蓝），一张大云倒影带横在中景（更像参考 01 的「深蓝镜面映云」）；与 R28 差 mean **4.46** / 水区 **13.7** / 近岸 5.66。
- 决定：**`MirrorLift` 默认 .30 → .45**（`r18_mirror.py`）；其它不变（Alpha .90 / Gain .65 / mirror grade 1.5·1.18 / LIFT 的旧 env `R18_LIFT` 仍在）。
- 读回：`verify_r31` → OK（Mirror alpha .90 / gain .65 / **lift .45**、expr 26；MIC Scattering (.011,.019,.030,.5)/Absorption (10,150,350,8) = R13 值；`r32_final` 与 r32d 差 0.64）。

### 36.3 不足 / 下一步

- LIFT .45 让云倒影更大更连续，但同时倒影跟天空的位置对应更「不对」（本来就是抬升作弊）；近岸亮带依旧（现在是 .45 下的低空反射）。
- 下一步：真·光束/丁达尔；湿沙边缘/sparkle 调制；暮色 06；测帧率；等用户选（3 个 mood）。

---

---

## 50. 第四十九轮（R49）：主线迁移到 UE 5.9（2027-01-02）

> 用户装了 UE 5.9 + DSH 的 unreal MCP 桥（`@local/dsh-unreal-mcp-link`，`http://127.0.0.1:8000/mcp`）→ 5.9 的官方 Unreal MCP 可用（115 个 toolset）。先做「副本试跑」（`D:\Project\Dream_UE59`），再切主线（本轮）。**回退点：tag `ue54-r48`**（= `4cbf03a`，5.4 最后一版）；5.4 的 VRM4U 插件备份在 `D:\Project\Dream_UE59\_downloads\VRM4U_54_backup_main`。
> 图：`97`（5.9 四 look 2×2，试跑副本）、`98`（5.4 vs 5.9 同机位 A）。

### 50.1 改了什么（5.4 → 5.9）

| 项 | 改动 |
|---|---|
| `DreamBeach.uproject` | `EngineAssociation` 5.4 → **5.9**；Description |
| `VRM4U` 插件 | 本地 5.4.0 → **5.9 版**（GitHub release `v1.2026.12.11` 的 `VRM4U_5_9_20261211.zip`，sha256 `48f6a29c…`；解压覆盖 `DreamBeach/Plugins/VRM4U`）。插件在 .gitignore 里，不进 git。 |
| `Source/DreamBeach.Target.cs` / `DreamBeachEditor.Target.cs` | `DefaultBuildSettings` V5 → **V8**；`IncludeOrderVersion` Unreal5_4 → **Unreal5_9**（不改会被 UBT 拒：`ReturnTypeWarningLevel Off != Error` is not allowed …） |
| `DreamBeachGameMode.cpp` | Water API：`GetDynamicWaterInfoCenter()` → `GetDynamicWaterInfoCenter(0, Center)`；`WaterInfoTexture`（2D RT）→ `WaterInfoTextureArray`（2D array RT）+ `WaterInfoTextureArrayNumSlices`；加 `#include "Engine/TextureRenderTarget2DArray.h"`。**`-DreamWaterDump` 的 PNG 导出 / 像素采样暂未适配（只打日志）** —— 仅调试用、不影响画面。 |
| `DreamLandscapeBuilder.cpp` | `ALandscape::bCanHaveLayersContent` 已废弃 → 删掉该赋值；`ALandscapeProxy::Import(...)` 多了一个 `TArrayView<const FLandscapeLayer> InImportLayers` → 传空 `TArray<FLandscapeLayer>()`。 |
| `scripts/*` | 引擎路径 `D:\Epic Games\UE_5.4\` → `UE_5.9\`：`Run-EditorScript.ps1`、`Shot-Play.ps1`、`Open-Project.cmd`；`Check-UE5Environment.ps1` 改查 `UE_5.9`；`Install-VRM4U.ps1` 默认 5.9；`Rebuild-Project.ps1` 提示文字。 |
| `L_Beach.umap` | 用 5.9 保存一次（升到 5.9 格式；只有 map 被重写，其余资产没有被 dirty） |

### 50.2 验证（主线，5.9）

- `Rebuild-Project.ps1 -Force` → **编译耗时 165.7 s，退出码 0**。
- `Run-EditorScript.ps1 -Script _downloads\verify_r31.py` → **RESULT: OK**（MIC (.011,.019,.030,.5) / Absorption (10,150,350,8) / M_ShallowMirror expr=26 α .90 gain .65 lift .45）。
- `verify_looks.py` → **OK**（dome M_Sky_ShinkaiHDRI yaw 0 / sun −48.5,35,4,5600 / skylight 1.00 / fog (.50,.66,.88)/.0025 / PPV −.45, 1.24, 1.60, 1.50, .50, 1.20 / mirror .90/.65/.45 / MIC）。
- 5.9 编辑器打开 `L_Beach`：**104 actors**（28 个 `Ruin*` + Sun/SkyLight/HeightFog/GlobalPPL/SkyDomeHDRI/MirrorSheet/WetMirrorStrip/ShoreFilm/BeachLandscape/Ocean/WaterZone…）；日志 **0 个 `Failed to compile`、0 个 AssetLog warning**（只有引擎自带 automation test / 弃用 cvar 的噪声）。
- **保存 → 重开**：MCP `save_current_level()` → true；`save_dirty_packages(True,True)` → true（git 里只有 `L_Beach.umap` 变动）；重开：104 actors / 28 Ruin / PPV exp −0.45 · contrast (1.24,1.22,1.20)；0 Failed compile。保存后 `-game` 截图 vs 保存前 5.9 差 **0.86**（T 相位）→ 保存没改画面。
- `-game` 四套 `-DreamLook=`：day / golden / night / dusk 都出图（图 97 为试跑副本；主线同）。
- MCP：`EditorToolset.LevelToolset.GetCurrentLevel` → `/Game/Maps/L_Beach`；`PythonScriptingTools.execute_python` 读 actor / PPV；`SceneCaptureToolset.CaptureEditorViewport` 抓编辑器视口；`list_toolsets` 115 个。
- **未在 5.9 复测**：1–4 键（5.4 已确认、5.9 代码同、未按）；`-DreamWaterDump` 的 RT 导出；打包发布。

### 50.3 和 5.4 的色差（R50 待调）

同机位同日 A 机位：5.4 `r49_ref54_A` vs 5.9 `r49m_A` → **mean 5.05**；**天空 0.91（几乎一致）**；水 mid 5.67；沙 7.43：

| 区域 | 5.4 均值 RGB | 5.9 均值 RGB |
|---|---|---|
| 天空 | 95 / 139 / 187 | 96 / 140 / 187 |
| 沙（干沙）| 222 / 206 / 207（偏粉）| 229 / 217 / 205（偏奶黄；G +11）|
| 水（A 机位中段）| 94 / 161 / 194 | 100 / 167 / 193 |

→ 观感还是那个 look（门 / 残垣 / 人物 / 云 / 光晕 / 风线都对），但**沙偏暖、水略亮** → **R50 先重调沙色 / 水色 / PPV**（或微调 MI）。

---

## 51. 第五十轮（R50）：5.9 上手 —— MCP 在 PIE 里验 1–4 键 + 5.9 色差诊断（2027-01-02）

> 迁到 5.9 之后第一轮「试 5.9 的效果」：① 用 5.9 官方 MCP 在 PIE 里真的按了一次 1–4 键（5.4 时 SendKeys 验不成）；② 追查 5.4↔5.9 那 5.05 的色差来源（试验后已还原，画面/地图保持 R49 状态）。

### 51.1 MCP 驱动 PIE 输入：1–4 键在 5.9 下有效 ✓

- 流程：`ue.ps1 open -McpPort 8000` → `EditorToolset.EditorAppToolset.StartPIE`（默认 PIE、2s warmup）→ `InputToolset.InputToolset.ApplyInput`（keyName `Two`，hold 0.2s）→ 日志 **`[DreamLook] applied golden (touched=7)`**；再按 `Four` → **`[DreamLook] applied dusk (touched=7)`** → `StopPIE` → `ExitEditor`。
- 注：`ApplyInput` 返回 `heldTicks=12, handledTicks=0, mappedTo=[], bHasHandler=false` —— 因为我们的按键是 `Tick` 里 **poll `WasInputKeyJustPressed`**（不是 InputComponent 绑定），工具不把它算 handler；**以日志为准**（确实应用了）。
- 结论：5.4 时 SendKeys 验不成是「输入没进游戏窗口」，不是键位逻辑问题；**5.9 下 1–4 键（day/golden/night/dusk）实测有效**。
- 顺带：5.9 编辑器开着时 `mcp__unreal__*` 可用（`list_toolsets` → 115 个；`GetCurrentLevel` → `/Game/Maps/L_Beach`；`execute_python` 直接读 actor/PPV；`CaptureEditorViewport` 抓视口；`StartPIE`/`StopPIE`/`ApplyInput`）。**编辑器的修改要 `LevelEditorSubsystem.save_current_level()` 才落到 map**（MCP 的 python 直接改内存，不自动存）。

### 51.2 色差诊断（5.4 vs 5.9 mean 5.05）

- **排除 Lumen**：读回 5.9 PPV 的 `dynamic_global_illumination_method=LUMEN` / `reflection_method=LUMEN`（**5.9 的 FPostProcessSettings 默认值改成了 Lumen**，`Scene.cpp` 588/655）——但这两项 `override=False`，且 cvar `r.DynamicGlobalIlluminationMethod=0`、`r.ReflectionMethod=0` → Lumen 没开。
- **排除曝光/色调曲线**：天空（自发光）5.4 95/139/187 vs 5.9 96/140/187 → 基本一样。
- 差异集中在「被照亮的东西」：沙（+7,+11,−2）、湿沙、近水、人物；远海/天几乎不变。
- **试验 SkyLight 1.0 → 0.85**（存盘 → 截图 `r50_sky085` → 读回 → 已还原 1.0）：沙 (229,217,205)→(227,213,199)，而 5.4 目标是 (222,206,207) → **B 反而更低，方向不对**；阴影样点：5.4 (146,156,192) 蓝紫 → 5.9 (181,188,189) 亮灰 → skylight .85 后 (169,177,178) 仍不蓝 → 5.4 的蓝紫阴影在 5.9 里变弱了（天空光捕获/雾一类，不是「环境光太强」）。
- **不硬凑**：离线试算全局 PPV gain 最优 (0.97,0.95,1.00) 可把 mean 5.05→3.30，但天空 diff 0.9→4.2（把天也带偏）→ 不做。
- **结论**：保持 5.9 现状为基线（沙更暖更亮、阴影更淡）；R51 再决定：调 SkyLight 颜色/雾色、查 5.9 天空光捕获参数、或接受新观感。
- 还原：skylight 回 1.0；`L_Beach.umap` `git checkout` 回 R49 版；工作树干净（`4fa876e`）。

### 51.3 清理

- 试跑副本 `D:\Project\Dream_UE59` 已删。
- VRM4U 备份移到 `_downloads\vrm4u_backup\`（`VRM4U_54_main`、`VRM4U_54_copy`、`VRM4U_5_9_20261211.zip`）；试跑截图在 `_downloads\r49_trial_shots\`。

---

## 52. 第五十一轮（R51）：把 5.9 的色差拉回 5.4 —— SkyLight `light_color` (165,180,255)（2027-01-02）

> R50 的结论：5.4 的「蓝紫阴影 / 粉沙」在 5.9 里变弱了。R50 试过降 SkyLight 强度（方向不对），但没试 **颜色** —— 这轮发现 5.9 的 SkyLight `light_color` 仍生效且影响很大 → 用它把那层蓝紫环境光补回来。
> 结果：A 机位 vs 5.4 mean **5.05 → 2.32**；沙 7.43 → **1.82**；水 5.67 → 3.95；door 机位 vs `95` mean **2.31**。图 `99–101`。

### 52.1 试验（A 机位 −16/−90 / 250,480，vs 5.4 参考 `r49_ref54_A`）

| SkyLight light_color | mean | 沙均值 RGB | 阴影样点 RGB（5.4 判定的阴影像素）|
|---|---|---|---|
| (200,215,255)（5.4 的默认 = 迁移后 5.9 读回）| 5.05 | 229/217/205 | 181/188/189 |
| (120,160,255)（过蓝）| 6.33 | 214/201/214 | 65/144/206 |
| (160,175,255) | 2.60 | 221/205/211 | 140/155/201 |
| **(165,180,255) ← 选** | **2.32** | **222/207/211** | 140/155/201 |
| (170,185,255) | 2.46 | 223/208/210 | — |
| **5.4 参考** | — | 222/206/207 | 146/156/192 |

- → 选 **(165,180,255)**。天空 diff 0.92（tint 不影响自发光穹顶）；水 mid 3.95（残差主要是 T 相位/浪）。
- 说明：5.4 时默认 light_color 是 (200,215,255)（迁移后读回）；同值在 5.9 只给中性阴影（181/188/189）→ **5.9 的天空光/环境表现变了**，要更蓝的 tint 才等效。没查到引擎层根因，但补偿有效。
- **落盘**：把 `light_color=(165,180,255)` 写进 `r17_hdri_sky.py` / `r20_sunset_sky.py` / `r30_night_sky.py` / `r38_dusk_sky.py`（各加一行）→ 以后 `Look-Switch` 重建 4 look 都不会丢；`verify_looks.py` 加打印 `skylight light_color`。
- 验证：`verify_looks` → `skylight=1.00 light_color=(165,180,255)` / dome/sun/fog/PPV/mirror 未变 → **OK**；四 look（`-DreamLook=`）出图正常（图 `101`）；door 机位（−8/−90, 250,430）vs `95` → mean 2.31 / sand 1.79（5.4 参考更紧）。
- **未验**：golden/night/dusk 与 5.4 的定量差（没有「带门」的 5.4 参考图）；视觉上 golden 沙粉、dusk 紫、night 正常。

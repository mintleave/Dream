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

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

**最终效果图**（1366×768；`Shot-Play.ps1` 固定机位）：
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

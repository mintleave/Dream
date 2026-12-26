# AGENTS.md · 给 AI / 自动化协作者的仓库指南

> 这是一个 **UE 5.4.4 C++ 工程（DreamBeach）+ 大量自动化脚本 + 中文文档** 的开源项目（Windows 11）。
> 本文件是给 AI agent / 新贡献者的「最短路径 + 硬约束」。**动手前先读它；改水之前再读 `docs/11` 第 2 节与 `docs/10` 第 8–15 节。**

## 项目一句话

「二次元少女在海滩自由漫步」的可交互 UE5 演示：VRoid→VRM4U 角色 + 程序化黄昏海滩 + Water 插件海面 +
按 E 躺躺椅。目标是**可复现、可开源、把踩过的坑完整写下来**（`docs/` 是核心产出之一）。

- 仓库：`https://github.com/mintleave/Dream`（main）
- 维护者：`mintleave`（用户 / 美术与验收）；AI（DeepSeek Harness）负责技术实现与文档
- 交流语言：**中文**；文档全部中文；提交用 Conventional Commits

## 先读什么

| 顺序 | 文件 | 为什么 |
| --- | --- | --- |
| 1 | [`docs/11-踩坑与经验手册.md`](docs/11-踩坑与经验手册.md) | **提炼版经验**：§0 速查、§2 Water、§3 编辑器 Python、§4 截图、§8 合规、§10 AI 清单 |
| 2 | [`docs/10-Water插件.md`](docs/10-Water插件.md) | Water 插件完整调查日志（第 2/7–19 节），含所有 A/B 与数值 |
| 3 | [`docs/README.md`](docs/README.md) | 文档索引与阅读路线 |
| 4 | [`docs/reports/water-plugin/README.md`](docs/reports/water-plugin/README.md) | 对比图逐张索引（01–93） |
| 5 | [`docs/TODO.md`](docs/TODO.md) / [`docs/03-资产合规清单.md`](docs/03-资产合规清单.md) | 待办 / 开源合规红线 |
| 6 | [`docs/16-画风转向-新海诚三部曲.md`](docs/16-画风转向-新海诚三部曲.md) | **当前主线：画风转向新海诚三部曲**（配方/审计/差距/路线图/要用户给什么） |

## 环境事实（本机；换机先看 `docs/06`）

- 引擎：`D:\Epic Games\UE_5.4\Engine\Binaries\Win64\UnrealEditor.exe`（**必须 5.4**；本机 `.uproject` 双击关联到 5.7 会误报编译失败 → 用 `scripts\Open-Project.cmd`）
- 工程：`D:\Project\Dream\DreamBeach\DreamBeach.uproject`；默认地图 `/Game/Maps/L_Beach`
- 源码：`DreamBeach/Source/DreamBeach/`；内容：`DreamBeach/Content/`
- 16GB RAM / RTX 5070 Laptop 8GB：**别同时开多个 UE / Blender / 浏览器**；只允许一个 `UnrealEditor` 进程
- 网络：Clash 代理（7897）时开时关；`git push` 可能因 stderr 返回 exit 1 —— **看输出里有没有 `main -> main`**
- 不要假设编辑器开着或关着：`Get-Process UnrealEditor` 先看；`Rebuild-Project.ps1 -Force` 会关掉它

## 常用命令（都在仓库根目录）

```powershell
scripts\Run-EnvCheck.cmd                                        # 环境自检
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Rebuild-Project.ps1 [-Force]   # 编译 C++
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water44_landscape.py -DoneFile _downloads\p93_done.txt   # 全套重建（末尾自动 exec water53 岸线水膜 + water52 浪冠白沫 + water54 浪壁）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water53_shorefilm.py -DoneFile _downloads\p110_done.txt  # 只重做岸线水膜（M_ShoreFilm + SM_ShoreFilmStrip + ShoreFilm；贴图/网格先跑 gen_foam_clump.py / gen_shore_noise.py / gen_shore_strip_obj.py）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water52_crestfoam.py -DoneFile _downloads\p109_done.txt  # 只重做浪冠白沫（M_CrestFoam + 网格 + actor）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water54_breaker.py -DoneFile _downloads\p111_done.txt  # 只重做近岸浪壁（M_BreakerWall + SM_BreakerRibbon + BreakerWall；网格先跑 gen_breaker_ribbon_obj.py）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water50_shorefoam.py -DoneFile _downloads\p99_done.txt  # 旧岸线白沫平面（回退用；第九轮起不再调用）
$env:DREAM_SWELL="swell_wavelength=2600;swell_amplitude=60;swell_steepness=0.32"; $env:DREAM_MASK_DEPTH="450"
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water51_swell.py -DoneFile _downloads\p101_done.txt  # 单步调浪/mask/MIC（改完浪要再跑 water52）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -View "250,800,165,-8,-90,90" -Name "check" -Delay 12 -PlayerAt "250,500" [-WaterDump]
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -FollowCam "-16,-90" -PlayerAt "250,480" -Name "check_follow" -Delay 8   # 默认第三人称跟随相机（第九轮验收机位；与 -View 二选一）
```

- 编辑器 Python：**只能**用 `-ExecutePythonScript`（`Run-EditorScript.ps1` 封装）；`-game` 不跑 Python；`-run=pythonscript`（commandlet）会崩（VRM4U）。
- 运行时调试/截图：`-game` + GameMode 开关 `-DreamView/-DreamFollow/-DreamShot/-DreamWaterDump/-DreamPlayerAt`（`Shot-Play.ps1` 封装）；`SceneCapture2D` 拍不到插件水面、曝光也与 Play 不同 → **画面验收以 `-game` 截图为准**。`-DreamFollow=pitch,yaw` = 不设固定机位、只设 ControlRotation → 用默认第三人称 SpringArm 相机（第九轮验收机位）。
- 日志：`DreamBeach/Saved/Logs/DreamBeach.log`（`Run-EditorScript.ps1` 会过滤 `[Wxx]`/`Traceback`/`Error`）；截图在 `DreamBeach/Saved/Screenshots/WindowsEditor/`。
- Done 标记约定：编辑器脚本末尾写 `D:\Project\Dream\_downloads\pNN_done.txt`（`_downloads/` 已被 gitignore）。

## 硬规则（违反会浪费一整轮或破坏可开源性）

1. **资产落盘要验证**：`EditorAssetLibrary.save_asset(path)` 默认 `only_if_is_dirty=true` → 必须 `mic.modify()` + `save_asset(path, False)`，并且**另起进程**读回（同进程 `load_asset` 是缓存，验证无效）。同进程 `get_*` 返回值 ≠ 落盘。
2. **改参数用单变量 A/B + 固定机位**：所有画面结论必须有同一机位的 Play 截图对照；别一次改一堆。
3. **先数值诊断，再调材质**：水面异常先 `-DreamWaterDump`（WaterInfo 反解/spline/groundZMin/MID）→ 再考虑材质。
4. **水材质的语义别猜**（`docs/11` §2.6）：`Scattering`=浑浊度；`Absorption`=水色；`target_wave_mask_depth`(Ocean 组件)=浪强+深水色深度的总旋钮（**当前 650**（R13，450→650：浅水更平更浅亮）；第八轮曾 900→450）；太阳高光 = `Water Specular=0.65` / `Water Fresnel Specular=0.55` / `Water Roughness=0.06`。改动写回 `scripts/ue/water44_landscape.py`，否则下次重建丢失。
5. **`set_editor_property` 不触发 `PostEditChangeProperty`**：改 Ocean spline 后要 `comp.on_water_body_changed(True, False, True)`；地图用 `LevelEditorSubsystem.save_current_level()`。
6. **合规红线**：Fab / Mixamo / Megascans / 商业字体 / 别人截图不进仓库；引擎插件内容可引用不拷贝；`_downloads/`、`art-reference/`、`Saved/` 不提交。VRM 当前许可证是 `OnlyAuthor`（开源前必须重导出，见 TODO）。另：淘宝购入的 **SoStylized「Stylized Water」** 是付费素材 → 只在本地 `DreamBeach/Content/SoStylized/`（已 gitignore，见 `docs/12-素材研究-SoStylized.md`），**不得入库**；试装/调研结论见 docs/12（暂不替换我们的水）。
7. **别碰 `MI_Ocean_Beach`**（干净基线）；当前在用 `MI_Ocean_Beach_Landscape`。重建场景用 `water44_landscape.py`（末尾自动 exec `water53_shorefilm.py` 岸线水膜 + `water52_crestfoam.py` 浪冠白沫 + `water54_breaker.py` 近岸浪壁），只重做岸线水膜用 `water53_shorefilm.py`（贴图/网格先跑 `gen_foam_clump.py` / `gen_shore_noise.py` / `gen_shore_strip_obj.py`），只重做浪冠白沫用 `water52_crestfoam.py`，只重做浪壁用 `water54_breaker.py`（网格先跑 `gen_breaker_ribbon_obj.py`），回退旧白沫平面用 `water50_shorefoam.py`（第九轮起不调用），回退自建海用 `water47_restore_custom.py`。
8. **别用 `get_anim_class()/set_anim_instance_class(None)`**（编辑器崩）；躺姿别用 VRM 弹簧骨的 Bounds；E 键走原生 `BindKey`（Enhanced Input 里不能有 E）。
9. **地图含 Landscape 高度纹理**（`L_Beach.umap` ≈11.6MB）：别无故重复重建；重建用 `water44`（会重建 2016m 地形+水面+材质，约 20s）。
10. **C++ 改动**：编辑器在跑时 Live Coding 会锁文件；涉及 UCLASS/USTRUCT 成员时关编辑器 + `Rebuild-Project.ps1 -Force`。
11. **岸线弯曲要同步**：`water44_landscape.py` 的 `SHORE_BEND`、`water53_shorefilm.py` 的 `BEND`（现用岸线水膜）、`water54_breaker.py` 的 `BEND`（浪壁峰线跟随岸线）、`water50_shorefoam.py` 的 `BEND`（旧，回退用）是同一组数（水线 `y=bend(x)`），不同步会错位；`gen_shore_strip_obj.py` 里的 `BEND` 也要同步（条带网格按它贴 bend(x) 走）。默认 0 = 直岸线旧行为（C++ `ShoreBend*` 参数）。
12. **`.py` 不要用 PowerShell `Set-Content -Encoding UTF8` 保存**（本机会加 BOM → `exec(compile)` 报 `U+FEFF`）；`.ps1` 要 BOM、`.py` 不要 BOM。
13. **材质节点引脚名先探再连**：`MaterialEditingLibrary.get_material_expression_input_names(e)`；单输入引脚返回 `'None'` 但连接用 `''`；`Saturate`/`AppendVector` 可用（`docs/11` §3.3、`water49_matprobe.py`）。
14. **浪 / 浪尖白沫的联动**：浪 = `UDreamShoreWaveGenerator`（`DreamShoreWaves.*`，water44 里建）；**浪尖白沫覆盖层 `M_CrestFoam` 的 HLSL 是从 Ocean 的 `gerstner_waves` 读的**（`water52` 自动读）→ 用 `water51` 改完浪要**再跑一次 `water52`**；`M_CrestFoam` 的 `Time Offset` / `SWASH_PHASE` 可用于对齐相位；OBJ 导入会**把 Y 取反**（`gen_foam_grid_obj.py` / `gen_shore_strip_obj.py` 里已写反号）；`MP_WorldPositionOffset` 是 hidden 枚举 → 只能走 C++ `UDreamMaterialTools.ConnectWorldPositionOffset`（`docs/11` §0 #21–26、§2.10）。**R14：`water52_crestfoam.py` 加 `DREAM_CREST_ENABLE`（默认 `"0"` → 只删 `CrestFoamOverlay` actor、不建材质）；`=1` 才重建（读 12 波）。**
15. **岸线水膜（第九轮；R12 12s 慢涨退；R13 泡沫时有时无+水膜更透；R14 泡沫全关）**：`M_ShoreFilm` 的主 Custom 输出 float4=rgb+alpha；前缘 `e(x,t)` 来自 `water53` 的 HLSL（**`SWASH_PERIOD=12.0`、`SWASH_RISE=.21`、`SWASH_PHASE=.0657`、`EDGE_XSHIFT=.60`、`EDGE_MIN=30`、`EDGE_SPAN=45` → e∈[30,75]±噪声，永远盖住 `d=0` 几何切线；x=250 低潮 T≈10.68、峰值 T≈13.2**）；**贴图 v 用 `d−e`**（随前缘走）；泡沫 `FOAM_EDGE_AHEAD=24`、`FOAM_EDGE_RAMP=26`、`FOAM_TAIL=20`、`FOAM_THR=.93`、`FOAM_SOFT=.20`、`FOAM_OPACITY=.82`、**`RESIDUAL=0`、`FOAM_TRAIL_GAIN=0`**；`act=smoothstep(.06,.45,(E−EDGE_MIN)/EDGE_SPAN)` → `covFront*=act; foam*=act`（退潮泡沫消失，低潮 e≈30 → act=0）；`gate=smoothstep(.30,.62,.5+.5·sin(2πT/36 + .9 + WP.x/2400)); act*=gate`（36s 慢门）；`FILM_SEA_OP=.55`（水侧水膜 α 1→.55）；**R14：`act *= SHORE_FOAM_ENABLE`（默认 0.0 → 岸边泡沫全关，水膜/前缘/湿沙保留；`DREAM_SHORE_FOAM=1` 恢复 R13 泡沫）**。**Custom 节点里不能定义函数** → 噪声采样 `T_ShoreNoise`；**TextureSample→Custom 默认输出是 float3** → A 通道单独连 `"A"`。`DREAM_FILM_DEBUG=0..4` 可看基线/只水膜/只泡沫/d 灰度/e 灰度（测完不带 env 重跑还原）。详见 `docs/11` §0 #27–30、§2.11/§2.14/§2.15/§2.16、`docs/10` §14/§17/§18/§19。
16. **验收机位**：第九轮起用**默认第三人称跟随相机** `Shot-Play.ps1 -FollowCam "pitch,yaw" -PlayerAt "x,y"`（`-DreamFollow`；`-View` 与它二选一）；推荐 `-FollowCam "-16,-90" -PlayerAt "250,480"`（同 `46/47` 机位）与 `-FollowCam "-8,-90" -PlayerAt "250,360"`（`48/49`）。
17. **近岸浪壁（第十轮；R11 做软/8s/接岸；→ R12 起默认撤下）**：**R12：`water54_breaker.py` 顶部 `DREAM_BRK_ENABLE` 默认 `"0"` → 只把 `BreakerWall`/`BreakerSpray` 从 `L_Beach` 删掉、不建材质**（`water44` 末尾仍调 water54 → 重建后保持无浪壁）。`DREAM_BRK_ENABLE=1` 才建（**注意 water53 已改 12s，单开只放回浪壁、水膜不同步；完整 R11 = 提交 `d78f95b`**）。资产：`M_BreakerWall`（Unlit/Translucent/TwoSided）+ `SM_BreakerRibbon`（`gen_breaker_ribbon_obj.py`：**x±250m×0.5m、40 行 u → 40,040 顶点**；**UV.y = 截面参数 u**、顶点位置只是底稿）+ actor `BreakerWall` @ `(0,0,0)`（MOVABLE、无阴影、`bounds_scale=2`、`translucency_sort_priority=5`）。WPO 与像素 Custom **各内联同一份 `shape_code()`**（`water54_breaker.py`）：`sw=frac((T+T0)/PERIOD + peel(x))`（**R11：PERIOD=8.0、T0=0、peel ±(.040+.020)≈±.48s**），峰线 `yc=bend+dC(sw)+waviness(x)`（**R11：`dC=−2612·(1−sw)^1.15` → 3.75→3.0→2.5 m/s，靠岸减速**）；截面 u：0–.26 后坡 → .26–.40 唇顶 → .40–.58 卷唇（前探 E、下卷 DROP）→ .58–1 浪面（WF）；**R11：`hfall=smoothstep(.82,.95,sw)` 晚掉、`brk=smoothstep(.76,.88,sw)`（0.96s 窗）、`FADE0=.96`、唇形噪声 `nx1/2/3` → `E×1+.13nx1`、`dropfac×1+.22nx2`、`H×1+.055nx3`、`LF×1+.10nx3`**；`WF=WF0+WF_BREAK·brk^1.5`；`skirt=32−10·brk`。**可见高度 = H+LIPTOP−skirt**（整条截面下移 SKIRT 32cm → 账面 H 比可见高 32cm；overhang/唇尖要按可见口径算，见 `docs/11` #31）。**WPO 不移动 x**（像素用 `WP.x` 当 x），u 只从 TexCoord 取（UV 被 UE 翻转也无害：u'=1−u 只是重参数化）。**R11 相位（已作废，存档）：`Delay≈8.0·sw+7.39`**。`DREAM_BRK_DEBUG=1..8 / FREEZE / HMAX / EMAX / WF / DROP / BRK0 / BRK1 / YC_POW / PERIOD / T0…` 可 A/B（测完必须不带 env 重跑还原）。**飞沫带试验默认关**：`DREAM_BRK_SPRAY=1` 才会建——一进场整屏白幕、原因未定位，**别开**（`docs/10` §16.5）。详见 `docs/10` §15–17、`docs/11` §2.12–2.14。
18. **平静海面（R12；R13 微调）**：`water44` 涟漪 6 条（`ripple_count=6, min/max λ=150/520, amplitude=3.0, steepness=.08, spread=40`）——主涌浪 2600/60/.32 不动；**R13：`target_wave_mask_depth 450→650`**、`Scattering=(0.011,0.019,0.030,0.5)`（×.55）；MIC `Default Near Normal Strength=.60` / `Default Near Water Scale=380`（Distant 仍 .30/.25）→ 中近景细碎小波纹+微光。**涟漪别加大**：amp 8cm 会让 `M_CrestFoam` 浪冠白线满屏（s2）；改涟漪跑 `water51_swell.py`（`DREAM_SWELL`）→ **再跑 `water52_crestfoam.py`**；只改 MIC 用 `DREAM_MIC2`（不重建波）。水膜 12s + 36s 慢门见规则 15；**相位 `Delay=T−0.61`**（T=12s 周期小数秒；低潮 10.68 / 峰值 13.2；`<6` 加 12）。验收图 69–86、`_downloads/verify_r12.py` / `verify_r13.py`、`r12_final.ps1`+`r12_compose.py`（R12）/ `r12_sweep.ps1`+`r13_compose.py`（R13）。
19. **R14：全部乳白泡沫暂时关掉**：`water52` 默认 `DREAM_CREST_ENABLE != 1` 只删 `CrestFoamOverlay`；`water53` 默认 `SHORE_FOAM_ENABLE=0`（`DREAM_SHORE_FOAM` 才 1）。→ 水面**无浪冠白沫、岸边无泡沫**；水膜/湿沙/细纹/12s 慢涨退/浅水通透/调色全在。**复现用户截图（及膝深水里）」：`-FollowCam "-16,-90" -PlayerAt "250,-1500" -Delay 12.59`**（R13 时这里是一大片乳白团块——图 87 上）；`-PlayerAt "250,-160"` 看浅水近景。恢复：`DREAM_CREST_ENABLE=1` → `water52_crestfoam.py`；`DREAM_SHORE_FOAM=1` → `water53_shorefilm.py`。验收图 87–93、`_downloads/verify_r14.py`、`r14_compose.py`。

## 当前水面状态（2026-12-26 深夜，第十四轮「暂时去掉全部乳白泡沫」完成，待用户实机验收）

- `L_Beach`：`BeachLandscape`（2016m²、沙滩 z=0→水线 z=-10→海床 z=-620，**岸线弧形**：`SHORE_BEND` A1=180/L1=70m/P1=0.6 + A2=55/L2=19m/P2=1.1 → ±235cm；水线 `y=bend(x)`）+ `Ocean`/`WaterZone` @ `(0,0,-10)`、zone/ocean extent 200000、WaterInfo RT 2048²；`Sea`/`Ground_Sand`/`Seabed` 已删。
- Ocean spline 岛洞已挪到 `x∈[-100,100]m, y∈[100,120]m`（干沙滩下）——**不要挪回 ±100m**，否则近岸无水面数据 → 冰凌。
- **浪（第八轮；R12 涟漪细化；R13 mask 650）**：`target_wave_mask_depth=650`；`UDreamShoreWaveGenerator`（`gen.swell_wavelength=2600` / `swell_amplitude=60` / `swell_steepness=0.32` / `wind_angle_deg=90` / **`ripple_count=6` / λ150–520 / amp 3.0 / steep .08 / spread 40** / `seed=17`）→ **12 个缓存波**（6 涌浪 + 6 ripple）。
- `MI_Ocean_Beach_Landscape`：WIT 开 / Waves 开 / **Foam 关** / `Absorption=(10,150,350,8)` / **`Scattering=(0.011,0.019,0.030,0.5)`（R13 ×.55）** / **`Water Specular=0.65`、`Water Fresnel Specular=0.55`、`Water Roughness=0.06`**；`Height Bias=-1`；`Near Normal .60/380`、`Distant .30/.25`；其余默认。
- **岸线水膜（第九轮；R12 12s 慢涨慢退；R13 36s 慢门 + 水膜更透）**：`SM_ShoreFilmStrip`（`gen_shore_strip_obj.py`，贴地条带 x±400m、d∈[−170,180] 每 10cm、`z=max(profile(d),−10)+2.5`）+ `M_ShoreFilm`（`water53_shorefilm.py`；Unlit/Translucent；主 Custom float4：浅水膜 AQUA(0.26,0.34,0.45) + 不规则进退前缘 e∈[30,75]cm（±噪声）+ 薄软泡沫边（`T_FoamClump`）；UV 的 v 用 `d−e`；`SWASH_PERIOD=12.0 / RISE=.21 / PHASE=.0657 / EDGE_XSHIFT=.60 / EDGE_MIN=30 / EDGE_SPAN=45 / AHEAD=24 / RAMP=26 / TAIL=20 / THR=.93 / SOFT=.20 / OPACITY=.82 / TRAIL_GAIN=0 / RESIDUAL=0` + `act` 包络；**R13：`FOAM_GATE_PERIOD=36 / PHASE=.9 / X=2400` → `gate` 乘进 act（T≈13.2 半量 / 25.2 没有 / 37.2 满量）；`FILM_SEA_OP=.55`**；**R14：`SHORE_FOAM_ENABLE=0`（默认）→ 岸边泡沫全关（`DREAM_SHORE_FOAM=1` 恢复）；水膜/前缘/湿沙保留**；低潮 T≈10.68、峰值 T≈13.2；`DREAM_FILM_*` 可 A/B）+ actor `ShoreFilm` @ (0,0,0)。**旧 `ShoreFoam` 平面/`M_ShoreFoam` 已停用**（保留 `water50` 回退）。
- **浪冠白沫（第九轮；R12 读 12 波；R14 起撤下）**：`M_CrestFoam` + `SM_CrestFoamGrid`（600m×96m）+ actor `CrestFoamOverlay`；**R14 默认 `DREAM_CREST_ENABLE != 1` → 只删 actor、不建材质（L_Beach 里没有 CrestFoamOverlay）**；资产/脚本保留（`=1` 可恢复）。R14 之前它从岸边看是远海几条白线、**走到及膝深水里就是一大片乳白团块**（图 87 上）→ 被用户点名去掉。
- **湿沙（第九轮改）**：`M_Sand_Final` 的 Custom：`d=y−bend(x)`；`edge=128+16·sin(x·2π/510+1.0)+7·sin(x·2π/113+2.2)`；`wet=saturate((d+10)/12)·saturate((edge−d)/75)` → 基色×0.66、rough 0.10、spec 0.60（d<−10 强制 0）。效果 = 湿带更深 + 高光斑（未到「整片镜面」）。
- **近岸浪壁（R11；R12 起默认撤下，脚本/资产保留）**：`M_BreakerWall` + `SM_BreakerRibbon`（0.5m×40 行）+ actor `BreakerWall`；**R12 的 `L_Beach` 里没有 BreakerWall**（`water54` 默认 `DREAM_BRK_ENABLE != 1` 只删 actor；`=1` 才建）。R11 参数存档：8.0s 一周期、`EMAX=170`、`WF=86`、`HMAX=112`、`hfall .82–.95`、`brk .76–.88`、`YC_POW=1.15`、`peel ±(.040+.020)`、`nx1/2/3` 噪声、`FADE0=.96`；R11 相位（作废）`Delay≈8.0·sw+7.39`。完整 R11 = 提交 `d78f95b`、图 61–68。**飞沫带未交付**（`DREAM_BRK_SPRAY=1` 才建，默认关）。
- **Ocean 细纹（R12；R13 mask 650）**：`UDreamShoreWaveGenerator`：主涌浪 2600/60/.32 不变；**涟漪 6 条：λ150–520、amp 3.0cm、steep .08、spread 40°**；**R13 `target_wave_mask_depth=650`（450→650：浅水更早衰减、水更浅亮）**。MIC：`Default Near Normal Strength=.60`、`Default Near Water Scale=380`（Distant 仍 .30/.25）；**R13 `Scattering=(0.011,0.019,0.030,0.5)`**。→ 远海基本同 R11；中近景细碎小波纹 + 微光 + 浅水更静更清（`docs/10` §17.2–17.3、§18）。
- `DefaultEngine.ini`：`r.GenerateMeshDistanceFields=False`（第八轮开过验内置 Ocean Foam → 证实它依赖 FluidSim 的 FoamRT，不开就只是静态泡沫白纱 → 关回）。
- **第九轮完成（2026-12-19 晚）**：把「水线」做真——贴地水膜条带 + 菜花团泡沫 + 湿沙镜面 + 浪冠白线；新机位 `-DreamFollow/-FollowCam`（默认第三人称跟随相机）；新图 46–52；详见 `docs/10` §14、`docs/11` §2.11、`docs/TODO.md` #0。参考/划线图在 `_downloads/user_r9/`（不入库）。**待用户实机验收动态**。
- **第十轮完成（2026-12-19 深夜）**：按用户「直接上浪壁吧」加**近岸破浪浪壁**（ribbon + WPO，卷唇/下砸/白水到岸）；新图 53–60（含动图 GIF 59）；`GameMode` 截图日志加 `WorldTime`（相位可复现：`delay = 4.1*sw + 7.438`）；详见 `docs/10` §15、`docs/11` §2.12、`docs/TODO.md` #0。**待用户实机验收动态**。
- **第十一轮完成（2026-12-20 深夜）**：浪壁**放慢到 8s**（`PERIOD=8.0`、`yc=−2612·(1−sw)^1.15` 靠岸减速、`brk` 0.96s / `hfall` 1.04s、peel ±.48s）+ **做软**（唇形 x 噪声、网格 0.5m×40 行、泡沫阈值过渡 .16→.22、`FADE0=.96`）+ **接岸合一**（`water53` 前缘重定时到白水到岸之后、`FOAM_EDGE_AHEAD 26→55`、`EDGE_SPAN 76`）→ 白水撞进泡沫带再一起爬滩；新图 61–68（含动图 GIF 64，21 帧≈8.0s）；`_downloads/verify_r11.py`；相位 `Delay=8.0·sw+7.39`（旧 4.1 公式作废）；详见 `docs/10` §16、`docs/11` §2.13、`docs/TODO.md` #0。**待用户实机验收动态**。**飞沫未交付**（独立 spray actor 白幕、原因未定位、默认关）；**唇尖圆钝/内卷加厚未做**。
- **第十二轮完成（2026-12-21 深夜）**：用户转向「平静海面」→ **撤浪壁**（R11 保留、默认关）+ **水膜 12s 慢涨慢退**（e 30→75cm；泡沫只在前缘薄软蕾丝边、退潮消失：`RESIDUAL/TRAIL=0` + `act` 包络）+ **Ocean 细涟漪 6 条** + **MIC 近景法线**（.60/380）→ 细碎小波纹+缓波；远海 Ocean/浪冠白线原样保留。新图 69–78（含 GIF 72，25 帧=12.0s）、`_downloads/verify_r12.py`、`Delay=T−0.61`；需求稿 `docs/13`；详见 `docs/10` §17、`docs/11` §2.14、`docs/TODO.md` #0r。**待用户实机验收**。
- **第十三轮完成（2026-12-22 深夜，R13 微调）**：按用户看 R12 的 5 条反馈（节奏幅度「现在挺合适」→ 不动；泡沫「某些时候干脆没有」→ **36s 慢门**；细纹/远海「目前先这样」→ 不动；浅水「再平静一点，清澈一点」→ **mask 650 + Scattering×.55 + 水侧水膜 α 1→.55**）。新图 79–86（79 四态、80 浅水对比、81–86 全图）；`_downloads/verify_r13.py` → OK；需求稿 `docs/14`；详见 `docs/10` §18、`docs/11` §2.15、`docs/TODO.md` #0s。**待用户实机验收**。
- **第十四轮完成（2026-12-26 深夜，R14）**：用户「这种乳白色的效果暂时先全都去掉吧，还有岸边的那部分」→ **关掉全部泡沫**：`water52` 撤 `CrestFoamOverlay`（`DREAM_CREST_ENABLE` 默认 0；深水里那大片乳白团块 = 它）；`water53` `SHORE_FOAM_ENABLE` 默认 0（岸边泡沫全关；水膜/湿沙/前缘保留）。水色/细纹/12s 慢涨退/浅水通透/调色不动。新图 87–93；`_downloads/verify_r14.py` → OK；需求稿 `docs/15`；详见 `docs/10` §19、`docs/11` §2.16、`docs/TODO.md` #0t。**待用户实机验收**。
- 已知未做：飞沫/水雾（R11 试验失败；可改并进 ribbon 或 Niagara）、R11 大浪的唇尖圆钝/内卷加厚（R11 保留待用）、水膜真实反射、湿沙强镜面（当前偏弱）、浅水带加宽 / 沙底色调、真正的焦散/浅水微光；平静海「细纹」主要靠法线+3cm 细涟漪（位移细波没加）；主涌浪仍 60cm（保远海，中景还有缓波带）；`Time Offset` 的严格同相未逐一核对；动作气质；描边；帽子；音效；VRM 许可证；LFS 决策（`docs/TODO.md`）。

## 任务手册（怎么干 + 怎么算完成）

### ★ 画风转向：新海诚三部曲（2026-12-26 起，长期主线）

- 用户：之后画风向 **新海诚《你的名字。》《天气之子》《铃芽之旅》** 偏，目标 **1:1 复刻**，慢慢来 → 详见 `docs/16`、`docs/TODO` ★。
- **定位**：先做「**关键帧 1:1**」（5–10 张标志性镜头逐张逼近）；同风格/同光色的**原创**画面（不复用电影画面/音乐/Logo；电影截图只放 `art-reference/shinkai/` 本地参考，**不入库**）。
- **现状审计（`_downloads/probe_scene_look.py`，2026-12-26 实测）**：`L_Beach` 74 actors；`Sun` pitch −14/yaw 95/intensity 4.1/暖白；`SkyLight` 1.5 冷；`Fog` .005 粉紫 (.70,.50,.64)；`GlobalPPL`：Bloom .8/thr .1、**contrast .96（降对比）**、sat (1.04,.98,1.10)、gain (1.03,.95,1.13)、WhiteTemp 5800、DOF 5.6@550、vignette .3；**无 VolumetricCloud / 无 grain / lens flare / 色差** → 天空是空渐变。→ 最大缺口：**天空/云 + 光 + 后期**。
- **参考帧已到（12-26 23:56）**：`art-reference/shinkai/01–06 + notes.md`（本地 gitignore）。用户：「**这种蓝色的清新感**，具体的事物以后再说」「**01和04的这种水我很喜欢**」→ 方向 = **清新蓝配色 + 镜面反射水**；门/电车/站台/天台等**先不做**。解读见 `docs/reports/shinkai/README.md`、`docs/16` §16.8。
- **R15 已完成第一版原型（2026-12-27 凌晨）**：切晴日蓝 —— `scripts/ue/r15_shinkai_sky.py` 默认值：Sun **−25°/5.5/5600K**；Rayleigh **.045** / Mie **.0025**；Fog **.0025 淡蓝 (.50,.66,.88)**；PPV **contrast (1.10,1.09,1.08)** / sat **(1.22,1.15,1.18)** / Bloom 1.0/.6 / flare .30 / 色差 .30 / grain .06 / vignette .25 / Exposure bias .35 / WhiteTemp 6000；新增 **`ShinkaiCloud`**（VolumetricCloud，层 2.5–7.5km）+ **`MI_ShinkaiCloud`**（父 `m_SimpleVolumetricCloud`：Extinction **.30** / WeatherUVScale **.0005** / BaseNoise .05）。图 `docs/reports/shinkai/01–03`；`verify_r15.py` → OK；`docs/10` §20、`docs/11` §2.17。
- **R15 的坑**：Volumetrics 插件示例云材质（Billowy/PaintClouds_Morning/CF_Midday）本工程直接/MIC 都**不渲染** → 已撤插件、删 `MI_ShinkaiCloud_billowy`；**`WeatherUVScale` 别乱改**（.00022 → 采样落空白 = 像没云）；Extinction .075–.15 只有细丝、.6 灰阴天、**.30** 正好；层 5–10km 只露细丝、**2.5–7.5km** 才铺开；**验收用 `r12_sweep.ps1`**（直接 `Shot-Play -FollowCam` 机位/曝光不同）。
- **R16 已完成（镜面水调研 · 负结果）**：5 种办法都没拿到天空/云倒影 —— ① SSR（`r.ReflectionMethod=2`）→ 水区差 8.9 只是蓝一点、无云倒影 ② **PlanarReflection → 水不镜面、云还被裁没**（`r.AllowGlobalClipPlane=True` 影响云）③ 水材质玻璃化（rough .012/spec 1/fresnel 1.0/expon 3）→ 没差 ④ `SphereReflectionCapture` → 没差 ⑤ 极端（rough 0/fresnel 1.5/CriticalAngleDot 0）→ 仍无云倒影。→ 本项目 `ReflectionMethod=None`+GI None+无 Lumen 时 **SingleLayerWater 只有低清天光色**，调水材质参数无解。**全部回退**（状态=R15；`r12_r16_final` 与 R15 差 0.79）；图 `docs/reports/shinkai/04`、`docs/10` §21、`docs/11` §2.18、`docs/16` §16.10；`_downloads/probe_watermat_r16.py`（92 参数）。
- **R17 已完成（路线 A：HDRI 天空）**：Poly Haven **CC0** `kloofendal_48d_partly_cloudy_puresky` 4K → `T_KloofendalSky`（**TextureCube**）、`M_Sky_ShinkaiHDRI`（Unlit/TwoSided/IsSky；`WorldPosition→TextureSample(UVs)×0.45→Emissive`）、`SkyDomeHDRI`（`/Engine/EngineSky/SM_SkySphere` + **scale 10000** + 原点 + **NoCollision**）；**撤 SkyAtmosphere + ShinkaiCloud**；Sun **−48.5°/yaw 35/4.0/5600K**；SkyLight 1.0；PPV **exposure −0.45 / WhiteTemp 6500**（R15 其它 PPV 保留）；水/岸线/湿沙/角色不动。→ 蓝天 + 一朵朵亮白积云（云型大进步）。**坑**：.hdr=TextureCube 要方向采样（TextureCoordinate 只会得渐变）；IsSky 穹顶要 SM_SkySphere+scale10000+原点（BasicShapes does not cover）；穹顶球有碰撞→玩家被顶飞（NoCollision）；SkyAtmosphere 会盖穹顶；Sun 对齐 HDRI 太阳（yaw 35）；HDRI 亮度要 SkyGain .45 + exposure −.45。图 `docs/reports/shinkai/05–07`；`verify_r17.py` → OK；`docs/10` §22、`docs/11` §2.19、`docs/16` §16.11；`docs/03` 记 CC0 credit。
- **R18 已完成（路线 B：自建浅水镜面层）**：`M_ShallowMirror`（Unlit/Translucent/TwoSided；`V=WP−CameraPositionWS` → `R=(V.x,V.y,−V.z)` → `normalize(R+(0,0,LIFT .30))` → `TextureSample(T_KloofendalSky, R)`×MirrorGain .52 → Emissive；alpha = 岸线 `bend(x)` 水侧遮罩 × MirrorAlpha .85 × 近岸渐隐 `0.15+0.85·saturate((−d−20)/130)`；+ 小波纹扰动）。`MirrorSheet`=BasicShapes/Plane，loc (250,−29900,−9.7)、scale (600,602,1)、NoCollision、cast_shadow False、**translucency_sort_priority 10**。调色：contrast **1.16/1.14/1.12**、sat **1.32/1.22/1.26**、gain (1.02,.99,1.02)（写进 r17 脚本）；exposure −0.45 不变。→ 云/天倒影进水里（A/B/H 三机位，与 R17 差 mean 6.1/水区 18.4）。**坑**：lift=0 真实镜像只反到地平线雾白（看不见云）→ 抬反射方向（LIFT .3）才有云（云位与天空不对应，美术作弊）；近岸渐隐；sort priority 10；alpha 用 bend(x) 遮罩。**是假反射**（只反 HDRI 天/云，不反人/岸/道具）。图 `08–12`、`verify_r18` → OK；`docs/10` §23、`docs/11` §2.20、`docs/16` §16.12。
- **R19 已完成（镜面定型 + 调色 v2）**：LIFT 三档：0=真镜像→只剩地平线雾白（看不到云）；**.30=中部云倒影（现选）**；.45=云倒影跑远/跑偏。→ 保持 Alpha .85 / Gain .52 / Lift .30。调色 v2：contrast **1.22/1.20/1.18**、sat **1.42/1.32/1.36**、gain **1.03/1.00/1.03** → 更深天/更鲜海/更亮云（写进 r17 脚本）。图 `13–17`、`verify_r19` → OK；`docs/10` §24、`docs/11` §2.21、`docs/16` §16.13。
- **R20 已完成（金色黄昏备选 · 不改默认）**：HDRI 换 Poly Haven **CC0** `kloppenheim_06_puresky`（低太阳 7.7°）→ `T_KloppenheimSky` + `M_Sky_ShinkaiSunset`（gain 1.1）→ SkyDomeHDRI；倒影换采新天空（`R18_SKY_TEX=/Game/Environment/Sky/T_KloppenheimSky` 跑 r18_mirror）；Sun **−14°/yaw39/10/3000K**、SkyLight **.55**、exposure **−0.35**、Fog 暖 **(0.80,0.62,0.52)/.003**、调色 v2；迭代 r20a 沙发紫 → r20b 沙粉 → **r20c 天金/沙暖金（选）**。**默认回退 R19 蓝天**（`verify_r19` OK）。图 `18–20`；`docs/10` §25、`docs/11` §2.22、`docs/16` §16.14；脚本 `r20_sunset_sky.py`；`docs/03` 记 CC0 credit。**待用户选**：默认蓝天（现选）/ 金色 / 两个都要（做白天/黄昏切换）。
- **R21 已完成（湿沙带倒影 · WetMirrorStrip）**：试错：给 M_ShallowMirror 加 wet alpha + 加长 MirrorSheet → 湿沙无变化（**平面 z=−9.7 比湿沙低、被沙面挡**）→ 复用贴地条带 `SM_ShoreFilmStrip` 做 actor **`WetMirrorStrip`**（mat M_ShallowMirror、sort 11、NoCollision；`scripts/ue/r21_wetmirror.py`；`R21_WET=0` 删）；alpha：`wet=saturate((110−d)/20)·saturate((d+5)/15)`，`A·(mask·fade+wet·.55)`；MirrorSheet loc −29750 / scale 605。→ 湿沙出现反天空/云镜面光（04 湿地面）。图 `21–25`；`verify_r21` → OK（76 actors）；`docs/10` §26、`docs/11` §2.23、`docs/16` §16.15。
- **R22 已完成（光感 pass：太阳光晕 + Bloom/Flare）**：`M_Sky_ShinkaiHDRI` 加 Custom glow（`d=normalize(WP)`；`S`=世界 yaw **−123°/elev 10°**；`g=pow(saturate(dot(d,S)),250)*5 + pow(...,16)*.8`，暖白 (1,.96,.86) → Add Emissive）；PPV **bloom 1.0→1.5 / thr .6→.5 / flare .3→1.2**（grain .06/fringe .30/vignette .25 不变）；r22a（yaw −140）偏出画 → **r22b 入画（选）**。**假光晕**（非丁达尔/不参与倒影；HDRI 真太阳 48.5° 画外）；B 机位略白爆。图 `26–29`；`verify_r22` → OK（9 表达式、bloom 1.5/thr .5/flare 1.2）；`docs/10` §27、`docs/11` §2.24、`docs/16` §16.16。
- **R23 已完成（倒影波纹 Time 动画）**：`r18_mirror.py` 反射 Custom 加 `T`（`MaterialExpressionTime` → Custom `T`）：`r=normalize(r+float3(.028*sin(WP.y*.06+WP.x*.02+T*1.1), .028*sin(WP.x*.05+T*1.5),0))`（幅度 .025→.028）；env `R18_RIPPLE/TSPD1/TSPD2`。同机位 T13.2→14.0 水区 diff **27.9**（天空 .6/沙 .7 → 只有水动）；`r12_sweep.ps1 -Cam A -Times "12.6,...,14.0" -Tag r23` 8 帧（步 .2s）→ GIF `30`（140ms/帧，裁 y180–470）+ 4 帧 `31` + 全图 `32`；`verify_r23` → OK（19 表达式、Alpha .85/Gain .52/Lift .30、PPV/bloom/flare、Sun）；`docs/10` §28、`docs/11` §2.25、`docs/16` §16.17。
- **R24 已完成（波光 sparkle）**：`M_ShallowMirror` 加 `SPARK_CODE`（输入 WP,T）：`p=WP.xy*(.09,.13)`；`h=hash(floor(p))`；`tw=.5+.5sin(T*2.2*(1+1.7h)+h*6.283)`；`s=step(.96,h)·pow(tw,6)·smoothstep(.45,0,|frac(p)−.5|)·near`（near=`saturate((WP.y+900)/700)`）；`g=s*3.2` 暖白 `(g,.98g,.90g)` → Add Emissive；env `R18_SPKX/SPKY/SPKTHR/SPKI/SPKSPD`。r24a（.07/.11, thr .93, I 2.5）偏多 → **r24b（.09/.13, thr .96, I 3.2）选**。图 `33` 前后、`34` 特写、`35–37`（A/B/H）；`verify_r24` → OK（`M_ShallowMirror` 23 表达式）；`docs/10` §29、`docs/11` §2.26、`docs/16` §16.18。**不足**：纯程序亮点不物理、亮青水区对比低、密度均匀。
- **R25 已完成（太阳光芒 rays）**：`r22_sunglow.py` 的 glow Custom 加 rays：`rt=normalize(cross(S,(0,0,1))); up2=cross(rt,S); ang=atan2(dot(d,up2),dot(d,rt)); rays=pow(c,6)*pow(saturate(.5+.5cos(ang*9+.7)),6)*.6; g+=rays`；env `R22_RAYS_N/I/P`（默认 9/.6/6）。→ 太阳周围 9 条放射光芒（A 图 38 下、B 图 40 像 05）。图 `38–41`；`verify_r25` → OK（`M_Sky_ShinkaiHDRI` 10 表达式；其余=R24）；`docs/10` §30、`docs/11` §2.27、`docs/16` §16.19。**不足**：假 2D 图案（非丁达尔、不随云/遮挡变）。
- **R26 已完成（更蓝更深 · 调色 v3）**：对照参考 01：① `r22_sunglow.py` 加 **sky grade** Custom（`lerp(lum,c,SAT)` → `pow(c,GAMMA)`；默认 **SKY_SAT 1.5 / SKY_GAMMA 1.18**，env `R22_SKY_SAT/SKY_GAMMA`）；② glow 收敛 I1 **4.0** / I2 **.65** / rays **.5**；③ `r17` PPV contrast **1.24/1.22/1.20**、sat **1.60/1.46/1.52**；④ `r18_mirror` **Gain .65 / Alpha .90**。迭代 r26a→b→c→**d/final**：skyR 136/155/182→**112/149/187**；远水 53/156/198→**44/167/212**；与 R25 差 mean 12.2。图 `42–45`；`verify_r26` → OK（`M_Sky_ShinkaiHDRI` 11 表达式；Mirror alpha .90/gain .65）；`docs/10` §31、`docs/11` §2.28、`docs/16` §16.20。**不足**：仍离 01 深天蓝（83/169/231）有距离；沙更粉白；水仍青绿底。
- **R27 已完成（倒影 sky grade · 水更蓝）**：R26 天空加了 grade 但倒影采未调色 cube → 淡；`r18_mirror.py` 在 `[ts×Gain]` 后加 mirror grade Custom：`lum=dot(c)`；`lerp(lum,c,MSAT)`；`pow(c,MGAM)`，默认 **MSAT 1.5 / MGAM 1.18**（env `R18_MSAT/MGAM`）。→ waterMid R26 106/174/203→**80/170/209**（参考 01 约 91/149/204）；远水 →31/164/215；与 R26 差 mean 3.41（水 9.56）；r27b（1.65/1.22→75/168/210）略深未选。图 `46–49`；`verify_r27` → OK（`M_ShallowMirror` 26 表达式；alpha .90/gain .65/lift .30、`M_Sky_ShinkaiHDRI` 11）；`docs/10` §32、`docs/11` §2.29、`docs/16` §16.21。**不足**：近岸浅水仍亮青绿（未动 Ocean 水色）。
- **R28 已完成（风线）**：`r22_sunglow.py` glow Custom 加 wind：两条世界方向细弧线 `f1=d.z−(0.125+0.055sin(4.5dx+.6)+0.025sin(7(dx+dy)))`、`f2=d.z−(0.070+0.035sin(3dx+2.1)+0.02sin(6dy+1))`；`w=exp(−(f/width)²)`（.0045/.0035）；`wind=(w1+.7w2)·smoothstep(.02,.12,d.z)·0.45` → `g+=wind`；env `R22_WIND/WIND_I`。**线要在 elev 4–10°（画面 y≈60–150）；放到 9–17° 会被画面顶裁掉**；r28b 太粗太亮 → **r28c/final 细线（选）**。图 `50–53`；`verify_r28` → OK（`M_Sky_ShinkaiHDRI` 12 表达式）；`docs/10` §33、`docs/11` §2.30、`docs/16` §16.22。**不足**：2D 图案（只在天上、不映水里、不随云遮挡、静止）。
- **R29 已完成（阶段盘点 · 不改画面）**：演进长图 `54-r29-evolution-filmstrip.png`（R14→R29 15 格）+ hero 1280×720 `55/56`（Shot-Play `-ResX 1920 -ResY 1080` 实际输出 1280×720；`FScreenshotRequest` 的截图分辨率）；`docs/16` §16.23 = R15–R28 做了什么 / 差距审计（天 112/149/187 vs 参考 83/169/231；水 80/170/209 vs 91/149/204；缺真反射/物件/手绘感）/ **需要用户做的 6 件事** / 路线 A–E；`_downloads/r29_compose.py`。
- **R30 已完成（夜/彗星备选 · 不改默认）**：HDRI Poly Haven **CC0** `rogland_clear_night`（Greg Zaal）→ `T_RoglandNightSky`；新材质 **`M_Sky_ShinkaiNight`**（`scripts/ue/r30_night_sky.py`）：sample z≥.02、grade+tint 偏蓝（sat 1.25 / tint .62,.78,1.18）、**低空 `smoothstep(.10,.42,d.z)`→深蓝**（盖 HDRI 岩石剪影）、**程序化彗星**（头 yaw−118/elev16→尾 yaw−55/elev34；`u=atan2(dot(d,Tdir),dot(d,H))`、`side=dot(d,N)`；尾 `exp(−(side/(.005+.035u))²)·exp(−u/.22)` 紫→蓝、头白）；Sun −40/35/**0.2**/7200K、SkyLight **.45**、exposure **−1.5**、flare **.4**、contrast 1.10 / sat 1.28、Fog (.03,.05,.11)/.0025、dome yaw **−144**；镜面 `R18_SKY_TEX=…T_RoglandNightSky`；夜机位 `-FollowCam "10,-90" -PlayerAt "250,480"`。**坑**：z 钳 0.35 → **星星竖纹**（低空全采同一圈天空）；不钳/钳 .1 → HDRI 岩石剪影（升到 ~20°）→ 用低空 mask + 高机位。**默认已回退**（map & M_ShallowMirror checkout；`verify_r28` OK）。图 `57–59`；`docs/10` §34、`docs/11` §2.31、`docs/16` §16.24、`docs/03` CC0 credit。
- **R31 已完成（水色调研 · 负结果）**：r31a Ocean `Scattering` `.011/.019/.030 → .007/.012/.020`（×.64；`DREAM_MIC2` + `water46_tune.py`）→ 全图 diff .79 / 水区 **1.42**（水 mid 80/169/209）→ 没变；r31b `M_ShallowMirror` 近岸 alpha 底 `FADE0` .15→.40（`r18_mirror.py` 新增 env `R18_FADE0`；`fade=FADE0+(1−FADE0)·shallow`）→ 近岸 diff **2.38** → 没变。**原因**：镜面层 Alpha .90 盖住 Ocean（只透 ~10%）；近岸亮青 = `M_ShoreFilm` AQUA 水膜 + 浅水 → 改深浅蓝要动 mirror grade/gain/alpha / ShoreFilm AQUA / 湿沙底色。已全部还原（`verify_r31` OK：Scattering (.011,.019,.030,.5)/Absorption (10,150,350,8) 读回；`verify_r28` OK）；`R18_FADE0` 默认 .15 保留。图 `60`；`docs/10` §35、`docs/11` §2.32、`docs/16` §16.25。**顺带**：docs/10 的 §29–§34 顺序理回 29→34。
- **R32 已完成（LIFT .45 复测 + 近岸亮带成因）**：普查：`DREAM_FILM_AQUA` (0.10,0.20,0.40) → diff 1.03；FADE0 .05 → 1.30；FADE0 .90 → 只 y370–400 变（25–35）、**亮带 y330–360 不动** → 那里 `shallow≈1`、alpha 已 .81–.9 → **亮带 = 镜面层反射的低空亮天**（更正 R31 的猜测；非 Ocean/ShoreFilm）。新 grade 下复测 **LIFT .45**：水 mid 57/157/206 → **44/151/206**；云倒影带更大；与 R28 差 mean 4.46 / 水区 13.7 → **`MirrorLift` 默认 .30→.45**（`r18_mirror.py`）。图 `61–64`；`verify_r31` 读回 lift .45 OK；`docs/10` §36、`docs/11` §2.33、`docs/16` §16.26。**不足**：倒影与天空位置对应更「作弊」；近岸亮带依旧。
- **R33 已完成（细节修）**：`SPARK_CODE` 加低频 patch：`patch=0.30+0.70·saturate(0.5+0.5·sin(WP.x·0.018+1.3)·sin(WP.y·0.031+0.4))`；`s *= patch` → 波光成片闪；`ALPHA_CODE` wet 外缘：`saturate((110−d+wob)/22)`，`wob = 9·sin(WP.x·0.047+0.8)+4·sin(WP.x·0.11+2.0)`（±13cm）→ 湿沙带外缘不规则。与 R32 差 mean 0.95（水 1.65 / 湿沙 1.44）；图 `65–68`；`verify_r31` → OK（26 表达式、alpha .90/gain .65/lift .45）；`docs/10` §37、`docs/11` §2.34、`docs/16` §16.27。
- **R34 已完成（三风格一键切换）**：`scripts/Look-Switch.ps1 -Look day|golden|night [-Shot]` + `scripts/ue/r34_look_extras.py`（LOOK=day/golden/night → PPV bloom/thr/flare、day 雾、dome yaw）。day = r17→r22→extras→r18（LIFT .45）；golden = r20→extras→r18（env：R18_SKY_TEX=T_KloppenheimSky / GAIN .52 / ALPHA .85 / LIFT .30 / MSAT 1 / MGAM 1；bloom 1.0/thr .6/flare .3）；night = r30→extras→r18（T_RoglandNightSky / LIFT .30；bloom 1.5/thr .5）。实测：day vs R33 差 **.81**、golden vs R20 差 **3.36**、night vs R30 差 **.42**；回 day 后 `verify_r31` OK（`verify_r28` 的 lift .30 断言过期 → 忽略）。图 `69–72`；`docs/10` §38、`docs/11` §2.35、`docs/16` §16.28。**坑**：换材质后立刻另起进程读回可能读到上一版（gain .52 旧值）→ 再跑一次 `r18_mirror.py` 即正确（画面本身对）。
- **R35 已完成（性能实测 `-DreamFpsLog`）**：`DreamBeachGameMode.cpp/.h` 重写 `Tick()`（`-DreamFpsLog` 才开；跳过 3s 预热；每 60 帧打 `[DreamFps] t=.. win=60 | avg=.. | slowest=.. (.. ms) | overall avg=..`；**坑：`AGameModeBase` 默认不 Tick → 构造函数 `PrimaryActorTick.bCanEverTick=true; bStartWithTickEnabled=true`**）；`Shot-Play.ps1` 加 `-FpsLog`。实测（1366×768，A 机位，T=13.2）：**day overall 129.7 fps**（窗口 avg 110.2/132.0/157.9，稳态 ~140.8，除截图最慢帧 66.3 fps/15.1ms）、**golden 126.1**（日志被覆盖仅 overall）、**night 141.6**（中位 145.3，稳态 151.4）、`-ResX 1920 -ResY 1080` 仍 1280×720（131.1）→ 1920 不生效；t≈13.5 凹口=截图卡顿（slowest 5.0 fps/203ms）；前 3s 着色器预热（~110→150）。图 `73`；`docs/10` §39、`docs/11` §2.36、`docs/16` §16.29。
- **R36 已完成（负结果：后处理 god rays + 1920 尝试）**：① PPV `weighted_blendables`（`WeightedBlendables.array`，原 0 个）可加 `WeightedBlendable{weight,object}`；`MD_POST_PROCESS` / `BL_SCENE_COLOR_AFTER_TONEMAPPING` / `PPI_POST_PROCESS_INPUT0` 可用。建 `M_PP_GodRays`（TextureCoordinate→SceneTexture(PPI0) + Custom(UV,SC)：24× `SceneTextureLookup(clamp(p),14,true)` 沿线→太阳 UV (0.095,0.045)）+ 亮度阈值 → **编译失败**（`Failed to compile Material for platform PCD3D_SM6` → Default Material → 画面糊）；最简 `return SC;` 也失败；对照 `M_PP_Test`（无 Custom）能编译但**全黑**（PostProcess 里 SceneTexture+TexCoord UV 不对）。② 1920：`-ResX 1920`→1280×720；`-ExecCmds "r.SetRes 1920x1080w"` 无效；`-RenderOffscreen`→888×500；桌面 1463×914 → 本机最大 1366×768。**已清空 blendables、删两材质**（`r36_clean` vs `r34_day` 差 .82；`verify_r31` OK）。图 `74`；`docs/10` §40、`docs/11` §2.37、`docs/16` §16.30。
- **R37 已完成（阶段盘点 #2 · 不改画面）**：演进长图 `75-r37-evolution-filmstrip-2.png`（R14→R36 16 格，含 R34 三风格）；`docs/16` §16.31 = R30–R36 新增 / 当前快照（三 look 一条命令 `Look-Switch.ps1`；day 129.7 fps；1920 出不了）/ 差距表（水 mid 44/151/206 vs 91/149/204；天 112/149/187 vs 83/169/231；近岸带 171/209/217）/ **等用户定的 3 件事**（默认风格、先追哪个镜头、愿不愿大改）/ 下一步候选；`_downloads/r37_compose.py`。
- **R38 已完成（第四套 look `dusk` 暮色 · 参考 06）**：HDRI Poly Haven **CC0** `qwantani_dusk_2_puresky`（Greg Zaal/Jarod Guest）→ `T_QwantaniDuskSky`；新材质 `M_Sky_ShinkaiDusk`（`scripts/ue/r38_dusk_sky.py`）：sample×.55 → sat 1.28 / gamma 1.12 / tint (.70,.74,1.15)；dome yaw **−126**；Sun **−12/−89/1.6/3600K**；SkyLight .8；Fog (.46,.40,.56)/.003；exposure −.65；contrast 1.18 / sat 1.44；bloom 1.4 / thr .5 / flare .8；镜面 `R18_SKY_TEX=T_QwantaniDuskSky` + `R18_LIFT=.30`。`Look-Switch.ps1` 新增 `-Look dusk`（r38 → env → r18_mirror）。r38a→**r38b（选）**；`-Look dusk -Shot` 与 r38b 差 .92。图 `76–78`（78=4 风格 2×2）；`docs/10` §41、`docs/11` §2.38、`docs/16` §16.32、`docs/03` CC0 credit。**已切回 day**（`verify_r31` OK）。现在 `Look-Switch` 支持 **day / golden / night / dusk**。
- **R39 已完成（四风格回归验证 · QA）**：新脚本 `scripts/ue/verify_looks.py`（`[V39]`：dome 材质/yaw、Sun、SkyLight、Fog、PPV、镜面 α/gain/lift、MIC Scattering、actors）。逐套 `Look-Switch` → 读回 → 截图对照：day（HDRI/0；−48.5/35/4/5600；1.0；(.50,.66,.88)/.0025；−.45/1.24/1.60/1.5/.5/1.2；.90/.65/.45）；golden（Sunset/0；−14/39/10/3000；.55；(.80,.62,.52)/.003；−.35/1.22/1.42/1.0/.6/.3；.85/.52/.30）；night（Night/−144；−40/35/.2/7200；.45；(.03,.05,.11)/.0025；−1.5/1.10/1.28/1.5/.5/.4；.90/.30）；dusk（Dusk/−126；−12/−89/1.6/3600；.8；(.46,.40,.56)/.003；−.65/1.18/1.44/1.4/.5/.8；.90/.30）。截图 vs 参考：golden 3.36 / night **0.41** / dusk **0.88** / day 0.81 → 4 套对齐。**怪癖：`MirrorGain` 读回滞后一拍**（night/dusk 读回 .52 实际 .65，以截图为准；day/golden 重跑一次 r18_mirror 读回正确）。MIC Scattering 四套不变。当前 = day（`verify_r31` OK）。`docs/10` §42、`docs/11` §2.39、`docs/16` §16.33。
- **R40 已完成（状态一页 + README 首页刷新 · 不改画面）**：新增 **`docs/17-当前状态一页.md`**（四 look + 一键命令 + 数字 + 差距 + 等用户定的 3 件事 + 关键图）；README 首页主图换 `70-r34-look-day.png`、标题改「第四十轮 · 四套 look」、经验条数 45→68、加 docs/17 入口；docs/README 加 17 行；`docs/16` §16.34。当前仍 = day（`verify_r31` OK）。
- **R41 已完成（暮色深化）**：`r38_dusk_sky.py` 的 grade Custom 加 `WP` 输入：**暖光晕**（`S`=太阳方向 yaw −89/elev 12 → `(cos(er)cos(yr), cos(er)sin(yr), sin(er))`；`cd=saturate(dot(d,S))`；`g=pow(cd,250)*2.0 + pow(cd,16)*0.5`；`c+=float3(g,.84g,.62g)`）+ **两条风线**（同 day 公式：f1 `0.115+0.05sin(4.5dx+.6)+0.02sin(7(dx+dy))`；f2 `0.060+0.03sin(3dx+2.1)+0.02sin(6dy+1)`；宽 .0045/.0035 × .35；`c+=float3(w,.95w,.9w)`）；env `R38_GLOW_I1/P1/I2/P2/WIND_I/WIND`。R41 vs R38 差 **3.53**（只动 dusk 天空材质）；`Look-Switch -Look dusk -Shot` 走通；切回 day + 重跑 r18 → `verify_r31` OK。图 `79–81`（81=前后）；`docs/10` §43、`docs/11` §2.40、`docs/16` §16.35、`docs/17` 更新。
- **R42 已完成（新机位「仰望太阳」· 不改参数）**：day `-FollowCam "18,-112"` → `82`（太阳光晕在人物左后方 + 9 光芒 + 两条风线 + 积云、人物逆光）；`"24,-125"` → `83`（侧逆光、天更大）；dusk `"16,-102"` → `84`（粉紫天+柔光+风线）。说明 `-DreamFollow` 的 pitch 可到 18–24、glow/rays/wind 从低仰角也成立；仍 2D、不进倒影。切回 day；`verify_r31` OK。图 `82–84`；`docs/10` §44、`docs/11` §2.41、`docs/16` §16.36、`docs/17` 更新。
- **R43 候选**：等用户定（4 风格选一；选 1:1 镜头；大改方向）；UI/按键切换（4 风格）；暮色深化 #2（云塔/灯/流星）；god rays 换路子；「1:1 关键帧」构图近似。回退 R41：`git checkout 8231c29 -- DreamBeach/Content/Maps/L_Beach.umap`（+ M_Sky_ShinkaiDusk / M_ShallowMirror）；回退 R38：`git checkout 09f2b73 -- DreamBeach/Content/Maps/L_Beach.umap`。
- **验收**：固定机位 A（`r12_sweep.ps1 -Cam A -Times "13.2"` = FollowCam −16,−90 / PlayerAt 250,480）+ 参考帧并排；A/B 记 `docs/10` §20 与 `docs/reports/shinkai/`；参数落盘（`_downloads/verify_r15.py`）。性能要量（16GB RAM / 8GB 显存）。

### A. 调水/画面
1. 改 `scripts/ue/water44_landscape.py`（永久）或临时 `DREAM_MIC2`/`DREAM_MASK_DEPTH`/`DREAM_WAVES` 跑 `water46_tune.py`（`docs/11` §9.3）；**岸线水膜/泡沫团 → `water53_shorefilm.py`（`DREAM_FILM_*` 可临时 A/B）；浪冠白沫 → `water52_crestfoam.py`；近岸浪壁 → `water54_breaker.py`（`DREAM_BRK_*` 可临时 A/B；改网格行分布跑 `gen_breaker_ribbon_obj.py`）**。
2. 跑 `Run-EditorScript.ps1`，日志确认 verify 值 + `save_current_level -> True`。
3. `Shot-Play.ps1` 拍同一机位前后对比（至少「水边玩家」+「全景」）；必要时 `-WaterDump` 看数值。
4. 满意 → 写回 `water44`（岸线水膜/泡沫常量写回 `water53`；浪冠写回 `water52`；浪壁写回 `water54`；岸线 `SHORE_BEND` 同步 `water44`/`water53`/`water54`/`water50` + `gen_shore_strip_obj.py`）→ 新图入库 `docs/reports/water-plugin/` + 更新其 README → 更新 `docs/10` §9–15 / `docs/11` §2.6 / TODO → commit（`tune(water): …`）。

### B. 改 C++ / 加调试开关
- 先 `Get-Process UnrealEditor`；`Rebuild-Project.ps1 -Force`；保持「不带开关时行为不变」；调试输出统一 `[Dream…]` 前缀（日志好过滤）。
- 运行时读 Water 状态需要 `Water` 依赖；Water 的 `UWaterBodyInfoMeshComponent` 在 **Private** 头里，游戏模块别引用（用 `Owner->GetComponents()` + `Cast<UPrimitiveComponent>`）。

### C. 改地图/材质/道具
- 用 Python 脚本（`Run-EditorScript.ps1`），别指望手工步骤可复现；随机性参数固定（seed）；
- 材质：`delete_all_material_expressions` + 重建 + `recompile_material`（`docs/11` §3.3）；贴图按**完整名字/组合关键词**选（`list_assets` 顺序不稳定）；
- 改完截图对照，`save_current_level -> True`。

### D. 文档 / 经验
- 新的坑：写「现象 → 原因 → 解法 → 怎么验证 → 出处（脚本/源码 file:line/图）」，补到对应文档 + `docs/11` §0/§10；
- 推翻旧结论：在 `docs/11` §2.8「误判修正史」加一行，别静默改；
- 新图：`docs/reports/water-plugin/NN-英文短名.png` + 更新 `README.md`（编号不复用）；
- 新文档/脚本：更新 `docs/README.md`、根 `README.md`、本文件。

## 提交 / 推送

```powershell
git add -A; git status --short          # 检查没有 _downloads/、Saved/、日志、Fab 资产
$msg = @'
feat(water): 一句话
- 要点（中文；可写多行）
'@
git -c user.name="mintleave" -c user.email="mintleave@users.noreply.github.com" commit -m $msg
git push origin main                     # 看输出 `main -> main` 才算成功（exit code 可能为 1）
```

Commit 类型：`feat:` / `fix:` / `tune:` / `docs:` / `chore:` / `art:` / `refactor:`。
每次改动完成 = 代码/资产已落盘 + 截图验证 + 文档更新 + commit + push。

## 已知「看起来像 bug，其实不是」

- `git push` exit 1 但打印 `main -> main` → 成功（stderr 引起）。
- 双击 `.uproject` 报 could not be compiled → 用的是 5.7，不是工程坏了。
- `-DreamWaterDump` 里 `WaterInfo .png` 的 RGBA 看起来奇怪 → 那是 float RT 的 R,G=速度编码 / B=水面Z / A=地面Z，用日志里的反解数值为准。
- `Shell` 输出中文乱码（PowerShell 控制台编码）→ 文件本身是 UTF-8；用 `read`/编辑器看。
- 编辑器里改完没生效 → 先查 `save_asset(..., False)` / 是否重启进程 / 是否被同旋钮接管。

---

*本文件随仓库以 CC BY 4.0 发布；如你修改了工作方式/命令/约束，请同步更新本文件。*

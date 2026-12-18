# AGENTS.md · 给 AI / 自动化协作者的仓库指南

> 这是一个 **UE 5.4.4 C++ 工程（DreamBeach）+ 大量自动化脚本 + 中文文档** 的开源项目（Windows 11）。
> 本文件是给 AI agent / 新贡献者的「最短路径 + 硬约束」。**动手前先读它；改水之前再读 `docs/11` 第 2 节与 `docs/10` 第 8–13 节。**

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
| 2 | [`docs/10-Water插件.md`](docs/10-Water插件.md) | Water 插件完整调查日志（第 2/7–13 节），含所有 A/B 与数值 |
| 3 | [`docs/README.md`](docs/README.md) | 文档索引与阅读路线 |
| 4 | [`docs/reports/water-plugin/README.md`](docs/reports/water-plugin/README.md) | 对比图逐张索引（01–45） |
| 5 | [`docs/TODO.md`](docs/TODO.md) / [`docs/03-资产合规清单.md`](docs/03-资产合规清单.md) | 待办 / 开源合规红线 |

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
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water44_landscape.py -DoneFile _downloads\p93_done.txt   # 全套重建（末尾自动 exec water50 白沫带 + water52 浪尖白沫）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water50_shorefoam.py -DoneFile _downloads\p99_done.txt  # 只重做岸线白沫带
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water52_crestfoam.py -DoneFile _downloads\p109_done.txt  # 只重做浪尖白沫覆盖层（M_CrestFoam + 网格 + actor）
$env:DREAM_SWELL="swell_wavelength=2600;swell_amplitude=60;swell_steepness=0.32"; $env:DREAM_MASK_DEPTH="450"
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 -Script scripts\ue\water51_swell.py -DoneFile _downloads\p101_done.txt  # 单步调浪/mask/MIC（改完浪要再跑 water52）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -View "250,800,165,-8,-90,90" -Name "check" -Delay 12 -PlayerAt "250,500" [-WaterDump]
```

- 编辑器 Python：**只能**用 `-ExecutePythonScript`（`Run-EditorScript.ps1` 封装）；`-game` 不跑 Python；`-run=pythonscript`（commandlet）会崩（VRM4U）。
- 运行时调试/截图：`-game` + GameMode 开关 `-DreamView/-DreamShot/-DreamWaterDump/-DreamPlayerAt`（`Shot-Play.ps1` 封装）；`SceneCapture2D` 拍不到插件水面、曝光也与 Play 不同 → **画面验收以 `-game` 截图为准**。
- 日志：`DreamBeach/Saved/Logs/DreamBeach.log`（`Run-EditorScript.ps1` 会过滤 `[Wxx]`/`Traceback`/`Error`）；截图在 `DreamBeach/Saved/Screenshots/WindowsEditor/`。
- Done 标记约定：编辑器脚本末尾写 `D:\Project\Dream\_downloads\pNN_done.txt`（`_downloads/` 已被 gitignore）。

## 硬规则（违反会浪费一整轮或破坏可开源性）

1. **资产落盘要验证**：`EditorAssetLibrary.save_asset(path)` 默认 `only_if_is_dirty=true` → 必须 `mic.modify()` + `save_asset(path, False)`，并且**另起进程**读回（同进程 `load_asset` 是缓存，验证无效）。同进程 `get_*` 返回值 ≠ 落盘。
2. **改参数用单变量 A/B + 固定机位**：所有画面结论必须有同一机位的 Play 截图对照；别一次改一堆。
3. **先数值诊断，再调材质**：水面异常先 `-DreamWaterDump`（WaterInfo 反解/spline/groundZMin/MID）→ 再考虑材质。
4. **水材质的语义别猜**（`docs/11` §2.6）：`Scattering`=浑浊度；`Absorption`=水色；`target_wave_mask_depth`(Ocean 组件)=浪强+深水色深度的总旋钮（**当前 450**，第八轮从 900 降下来让长涌浪进浅水）；太阳高光 = `Water Specular=0.65` / `Water Fresnel Specular=0.55` / `Water Roughness=0.06`。改动写回 `scripts/ue/water44_landscape.py`，否则下次重建丢失。
5. **`set_editor_property` 不触发 `PostEditChangeProperty`**：改 Ocean spline 后要 `comp.on_water_body_changed(True, False, True)`；地图用 `LevelEditorSubsystem.save_current_level()`。
6. **合规红线**：Fab / Mixamo / Megascans / 商业字体 / 别人截图不进仓库；引擎插件内容可引用不拷贝；`_downloads/`、`art-reference/`、`Saved/` 不提交。VRM 当前许可证是 `OnlyAuthor`（开源前必须重导出，见 TODO）。
7. **别碰 `MI_Ocean_Beach`**（干净基线）；当前在用 `MI_Ocean_Beach_Landscape`。重建场景用 `water44_landscape.py`（末尾自动 exec `water50_shorefoam.py` 岸线白沫 + `water52_crestfoam.py` 浪尖白沫），只重做白沫用 `water50_shorefoam.py`，只重做浪尖白沫用 `water52_crestfoam.py`，回退自建海用 `water47_restore_custom.py`。
8. **别用 `get_anim_class()/set_anim_instance_class(None)`**（编辑器崩）；躺姿别用 VRM 弹簧骨的 Bounds；E 键走原生 `BindKey`（Enhanced Input 里不能有 E）。
9. **地图含 Landscape 高度纹理**（`L_Beach.umap` ≈11.6MB）：别无故重复重建；重建用 `water44`（会重建 2016m 地形+水面+材质，约 20s）。
10. **C++ 改动**：编辑器在跑时 Live Coding 会锁文件；涉及 UCLASS/USTRUCT 成员时关编辑器 + `Rebuild-Project.ps1 -Force`。
11. **岸线弯曲要改两处**：`water44_landscape.py` 的 `SHORE_BEND` 与 `water50_shorefoam.py` 的 `BEND` 是同一组数（水线 `y=bend(x)`），不同步白沫会错位；默认 0 = 直岸线旧行为（C++ `ShoreBend*` 参数）。
12. **`.py` 不要用 PowerShell `Set-Content -Encoding UTF8` 保存**（本机会加 BOM → `exec(compile)` 报 `U+FEFF`）；`.ps1` 要 BOM、`.py` 不要 BOM。
13. **材质节点引脚名先探再连**：`MaterialEditingLibrary.get_material_expression_input_names(e)`；单输入引脚返回 `'None'` 但连接用 `''`；`Saturate`/`AppendVector` 可用（`docs/11` §3.3、`water49_matprobe.py`）。
14. **浪 / 浪尖白沫的联动**：浪 = `UDreamShoreWaveGenerator`（`DreamShoreWaves.*`，water44 里建）；**浪尖白沫覆盖层 `M_CrestFoam` 的 HLSL 是从 Ocean 的 `gerstner_waves` 读的**（`water52` 自动读）→ 用 `water51` 改完浪要**再跑一次 `water52`**；`M_CrestFoam` 的 `Time Offset` / `SWASH_PHASE` 可用于对齐相位；OBJ 导入会**把 Y 取反**（`gen_foam_grid_obj.py` 里已写反号）；`MP_WorldPositionOffset` 是 hidden 枚举 → 只能走 C++ `UDreamMaterialTools.ConnectWorldPositionOffset`（`docs/11` §0 #21–26、§2.10）。

## 当前水面状态（2026-12-18，第八轮完成）

- `L_Beach`：`BeachLandscape`（2016m²、沙滩 z=0→水线 z=-10→海床 z=-620，**岸线弧形**：`SHORE_BEND` A1=180/L1=70m/P1=0.6 + A2=55/L2=19m/P2=1.1 → ±235cm；水线 `y=bend(x)`）+ `Ocean`/`WaterZone` @ `(0,0,-10)`、zone/ocean extent 200000、WaterInfo RT 2048²；`Sea`/`Ground_Sand`/`Seabed` 已删。
- Ocean spline 岛洞已挪到 `x∈[-100,100]m, y∈[100,120]m`（干沙滩下）——**不要挪回 ±100m**，否则近岸无水面数据 → 冰凌。
- **浪（第八轮）**：`target_wave_mask_depth=450`；`UDreamShoreWaveGenerator`（`gen.swell_wavelength=2600` / `swell_amplitude=60` / `swell_steepness=0.32` / `wind_angle_deg=90` / `ripple_count=3` / `seed=17`）→ **9 个缓存波**（6 涌浪 + 3 ripple）。
- `MI_Ocean_Beach_Landscape`：WIT 开 / Waves 开 / **Foam 关** / `Absorption=(10,150,350,8)` / `Scattering=(0.02,0.035,0.055,0.5)` / **`Water Specular=0.65`、`Water Fresnel Specular=0.55`、`Water Roughness=0.06`**；`Height Bias=-1`；其余默认。
- **岸线白沫带（自建）**：`M_ShoreFoam`（Unlit/Translucent，~197 节点；主纹理**引用**插件 `T_WaterFlow_01_Foam_Tiled` + `T_FoamMask` 孔洞层；厚度 alpha + 水膜 + 假光照浮雕；**swash 4.1s 同主涌浪周期 + 相位 0.255**；`Foam Opacity=0.95`）+ 平面 `ShoreFoam`（1600m×14m @ `(0,-100,-9.75)`）。
- **浪尖白沫（第八轮，自建）**：`M_CrestFoam`（Unlit/Translucent，两个 Custom HLSL：WPO + crest；9 波同源；`CREST_BIAS=0.33`、`WIDTH=0.26`、`OPACITY=0.9`；有 `Time Offset` 参数）+ `SM_CrestFoamGrid`（600m×96m、2m 一格，OBJ 导入@`/Game/Environment/Meshes`，源 `SourceArt/Environment/Generated/SM_CrestFoamGrid.obj`）+ actor `CrestFoamOverlay` @ `(0,0,-10)`。
- **湿沙**：`M_Sand_Final` 的 Custom：`d=y−bend(x)`；`wet=saturate(d/25)·saturate((115−d)/85)` → 基色×0.74、rough 0.42、spec 0.32。
- `DefaultEngine.ini`：`r.GenerateMeshDistanceFields=False`（第八轮开过验内置 Ocean Foam → 证实它依赖 FluidSim 的 FoamRT，不开就只是静态泡沫白纱 → 关回）。
- **第九轮（2026-12-19 开工，方案已确认）**：用户反馈「岸边还是平」「红线处截断边缘很平滑很突兀」。诊断 = **Ocean 平面 ∩ 沙面的几何交线 `y=bend(x)` 被露出来**（近岸 WPO→0、SLW 硬边、湿沙弱、swash 低相位泡沫退走）。计划：**把水线藏进会动的浅水膜 + 泡沫团**（贴地近岸条带取代 `ShoreFoam` 平面；不规则会进退的前缘；泡沫团；湿沙镜面；浪冠白线）→ **详见 `docs/10` §14、`docs/TODO.md` #0**。参考/划线图在 `_downloads/user_r9/`（不入库）。**验收机位 = 默认第三人称跟随相机**（`Shot-Play.ps1` 待加该模式）。
- 已知未做：白沫只覆盖近岸 90m、偏细碎（不是白浪团）；`Time Offset`/`SWASH_PHASE` 的严格同相未核对；飞沫/碎浪翻卷（Niagara）；浅水带加宽 / 沙底色调；动作气质；描边；帽子；音效；VRM 许可证；LFS 决策（`docs/TODO.md`）。

## 任务手册（怎么干 + 怎么算完成）

### A. 调水/画面
1. 改 `scripts/ue/water44_landscape.py`（永久）或临时 `DREAM_MIC2`/`DREAM_MASK_DEPTH`/`DREAM_WAVES` 跑 `water46_tune.py`（`docs/11` §9.3）。
2. 跑 `Run-EditorScript.ps1`，日志确认 verify 值 + `save_current_level -> True`。
3. `Shot-Play.ps1` 拍同一机位前后对比（至少「水边玩家」+「全景」）；必要时 `-WaterDump` 看数值。
4. 满意 → 写回 `water44`（白沫常量写回 `water50`；岸线 `SHORE_BEND` 两处同步）→ 新图入库 `docs/reports/water-plugin/` + 更新其 README → 更新 `docs/10` §9–13 / `docs/11` §2.6 / TODO → commit（`tune(water): …`）。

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

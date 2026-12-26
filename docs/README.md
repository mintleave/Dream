# 文档导航（`docs/`）

> 这里既有**项目设计/操作手册**，也有大量**踩坑记录**。第一次来先看根目录 [README](../README.md)。
> 想直接抄经验：看 **[11-踩坑与经验手册](11-踩坑与经验手册.md)**（提炼版）和 **[10-Water插件](10-Water插件.md)**（Water 全记录）。

## 按目标选阅读路线

| 你想… | 建议顺序 |
| --- | --- |
| 5 分钟了解这个项目 | 根 [README](../README.md) → [00-项目启动方案](00-项目启动方案.md) → [11-踩坑与经验手册](11-踩坑与经验手册.md) §0 |
| 做/改水面（Water 插件、Landscape、材质、浪、岸线/白沫） | [10-Water插件](10-Water插件.md) → [11 第 2 节](11-踩坑与经验手册.md) → [reports/water-plugin/README](reports/water-plugin/README.md) → 脚本 `water44`/`water53`/`water52`/`water51` |
| 做角色 / 动画 / 卡通渲染 | [04-二次元渲染管线-VRM4U](04-二次元渲染管线-VRM4U.md) → [07-动画蓝图搭建](07-动画蓝图搭建.md) → [06-安装与排错](06-安装与排错.md) |
| 用 Python 自动化 UE 编辑器 / 自动截图 | [11 第 3、4 节](11-踩坑与经验手册.md) → [06-安装与排错](06-安装与排错.md) → `scripts/ue/Run-EditorScript.ps1`、`scripts/Shot-Play.ps1` |
| 先解决环境/编译/打不开工程 | [06-安装与排错](06-安装与排错.md) → [02-环境配置与代理](02-环境配置与代理.md) |
| 开源前检查资产合规 | [03-资产合规清单](03-资产合规清单.md) → [11 第 8 节](11-踩坑与经验手册.md) → [CREDITS](../CREDITS.md) |
| 看还剩什么没做 | [TODO](TODO.md) |
| **AI agent 接手本仓库** | 根目录 **[AGENTS.md](../AGENTS.md)** → [11-踩坑与经验手册](11-踩坑与经验手册.md) → [10-Water插件](10-Water插件.md) |

## 文档清单

| 文档 | 内容 | 状态 |
| --- | --- | --- |
| [00-项目启动方案](00-项目启动方案.md) | 目标、硬件评估、角色分工、里程碑 M0–M6 | 基线 |
| [01-硬件评估与性能预算](01-硬件评估与性能预算.md) | 16GB 内存 / 8GB 显存的取舍、渲染基线 | 基线 |
| [02-环境配置与代理](02-环境配置与代理.md) | UE/VS/Git/Clash 代理配置与实测 | 基线 |
| [03-资产合规清单](03-资产合规清单.md) | 哪些资产能进开源仓库、自检命令 | **开源前必读** |
| [04-二次元渲染管线-VRM4U](04-二次元渲染管线-VRM4U.md) | VRoid→VRM4U 导入、MToon/描边/灯光、常见排查 | 手册 |
| [05-交互设计-躺椅](05-交互设计-躺椅.md) | 躺椅交互的设计与实现思路 | 设计稿 |
| [06-安装与排错](06-安装与排错.md) | **持续增长**的排错手册（编译/打开/VRM/commandlet/许可证） | 持续更新 |
| [07-动画蓝图搭建](07-动画蓝图搭建.md) | 重定向 + BlendSpace + AnimBP 手工步骤 | 手册 |
| [08-海面与地平线修复](08-海面与地平线修复.md) | 地平线硬带、雾、曝光、材质节点坑（自建海时期） | 历史阶段 |
| [09-M5交互实现](09-M5交互实现.md) | 三个 C++ 类、E 键、躺姿实现 | 已实现 |
| [10-Water插件](10-Water插件.md) | **Water 插件完整调查日志**（42 节，按时间顺序）：从完全看不见 → 冰凌 → 真凶（spline 岛洞）→ Landscape → 清澈 → 淡紫远水 → 朝岸长涌浪/浪尖白沫 → 第九轮水线重做 → 第十轮近岸浪壁（卷唇/白水）→ 第十一轮做软/8s/接岸（含飞沫失败记录）→ 第十二轮**平静海面** → 第十三轮**泡沫时有时无 + 浅水更平静/更清澈** → 第十四轮**暂时去掉全部乳白泡沫** → 第十五轮**画风转向：清新蓝 + 云 原型** → 第十六轮**镜面水调研（负结果）** → 第十七轮**HDRI 天空（蓝天+亮白积云）** → 第十八轮**自建浅水镜面层（云倒影进水里）** → 第十九轮**镜面 LIFT 三档 + 调色 v2** → 第二十轮**金色黄昏备选（HDRI kloppenheim_06）** → 第二十一轮**湿沙带倒影（WetMirrorStrip）** → 第二十二轮**光感 pass（太阳光晕 + Bloom/Flare）** → 第二十三轮**倒影波纹 Time 动画** → 第二十四轮**波光 sparkle** → 第二十五轮**太阳光芒 rays** → 第二十六轮**更蓝更深 调色 v3** → 第二十七轮**倒影 sky grade（水更蓝）** → 第二十八轮**风线** → 第二十九轮**阶段盘点** → 第三十轮**夜/彗星备选** → 第三十一轮**水色调研（负结果）** → 第三十二轮**LIFT .45 复测 + 亮带成因** → 第三十三轮**细节修（波光成片 + 湿沙外缘噪声）** → 第三十四轮**三风格一键切换** → 第三十五轮**性能实测（-DreamFpsLog）** → 第三十六轮**后处理 god rays + 1920 尝试（负结果）** → 第三十七轮**阶段盘点 #2** → 第三十八轮**第四套 look dusk 暮色** → 第三十九轮**四风格回归验证（QA）** | **核心记录** |
| [11-踩坑与经验手册](11-踩坑与经验手册.md) | **按主题提炼的可复用经验**（Water/Landscape/编辑器自动化/截图/合规/AI 清单 + 误判修正史 + 源码索引） | **核心记录** |
| [12-素材研究-SoStylized](12-素材研究-SoStylized.md) | 淘宝购入的第三方水体素材 **SoStylized「Stylized Water」** 调研：包内容 / 170 个参数 / 试装（会淹我们的沙滩）/ 编译问题 / 为什么暂不替换 R11（付费素材，不入库） | 调研（本地素材） |
| [13-第十二轮需求-平静海面](13-第十二轮需求-平静海面.md) | **R12 需求确认稿**：用户转向「不做大浪、要平静海」；Q1–Q6 逐项拍板（远海原样 / 细纹+缓波 / 潮前缘薄泡沫+退潮消失 / 12s / 素材只当参考 / 保留 R11） | 已确认 → 已实施（`10` §17） |
| [14-第十三轮需求-泡沫时有时无与浅水更清澈](14-第十三轮需求-泡沫时有时无与浅水更清澈.md) | **R13 需求稿**：用户看 R12 的 5 条反馈 → 泡沫 36s 慢门（半量/没有/满量）+ 浅水 mask 650 / Scattering×.55 / 水侧水膜 α .55；节奏/细纹/远海不动 | 已确认 → 已实施（`10` §18） |
| [15-第十四轮需求-去掉乳白泡沫](15-第十四轮需求-去掉乳白泡沫.md) | **R14 需求稿**：用户「这种乳白色的效果暂时先全都去掉吧，还有岸边的那部分」→ `water52` 撤 `CrestFoamOverlay`（`DREAM_CREST_ENABLE` 默认 0）+ `water53` `SHORE_FOAM_ENABLE` 默认 0（水膜/湿沙保留）；可恢复 | 已确认 → 已实施（`10` §19） |
| [16-画风转向-新海诚三部曲](16-画风转向-新海诚三部曲.md) | **长期主线（2026-12-26 起）**：画风转向新海诚《你的名字。》《天气之子》《铃芽之旅》→ 配方拆解 / 现状审计 / 差距表 / 路线图 / 用户参考帧解读（**清新蓝 + 镜面水**）/ R15–R39 记录 / R29 阶段盘点 / R37 阶段盘点 #2 / R38 第四套 look「dusk 暮色」/ **R39 四风格回归验证** | 进行中（R39：4 套 look 已回归） |
| [17-当前状态一页](17-当前状态一页.md) | **一页速览（R40）**：四套 look + 一键切换命令 + 数字 + 差距 + 等你定的 3 件事 + 关键图 | 随时看 |
| [reports/shinkai/README](reports/shinkai/README.md) | 画风转向对照图：用户 6 张参考帧解读 + R15 前后对比 `01`、原型 `02`、天空迭代 `03` | R15 起 |
| [TODO](TODO.md) | 待办、已知问题、优先级 | 持续更新 |
| [reports/](reports/) | 各阶段截图与自检存档；[reports/water-plugin/](reports/water-plugin/README.md) 有逐图索引 | 证据 |

## 关键脚本 / 路径

| 路径 | 作用 |
| --- | --- |
| `scripts/Open-Project.cmd` | 用 UE 5.4 打开工程（**别直接双击 `.uproject`**，本机关联到 5.7） |
| `scripts/Rebuild-Project.ps1` | 命令行编译（`-Force` 可强制关编辑器） |
| `scripts/Shot-Play.ps1` | `-game` 截图：`-View` 固定机位 / `-FollowCam "pitch,yaw"` 默认第三人称跟随相机（二选一）；`-WaterDump` 打印水调试信息；`-PlayerAt "x,y"` 传送角色 |
| `scripts/ue/Run-EditorScript.ps1` | 启动编辑器跑 Python 脚本并收集日志 |
| `scripts/ue/water44_landscape.py` | **重建水面+地形+材质+岸线水膜+浪冠白沫+浪壁+湿沙**（要重来一遍就跑它；末尾自动调用 `water53`、`water52`、`water54`；**R12**：涟漪 6 条/细、MIC 近景法线 .60/380；**R13**：mask 650、`Scattering=(0.011,0.019,0.030,.5)`；`water54` 默认只删浪壁） |
| `scripts/ue/water46_tune.py` | 改水材质/浪/衰减（环境变量参数） |
| `scripts/ue/water47_restore_custom.py` | 回退到「自建海」旧基线 |
| `scripts/ue/water53_shorefilm.py` | **第九轮岸线水膜**：导入 `T_FoamClump`/`T_ShoreNoise`/`SM_ShoreFilmStrip` → `M_ShoreFilm` → `ShoreFilm`（删旧 `ShoreFoam`）；**R12**：12s 慢涨退（e 30→75cm）、泡沫只在前缘窄带 + 活跃度包络（退潮消失）、`RESIDUAL/TRAIL=0`；**R13**：泡沫 36s 慢门（半量/没有/满量）、水侧水膜 `FILM_SEA_OP=.55`；**R14：`SHORE_FOAM_ENABLE` 默认 0 → 岸边泡沫全关（水膜/湿沙/前缘保留）；`DREAM_SHORE_FOAM=1` 恢复** |
| `scripts/ue/water50_shorefoam.py` | 旧岸线白沫平面（回退用；第九轮起不调用）：`T_FoamMask` → `M_ShoreFoam` → `ShoreFoam` |
| `scripts/ue/water52_crestfoam.py` | 浪冠白沫覆盖层：`SM_CrestFoamGrid` → `M_CrestFoam`（第九轮：`T_FoamClump` 团块白沫）→ `CrestFoamOverlay`；**R14：默认 `DREAM_CREST_ENABLE != 1` 时只删 actor、不建材质**（`=1` 恢复） |
| `scripts/ue/water54_breaker.py` | **第十轮/十一轮近岸浪壁（R12 起默认撤下）**：导入 `SM_BreakerRibbon` → `M_BreakerWall`（WPO + 主着色；卷唇/下砸/白水）→ `BreakerWall`；**R12**：`DREAM_BRK_ENABLE`（默认 0）只删 actor、不建材质；`=1` 切回（完整 R11 = 提交 `d78f95b`）；飞沫带 `DREAM_BRK_SPRAY=1` 才建（默认关，白幕问题见 docs/10 §16.5） |
| `scripts/gen_foam_clump.py` / `gen_shore_noise.py` / `gen_shore_strip_obj.py` | 第九轮：菜花团泡沫贴图 / 前缘 1D 噪声 / 贴地岸线条带（numpy/纯 Python，无 UE 依赖） |
| `scripts/gen_breaker_ribbon_obj.py` | 第十轮/十一轮：浪壁 ribbon 网格 `SM_BreakerRibbon.obj`（**R11：x±250m×0.5m × 40 行 u → 40,040 顶点**；**UV.y = 截面参数 u**） |
| `scripts/gen_breaker_spray_obj.py` | 第十一轮：飞沫带网格 `SM_BreakerSpray.obj`（501×10 行；试验，默认不建） |
| `scripts/gen_foam_mask.py` | 生成可平铺白沫遮罩 `SourceArt/Environment/Generated/T_FoamMask.png`（numpy，无 UE 依赖） |
| `scripts/ue/water49_matprobe.py` | 材质节点探针：列 `MaterialExpression*` 类与输入引脚名 |
| `DreamBeach/Source/DreamBeach/DreamLandscapeBuilder.*` | C++ Landscape 生成工具（Python 无对应 API） |
| `DreamBeach/Source/DreamBeach/DreamBeachGameMode.cpp` | 调试开关：`-DreamView/-DreamFollow/-DreamShot/-DreamWaterDump/-DreamPlayerAt` |

更细的脚本/命令/参数表见 [11-踩坑与经验手册](11-踩坑与经验手册.md) 第 9、10 节。

## 维护约定

- **踩坑记录**：写到对应主题文档，并在 [11-踩坑与经验手册](11-踩坑与经验手册.md) 补一行（现象 → 原因 → 解法 → 验证 → 出处）。
  分领域归属：Water/水→`10`/`11 §2`；安装环境→`06`；海面/渲染→`08`；角色→`04`/`07`；交互→`09`。
- **推翻旧结论**：别静默改；在 `11` §2.8「误判修正史」加一行（当时以为…/后来发现…/证据…）。
- **新截图**：水相关放 `reports/water-plugin/` 并更新其 `README.md`；编号 `NN-英文短名.png`，不复用。
- **新文档/脚本**：更新本文件与根 [README](../README.md) 的目录；AI 相关约定同时更新 [AGENTS.md](../AGENTS.md)。
- 文档均为中文（含少量英文关键词便于检索）；经验均标注验证环境（**UE 5.4.4 / Windows 11**），换版本请重新验证。
- 截图与文档以 CC BY 4.0 发布；第三方资产见 [CREDITS](../CREDITS.md)。

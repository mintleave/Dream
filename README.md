# Dream · 二次元少女的海滩漫步

一个用 **Unreal Engine 5.9** 制作的「二次元风格角色在海滩自由漫步」的可交互演示工程（R49 起从 UE 5.4.4 迁到 5.9.0；历史记录按当时版本写）。

角色由 **VRoid Studio** 制作，通过 **VRM4U** 导入引擎，采用赛璐璐卡通渲染；
场景里有一把沙滩躺椅，走到跟前按 **E** 就能躺下休息。

> 这个项目的另一半目标是：**给第一次接触 UE5 的人一条能走通的路。**
> 所有踩过的坑都写进 `docs/`，所有能自动化的都写进 `scripts/`。

> **🧭 当前主线（2026-12-26 起）：画风转向 新海诚三部曲**（《你的名字。》《天气之子》《铃芽之旅》）——目标「关键帧 1:1 复刻」。现状一页 → [docs/17-当前状态一页.md](docs/17-当前状态一页.md)；全记录 → [docs/16-画风转向-新海诚三部曲.md](docs/16-画风转向-新海诚三部曲.md)。

### 📚 经验文档入口

- **想抄经验** → [docs/11-踩坑与经验手册.md](docs/11-踩坑与经验手册.md)：按主题提炼的 68 条速查 + Water 插件 / Landscape / 编辑器 Python 自动化 / 自动截图 / 开源合规，每条带「现象 → 原因 → 解法 → 怎么验证 → 源码 file:line」，还记录了**被推翻的误判**。
- **想深挖水面** → [docs/10-Water插件.md](docs/10-Water插件.md)（完整调查日志）+ [docs/reports/water-plugin/README.md](docs/reports/water-plugin/README.md)（93 张 A/B 对比图逐张索引，含 R10/R12 动图）。
- **用 AI 协作** → [AGENTS.md](AGENTS.md)（给 AI agent 的硬规则、命令、任务手册）。
- **全部文档导航** → [docs/README.md](docs/README.md)。

---

仓库地址：<https://github.com/mintleave/Dream>

## 效果预览

`2026-12-27 晚`（**第四十八轮：画风转向新海诚三部曲 —— 「01 关键帧」v1：白门 + 残垣**；四套 look：`day` 默认蓝天、`golden`、`night`、`dusk`；运行时 `-DreamLook=` + 游戏内 1–4 键切 look；**WIP**）：

![R48「01 关键帧」v1（day · -8/-90 · PlayerAt 250,430）](docs/reports/shinkai/95-r48-01-door-v1.png)

> **R48 前后**：[`96-r48-before-after-01.png`](docs/reports/shinkai/96-r48-before-after-01.png)（上 R47 空沙滩 → 下 R48 白门 + 残垣）；旧 A 机位图 66–70 已不是当前画面（现在会看到门）。

> **四套 look 2×2**：[`78-r38-look-switch-4looks.png`](docs/reports/shinkai/78-r38-look-switch-4looks.png)；**状态一页** → [docs/17-当前状态一页.md](docs/17-当前状态一页.md)。
> **演进长图 #3（R14→R44）**：[`88-r45-evolution-filmstrip-3.png`](docs/reports/shinkai/88-r45-evolution-filmstrip-3.png)（16 格：含四套 look / 仰望太阳机位 / 流星群）。

> **R18→R19 调色对比**：[`13-r19-grade-compare-A.png`](docs/reports/shinkai/13-r19-grade-compare-A.png)；**LIFT 三档** [`14-r19-lift-tests-A.png`](docs/reports/shinkai/14-r19-lift-tests-A.png)（0=雾白看不到云 / .30=中部云倒影现选 / .45=跑偏）；B/H 机位 [`16`](docs/reports/shinkai/16-r19-final-B.png)/[`17`](docs/reports/shinkai/17-r19-final-H.png)。
> **R20 金色黄昏备选**（不改默认）：[`18-r20-day-vs-sunset-A.png`](docs/reports/shinkai/18-r20-day-vs-sunset-A.png)（上 R19 蓝天 默认 / 下 R20 金色黄昏）+ [`19`](docs/reports/shinkai/19-r20-sunset-A.png)/[`20`](docs/reports/shinkai/20-r20-sunset-B.png)；HDRI 换 Poly Haven CC0 `kloppenheim_06_puresky`（低太阳）+ 暖阳/暖雾；默认仍蓝天，待你选。
> **R21 湿沙带倒影**：[`21-r21-before-after-A.png`](docs/reports/shinkai/21-r21-before-after-A.png)（上 R19 湿沙哑光 → 下 R21 湿沙反天空/云）+ 特写 [`22`](docs/reports/shinkai/22-r21-wet-closeup.png) + B/H [`24`](docs/reports/shinkai/24-r21-final-B.png)/[`25`](docs/reports/shinkai/25-r21-final-H.png)；贴地条带 `WetMirrorStrip` + M_ShallowMirror wet 遮罩（04 的湿地面倒影）。
> **R22 光感 pass（太阳光晕 + Bloom/Flare）**：[`26-r22-before-after-A.png`](docs/reports/shinkai/26-r22-before-after-A.png) + [`27`](docs/reports/shinkai/27-r22-final-A.png)/[`28`](docs/reports/shinkai/28-r22-final-B.png)/[`29`](docs/reports/shinkai/29-r22-final-H.png)；天空材质加世界方向 glow（yaw −123°/elev 10°）+ bloom 1.5 / flare 1.2。
> **R23 倒影波纹动画**：[`30-r23-ripple.gif`](docs/reports/shinkai/30-r23-ripple.gif)（8 帧 GIF，云倒影随波纹流动）+ 4 帧图 [`31`](docs/reports/shinkai/31-r23-ripple-frames.png) + 全图 [`32`](docs/reports/shinkai/32-r23-final-A.png)；镜面反射波纹加 `Time`。
> **R24 波光 sparkle**：[`33-r24-before-after-A.png`](docs/reports/shinkai/33-r24-before-after-A.png)（上 R23 无碎光 → 下 R24 有）+ 特写 [`34`](docs/reports/shinkai/34-r24-sparkle-zoom.png) + 全图 [`35`](docs/reports/shinkai/35-r24-final-A.png)/[`36`](docs/reports/shinkai/36-r24-final-B.png)/[`37`](docs/reports/shinkai/37-r24-final-H.png)；图 `35–37`；镜面材质里加 hash 亮点 + Time 闪烁。
> **R25 太阳光芒 rays**：[`38-r25-before-after-A.png`](docs/reports/shinkai/38-r25-before-after-A.png)（上 R24 团状光晕 → 下 R25 光晕 + 放射光芒）+ B 机位 [`40`](docs/reports/shinkai/40-r25-final-B.png)（更像 05 的太阳）+ [`39`](docs/reports/shinkai/39-r25-final-A.png)/[`41`](docs/reports/shinkai/41-r25-final-H.png)；glow Custom 里加 rays。
> **R26 更蓝更深（调色 v3）**：[`42-r26-before-after-A.png`](docs/reports/shinkai/42-r26-before-after-A.png)（上 R25 灰蓝 → 下 R26 深蓝）+ 全图 [`43`](docs/reports/shinkai/43-r26-final-A.png)/[`44`](docs/reports/shinkai/44-r26-final-B.png)/[`45`](docs/reports/shinkai/45-r26-final-H.png)；天空材质 grade（sat 1.5/gamma 1.18）+ PPV sat 1.60 + 镜面 Gain .65/Alpha .90 + 光晕收敛。
> **R27 倒影 sky grade（水更蓝）**：[`46-r27-before-after-A.png`](docs/reports/shinkai/46-r27-before-after-A.png)（上 R26 倒影淡 → 下 R27 深蓝镜面）+ 全图 [`47`](docs/reports/shinkai/47-r27-final-A.png)/[`48`](docs/reports/shinkai/48-r27-final-B.png)/[`49`](docs/reports/shinkai/49-r27-final-H.png)；倒影采样也加 SAT 1.5/gamma 1.18。
> **R28 风线**：[`50-r28-before-after-A.png`](docs/reports/shinkai/50-r28-before-after-A.png)（上 R27 无风线 → 下 R28 两条细白弧线）+ 全图 [`51`](docs/reports/shinkai/51-r28-final-A.png)/[`52`](docs/reports/shinkai/52-r28-final-B.png)/[`53`](docs/reports/shinkai/53-r28-final-H.png)；天空材质加世界方向细弧线（参考 01/06）。
> **R29 阶段盘点**：[`54-r29-evolution-filmstrip.png`](docs/reports/shinkai/54-r29-evolution-filmstrip.png)（R14→R29 演进长图 15 格）+ hero [`55`](docs/reports/shinkai/55-r29-hero-A.png)/[`56`](docs/reports/shinkai/56-r29-hero-B.png)；差距审计 & 需要你做的事 → [docs/16 §16.23](docs/16-画风转向-新海诚三部曲.md)。
> **R30 夜/彗星备选**（不改默认）：[`57-r30-day-vs-night.png`](docs/reports/shinkai/57-r30-day-vs-night.png)（上 R28 白天 默认 / 下 R30 夜/彗星）+ [`58`](docs/reports/shinkai/58-r30-night-pitch10.png)/[`59`](docs/reports/shinkai/59-r30-night-pitch6.png)；HDRI `rogland_clear_night`（CC0）+ 程序化彗星；默认仍白天。
> **R31 水色调研（负结果）**：[`60-r31-watercolor-tests.png`](docs/reports/shinkai/60-r31-watercolor-tests.png)（水区 3 行：基线 / Ocean Scattering ×.64 / FADE0 .40）→ 都几乎没变（镜面层盖住 Ocean）；已还原。
> **R32 LIFT .45 复测**：[`61-r32-before-after-A.png`](docs/reports/shinkai/61-r32-before-after-A.png)（上 LIFT .30 → 下 LIFT .45：中景更深蓝、云倒影带更大）+ 全图 [`62`](docs/reports/shinkai/62-r32-final-A.png)/[`63`](docs/reports/shinkai/63-r32-final-B.png)/[`64`](docs/reports/shinkai/64-r32-final-H.png)。
> **R33 细节修**：[`65-r33-before-after-A.png`](docs/reports/shinkai/65-r33-before-after-A.png)（波光成片闪 + 湿沙外缘噪声）+ 全图 [`66`](docs/reports/shinkai/66-r33-final-A.png)/[`67`](docs/reports/shinkai/67-r33-final-B.png)/[`68`](docs/reports/shinkai/68-r33-final-H.png)。
> **R34 三风格一键切换**：[`69-r34-look-switch-3looks.png`](docs/reports/shinkai/69-r34-look-switch-3looks.png)（day 默认蓝天 / golden 金色黄昏 / night 夜·彗星）+ [`70`](docs/reports/shinkai/70-r34-look-day.png)/[`71`](docs/reports/shinkai/71-r34-look-golden.png)/[`72`](docs/reports/shinkai/72-r34-look-night.png)；命令 `powershell -File scripts\Look-Switch.ps1 -Look day|golden|night [-Shot]`。
> **R35 性能实测**：[`73-r35-fps-windows.png`](docs/reports/shinkai/73-r35-fps-windows.png)（`-DreamFpsLog` 60 帧窗口 avg fps 曲线）；1366×768：**day 129.7 / golden 126.1 / night 141.6 fps**（含预热，稳态 ~141–151）；`-ResX 1920` 仍出 1280×720。
> **R36 负结果**（后处理 god rays + 1920 尝试）：[`74-r36-godrays-fail.png`](docs/reports/shinkai/74-r36-godrays-fail.png)（`M_PP_GodRays` 编译失败→默认材质）；已清理还原。
> **R37 阶段盘点 #2**：[`75-r37-evolution-filmstrip-2.png`](docs/reports/shinkai/75-r37-evolution-filmstrip-2.png)（R14→R36 16 格）；现状 / 差距 / 等你定的 3 件事 → [docs/16 §16.31](docs/16-画风转向-新海诚三部曲.md)。
> **R38 第四套 look「dusk 暮色」**：[`78-r38-look-switch-4looks.png`](docs/reports/shinkai/78-r38-look-switch-4looks.png)（day / golden / night / dusk 2×2）+ [`76`](docs/reports/shinkai/76-r38-dusk-A.png)/[`77`](docs/reports/shinkai/77-r38-dusk-B.png)；`Look-Switch.ps1 -Look dusk`。
> **R41 暮色深化**：[`81-r41-dusk-v1-vs-v2.png`](docs/reports/shinkai/81-r41-dusk-v1-vs-v2.png)（上 R38 原版 → 下 R41：低太阳暖光晕 + 两条风线）+ [`79`](docs/reports/shinkai/79-r41-dusk-v2-A.png)/[`80`](docs/reports/shinkai/80-r41-dusk-v2-B.png)。
> **R42 仰望太阳（新机位）**：[`82-r42-sun-hero-A.png`](docs/reports/shinkai/82-r42-sun-hero-A.png)（pitch 18 / yaw −112：光晕 + 9 光芒 + 风线 + 积云、人物逆光）+ [`83`](docs/reports/shinkai/83-r42-sun-hero-B.png)（pitch 24 / yaw −125）+ [`84`](docs/reports/shinkai/84-r42-dusk-up.png)（dusk 仰望）；`-FollowCam "18,-112"` 等，无参数改动。
> **R43 夜 · 流星群**：[`85-r43-night-meteors-A.png`](docs/reports/shinkai/85-r43-night-meteors-A.png)（原 pitch 10 机位 + 6 条小流星）+ [`86-r43-night-meteors-up.png`](docs/reports/shinkai/86-r43-night-meteors-up.png)（pitch 24 / yaw −100 仰望：银河 + 大彗星 + 流星）。
> **R44 流星动起来**：[`87-r44-meteor-anim-zoom.png`](docs/reports/shinkai/87-r44-meteor-anim-zoom.png)（放大 3×：T13.2 vs T13.9 亮段沿尾滑动，很轻）；`R30_METEOR_ANIM`。
> **R46 golden 仰望 + 沙滩侧**：[`89-r46-golden-up-A.png`](docs/reports/shinkai/89-r46-golden-up-A.png)（pitch 16 / yaw −90：落日暖云 + 金色日光）+ [`90`](docs/reports/shinkai/90-r46-golden-up-B.png)（pitch 22 / yaw −100）+ [`91`](docs/reports/shinkai/91-r46-golden-beachside.png)（yaw 45 沙滩侧：棕榈/太阳伞/躺椅/岩石）+ [`92`](docs/reports/shinkai/92-r46-4looks-sun-hero-2x2.png)（四 look 仰望 2×2）。
> **R47 运行时切 look**：[`93-r47-runtime-look-switch-4looks.png`](docs/reports/shinkai/93-r47-runtime-look-switch-4looks.png)（同一份 L_Beach，`-DreamLook=` 四套 2×2，全部对齐参考）；游戏内 1–4 键（待实机确认）；详见 `docs/10` §48。
> **R48「01 关键帧」v1**：[`95-r48-01-door-v1.png`](docs/reports/shinkai/95-r48-01-door-v1.png) + [`96`](docs/reports/shinkai/96-r48-before-after-01.png)（前/后）；28 个 Cube：白门 + 残垣，`scripts/ue/r48_door.py`。
> **R49 迁 UE 5.9**：[`98-r49-54-vs-59-A.png`](docs/reports/shinkai/98-r49-54-vs-59-A.png)（同机位 5.4 vs 5.9）+ [`97`](docs/reports/shinkai/97-r49-ue59-trial-4looks.png)（5.9 四 look）。
> **R51 5.9 色差收回**：[`100-r51-54-vs-59-tinted-A.png`](docs/reports/shinkai/100-r51-54-vs-59-tinted-A.png)（上 5.4 / 下 5.9-tint，mean 2.32）+ [`99`](docs/reports/shinkai/99-r51-5.9-skylight-tint-A.png) + [`101`](docs/reports/shinkai/101-r51-4looks-tinted.png)（四 look）。
> **R17→R18 前后对比**：[`08-r18-before-after-A.png`](docs/reports/shinkai/08-r18-before-after-A.png)（上 R17 无倒影 → 下 R18 云倒影进水里）；**镜面迭代 6 格** [`09-r18-mirror-iterations-A.png`](docs/reports/shinkai/09-r18-mirror-iterations-A.png)；R18 全图 `10`/`11`/`12`。
> **R15→R17 前后对比**：[`05-r17-before-after-A.png`](docs/reports/shinkai/05-r17-before-after-A.png)（R15 体积云 → R17 HDRI 天空）；HDRI 迭代 6 格 [`06-r17-hdri-iterations-A.png`](docs/reports/shinkai/06-r17-hdri-iterations-A.png)；R14→R15 [`01`](docs/reports/shinkai/01-r15-before-after-A.png)；R16 镜面水调研（负结果）[`04`](docs/reports/shinkai/04-r16-reflection-attempts-A.png)；参考帧解读见 [docs/reports/shinkai/README.md](docs/reports/shinkai/README.md)（参考图本地 `art-reference/shinkai/`，不入库）。
> **R14 阶段**（暂时去掉全部乳白泡沫）的图仍保留 `87`–`93`；**R12 的 12.0s 动图**（机位 B，25 帧）仍是水膜节奏参考 [`72-r12-motion-low.gif`](docs/reports/water-plugin/72-r12-motion-low.gif)（按 R12 满量泡沫）。
> **R11 的「大浪/浪壁」思路保留**（脚本/网格/图 61–68 都在，`DREAM_BRK_ENABLE=1` 可切回）；第十轮 4.1s 的图仍是 `53–60`。
> 更多对比图见 [docs/reports/water-plugin/](docs/reports/water-plugin/README.md) + [docs/reports/shinkai/](docs/reports/shinkai/README.md)。

## 当前状态

**M0 · 环境就位**（✅ 2026-12-13）

- [x] 环境自检脚本（34 项检查，0 项缺失）
- [x] 仓库骨架（`.gitignore` / `.gitattributes` / `LICENSE` / 文档）
- [x] 安装 VRoid Studio
- [x] GitHub 仓库建立并推送首个提交

**M1 · 空跑**（✅ 2026-12-13）

- [x] UE 5.4 C++ 工程 `DreamBeach` 创建，第三人称模板跑通（1080p / 60 FPS / 16.67ms）
- [x] 卡通渲染基线写入 `DefaultEngine.ini`（关 Lumen / 虚拟阴影 / 距离场，TSR，纹理池 3000MB）
- [x] VRM4U 与 MotionWarping 接入，附一键安装脚本
- [x] 工程首次提交入库

**M2 · 角色进场景**（✅ 2026-12-13）

- [x] VRoid Studio 捏出角色并导出 `.vrm`
- [x] VRM4U 导入，MToon 材质 / 描边 / 表情 / 头发物理全部正确
- [x] 替换 Mannequin 作为可操控角色

**M3 · 动起来**（✅ 2026-12-13）

- [x] 打通骨骼重定向链路
- [x] 隐藏 Mannequin 实时驱动角色（C++ 实现，见 `DreamBeachCharacter.cpp`）
- [x] 待机 / 走路 / 跑步 / 跳跃 全部可用
- [ ] 动作气质调优（「不够少女」，见 [docs/TODO.md](docs/TODO.md) 第 1 条）

**M4 · 海滩场景**（✅ 2026-12-13，M4.5 修复海面/地平线）

- [x] 程序化生成海滩关卡 `L_Beach`（沙地 / 海面 / 天空 / 道具 / 布光），默认地图切换
- [x] 沙地换 ambientCG Ground054 真实贴图（CC0）；海面改世界坐标渐变，修掉地平线深蓝硬带
- [x] 黄昏紫色调：Sun / FillLight / SkyLight / HeightFog / PPV 基线；程序化 SkyAtmosphere
- [x] 遮阳伞、躺椅、长椅、棕榈树（×3）、岩石、沙滩球、椰子

**M5 · 交互**（✅ 2026-12-13 实现）

- [x] 走近躺椅 → HUD 提示 → 按 E 躺下 / 起身（纯 C++，零 UMG；见 [docs/09](docs/09-M5交互实现.md)）
- [ ] 实机试玩确认 E 键与躺姿观感（见 [docs/TODO.md](docs/TODO.md)）

**M6 · 打磨与开源**（进行中）

- [x] Water 插件海面：Ocean spline 岛洞 → Landscape → WaterInfo → 清澈见底 → 淡紫远水
      （[docs/10](docs/10-Water插件.md)、[docs/11](docs/11-踩坑与经验手册.md) 第 2 节）
- [x] 水面第五轮：弧形岸线（C++ `ShoreBend*`）+ 自建岸线白沫带（`M_ShoreFoam`）+ 太阳高光带
      （[docs/10](docs/10-Water插件.md) 第 10 节；图 22–29）
- [x] 水面第六、七轮：白沫「立体化」v2（插件泡沫图/厚度 alpha/假光照浮雕）+ 动画 v3（非对称 swash/纹理跟浪头/残沫）
- [x] 水面第八轮：自定义朝岸长涌浪（C++ `UDreamShoreWaveGenerator`，mask 450）+ 浪尖白沫覆盖层
      （`M_CrestFoam` + `SM_CrestFoamGrid`，WPO 跟真实浪面）+ 湿沙带 + swash 4.1s 同步
      （[docs/10](docs/10-Water插件.md) 第 13 节；图 40–45）
- [x] 水面第九轮：**水线重做**——贴地浅水膜条带（`SM_ShoreFilmStrip` + `M_ShoreFilm`，不规则进退前缘 + 菜花团泡沫）
      + `T_FoamClump`/`T_ShoreNoise` + 湿沙镜面 + `M_CrestFoam` 团块浪冠白线 + 默认跟随相机验收模式
      （[docs/10](docs/10-Water插件.md) 第 14 节；图 46–52；待用户实机验收）
- [x] 水面第十轮：**近岸浪壁**——ribbon + WPO 的会卷破浪（暗青浪面 + 亮青唇顶 + 唇下暗腔 + 菜花团白帽 + 白水舌）
      → 唇下砸、白水墙 → 低白水脊到岸接水膜；`M_BreakerWall` + `SM_BreakerRibbon` + `BreakerWall` + `water54_breaker.py`；
      4.1s 一循环；动图 59 + 相位 55/56 + 前后对比 60（[docs/10](docs/10-Water插件.md) 第 15 节；图 53–60；待用户实机验收）
- [x] 水面第十一轮：**浪壁做软 + 放慢到 8s + 接岸合一**——`PERIOD=8.0`、`yc=−2612·(1−sw)^1.15`（靠岸减速）、
      brk 0.96s / hfall 1.04s / peel ±.48s、唇形 x 噪声（E/dropfac/H/LF）、网格 0.5m×40 行、泡沫阈值过渡加宽；
      `water53` 前缘重定时（白水过水线后才涨，峰值 T≈8.4）+ `FOAM_EDGE_AHEAD 55` → 白水撞进泡沫带再一起爬滩；
      动图 64（21 帧≈8.0s）+ 相位 61/62 + 接岸特写 63 + 前后对比 65（[docs/10](docs/10-Water插件.md) 第 16 节；图 61–68；待用户实机验收）。
      ⚠ 飞沫/水雾试过但未交付（独立 actor 白幕、原因未定位、默认关）；唇尖圆钝/内卷加厚未做。
- [x] 水面第十二轮：**平静海面**——按用户「不做大波浪了」：撤下 R11 浪壁（脚本保留、默认关）+ 归零残沫 + `water53` 改 **12s 慢涨慢退**（e 30→75cm，泡沫只在涨潮前缘一条薄软蕾丝边、退潮消失）+ Ocean 涟漪 6 条/3cm/λ150–520 + MIC 近景法线（.60/380）→ 细碎小波纹 + 缓波；**远海 Ocean/浪冠白线原样保留**；
      动图 72（25 帧=12.0s）+ 相位 69/70 + 岸线特写 71 + R11→R12 对比 73 + 全图 74–78（[docs/10](docs/10-Water插件.md) 第 17 节；需求稿 [docs/13](docs/13-第十二轮需求-平静海面.md)；待用户实机验收）。
- [x] 水面第十三轮（R13 微调）：按用户看 R12 的反馈（节奏「现在挺合适」/ 泡沫「某些时候干脆没有」/ 浅水「再平静一点，清澈一点」）：
      **泡沫 36s 慢门**（3 个高潮：半量 → 完全没有 → 满量；`FOAM_GATE_PERIOD=36`）→ 图 79；**浅水更平静/更清澈**：`target_wave_mask_depth 450→650` + `Scattering×.55` + 水侧水膜 alpha 1.0→0.55（`FILM_SEA_OP`）→ 图 80；细纹/远海/主涌浪/调色不动；图 79–86（[docs/10](docs/10-Water插件.md) 第 18 节；需求稿 [docs/14](docs/14-第十三轮需求-泡沫时有时无与浅水更清澈.md)）。
- [x] 水面第十四轮（R14）：按用户「这种乳白色的效果暂时先全都去掉吧，还有岸边的那部分」→ **关掉全部泡沫**：`water52_crestfoam.py` 加 `DREAM_CREST_ENABLE`（默认 0 → 只删 `CrestFoamOverlay` actor、不建材质）；`water53_shorefilm.py` 加 `SHORE_FOAM_ENABLE`（默认 0 → `act*=0`，岸边泡沫全关；水膜/湿沙/前缘保留）。
      深水同机位前后 `87`（及膝深水里的乳白团块 → 干净青绿）、A 机位前后 `88`（岸边蕾丝泡沫+远海白线 → 只剩淡蓝水膜+湿沙）、全图 89–93；`_downloads/verify_r14.py` → OK；可恢复（`DREAM_CREST_ENABLE=1` / `DREAM_SHORE_FOAM=1`）。（[docs/10](docs/10-Water插件.md) 第 19 节；需求稿 [docs/15](docs/15-第十四轮需求-去掉乳白泡沫.md)）
- [x] **画风转向（2026-12-26 起，长期主线）**：往新海诚三部曲偏 → 用户参考帧 6 张（`art-reference/shinkai/`，本地）+ notes「**这种蓝色的清新感**」「**01/04 的这种水**」「具体事物以后再说」→ 方向 = **清新蓝 + 镜面反射水**。
      **R15 第一版原型**：从粉紫黄昏切晴日蓝（Sun −25°/5.5/5600K、Rayleigh .045、Mie .0025、Fog 淡蓝 .0025、PPV contrast 1.10/sat 1.22/bloom 1.0/flare .3/色差 .3/grain .06）+ 新增 `ShinkaiCloud`（VolumetricCloud 2.5–7.5km）+ `MI_ShinkaiCloud`（simple 云：Ext .30/.0005/.05）→ 图 `docs/reports/shinkai/01–03`；`verify_r15.py` → OK（[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.8–16.9、[docs/10](docs/10-Water插件.md) §20、[docs/11](docs/11-踩坑与经验手册.md) §2.17）。**WIP**：云还不够亮白蓬松；镜面反射水（01/04）未做 → R16。
- [x] **R16 镜面反射水调研（负结果）**：同机位试了 SSR / PlanarReflection / 水材质玻璃化（rough .012·spec 1·fresnel 1）/ SphereReflectionCapture / 极端参数（rough 0·fresnel 1.5）→ **5 种都拿不到天空/云倒影**（Planar 还把云裁没）。结论：`ReflectionMethod=None` + 无 Lumen 时 SingleLayerWater 只有低清天光色。**全部回退**（状态 = R15，`r12_r16_final` 与 R15 差 0.79）；图 `docs/reports/shinkai/04`；[docs/10](docs/10-Water插件.md) §21、[docs/11](docs/11-踩坑与经验手册.md) §2.18、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.10。**下一步换路线**：HDRI/贴图天空 + 反射，或自建浅水镜面层（屏幕空间 SceneColor 镜像 / SceneCapture 镜像相机 RT）。
- [x] **R17 路线 A：HDRI 天空**（Poly Haven **CC0** `kloofendal_48d_partly_cloudy_puresky` 4K）→ 蓝天 + **一朵朵亮白积云**（云型大进步，近参考 01/05）。`T_KloofendalSky`（TextureCube）+ `M_Sky_ShinkaiHDRI`（Unlit/TwoSided/IsSky；WorldPosition 当方向×.45→Emissive）+ `SkyDomeHDRI`（`SM_SkySphere` scale 10000 / 原点 / NoCollision）；撤 `SkyAtmosphere`+`ShinkaiCloud`；Sun −48.5°/yaw35/4.0/5600K；SkyLight 1.0；PPV exposure −0.45 / WhiteTemp 6500；水/岸线/湿沙/角色不动。图 `docs/reports/shinkai/05`（前后）、`06`（迭代 6 格）、`07`（全图）；`verify_r17.py` → OK；[docs/10](docs/10-Water插件.md) §22、[docs/11](docs/11-踩坑与经验手册.md) §2.19、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.11。**仍缺：水倒影**（→ R18 自建浅水镜面层）；画面偏白淡 → 调色。
- [x] **R18 路线 B：自建「浅水镜面层」** → **天空/云的倒影进水里**（用户点名 01/04 的水）。`M_ShallowMirror`（Unlit/Translucent/TwoSided）：`V=WP−CameraPos`→`R=(V.x,V.y,−V.z)`→`+LIFT .30`→采样 `T_KloofendalSky`×MirrorGain .52→Emissive；alpha=岸线 `bend(x)` 水侧遮罩 × MirrorAlpha .85 × 近岸渐隐(0.15→1) + 小波纹扰动；`MirrorSheet`=Plane loc(250,−29900,−9.7) scale(600,602,1) NoCollision sort priority 10。调色：contrast 1.16/1.14/1.12、sat 1.32/1.22/1.26、gain (1.02,.99,1.02)。图 `08`（前后）、`09`（迭代 6 格）、`10–12`（A/B/H）；`verify_r18.py` → OK；[docs/10](docs/10-Water插件.md) §23、[docs/11](docs/11-踩坑与经验手册.md) §2.20、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.12。**是假反射**（只反 HDRI 天/云，不反人/岸/道具）；倒影偏白雾。
- [x] **R19 镜面定型 + 调色 v2**：LIFT 三档验证（0=只有地平线雾白看不到云；**.30=中部云倒影（现选）**；.45=跑远跑偏）；调色 v2：contrast 1.22/1.20/1.18、sat 1.42/1.32/1.36、gain 1.03/1.00/1.03 → 更深天/更鲜海/更亮云（写进 r17 脚本）。图 `13`（调色对比）、`14`（lift 三档）、`15–17`（最终 A/B/H）；`verify_r19.py` → OK；[docs/10](docs/10-Water插件.md) §24、[docs/11](docs/11-踩坑与经验手册.md) §2.21、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.13。
- [x] **R20 金色黄昏备选（不改默认）**：HDRI 换 Poly Haven **CC0** `kloppenheim_06_puresky`（低太阳 7.7°）→ `T_KloppenheimSky` + `M_Sky_ShinkaiSunset` → SkyDomeHDRI；倒影换采新天空（`R18_SKY_TEX`）；Sun −14°/yaw39/10/3000K、SkyLight .55、exposure −0.35、Fog 暖 (.80,.62,.52)/.003、调色 v2。r20a 沙发紫 → r20b 沙粉 → r20c 天金/沙暖金（选）。**默认回退 R19 蓝天**（`verify_r19` OK）。图 `18–20`；[docs/10](docs/10-Water插件.md) §25、[docs/11](docs/11-踩坑与经验手册.md) §2.22、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.14。**待你选**：默认蓝天 / 金色 / 都要（做切换）。
- [x] **R21 湿沙带倒影**：试错（直接给 alpha 加 wet 遮罩+加长 MirrorSheet → 湿沙无变化：平面 z=−9.7 比湿沙低、被沙挡）→ 复用贴地条带 `SM_ShoreFilmStrip` 做 actor **`WetMirrorStrip`**（mat M_ShallowMirror、sort 11、NoCollision、`scripts/ue/r21_wetmirror.py`；`R21_WET=0` 删）；alpha 加 `wet=saturate((110−d)/20)·saturate((d+5)/15)`、`A·(mask·fade+wet·.55)`；MirrorSheet loc −29750/scale 605。→ 湿沙出现反天空/云镜面光（04 湿地面）。图 `21–25`；`verify_r21.py` → OK；[docs/10](docs/10-Water插件.md) §26、[docs/11](docs/11-踩坑与经验手册.md) §2.23、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.15。
- [x] **R22 光感 pass（太阳光晕 + Bloom/Flare）**：`M_Sky_ShinkaiHDRI` 加 Custom 太阳光晕（世界方向 yaw −123°/elev 10°；`pow(dot(d,S),250)*5 + pow(...,16)*.8` 暖白 → Add Emissive）；PPV bloom 1.0→1.5、thr .6→.5、flare .3→1.2；r22a 偏出画 → r22b 入画（选）。**假光晕**（非丁达尔、不参与倒影）。图 `26–29`；`verify_r22.py` → OK；[docs/10](docs/10-Water插件.md) §27、[docs/11](docs/11-踩坑与经验手册.md) §2.24、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.16。
- [x] **R23 倒影波纹 Time 动画**：`r18_mirror.py` 反射 Custom 加 `T`（`MaterialExpressionTime`）：`r=normalize(r+float3(.028*sin(WP.y*.06+WP.x*.02+T*1.1), .028*sin(WP.x*.05+T*1.5),0))`；幅度 .025→.028；env `R18_RIPPLE/TSPD1/TSPD2`。同机位 T13.2→14.0 水区 diff **27.9**（天空 .6/沙 .7）；8 帧 GIF `30` + 4 帧 `31` + 全图 `32`；`verify_r23.py` → OK；[docs/10](docs/10-Water插件.md) §28、[docs/11](docs/11-踩坑与经验手册.md) §2.25、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.17。
- [x] **R24 波光 sparkle**：`M_ShallowMirror` 加 `SPARK_CODE`（世界格 .09×.13 hash 亮点 thr .96 + `pow(tw,6)` 闪烁 T·2.2 + 近景 y>−900；`g*3.2` 暖白 → Add Emissive）；r24a（.07/.11,.93,2.5）偏多 → **r24b（.09/.13,.96,3.2）选**。图 `33` 前后、`34` 特写、`35–37` 全图；`verify_r24.py` → OK（23 表达式）；[docs/10](docs/10-Water插件.md) §29、[docs/11](docs/11-踩坑与经验手册.md) §2.26、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.18。**不足**：纯程序亮点不物理、亮青水区对比低。
- [x] **R25 太阳光芒 rays**：`r22_sunglow.py` 的 glow Custom 加 rays：`ang=atan2(dot(d,up2),dot(d,rt))` 绕太阳极角；`rays=pow(c,6)*pow(saturate(.5+.5cos(ang*9+.7)),6)*.6`；env `R22_RAYS_N/I/P`。太阳周围 9 条放射光芒（A 向右下扇开；B 更像 05 太阳）。图 `38–41`；`verify_r25.py` → OK（`M_Sky_ShinkaiHDRI` 10 表达式）；[docs/10](docs/10-Water插件.md) §30、[docs/11](docs/11-踩坑与经验手册.md) §2.27、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.19。**不足**：假 2D 图案（非丁达尔、不随云/遮挡变）。
- [x] **R26 更蓝更深（调色 v3）**：对照参考 01 → 天空材质加 sky grade（SAT 1.5 / GAMMA 1.18）；光晕收敛（I1 4.0 / I2 .65 / rays .5）；PPV contrast 1.24 / sat 1.60/1.46/1.52；镜面 Gain .65 / Alpha .90。迭代 r26a→b→c→**d/final**；skyR 136/155/182→**112/149/187**；远水 53/156/198→**44/167/212**；与 R25 差 mean 12.2。图 `42–45`；`verify_r26.py` → OK（`M_Sky_ShinkaiHDRI` 11 表达式）；[docs/10](docs/10-Water插件.md) §31、[docs/11](docs/11-踩坑与经验手册.md) §2.28、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.20。**不足**：仍离 01 深天蓝有距离；沙更粉白。
- [x] **R27 倒影 sky grade（水更蓝）**：R26 天空加了 grade 但倒影采未调色 cube → 倒影淡、水浅；`r18_mirror.py` 在 `[ts×Gain]` 后加 mirror grade Custom（`lerp(lum,c,MSAT)` → `pow(c,MGAM)`；默认 **MSAT 1.5 / MGAM 1.18**，env `R18_MSAT/MGAM`）。waterMid 106/174/203→**80/170/209**（参考 01 约 91/149/204）；远水 →31/164/215；与 R26 差 mean 3.41；r27b（1.65/1.22 → 75/168/210）略深未选。图 `46–49`；`verify_r27.py` → OK（26 表达式）；[docs/10](docs/10-Water插件.md) §32、[docs/11](docs/11-踩坑与经验手册.md) §2.29、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.21。**不足**：近岸浅水仍亮青绿（未动 Ocean 水色）。
- [x] **R28 风线**：`r22_sunglow.py` glow Custom 加 wind：两条世界方向曲线 `f1=d.z−(0.125+0.055sin(4.5dx+.6)+0.025sin(7(dx+dy)))`、`f2=d.z−(0.070+0.035sin(3dx+2.1)+0.02sin(6dy+1))`；宽度 .0045/.0035；`wind=(w1+.7w2)·smoothstep(.02,.12,d.z)·0.45` → `g+=wind`；env `R22_WIND/WIND_I`。r28a 线在画顶被裁 → r28b 太粗 → **r28c/final 细线（选）**。图 `50–53`；`verify_r28.py` → OK（`M_Sky_ShinkaiHDRI` 12 表达式）；[docs/10](docs/10-Water插件.md) §33、[docs/11](docs/11-踩坑与经验手册.md) §2.30、[docs/16](docs/16-画风转向-新海诚三部曲.md) §16.22。**不足**：2D 图案（只在天上、不映水里、不随云遮挡、静止）。
- [x] **R29 阶段盘点**（不改画面）：演进长图 `54`（R14→R29 15 格）+ hero 1280×720 `55/56`；`docs/16` §16.23 = R15–R28 做了什么 / 与参考 01 的差距审计 / **需要你做的 6 件事**（选默认风格、指一个 1:1 镜头、是否允许动水色、具体物件何时开始、实机试跑、想加的元素）/ 下一阶段路线 A–E。
- [x] **R30 夜/彗星备选**（不改默认）：HDRI Poly Haven CC0 `rogland_clear_night` → `T_RoglandNightSky`；新材质 `M_Sky_ShinkaiNight`：z≥.02 采样 + grade/tint 偏蓝 + **低空 mask(.10–.42)→深蓝**（盖 HDRI 岩石剪影）+ **程序化彗星**（头 yaw−118/elev16→尾 yaw−55/elev34，紫→蓝长尾）；Sun −40/35/.2/7200K、SkyLight .45、exposure −1.5、flare .4、dome yaw −144；镜面采夜 HDRI；夜机位 pitch +10。坑：z 钳 0.35→**星星竖纹**；不钳→岩石剪影。图 `57`（昼 vs 夜）、`58`/`59`（夜）；`docs/10` §34、`docs/11` §2.31、`docs/16` §16.24、`docs/03` CC0 credit。**默认已回退，`verify_r28` OK**。
- [x] **R31 水色调研（负结果）**：想「动 Ocean 水色 / 抬近岸 alpha 让浅水更深蓝」→ Scattering ×.64 水区 diff 1.42、FADE0 .15→.40 近岸 diff 2.38，都几乎没变（镜面层 Alpha .90 盖住 Ocean；近岸亮青来自 `M_ShoreFilm` AQUA 水膜）。已全部还原（`verify_r31` OK；`verify_r28` OK）；`r18_mirror.py` 留 env `R18_FADE0`（默认 .15）。图 `60`；`docs/10` §35、`docs/11` §2.32、`docs/16` §16.25；顺带把 docs/10 §29–§34 顺序理回。
- [x] **R32 LIFT .45 复测 + 亮带成因**：近岸亮带普查：AQUA (0.10,0.20,0.40) diff 1.03；FADE0 .05 → 1.30；FADE0 .90 → 只 y370–400 变、亮带 y330–360 不动 → **亮带 = 镜面层反射的低空亮天**（非 Ocean/ShoreFilm）。新 grade 下复测 **LIFT .45**：水 mid 57/157/206 → **44/151/206**、云倒影带更大 → **`MirrorLift` 默认 .30→.45**。图 `61–64`；`verify_r31` 读回 lift .45 OK（与 R28 差 mean 4.46 / 水区 13.7）；`docs/10` §36、`docs/11` §2.33、`docs/16` §16.26。
- [x] **R33 细节修**：`SPARK_CODE` 加低频 patch（`0.30+0.70·saturate(0.5+0.5·sin(WP.x·0.018+1.3)·sin(WP.y·0.031+0.4))`）→ 波光成片闪；`ALPHA_CODE` wet 外缘加 wob（±13cm）→ 湿沙带外缘不规则。与 R32 差 mean 0.95（水 1.65 / 湿沙 1.43）；图 `65–68`；`verify_r31` → OK；`docs/10` §37、`docs/11` §2.34、`docs/16` §16.27。
- [x] **R34 三风格一键切换**：`scripts/Look-Switch.ps1 -Look day|golden|night [-Shot]` + `scripts/ue/r34_look_extras.py`（PPV bloom/thr/flare、day 雾、dome yaw）—— day = r17→r22→extras→r18（LIFT .45）；golden = r20→extras→r18（T_KloppenheimSky / gain .52 / alpha .85 / lift .30 / MSAT·MGAM 1.0 / bloom 1.0 / thr .6 / flare .3）；night = r30→extras→r18（T_RoglandNightSky / lift .30）。实测：day vs R33 差 .81、golden vs R20 差 3.36、night vs R30 差 .42；回 day 后 `verify_r31` OK（`verify_r28` 的 lift .30 断言过期，忽略）。图 `69–72`；`docs/10` §38、`docs/11` §2.35、`docs/16` §16.28。
- [x] **R35 性能实测 `-DreamFpsLog`**：`DreamBeachGameMode::Tick()` + 构造函数 `PrimaryActorTick.bCanEverTick=true`（GameMode 默认不 Tick）；`-DreamFpsLog` 跳过 3s 预热、每 60 帧打 `[DreamFps]` 窗口 avg / slowest / overall；`Shot-Play.ps1 -FpsLog`。1366×768：**day 129.7 fps**（窗口中位 132 / 稳态 ~141 / 除截图最慢帧 66.3 fps）、**golden 126.1**、**night 141.6**（稳态 151）；`-ResX 1920 -ResY 1080` 仍出 1280×720（≈131）→ 1920 不生效。图 `73`；`docs/10` §39、`docs/11` §2.36、`docs/16` §16.29。
- [x] **R36 负结果（god rays + 1920）**：PPV `weighted_blendables` + `MD_POST_PROCESS` 可挂（读回有 M_PP_GodRays），但 `M_PP_GodRays`（Custom，24× `SceneTextureLookup`）**编译失败**（PCD3D_SM6 → Default Material → 画面糊）；最简 `return SC;` 也失败；对照 `M_PP_Test` 能编译但**全黑**。1920：`-ResX 1920`→1280×720、`r.SetRes` 无效、`-RenderOffscreen`→888×500（桌面 1463×914）。已删 2 材质、清空 blendables（`r36_clean` vs `r34_day` 差 .82；`verify_r31` OK）。图 `74`；`docs/10` §40、`docs/11` §2.37、`docs/16` §16.30。
- [x] **R37 阶段盘点 #2**（不改画面）：演进长图 `75`（R14→R36 16 格）；`docs/16` §16.31 = R30–R36 新增表 / 当前快照（三 look 一条命令、129.7 fps、1920 出不了）/ 差距表 / **等你定的 3 件事**（默认风格、先追哪个镜头、愿不愿大改）/ 下一步候选。
- [x] **R38 第四套 look「dusk 暮色」**：HDRI Poly Haven CC0 `qwantani_dusk_2_puresky` → `T_QwantaniDuskSky`；新材质 `M_Sky_ShinkaiDusk`（`scripts/ue/r38_dusk_sky.py`：sample×.55 → sat 1.28 / gamma 1.12 / tint (.70,.74,1.15)）；dome yaw −126；Sun −12/−89/1.6/3600K；SkyLight .8；Fog (.46,.40,.56)/.003；exposure −.65；contrast 1.18 / sat 1.44；bloom 1.4 / thr .5 / flare .8；镜面 same sky + LIFT .30。`Look-Switch.ps1` 新增 `-Look dusk`；r38a→**r38b（选）**；`-Look dusk -Shot` 差 .92。图 `76–78`；`docs/10` §41、`docs/11` §2.38、`docs/16` §16.32。已切回 day，`verify_r31` OK。
- [x] **R39 四风格回归验证（QA）**：新脚本 `scripts/ue/verify_looks.py`（读回 dome 材质/yaw、Sun、SkyLight、Fog、PPV、镜面 α/gain/lift、MIC Scattering、actors；`[V39]`）；day/golden/night/dusk 逐套 `Look-Switch` → 读回 → 截图对照：golden 3.36（vs R20）/ night **0.41**（vs 58）/ dusk **0.88**（vs 76）/ day 0.81（vs 66）→ 4 套都对齐。坑：`MirrorGain` 读回滞后一拍（night/dusk 读回 .52、实际 .65；以截图为准）；day/golden 重跑一次 r18_mirror 后读回正确。当前 = day，`verify_r31` OK。`docs/10` §42、`docs/11` §2.39、`docs/16` §16.33。
- [x] **R40 状态一页 + README 首页刷新**（不改画面）：新增 [`docs/17-当前状态一页.md`](docs/17-当前状态一页.md)（四 look + 命令 + 数字 + 差距 + 3 件事 + 关键图）；README 首页主图换 `70-r34-look-day.png`、标题改「第四十轮 · 四套 look」、经验条数 45→68、加 docs/17 入口；docs/README 加 17 行；`docs/16` §16.34。
- [x] **R41 暮色深化**：`r38_dusk_sky.py` 的 grade Custom 加 WP 输入 → **暖光晕**（S=太阳方向 yaw−89/elev12；`pow(cd,250)*2.0 + pow(cd,16)*0.5`；暖白 g,.84g,.62g）+ **两条风线**（同 day 公式 × .35）。R41 vs R38 差 **3.53**（只动 dusk 天空材质）；`Look-Switch -Look dusk -Shot` 走通；切回 day → `verify_r31` OK。图 `79–81`（81=前后）；`docs/10` §43、`docs/11` §2.40、`docs/16` §16.35、`docs/17` 更新。
- [x] **R42 新机位「仰望太阳」**（不改参数）：day `-FollowCam "18,-112"` → `82`（太阳光晕在人物左后方 + 9 光芒 + 风线 + 积云、人物逆光）；`"24,-125"` → `83`；dusk `"16,-102"` → `84`（粉紫天+柔光+风线）。图 `82–84`；`docs/10` §44、`docs/11` §2.41、`docs/16` §16.36、`docs/17` 更新；切回 day，`verify_r31` OK。
- [x] **R43 夜·流星群**：`r30_night_sky.py` 彗星 Custom 加 6 条短尾小流星（dot+exp：`mta=exp(-mn²/mw²)*exp(-(1-mh)/.00060)*smoothstep(0,.003,mt)` + 亮白头 `mhe=exp(-((1-mh)/.000004+mn²/.000010))`；env `R30_METEORS` / `R30_METEOR_I` .8）。坑：第一版 `atan2`+`pow` → 右侧灰色竖带 → 改 dot+exp 后干净。图 `85`（pitch 10，vs `58` 差 9.8）、`86`（pitch 24 / yaw −100 仰望）；`docs/10` §45、`docs/11` §2.42、`docs/16` §16.37、`docs/17` 更新；切回 day，`verify_r31` OK。
- [x] **R44 流星动起来**：`r30_night_sky.py` 加 `MaterialExpressionTime` → comet Custom 输入 `T`；`mu=sqrt(2(1-mh))`、`uh=frac(T*(.45+.11i)+.37i)*.035`、`mseg=exp(-(mu-uh)^2/.0004)`、`mta*=(0.22+1.15*mseg)`；env `R30_METEOR_ANIM` / `R30_METEOR_SPD`。第一版滑程 .055 → T13.2 帧偏暗 → 改 .035+提亮。效果**很轻**（T13.2 vs 13.9 流星区 diff .71–.90 vs 空白 .47；放大 3× 才看得出）。图 `87`（zoom）；`docs/10` §46、`docs/11` §2.43、`docs/16` §16.38、`docs/17` 更新；切回 day，`verify_r31` OK。
- [x] **R45 阶段盘点 #3**（不改画面）：演进长图 `88-r45-evolution-filmstrip-3.png`（R14→R44，4×4，含四套 look / 仰望太阳 / 流星群）；`docs/16` §16.39 = R38–R44 表 / 当前快照（四 look + 氛围件）/ 仍是那 3 件事 / R46 候选；`docs/17` 更新；`_downloads/r45_compose.py`。
- [x] **R46 golden 仰望 + 沙滩侧**（不改参数）：golden `-FollowCam "16,-90"` → `89`（落日暖云 + 金色日光 + 大积云）；`"22,-100"` → `90`（云更高）；`"16,45"` → `91`（**沙滩侧**：棕榈树/太阳伞/躺椅/橙色岩石）+ `92` 四 look 仰望 2×2；`docs/10` §47、`docs/11` §2.44、`docs/16` §16.40；回 day 后 r18 跑两次（gain 读回 .52 → 再跑 → .65），`verify_r31` OK。
- [x] **R47 运行时切 look**（`-DreamLook=` + 游戏内 1–4 键）：`r18_mirror.py` 加 `R18_MATNAME` → 镜面变体 `M_ShallowMirror_Golden/Night/Dusk`；C++ `ADreamBeachGameMode::ApplyLook(0..3)`（`GLookDefs[4]` 数值表）按 actor label 换 dome/镜面材质 + Sun/SkyLight/HeightFog/GlobalPPL 数值；`-DreamLook=day|golden|night|dusk`（启动 0.6s 后）+ Tick 里 `EKeys::One..Four` + HUD 提示 3.5s + `Shot-Play.ps1 -Look`。验证：`-DreamLook=` 四套 vs 70/71/72/79 = **.77/.84/.45/.96**，日志 `[DreamLook] applied X (touched=7)`，图 `93`；**按键路径未验证成功**（SendKeys 试按 '2' 无日志、仍 day）→ 待实机确认。保存状态仍 day（`verify_r31` + `verify_looks` OK）。`docs/10` §48、`docs/11` §2.45、`docs/16` §16.41。
- [x] **R48「01 关键帧」v1（白门 + 残垣）**：用户「按你的建议来吧，1-4 键有效果」→ 默认 day；`scripts/ue/r48_door.py`：28 个 Cube（门：框3+板1+门芯6+把手2+藤蔓5，中心 (10,30)，底 z=−9.7；残垣 11 + 石 1）+ 6 个 **Unlit 纯色**材质 `M_Ruin_Door/DoorPanel/DoorFrame/Concrete/Vine/Handle`。坑：Lit 全黑（太阳在海侧、+Y 面背光）→ Unlit；门 x=150 挡少女 → x=10；门芯同色看不出 → 单独亮色。机位 `-FollowCam "-8,-90" -PlayerAt "250,430"`；图 `95`（v1）、`96`（前后）；A 机位也进画面（旧 66–70 过期）。`docs/10` §49、`docs/11` §2.46、`docs/16` §16.42、`docs/17` 更新。1–4 键已由用户实机确认有效。
- [x] **R49 主线迁移到 UE 5.9**：5.9 试跑副本 → 切主线。`Target.cs` V8 + Unreal5_9；Water `GetDynamicWaterInfoCenter(0, Center)` / `WaterInfoTextureArray`；Landscape `Import(..., InImportLayers)`、删 `bCanHaveLayersContent`；VRM4U 5.9 插件（release v1.2026.12.11）；脚本引擎路径 → UE_5.9；`L_Beach.umap` 5.9 存一次。验证：构建 165.7s OK、`verify_r31` OK、`verify_looks` OK、104 actors、0 Failed compile、保存→重开 OK、`-DreamLook=` 四 look 出图。**色差** mean 5.05（天空 0.91、沙 7.43 偏奶黄、水 5.67）→ R50 重调。回退 tag `ue54-r48`。图 `97`/`98`；`docs/10` §50、`docs/11` §2.47、`docs/16` §16.43。
- [x] **R50 5.9 上手（MCP 验 1–4 键 + 色差诊断）**：`EditorAppToolset.StartPIE` → `InputToolset.ApplyInput`（key `Two` → 日志 `[DreamLook] applied golden`；`Four` → `dusk`）→ **1–4 键在 5.9 下有效 ✓**（5.4 时 SendKeys 失败是没进窗口）。色差：排除 Lumen（5.9 PPV 默认 GI/Refl=Lumen 但 override=False、cvar=0）与曝光（天空同）；SkyLight 1.0→0.85 方向不对 → 还原；蓝紫阴影在 5.9 变弱；不做全局 gain 硬凑。试跑副本已删（备份在 `_downloads\vrm4u_backup\`）。`docs/10` §51、`docs/11` §2.48、`docs/16` §16.44。
- [x] **R51 5.9 色差收回**：给 SkyLight 加蓝 tint **`light_color=(165,180,255)`**（写进 `r17/r20/r30/r38` 四个 look 脚本 + `verify_looks` 增打 light_color）。A 机位 vs 5.4：mean **5.05→2.32**（沙 7.43→**1.82**、水 5.67→3.95、天空 0.92）；门机位 vs `95` = 2.31；四 look 出图正常。图 `99–101`；`docs/10` §52、`docs/11` §2.49、`docs/16` §16.45。
- [x] 自动 Play 截图（`Shot-Play.ps1`，固定机位 + 第九轮默认跟随相机 `-FollowCam`）+ 编辑器 Python 运行器（`Run-EditorScript.ps1`）
- [x] 文档体系：踩坑手册、文档导航、逐图索引、`AGENTS.md`
- [ ] 下一轮候选（画风主线）：**等用户定：默认风格（day/golden/night/dusk）+ 先追哪个 1:1 镜头 + 愿不愿大改** → UI/按键切换（4 风格）→ 暮色深化（云塔/灯/流星/glow）→ god rays 换路子 → 「1:1 关键帧」构图近似 → 镜像相机 RT（含人/岸）→ 具体场景物件。其余：1920 分辨率另想办法（-game 窗口被限）、真正的焦散/浅水微光、R11 大浪思路、动作气质、描边、帽子、音效、打包/发布（[docs/TODO.md](docs/TODO.md) ★ / 0t / 0s / 0 / 2b）
- [ ] 开源前：VRM 许可证重导出、模板资产清理、Git LFS 决策

路线图见 [docs/00-项目启动方案.md](docs/00-项目启动方案.md)；剩余待办见 [docs/TODO.md](docs/TODO.md)。

---

## 目标规格

| 项目 | 目标 |
| --- | --- |
| 平台 | Windows 10/11，DX12 |
| 分辨率 / 帧率 | 1080p / 60 FPS |
| 引擎版本 | UE 5.4.4 |
| 渲染风格 | 赛璐璐卡通（Cel Shading），明暗 2~3 阶 + 描边 + 边缘光 |
| 角色 | VRoid 自制 VRM，含表情与头发物理 |
| 交互 | 走近躺椅 → 提示 → 按 E 躺下 / 起身 |

---

## 快速开始

### 0. 克隆仓库

```powershell
git clone https://github.com/mintleave/Dream.git D:\Project\Dream
```

### 1. 检查环境

```powershell
D:\Project\Dream\scripts\Run-EnvCheck.cmd
```

### 2. 你需要自己准备

| 工具 | 用途 | 地址 |
| --- | --- | --- |
| Unreal Engine 5.4 | 引擎 | Epic Games Launcher |
| Visual Studio 2022（含"使用 C++ 的游戏开发"） | 编译 | https://visualstudio.microsoft.com/ |
| VRoid Studio | 制作角色 | https://vroid.com/en/studio |

### 3. 安装 VRM4U 插件

插件解压后约 175MB，**不放进 Git 仓库**，一条命令自动下载安装：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Install-VRM4U.ps1
```

> 脚本会自动识别工程的引擎版本（5.4）、探测本地 Clash 代理、下载对应版本的官方发布包。

### 4. 打开工程

**必须用 5.4 打开。** 本机 `.uproject` 的双击关联固定成了 UE 5.7，直接双击会报「could not be compiled」——那不是工程坏了，是 5.7 编不动 5.4 的工程。

两个正确入口：

| 方式 | 说明 |
| --- | --- |
| 双击 `scripts\Open-Project.cmd` | ✅ 推荐，写死 5.4 路径 |
| Epic 启动器 → 库 → 5.4.4 → 启动 → 打开项目 | ✅ 官方路径 |

> 首次打开会自动编译插件与着色器，可能要等 10~30 分钟，属于正常现象。

**编译失败怎么办？**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Rebuild-Project.ps1
```

脚本会检测编辑器进程（Live Coding 会锁文件）、调用引擎构建工具、只把真正的错误行摘出来。

更多问题见 [docs/06-安装与排错.md](docs/06-安装与排错.md)。

---

## 目录结构

```
Dream/
├─ README.md / AGENTS.md         项目说明 / 给 AI 与协作者的硬规则与任务手册
├─ docs/                         设计文档 + 踩坑记录（导航见 docs/README.md）
│  ├─ README.md                  文档导航：按目标选阅读路线
│  ├─ 00-项目启动方案.md … 10-Water插件.md / 11-踩坑与经验手册.md
│  ├─ TODO.md                    待办与已知问题
│  └─ reports/                   验收截图与对比图；water-plugin/ 有逐图索引（01–68，含 GIF 59/64）
├─ scripts/                      自动化脚本
│  ├─ Open-Project.cmd           用 UE 5.4 打开工程（推荐入口）
│  ├─ Run-EnvCheck.cmd / Check-UE5Environment.ps1   环境自检
│  ├─ Rebuild-Project.ps1        命令行重新编译
│  ├─ Shot-Play.ps1              Play 截图（固定机位 -View / 默认跟随相机 -FollowCam；-WaterDump / -PlayerAt）
│  ├─ Install-VRM4U.ps1 / Inspect-VRM.ps1
│  ├─ gen_foam_clump.py / gen_shore_noise.py / gen_shore_strip_obj.py   第九轮：菜花团泡沫 / 前缘噪声 / 贴地岸线条带
│  ├─ gen_breaker_ribbon_obj.py   第十轮/十一轮：浪壁 ribbon 网格（R11 x±250m×0.5m × 40 行 u；UV.y = 截面参数 u）
│  ├─ gen_breaker_spray_obj.py    第十一轮：飞沫带网格（试验，默认不建；SM_BreakerSpray.obj）
│  └─ ue/                        编辑器内 Python + 运行器
│     ├─ Run-EditorScript.ps1    跑 -ExecutePythonScript、等 done 标记、收日志
│     ├─ water44_landscape.py    ★ 重建水面 + Landscape + 材质 + 水膜 + 浪冠白沫 + 浪壁 + 湿沙（要重来就跑它）
│     ├─ water54_breaker.py      ★ 第十轮/十一轮近岸浪壁（M_BreakerWall + SM_BreakerRibbon + BreakerWall；R11 8s/做软/接岸；飞沫带 DREAM_BRK_SPRAY=1 才建）
│     ├─ water53_shorefilm.py    ★ 第九轮岸线水膜（M_ShoreFilm + SM_ShoreFilmStrip + ShoreFilm）
│     ├─ water52_crestfoam.py    浪冠白沫覆盖层（M_CrestFoam + SM_CrestFoamGrid + CrestFoamOverlay）
│     ├─ water50_shorefoam.py    旧岸线白沫平面（回退用）
│     ├─ water51_swell.py / water46_tune.py   调浪 / mask / MIC 材质
│     ├─ water47_restore_custom.py / water45_nolandscape.py   回退 / A-B
│     └─ water1…water54         按调查顺序保留的探索脚本（见 docs/11 §9.3）
├─ SourceArt/                    美术源文件（角色 .vrm、贴图源）
├─ art-reference/                美术参考（本地用，不进仓库）
└─ DreamBeach/                   UE 工程
   ├─ Source/DreamBeach/         C++：GameMode / Character / HUD / InteractableZone / LandscapeBuilder / ShoreWaves / MaterialTools
   ├─ Content/                   地图 L_Beach、材质、Water MIC、贴图、角色…
   └─ Config/                    DefaultEngine.ini（渲染基线、WaterBodyCollision 等）
```

---

## 开发约定

- **提交信息**遵循 Conventional Commits：`feat:` / `fix:` / `tune:` / `docs:` / `chore:` / `art:`
- **每个里程碑结束打一个 tag**：`git tag m1-hello`
- **资产进仓库前先过一遍** [资产合规清单](docs/03-资产合规清单.md)
- **踩坑记录**：写到对应主题文档，并在 [docs/11-踩坑与经验手册.md](docs/11-踩坑与经验手册.md) 补一行；
  被推翻的旧结论写进其 §2.8「误判修正史」，不要静默改掉
- **新截图**：水相关放 `docs/reports/water-plugin/` 并更新其 `README.md`（编号不复用）
- **新文档 / 脚本 / 工作方式**：同步更新 [docs/README.md](docs/README.md)、本文件与 [AGENTS.md](AGENTS.md)

---

## License

- 源代码：[MIT](LICENSE)
- 原创美术与文档：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 第三方资产：见 [CREDITS.md](CREDITS.md)

本项目不包含 Unreal Engine 源代码。使用本项目需自行安装 Unreal Engine
并遵守 Epic Games 的许可协议。

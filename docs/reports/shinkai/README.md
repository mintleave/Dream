# docs/reports/shinkai · 画风转向（新海诚三部曲）对照图

> 2026-12-26 23:31 用户：「之后的画风要往这三部动漫的画风偏（《你的名字。》《天气之子》《铃芽之旅》），目标是一比一复刻…慢慢来，需要我做什么吗?」
> 需求/配方/审计/路线：`docs/16-画风转向-新海诚三部曲.md`；R15 记录：`docs/10` §20、`docs/11` §2.17。
> 参考帧（本地，**不入库**）：`art-reference/shinkai/01–06 + notes.md`。
> 用户 notes（原文）：
> 1. 「这种色调还有颜色的搭配我很喜欢，就是这种美术风格，这种蓝色的清新感，具体的事物以后再说」
> 2. 「01和04的这种水我很喜欢」

## 用户参考帧 → 我们要对齐的

| 文件 | 内容 | 关键词（我们要抄的） |
|---|---|---|
| `01_玲芽之旅.jpg` | 蓝天 + 朵朵白云 + 废墟里立着门；前景浅水**镜面般倒映天空/云/门/少女**；底部紫色星云 | **清新饱和的蓝、明亮白云、镜面反射水**（用户点名喜欢「这种水」） |
| `02_你的名字.jpg` | 夜空厚云 + 紫/粉/青彗星划过 + 城市灯光 + 天台天线 | 深蓝夜色、彗星发光、夜景灯光暖点 |
| `03_天气之子.jpg` | 云海之上、夕阳金光/射线、两人伸手、下方城市 | 金色逆光 + 云海 + 光芒射线、蓝紫阴影 |
| `04_玲芽之旅.jpg` | 雨中的车站站台/绿白电车；地面湿、**积水镜面倒影**；左后方金色阳光 + 蓝天白云 | **湿面镜面反射 + 金蓝对撞 + 清新蓝天**（用户点名喜欢「这种水」） |
| `05_天气之子.jpg` | 云海之上、晴空烈日 + 镜头光晕/射线、巨大积云 | 明亮蓝白、大积云、太阳光晕/眩光 |
| `06_你的名字.jpg` | 黄昏/暮色天：深蓝→紫→粉→橙，左右积云塔被暖光勾边，彗星、湖面倒影 | 晚霞渐变 + 大积云 + 湖面倒影 |

**用户自己的总结（最高优先级）**：
- **① 蓝色清新感的配色/色调**（不是我们 R14 的低饱和粉紫；参考里的蓝是又亮又透又饱和的）。
- **② 01 / 04 的「水」= 镜面反射**（天空/云/环境倒映在水面与湿地上）。
- **③「具体的事物以后再说」** → 暂时不做门/电车/站台/天台/城市等具体场景物件；先把**天、色、水**做对。

## 图索引（R15）

| 文件 | 内容 | 说明 |
|---|---|---|
| `01-r15-before-after-A.png` | 上：R14 现状（图 89，粉紫黄昏·无云）；下：R15 原型（机位 A 高潮） | **从粉紫黄昏 → 清新蓝 + 暖阳 + 云层 + 青绿海水**；同机位 A |
| `02-r15-proto-A.png` | R15 原型 全图（= r12_r15m_A1320） | 当前仓库 `L_Beach` 的状态（WIP 原型） |
| `03-r15-sky-iterations-A.png` | 4 格：① 默认云（细丝）② 蓝天但云未渲染 ③ 云过厚发灰 ④ 现选 | 迭代记录（同一机位 A） |
| `04-r16-reflection-attempts-A.png` | 6 格：R15 基线 + R16 的 5 种反射尝试（SSR / PlanarReflection / 玻璃化水材质 / ReflectionCapture / 极端参数） | **R16 镜面水调研（负结果）**：5 种都没拿到天空/云倒影；Planar 还把云裁没。详见 `docs/10` §21、`docs/11` §2.18、`docs/16` §16.10 |
| `05-r17-before-after-A.png` | 上 R15（体积云）vs 下 R17（HDRI 天空） | **R17 路线 A**：体积云 → HDRI 天空（CC0）；蓝天+亮白积云；水仍无云倒影 |
| `06-r17-hdri-iterations-A.png` | 6 格：HDRI 天空迭代（is_sky 100km→…→最终） | 踩坑记录：TextureCube 采样 / SM_SkySphere / 碰撞 / SkyAtmosphere / Sun 对齐 |
| `07-r17-hdri-proto-A.png` | R17 最终 全图（= r12_r17_final_A1320） | 当前 `L_Beach` 的状态（WIP 原型） |
| `08-r18-before-after-A.png` | 上 R17（无倒影）vs 下 R18（浅水镜面层） | **R18 路线 B**：天空/云的倒影进水里（+ 调色 contrast 1.16 / sat 1.32） |
| `09-r18-mirror-iterations-A.png` | 6 格：R17 基线 + R18 的 5 版镜面（lift/alpha/近岸渐隐/波纹/调色） | R18 迭代；详见 `docs/10` §23 |
| `10-r18-final-A.png` | R18 最终 · 机位 A | 当前 `L_Beach` 状态（WIP 原型） |
| `11-r18-final-B.png` | R18 最终 · 机位 B | 低机位看倒影 |
| `12-r18-final-H.png` | R18 最终 · 高机位 H | 高机位看倒影 |
| `13-r19-grade-compare-A.png` | 上 R18（调色 v1）vs 下 R19（调色 v2） | **R19**：对比 1.22 / 饱和 1.42 / gain 1.03 → 更深天、更鲜海、更亮云 |
| `14-r19-lift-tests-A.png` | 3 格：lift .30（现选）/ 0（真镜像→雾白）/ .45（云倒影跑偏） | R19：反射抬升三档对比 |
| `15-r19-final-A.png` / `16-r19-final-B.png` / `17-r19-final-H.png` | R19 最终 A / B / H 全图 | 当前 `L_Beach` 状态（WIP 原型） |
| `18-r20-day-vs-sunset-A.png` | 上 R19 蓝天（默认）vs 下 R20 金色黄昏（备选） | **R20 备选**：HDRI `kloppenheim_06_puresky`（CC0，低太阳）+ 暖阳/暖雾；不改默认 |
| `19-r20-sunset-A.png` / `20-r20-sunset-B.png` | R20 金色黄昏 A / B 全图 | 备选方案静帧（默认仍是 R19 蓝天） |
| `21-r21-before-after-A.png` | 上 R19（湿沙哑光）vs 下 R21（湿沙反天空/云） | **R21 湿沙带倒影**：贴地条带 `WetMirrorStrip` + M_ShallowMirror wet 遮罩 |
| `22-r21-wet-closeup.png` | 湿沙带特写（裁剪 y 330–510）before/after | 看湿沙的镜面光 |
| `23-r21-final-A.png` / `24-r21-final-B.png` / `25-r21-final-H.png` | R21 最终 A / B / H 全图 | 当前 `L_Beach` 状态（WIP 原型；默认仍 R19 蓝天 + R21 湿沙） |
| `26-r22-before-after-A.png` | 上 R21（无太阳/眩光）vs 下 R22（太阳光晕 + bloom/flare） | **R22 光感 pass**：天空材质加 glow + 推高 Bloom/Flare |
| `27-r22-final-A.png` / `28-r22-final-B.png` / `29-r22-final-H.png` | R22 最终 A / B / H 全图 | 当前 `L_Beach` 状态（WIP 原型） |
| `30-r23-ripple.gif` | **R23 倒影波纹动画**（8 帧，T 12.6→14.0，裁 y 180–470，140ms/帧） | 云倒影随波纹缓慢流动 |
| `31-r23-ripple-frames.png` | R23 4 帧静态对比（T 12.8 / 13.2 / 13.6 / 14.0） | 看倒影波纹随时间变化 |
| `32-r23-final-A.png` | R23 A 全图（T 13.2） | 当前 `L_Beach` 状态 |
| `33-r24-before-after-A.png` | 上 R23（无碎光）vs 下 R24（波光 sparkle） | **R24 波光**：镜面材质里加 hash 亮点 + Time 闪烁 |
| `34-r24-sparkle-zoom.png` | 波光特写（裁 y 300–470）before/after | 看细碎亮点 |
| `35-r24-final-A.png` / `36-r24-final-B.png` / `37-r24-final-H.png` | R24 最终 A / B / H 全图 | 当前 `L_Beach` 状态 |
| `38-r25-before-after-A.png` | 上 R24（团状光晕）vs 下 R25（光晕 + 放射光芒） | **R25 太阳光芒**：glow Custom 加 rays |
| `39-r25-final-A.png` / `40-r25-final-B.png` / `41-r25-final-H.png` | R25 最终 A / B / H 全图 | 当前 `L_Beach` 状态 |
| `42-r26-before-after-A.png` | 上 R25（天偏灰蓝）vs 下 R26（更蓝更深） | **R26 调色 v3**：天空 grade + PPV 饱和 + 镜面加深 + 光晕收敛 |
| `43-r26-final-A.png` / `44-r26-final-B.png` / `45-r26-final-H.png` | R26 最终 A / B / H 全图 | 当前 `L_Beach` 状态 |
| `46-r27-before-after-A.png` | 上 R26（倒影淡、水偏浅）vs 下 R27（倒影同 sky grade → 深蓝镜面） | **R27 倒影 grade**：水更蓝 |
| `47-r27-final-A.png` / `48-r27-final-B.png` / `49-r27-final-H.png` | R27 最终 A / B / H 全图 | 当前 `L_Beach` 状态 |
| `50-r28-before-after-A.png` | 上 R27（无风线）vs 下 R28（两条细白弧线） | **R28 风线**：天空材质 glow Custom 里加 wind |
| `51-r28-final-A.png` / `52-r28-final-B.png` / `53-r28-final-H.png` | R28 最终 A / B / H 全图 | 当前 `L_Beach` 状态 |
| `54-r29-evolution-filmstrip.png` | **R29 演进长图**：R14→R29 共 15 格（机位 A） | 一眼看到画风转向后的全部变化 |
| `55-r29-hero-A.png` / `56-r29-hero-B.png` | R29 hero 1280×720（A / B） | 当前最佳画面（= r29_hero_A/B） |
| `57-r30-day-vs-night.png` | 上 R28 白天（默认）vs 下 R30 夜/彗星（备选） | **R30 夜/彗星**：夜 HDRI + 程序化彗星；默认仍白天 |
| `58-r30-night-pitch10.png` | R30 夜 · 机位 pitch +10（主图） | 星空+银河+彗星完整 |
| `59-r30-night-pitch6.png` | R30 夜 · 机位 pitch +6 | 另一机位 |
| `60-r31-watercolor-tests.png` | R31 水色调研（负结果）：水区裁切 3 行 = R28 基线 / Scattering ×.64 / FADE0 .40 | 证明「动 Ocean 水色 / 近岸 alpha」几乎无效 |
| `61-r32-before-after-A.png` | 上 R28（LIFT .30）vs 下 R32（LIFT .45） | **R32**：新 grade 下 LIFT .45 → 中景更深蓝、云倒影带更大 |
| `62-r32-final-A.png` / `63-r32-final-B.png` / `64-r32-final-H.png` | R32 最终 A / B / H 全图 | 当前 `L_Beach` 状态（LIFT .45） |
| `65-r33-before-after-A.png` | 上 R32 vs 下 R33（波光成片 + 湿沙外缘噪声） | **R33 细节修** |
| `66-r33-final-A.png` / `67-r33-final-B.png` / `68-r33-final-H.png` | R33 最终 A / B / H 全图 | 当前 `L_Beach` 状态 |
| `69-r34-look-switch-3looks.png` | **R34 三风格对比**：day（默认蓝天）/ golden（金色黄昏）/ night（夜·彗星） | `Look-Switch.ps1 -Look day|golden|night` |
| `70-r34-look-day.png` / `71-r34-look-golden.png` / `72-r34-look-night.png` | R34 切回后的 day / golden / night 单图 | 一键切换的验证图 |
| `73-r35-fps-windows.png` | **R35 性能实测**：`-DreamFpsLog` 60 帧窗口 avg fps 曲线（day / night，1366×768） | day overall 129.7 fps / night 141.6 fps（含预热；截图处凹口）|
| `74-r36-godrays-fail.png` | R36 后处理 god rays 尝试失败（上基准 / 下 M_PP_GodRays 编译失败→默认材质） | 负结果存档；已还原 |
| `75-r37-evolution-filmstrip-2.png` | **R37 演进长图 #2**：R14→R36 共 16 格（含 R34 三风格） | 第二次阶段盘点 |
| `76-r38-dusk-A.png` / `77-r38-dusk-B.png` | R38 第四套 look「dusk 暮色」A / B 机位 | `Look-Switch.ps1 -Look dusk` |
| `78-r38-look-switch-4looks.png` | **R38 四风格 2×2**：day / golden / night / dusk | 现有 4 套 mood |
| `79-r41-dusk-v2-A.png` / `80-r41-dusk-v2-B.png` | R41 dusk 深化（暖光晕 + 风线）A / B 机位 | dusk 最新状态 |
| `81-r41-dusk-v1-vs-v2.png` | R41 前后：上 R38 原版 / 下 R41（暖光晕 + 风线） | 差 3.53 |
| `82-r42-sun-hero-A.png` / `83-r42-sun-hero-B.png` | **R42「仰望太阳」**：day pitch 18/yaw −112、pitch 24/yaw −125 | 太阳光晕 + 光芒 + 风线 + 积云；逆光 |
| `84-r42-dusk-up.png` | R42 dusk 仰望（pitch 16 / yaw −102）| 粉紫天 + 柔光 + 风线 |
| `85-r43-night-meteors-A.png` | R43 夜 + 6 条小流星（pitch 10，原机位）| vs `58` 差 9.8 |
| `86-r43-night-meteors-up.png` | R43 夜仰望（pitch 24 / yaw −100）：银河 + 大彗星 + 流星 | 最像 02 的夜空 |
| `87-r44-meteor-anim-zoom.png` | R44 流星动起来：同位置放大 3×（上 T13.2 / 下 T13.9）| 亮段沿尾滑动（很轻）|
| `88-r45-evolution-filmstrip-3.png` | **R45 演进长图 #3**：R14→R44，4×4（含四套 look / 仰望机位 / 流星）| 阶段盘点 |
| `89-r46-golden-up-A.png` / `90-r46-golden-up-B.png` | R46 golden 仰望（pitch 16/yaw −90、pitch 22/yaw −100）| 落日暖云 + 金色日光 |
| `91-r46-golden-beachside.png` | R46 golden 沙滩侧（pitch 16 / yaw 45）| 棕榈树/太阳伞/躺椅/橙色岩石 |
| `92-r46-4looks-sun-hero-2x2.png` | R46 四套 look 的仰望 2×2（day 82 / golden 89 / night 86 / dusk 84）| — |
| `93-r47-runtime-look-switch-4looks.png` | R47 运行时切 look（`-DreamLook=` 四套 2×2，vs 70/71/72/79 差 .77/.84/.45/.96）| 同一份 L_Beach |
| `95-r48-01-door-v1.png` | **R48「01 关键帧」v1**：白门 + 残垣（`-FollowCam "-8,-90" -PlayerAt "250,430"`）| 01 构图近似 |
| `96-r48-before-after-01.png` | R48 前后：上 R47 空沙滩 / 下 R48 白门 + 残垣 | — |
| `97-r49-ue59-trial-4looks.png` | R49：5.9 试跑副本的四 look（-DreamLook= day/golden/night/dusk）| 迁移验证 |
| `98-r49-54-vs-59-A.png` | R49：同机位 5.4（上）vs 5.9（下）—— mean 5.05，天空 0.91，沙偏奶黄 | 色差对比 |
| `99-r51-5.9-skylight-tint-A.png` | R51：5.9 + SkyLight light_color (165,180,255)，day A 机位 | 与 5.4 差 2.32 |
| `100-r51-54-vs-59-tinted-A.png` | R51：上 5.4 / 下 5.9-tint（mean 5.05→2.32，沙 7.43→1.82）| 色差收回 |
| `101-r51-4looks-tinted.png` | R51：tint 后的四 look（day/golden/dusk + day door）| 检查 |

## 复现 / 脚本

- 改天/光/雾/PPV/云：`scripts/ue/r15_shinkai_sky.py`（env `R15_*` 可临时调；当前默认 = 现选值）
- 拍图：`_downloads/r12_sweep.ps1 -Cam A -Times "13.2" -Tag r15m`（注意用 `r12_sweep.ps1`，不要直接 `Shot-Play -FollowCam ...` 的机位——那会得到不同构图/曝光）
- 拼图：`_downloads/r15_compose.py`
- 验证：`_downloads/verify_r15.py` → RESULT: OK
- 备份：`_downloads/r15_backup/L_Beach.umap`（R14 状态；要回退 R14 用 `git checkout` 到 `953ddb4` 即可）

## R16（镜面水调研 · 负结果）

- 用户点名喜欢 **01 / 04 的水 = 镜面反射**。R16 试了 5 种（见 `04` 图）：SSR、PlanarReflection、水材质玻璃化、SphereReflectionCapture、极端参数（rough 0 / fresnel 1.5）→ **都没有云/环境倒影**；PlanarReflection 还把云裁没了；全部回退（仓库状态仍 = R15 `917730d`）。`r12_r16_final_A1320.png` 与 R15 差 0.79（=R15 状态确认）。
- 结论与下一步：`docs/10` §21、`docs/16` §16.10 → **R17：A) HDRI/贴图天空 + 反射；B) 自建浅水镜面层（屏幕空间 SceneColor 镜像 / SceneCapture2D 镜像相机 RT）**。
- 复现脚本：`_downloads/probe_watermat_r16.py`（MIC 92 个参数表）、`_downloads/r16_refcap.py`、`_downloads/r16_compose.py`；截图 `r12_r16a..e_*`。`scripts/ue/r16_mirror.py` 已删（试验失败）。

## R17（路线 A：HDRI 天空）

- Poly Haven **CC0** `kloofendal_48d_partly_cloudy_puresky` 4K（Greg Zaal / Jarod Guest）→ `T_KloofendalSky`（**TextureCube**）、`M_Sky_ShinkaiHDRI`（Unlit/TwoSided/IsSky；WorldPosition→TextureSample×.45→Emissive）、`SkyDomeHDRI`（`SM_SkySphere` scale 10000 / 原点 / NoCollision）。
- **撤 SkyAtmosphere + ShinkaiCloud**；Sun −48.5°/yaw 35/4.0/5600K；SkyLight 1.0；PPV exposure −0.45 / WhiteTemp 6500（R15 其它 PPV 保留）；水/岸线/湿沙/角色不动。
- 结果：蓝天 + 一朵朵亮白积云（近参考 01/05）；**水倒影仍无** → R18 走 B：自建浅水镜面层。
- 复现：`scripts/ue/r17_hdri_sky.py`（env `R17_*` 可调）；`_downloads/r17_compose.py`；`_downloads/verify_r17.py` → OK；HDRI 原文件/缩略图/自写解码在 `_downloads/shinkai_hdri/`（ignored）。回退 R15：`git checkout 917730d -- DreamBeach/Content/Maps/L_Beach.umap`。

## R18（路线 B：自建浅水镜面层）

- `M_ShallowMirror`（Unlit/Translucent/TwoSided）：`V=WP−CameraPositionWS` → `R=(V.x,V.y,−V.z)` → `normalize(R+(0,0,LIFT .30))` → `TextureSample(T_KloofendalSky, R)`×MirrorGain .52 → Emissive；alpha = `bend(x)` 水侧遮罩 × MirrorAlpha .85 × 近岸渐隐（0.15→1）；小波纹扰动。
- `MirrorSheet` = BasicShapes/Plane，loc (250,−29900,−9.7)，scale (600,602,1)，NoCollision、cast_shadow False、translucency_sort_priority 10。
- 调色：contrast 1.16/1.14/1.12、sat 1.32/1.22/1.26、gain (1.02,.99,1.02)（写进 `r17_hdri_sky.py`）。
- **是假反射**：只反 HDRI 天空/云，不反人/岸/道具；云倒影位置靠 LIFT 抬高（与天空云不对应）。→ R19：调质感 / 试 SceneCapture2D 镜像相机 RT（含人/岸）。
- 复现：`scripts/ue/r18_mirror.py`（env `R18_ALPHA/GAIN/LIFT`；`R18_MIRROR=0` 删 actor）；`_downloads/r18_compose.py`；`_downloads/verify_r18.py` → OK；调色小试 `_downloads/r18_grade.py`（已并入 r17 脚本）。

## R19（镜面定型 + 调色 v2）

- LIFT 三档：0=只有地平线雾白；**.30=中部云倒影（现选）**；.45=跑远/跑偏。→ 保持 Alpha .85 / Gain .52 / Lift .30。
- 调色 v2：contrast 1.22/1.20/1.18、sat 1.42/1.32/1.36、gain 1.03/1.00/1.03（写进 r17 脚本）。
- 图 `13`（调色对比）、`14`（lift 三档）、`15–17`（最终 A/B/H）；`_downloads/r19_compose.py`；`_downloads/verify_r19.py` → OK。

## R20（金色黄昏备选 · 不改默认）

- HDRI 换 Poly Haven CC0 `kloppenheim_06_puresky`（Greg Zaal / Jarod Guest；low sun 7.7°）→ `T_KloppenheimSky`、`M_Sky_ShinkaiSunset`（gain 1.1）→ SkyDomeHDRI；倒影：`R18_SKY_TEX=/Game/Environment/Sky/T_KloppenheimSky` 跑 `r18_mirror.py`。
- Sun −14°/yaw39/10/3000K；SkyLight .55；exposure −0.35；Fog 暖 (0.80,0.62,0.52)/.003；调色 v2 保留。
- 图 `18`（日/暮对比）、`19/20`（金色 A/B）；`scripts/ue/r20_sunset_sky.py`；`_downloads/r20_compose.py`。
- **默认已回退 R19 蓝天**（`verify_r19` OK）；金色为备选（素材+脚本入库）；待用户选默认要哪个。

## R21（湿沙带倒影 · WetMirrorStrip）

- 试错：给 M_ShallowMirror 加 wet alpha + 加长 MirrorSheet → 湿沙无变化（平面 z=−9.7 比湿沙低，被沙面挡）。
- 解法：复用贴地条带 `SM_ShoreFilmStrip` → actor **`WetMirrorStrip`**（mat `M_ShallowMirror`、sort 11、NoCollision；`scripts/ue/r21_wetmirror.py`；`R21_WET=0` 删）；alpha 加 wet 遮罩 `wet=saturate((110−d)/20)·saturate((d+5)/15)`，`A·(mask·fade+wet·.55)`；MirrorSheet loc −29750/scale 605。
- 图 `21`（前后）、`22`（特写）、`23–25`（最终 A/B/H）；`_downloads/r21_compose.py`；`_downloads/verify_r21.py` → OK（76 actors）。

## R22（光感 pass：太阳光晕 + Bloom/Flare）

- `M_Sky_ShinkaiHDRI` 加 Custom glow：`S`=世界 yaw −123° / elev 10°；`pow(dot(d,S),250)*5 + pow(...,16)*.8` 暖白 → Add Emissive；PPV bloom 1.5 / thr .5 / flare 1.2。
- 是假光晕（非丁达尔/不参与倒影）；r22a 偏出画 → r22b（yaw −123 / elev 10 / I1 5 P1 250 / I2 .8 P2 16）选。
- 图 `26`（前后）、`27–29`（A/B/H）；`scripts/ue/r22_sunglow.py`；`_downloads/r22_compose.py`；`_downloads/verify_r22.py` → OK。

## R23（倒影波纹 Time 动画）

- `M_ShallowMirror` 反射 Custom 加 `T`（`MaterialExpressionTime`）：`r=normalize(r+float3(.028*sin(WP.y*.06+WP.x*.02+T*1.1), .028*sin(WP.x*.05+T*1.5),0))`；幅度 .025→.028；env `R18_RIPPLE/TSPD1/TSPD2`。
- 同机位 T13.2→14.0 水区 diff 27.9（天空 .6/沙 .7）；GIF `30`（8 帧）、4 帧 `31`、全图 `32`；`_downloads/r23_compose.py`；`_downloads/verify_r23.py` → OK。

## R24（波光 sparkle）

- `M_ShallowMirror` 加 `SPARK_CODE`：世界格 .09×.13 hash 亮点（thr .96）+ `pow(tw,6)` 闪烁（T·2.2）+ 近景；`g*3.2` 暖白 → Add Emissive；env `R18_SPK*`。
- r24a 偏多 → **r24b 选**；图 `33` 前后、`34` 特写、`35–37` 全图；`_downloads/r24_compose.py`；`_downloads/verify_r24.py` → OK（23 表达式）。

## R25（太阳光芒 rays）

- `r22_sunglow.py` glow Custom 加 rays：`ang=atan2(dot(d,up2),dot(d,rt))` 绕太阳极角；`rays=pow(c,6)*pow(saturate(.5+.5cos(ang*9+.7)),6)*.6`；env `R22_RAYS_N/I/P`。
- 图 `38`（前后）、`39–41`（A/B/H）；`_downloads/r25_compose.py`；`_downloads/verify_r25.py` → OK（`M_Sky_ShinkaiHDRI` 10 表达式）。

## R26（更蓝更深 · 调色 v3）

- 天空材质加 sky grade（SAT 1.5 / GAMMA 1.18）；glow I1 4.0 / I2 .65 / rays .5；PPV contrast 1.24 / sat 1.60/1.46/1.52；MirrorGain .65 / Alpha .90。
- 图 `42`（前后）、`43–45`（A/B/H）；`_downloads/r26_compose.py`；`_downloads/verify_r26.py` → OK（`M_Sky_ShinkaiHDRI` 11 表达式）。

## R27（倒影也做 sky grade · 水更蓝）

- `r18_mirror.py` 在 `[ts×Gain]` 后加 mirror grade Custom：`lerp(lum,c,MSAT)` → `pow(c,MGAM)`，默认 MSAT 1.5 / MGAM 1.18（env `R18_MSAT/MGAM`）。
- 图 `46`（前后）、`47–49`（A/B/H）；`_downloads/r27_compose.py`；`_downloads/verify_r27.py` → OK（`M_ShallowMirror` 26 表达式）。

## R28（风线）

- `r22_sunglow.py` glow Custom 加 wind：两条世界方向曲线（f1/f2），`w=exp(−(f/width)²)`，`wind=(w1+.7w2)·smoothstep(.02,.12,d.z)·0.45` → `g+=wind`；env `R22_WIND/WIND_I`。
- 图 `50`（前后）、`51–53`（A/B/H）；`_downloads/r28_compose.py`；`_downloads/verify_r28.py` → OK（`M_Sky_ShinkaiHDRI` 12 表达式）。

## R29（阶段盘点）

- 没有改画面：`_downloads/r29_compose.py` 拼了演进长图 `54`（R14→R29 15 格）与 hero `55/56`（1280×720 A/B；Shot-Play `-ResX 1920` 实际出 1280×720）。
- 盘点/差距审计/需要用户做的事/下一阶段路线 → `docs/16` §16.23。

## R30（夜 / 彗星 · 备选）

- HDRI `rogland_clear_night`（CC0）→ `T_RoglandNightSky`；`M_Sky_ShinkaiNight`（`scripts/ue/r30_night_sky.py`）：z≥.02、grade+tint、低空 mask→深蓝、程序化彗星；Sun −40/35/.2/7200K、SkyLight .45、exposure −1.5、flare .4、dome yaw −144；镜面采夜 HDRI。
- 图 `57`（昼 vs 夜）、`58`（pitch10）、`59`（pitch6）；`_downloads/r30_compose.py`。**默认不改**（回退后 `verify_r28` OK）。

## R31（水色调研 · 负结果）

- Scattering ×.64 → 水区 diff 1.42；FADE0 .15→.40 → 近岸 diff 2.38：都几乎没变（镜面层 alpha .90 盖住 Ocean；近岸亮青来自 ShoreFilm）。
- 已还原；`verify_r31` OK。图 `60`（`_downloads/r31_compose.py`）；结论 → `docs/10` §35 / `docs/11` §2.32。

## R32（LIFT .45 复测 + 近岸亮带成因）

- 近岸亮带：AQUA/FADE0 都无效 → 是低空镜面反射；新 grade 下 **LIFT .45**：mid 57/157/206 → 44/151/206，云倒影带更大 → `MirrorLift` 默认 .30→.45。
- 图 `61`（前后）、`62–64`（A/B/H）；`_downloads/r32_compose.py`；`verify_r31` 读回 lift .45 OK。

## R33（细节修：波光成片 + 湿沙外缘噪声）

- `SPARK_CODE` 低频 patch（成片闪）；`ALPHA_CODE` wet 外缘 wob ±13cm；与 R32 差 mean 0.95。
- 图 `65`（前后）、`66–68`（A/B/H）；`_downloads/r33_compose.py`。

## R34（三风格一键切换）

- `scripts/Look-Switch.ps1 -Look day|golden|night [-Shot]`：一条命令切换 3 个 mood（天空材质 + 倒影 + PPV + 雾 + dome yaw 全复原）。
- 实测：day vs R33 差 0.81、golden vs R20 差 3.36、night vs R30 差 0.42；回 day 后 `verify_r31` OK。
- 图 `69`（三风格对比）、`70–72`；`_downloads/r34_compose.py`；`docs/10` §38、`docs/11` §2.35。

## R35（性能实测：`-DreamFpsLog`）

- C++ `DreamBeachGameMode::Tick()` + `-DreamFpsLog`（3s 预热，60 帧窗口 avg / slowest / overall）；`Shot-Play.ps1 -FpsLog`。
- 1366×768：day 129.7 fps / golden 126.1 / night 141.6；`-ResX 1920` 仍 1280×720（≈131 fps）。
- 图 `73`（`_downloads/r35_chart.py`）；日志 `_downloads/r35_fps_*.log`（不入库）；`docs/10` §39、`docs/11` §2.36。

## R36（负结果：后处理 god rays + 1920 尝试）

- PPV `weighted_blendables` 可加 post material，但 `SceneTexture(PPI0)` 采样全黑 / Custom 版编译失败 → 删材质清空。
- 1920：-ResX 1920→1280×720；r.SetRes 无效；-RenderOffscreen→888×500；桌面 1463×914。
- 图 `74`；`docs/10` §40、`docs/11` §2.37。

## R37（阶段盘点 #2 · 不改画面）

- 演进长图 `75`（R14→R36 16 格）+ 状态/差距/待用户定的 3 件事 → `docs/16` §16.31。
- `_downloads/r37_compose.py`；当前默认 = `70-r34-look-day.png`（= R33 最终，R36 后未变）。

## R38（第四套 look：dusk 暮色）

- HDRI `qwantani_dusk_2_puresky`（CC0）+ 新材质 `M_Sky_ShinkaiDusk`；`Look-Switch.ps1` 支持 `-Look dusk`。
- r38a→r38b（选，偏蓝紫）；图 `76`（A）、`77`（B）、`78`（4 风格 2×2）；`_downloads/r38_compose.py`；`docs/10` §41、`docs/11` §2.38。

## R41（暮色深化：dusk 加暖光晕 + 风线）

- `r38_dusk_sky.py` grade Custom 加 WP 输入：glow `pow(cd,250)*2.0+pow(cd,16)*0.5`（S=yaw−89/elev12，暖白 g,.84g,.62g）；wind 同 day 公式 × .35。
- R41 vs R38 差 3.53；图 `79`（A）、`80`（B）、`81`（前后）；`docs/10` §43、`docs/11` §2.40。

## R42（新机位「仰望太阳」）

- 不改参数，只抬镜头：day `18,-112` / `24,-125`；dusk `16,-102`。图 `82–84`；`docs/10` §44、`docs/11` §2.41。

## R43（夜/彗星深化：流星群）

- `r30_night_sky.py` 加 6 条短尾小流星（dot+exp）；env `R30_METEORS`/`R30_METEOR_I`；坑：第一版 atan2+pow → 灰色竖带。
- 图 `85`（pitch 10）、`86`（pitch 24 / yaw −100）；`docs/10` §45、`docs/11` §2.42。

## R44（流星动起来 · Time）

- comet Custom 加 `T`：`uh=frac(T*(.45+.11i)+.37i)*.035`、`mseg=exp(-(mu-uh)^2/.0004)`、`mta*=(0.22+1.15*mseg)`；env `R30_METEOR_ANIM`/`R30_METEOR_SPD`。
- 效果很轻；图 `87`（zoom）；`docs/10` §46、`docs/11` §2.43。

## R45（阶段盘点 #3 · 演进长图 #3）

- `88-r45-evolution-filmstrip-3.png`（R14→R44）；`_downloads/r45_compose.py`；`docs/16` §16.39。

## R46（golden 仰望 + 沙滩侧）

- golden `16,-90` → `89`；`22,-100` → `90`；`16,45` → `91`（沙滩道具）；`92` = 四 look 仰望 2×2。`docs/10` §47、`docs/11` §2.44。

## R47（运行时切 look：`-DreamLook=` + 1–4 键）

- 镜面变体 `M_ShallowMirror_Golden/Night/Dusk` + C++ `ApplyLook`；`-DreamLook=` 四套对齐（图 `93`）；按键待实机确认。
- `docs/10` §48、`docs/11` §2.45、`docs/16` §16.41。

## R48（「01 关键帧」v1：白门 + 残垣）

- `scripts/ue/r48_door.py`：28 个 Cube + 6 个 Unlit 纯色材质；门 (10,30) 底 z=−9.7；残垣 11 + 石 1。
- 图 `95`（v1）、`96`（前后）；机位 `-FollowCam "-8,-90" -PlayerAt "250,430"`；`docs/10` §49、`docs/11` §2.46。
- 注意：A 机位（−16,−90 / 250,480）也会看到门 → 旧图 66–70 不再是当前画面。

## R49（主线迁移到 UE 5.9）

- 5.9 试跑（副本）+ 主线切换：构建 165.7s OK；`verify_r31`/`verify_looks` OK；104 actors；0 Failed compile；保存→重开 OK；`-DreamLook=` 四 look 出图。
- 图 `97`（5.9 四 look 2×2）、`98`（5.4 vs 5.9 同机位，mean 5.05）。`docs/10` §50、`docs/11` §2.47、`docs/16` §16.43。

## R51（5.9 色差收回：SkyLight light_color 165,180,255）

- 试验 200→5.05 / 120→6.33 / 160→2.60 / **165→2.32** / 170→2.46；沙 7.43→1.82；门机位 95 → 2.31。写进 r17/r20/r30/r38。
- 图 `99`（day A）、`100`（5.4 vs 5.9-tint）、`101`（四 look）；`docs/10` §52、`docs/11` §2.49。

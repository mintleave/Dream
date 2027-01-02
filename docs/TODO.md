# TODO · 待办与已知问题

> 按优先级排列。完成一项就划掉，别让它躺在脑子里。

---

## 🔴 高优先级（影响观感或阻塞后续）

### ★ 长期主线（2026-12-26 起）：画风转向 新海诚三部曲（《你的名字。》《天气之子》《铃芽之旅》）

**用户 12-26 23:31**：「之后的画风要往这三部动漫的画风偏，目标是一比一复刻…这可能会很难，我们慢慢来，需要我做什么吗?」→ **方向已确认，长期目标**（目标轮 1/256）。详见 [docs/16](16-画风转向-新海诚三部曲.md)。
- **定位**：先做「**关键帧 1:1**」（选 5–10 张标志性镜头逐张逼近），不是全片复刻；**同风格、同光色/构图语言的原创画面**（自己的角色/场景；电影截图只本地参考 `art-reference/shinkai/`，不入库/不进游戏；不复用电影画面/音乐/Logo）。
- **现状审计（`_downloads/probe_scene_look.py`，2026-12-26）**：`L_Beach` 74 actors；Sun pitch −14/yaw 95/4.1/暖白；SkyLight 1.5 冷；Fog .005 粉紫 (.70,.50,.64)；GlobalPPL：Bloom .8/thr .1、**contrast .96（降对比）**、sat (1.04,.98,1.10)、gain (1.03,.95,1.13)、WhiteTemp 5800、DOF 5.6@550、vignette .3；**没有 VolumetricCloud、没有 grain / lens flare / 色差** → 天空是空渐变。
- **差距排序**：① 天空/云（最大）② 光（低角度逆光/冷暖/光束）③ 后期质感（溢光/眩光/色差/颗粒）④ 色彩（蓝紫阴影+橙粉高光）⑤ 环境密度 ⑥ 水（天光倒影/波光） ⑦ 角色 ⑧ 镜头演出。
- **路线**：**R15 先做「黄昏 + 大积云 + 海」基准帧 A/B**（VolumetricCloud/云层 + 低角度暖阳 + 逆光 + 后期）→ A 天空与光 → B 后期/调色 → C 海/水 → D 环境 → E 角色 → F 镜头演出（`docs/16` §16.4）。
- **等用户**：① 参考帧 5–10 张（放 `art-reference/shinkai/`，本地 gitignore）② 第一张要复刻的镜头（建议黄昏+大积云+海）③ 确认 1:1 边界＝同风格原创 ④ 优先级排序 ⑤ 角色/场景是否换 ⑥ 工具预算（先免费/自带）。
- **可用资料**：`art-reference/shinkai/README.md`（放参考帧的说明）；`_downloads/probe_scene_look.py`（可复跑审计）。
- **参考帧已到（12-26 23:56）**：`art-reference/shinkai/01–06 + notes.md`。用户原话：「**这种蓝色的清新感**，具体的事物以后再说」「**01和04的这种水我很喜欢**」→ 方向 = **清新蓝配色 + 镜面反射水**；门/电车/站台/天台等**先不做**。
- **R15（2026-12-27 凌晨，第一版原型已完成）**：切晴日蓝 —— Sun −25°/5.5/5600K、Rayleigh .045/Mie .0025、Fog .0025 淡蓝、PPV contrast 1.10 / sat 1.22 / bloom 1.0 / flare .3 / 色差 .3 / grain .06；新增 `ShinkaiCloud`（VolumetricCloud，层 2.5–7.5km）+ `MI_ShinkaiCloud`（父 `m_SimpleVolumetricCloud`：Extinction .30 / WeatherUVScale .0005 / BaseNoise .05）。**坑**：Volumetrics 插件云材质不渲染（已撤插件）；WeatherUVScale 别乱动；验收用 `r12_sweep.ps1`（直接 Shot-Play -FollowCam 机位/曝光不同）。图 `docs/reports/shinkai/01–03`；`verify_r15.py` → OK；`docs/10` §20、`docs/11` §2.17、`docs/16` §16.8–16.9。
- **R15 不足 / R16 下一步**：云还是软/灰大片，不够「亮白蓬松积云」（01/05）→ 试 2D 云穹顶 / HDRI / 云参数；**镜面反射水未做**（用户点名 01/04）→ 降 Water Roughness / SSR / PlanarReflection / 湿沙倒影 = **R16 主目标**；之后 金色逆光/光束/光晕（03/04）、暮色/夜/彗星（02/06）。
- **R16（2026-12-27 凌晨，镜面水调研 · 负结果）**：5 种办法都没拿到天空/云倒影 —— ① SSR(`ReflectionMethod=2`)：水区差 8.9 只蓝一点；② PlanarReflection：水不镜面且云被裁没；③ 水材质玻璃化（rough .012/spec 1/fresnel 1）：没差；④ SphereReflectionCapture：没差；⑤ 极端 rough 0/fresnel 1.5：仍无云倒影。→ 本项目 ReflectionMethod=None+GI None 时 SingleLayerWater 只有低清天光色。**全部回退**（状态=R15）；图 `docs/reports/shinkai/04`；`docs/10` §21、`docs/11` §2.18、`docs/16` §16.10。
- **R17 路线**：A) **HDRI/贴图天空 + SkyLight 反射**（同时解决云型）；B) **自建浅水镜面层**（屏幕空间 SceneColor 镜像 / SceneCapture2D 镜像相机 RT）；C) 湿沙镜面；D) 换水材质（暂不）。另：亮白积云、金色逆光/光晕、暮色/夜/彗星。
- **R17（2026-12-27 凌晨，已完成 · 路线 A）**：换 **HDRI 天空**（Poly Haven **CC0** `kloofendal_48d_partly_cloudy_puresky` 4K）→ 蓝天 + **一朵朵亮白积云**（云型大进步，近参考 01/05）。`T_KloofendalSky`（**TextureCube**）、`M_Sky_ShinkaiHDRI`（Unlit/TwoSided/IsSky；WorldPosition 当方向采样 ×.45 → Emissive）、`SkyDomeHDRI`（`/Engine/EngineSky/SM_SkySphere` scale 10000 + 原点 + NoCollision）；**撤 SkyAtmosphere + ShinkaiCloud**；Sun **−48.5°/yaw 35/4.0/5600K**；SkyLight 1.0；PPV **exposure −0.45 / WhiteTemp 6500**；水/岸线/湿沙/角色不动。坑：.hdr=TextureCube 要方向采样、IsSky 穹顶要 SM_SkySphere+scale10000、有碰撞会顶飞玩家、SkyAtmosphere 会盖穹顶、Sun 对齐 HDRI 太阳。图 `docs/reports/shinkai/05–07`；`verify_r17.py` → OK；`docs/10` §22、`docs/11` §2.19、`docs/16` §16.11；`docs/03` 记 CC0 credit。
- **R17 不足 / R18 下一步**：**水倒影仍无**（HDRI 天上加 SphereReflectionCapture / 拉满 Fresnel 都没云倒影）→ **R18 走 B：自建浅水镜面层**（屏幕空间 SceneColor 镜像 / SceneCapture2D 镜像相机 RT；浅水带/湿沙）；画面还偏白淡 → 调色（对比/饱和/蓝调+曝光分层）；HDRI 云静态；金色逆光/光晕、暮色/夜/彗星未做。
- **R18（2026-12-27 凌晨，已完成 · 路线 B）**：自建「浅水镜面层」→ **天空/云的倒影进水里**。`M_ShallowMirror`（Unlit/Translucent/TwoSided）：`V=WP−CameraPos` → `R=(V.x,V.y,−V.z)` → `+LIFT .30` → 采样 `T_KloofendalSky` × MirrorGain .52 → Emissive；alpha = `bend(x)` 水侧遮罩 × MirrorAlpha .85 × 近岸渐隐（0.15→1）+ 小波纹扰动；`MirrorSheet`=Plane loc (250,−29900,−9.7)、scale (600,602,1)、NoCollision、sort priority 10。调色：contrast 1.16 / sat 1.32 / gain (1.02,.99,1.02)。图 `docs/reports/shinkai/08–12`；`verify_r18.py` → OK；`docs/10` §23、`docs/11` §2.20、`docs/16` §16.12。
- **R18 不足 / R19 下一步**：是**假反射**（只反 HDRI 天空/云，不反人/岸/道具）；倒影偏白雾云絮、近岸略白、不到 01 的清晰镜面 → 调 alpha/lift/波纹，或试 SceneCapture2D 镜像相机 RT（倒影含人/岸）；未测性能；调色刚起步；金色逆光/光晕、暮色/夜/彗星未做。
- **R19（2026-12-27 凌晨，已完成 · 镜面定型 + 调色 v2）**：LIFT 三档：0=只有地平线雾白（看不到云）、**.30=中部有云倒影（现选）**、.45=跑远/跑偏。调色 v2：contrast 1.22/1.20/1.18、sat 1.42/1.32/1.36、gain 1.03/1.00/1.03 → 更深天/更鲜海/更亮云（写进 r17 脚本）。图 `docs/reports/shinkai/13–17`；`verify_r19.py` → OK；`docs/10` §24、`docs/11` §2.21、`docs/16` §16.13。
- **R20 候选**：金色逆光/光束/光晕（03/04）；镜像相机 RT 让倒影含人/岸（从水下看世界的背面剔除/clip plane 要处理）；湿沙倒影（alpha 遮罩放宽到 d 0..80）；Time 波纹动画；performance 测帧率；暮色/夜/彗星。
- **R20（2026-12-27 凌晨，金色黄昏备选 · 不改默认）**：HDRI 换 Poly Haven **CC0** `kloppenheim_06_puresky`（低太阳 7.7°）→ `T_KloppenheimSky` + `M_Sky_ShinkaiSunset`（gain 1.1）→ SkyDomeHDRI；倒影换采新天空（`R18_SKY_TEX`）；Sun −14°/yaw39/10/3000K、SkyLight .55、exposure −0.35、Fog 暖 (.80,.62,.52)/.003、调色 v2；迭代 r20a（沙发紫）→ r20b（沙粉）→ r20c（天金/沙暖金，选）。**默认回退 R19 蓝天**（`verify_r19` OK）。图 `docs/reports/shinkai/18–20`；`docs/10` §25、`docs/11` §2.22、`docs/16` §16.14；脚本 `r20_sunset_sky.py`。
- **待用户选**：默认蓝天（现选）/ 金色黄昏 / 两个都要（做白天/黄昏切换）。若选金色：跑 `r20_sunset_sky.py` → `R18_SKY_TEX=…T_KloppenheimSky` 跑 `r18_mirror.py` 并提交 map。其余仍待：光束/丁达尔/光晕、镜像相机 RT（含人/岸）、湿沙倒影、Time 波纹、性能、暮色/夜/彗星。
- **R21（2026-12-27 凌晨，已完成 · 湿沙带倒影）**：试错：直接给 alpha 加 wet 遮罩+加长 MirrorSheet → 湿沙无变化（平面 z=−9.7 比湿沙低 → 被沙挡住）。解：复用贴地条带 `SM_ShoreFilmStrip` → 新 actor **`WetMirrorStrip`**（mat M_ShallowMirror、sort 11、NoCollision、`scripts/ue/r21_wetmirror.py`）；alpha 加 `wet=saturate((110−d)/20)·saturate((d+5)/15)`，`A·(mask·fade+wet·.55)`。→ 湿沙出现反天空/云镜面光（04 湿地面）。图 `docs/reports/shinkai/21–25`；`verify_r21` → OK；`docs/10` §26、`docs/11` §2.23、`docs/16` §16.15。
- **R22 候选**：光束/丁达尔/光晕；镜像相机 RT（含人/岸）；湿沙条带边缘修（略硬/白纹）；Time 波纹动画；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。
- **R22（2026-12-27 凌晨，已完成 · 光感 pass）**：`M_Sky_ShinkaiHDRI` 加 Custom 太阳光晕（世界 yaw −123°/elev 10°；`pow(dot(d,S),250)*5 + pow(...,16)*.8`，暖白 → Add Emissive）；PPV bloom 1.0→1.5、thr .6→.5、flare .3→1.2；r22a 偏出画 → r22b 入画（选）。假光晕（非丁达尔、不参与倒影）。图 `docs/reports/shinkai/26–29`；`verify_r22` → OK；`docs/10` §27、`docs/11` §2.24、`docs/16` §16.16。
- **R23 候选**：真·光束/丁达尔；镜像相机 RT（含人/岸）；湿沙边缘修；Time 波纹动画；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。
- **R23（2026-12-27 凌晨，已完成 · 倒影 Time 动画）**：`r18_mirror.py` 反射 Custom 加 `T`（`MaterialExpressionTime`）：`r=normalize(r+float3(.028*sin(WP.y*.06+WP.x*.02+T*1.1), .028*sin(WP.x*.05+T*1.5),0))`；幅度 .025→.028；env `R18_RIPPLE/TSPD1/TSPD2`。同机位 T13.2→14.0 水区 diff 27.9（天空 .6/沙 .7）；8 帧 GIF `docs/reports/shinkai/30`（140ms/帧，裁 y180–470）+ 4 帧图 `31` + 全图 `32`；`verify_r23` → OK；`docs/10` §28、`docs/11` §2.25、`docs/16` §16.17。
- **R24 候选**：真·光束/丁达尔；镜像相机 RT（含人/岸）；湿沙边缘修；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星；波光 sparkle。
- **R24（2026-12-27 凌晨，已完成 · 波光 sparkle）**：`M_ShallowMirror` 加 `SPARK_CODE`（WP,T）：世界格 .09×.13 hash 亮点（thr .96）+ `pow(tw,6)` 闪烁（T·2.2）+ 近景 y>−900；`g*3.2` 暖白 → Add Emissive；env `R18_SPKX/SPKY/SPKTHR/SPKI/SPKSPD`。r24a 偏多 → r24b（.09/.13/.96/3.2）选。图 `docs/reports/shinkai/33–37`；`verify_r24` → OK（23 表达式）；`docs/10` §29、`docs/11` §2.26、`docs/16` §16.16。
- **R25 候选**：真·光束/丁达尔；镜像相机 RT（含人/岸）；湿沙边缘修；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星；sparkle 按太阳/菲涅尔调制。
- **R25（2026-12-27 凌晨，已完成 · 太阳光芒）**：`r22_sunglow.py` glow Custom 加 rays（绕太阳极角 `ang=atan2(...)`；`rays=pow(c,6)·pow(saturate(.5+.5cos(ang*9+.7)),6)·.6`；env `R22_RAYS_N/I/P`）→ 太阳周围 9 条放射光芒；A/B 都明显。图 `docs/reports/shinkai/38–41`；`verify_r25` → OK（`M_Sky_ShinkaiHDRI` 10 表达式）；`docs/10` §30、`docs/11` §2.27、`docs/16` §16.19。仍是假 2D 图案。
- **R26 候选**：真·光束/丁达尔；湿沙条带边缘修；sparkle 按太阳/菲涅尔调制；测帧率；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星；镜像相机 RT（含人/岸）。
- **R26（2026-12-27 凌晨，已完成 · 更蓝更深 调色 v3）**：对照参考 01 → 天空材质加 sky grade（SAT 1.5 / GAMMA 1.18）、光晕收敛（I1 4.0 / I2 .65 / rays .5）、PPV contrast 1.24 / sat 1.60/1.46/1.52、镜面 Gain .65 / Alpha .90；迭代 r26a→b→c→d/final；skyR 136/155/182→112/149/187；远水 53/156/198→44/167/212；与 R25 差 mean 12.2；图 `docs/reports/shinkai/42–45`；`verify_r26` → OK（`M_Sky_ShinkaiHDRI` 11 表达式）；`docs/10` §31、`docs/11` §2.28、`docs/16` §16.20。仍离 01 深天蓝有距离、沙更粉白。
- **R27 候选**：湿沙条带边缘修；sparkle 按太阳/菲涅尔调制；测帧率；真·光束/丁达尔；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星；镜像相机 RT（含人/岸）。
- **R27（2026-12-27 凌晨，已完成 · 倒影 sky grade）**：R26 天空加了 grade 但倒影采未调色 cube → 倒影淡、水浅；`r18_mirror.py` 在 `[ts×Gain]` 后加 mirror grade Custom（`lerp(lum,c,MSAT)` → `pow(c,MGAM)`；默认 **MSAT 1.5 / MGAM 1.18**，env `R18_MSAT/MGAM`）。→ waterMid 106/174/203 → **80/170/209**（参考 01 约 91/149/204）；远水 31/164/215；与 R26 差 mean 3.41。r27b（1.65/1.22）略深未选。图 `docs/reports/shinkai/46–49`；`verify_r27` → OK（26 表达式）；`docs/10` §32、`docs/11` §2.29、`docs/16` §16.21。
- **R28 候选**：湿沙条带边缘修；sparkle 按太阳/菲涅尔调制；测帧率；动 Ocean 水色（Scattering/Absorption）让近岸浅水也更深蓝；真·光束/丁达尔；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。
- **R28（2026-12-27 凌晨，已完成 · 风线）**：`r22_sunglow.py` glow Custom 加 wind：两条世界方向曲线 `f1=d.z−(0.125+0.055sin(4.5dx+.6)+0.025sin(7(dx+dy)))`、`f2=d.z−(0.070+0.035sin(3dx+2.1)+0.02sin(6dy+1))`；宽度 .0045/.0035；`wind=(w1+.7w2)·smoothstep(.02,.12,d.z)·0.45` → `g+=wind`；env `R22_WIND/WIND_I`。迭代 r28a（画顶裁掉）→ r28b（太粗）→ **r28c/final（细线选）**。图 `docs/reports/shinkai/50–53`；`verify_r28` → OK（`M_Sky_ShinkaiHDRI` 12 表达式）；`docs/10` §33、`docs/11` §2.30、`docs/16` §16.22。2D 图案：只在天上、不映水里、不随云遮挡、静止。
- **R29 候选**：湿沙条带边缘修；sparkle 按太阳/菲涅尔调制；测帧率；动 Ocean 水色（Scattering/Absorption）；真·光束/丁达尔；等用户选默认（蓝天/金色/切换）；暮色/夜/彗星。
- **R29（2026-12-27 凌晨，已完成 · 阶段盘点）**：不调画面，做盘点：演进长图 `docs/reports/shinkai/54-r29-evolution-filmstrip.png`（R14→R29 共 15 格）+ hero 1280×720 A/B（`55/56`，Shot-Play `-ResX 1920 -ResY 1080` 实际输出 1280×720）；`docs/16` §16.23 = 14 轮做了什么 / 差距审计（天空 112/149/187 vs 参考 83/169/231；水 80/170/209 vs 91/149/204；缺真反射/物件/手绘感）/ **需要用户做的 6 件事** / 下一阶段路线 A–E。
- **R30 候选**：等用户选（蓝天/金色/切换 + 指一个 1:1 镜头 + 是否允许动水色）；不动则做夜/彗星（02）或 Ocean 水色 A/B 或湿沙边缘/sparkle 调制。
- **R30（2026-12-27 凌晨，已完成 · 夜/彗星备选）**：HDRI Poly Haven **CC0** `rogland_clear_night`（Greg Zaal）→ `T_RoglandNightSky`；新材质 `M_Sky_ShinkaiNight`：z≥.02 采样、grade+tint 偏蓝、**低空 mask(.10→.42)→深蓝**（盖 HDRI 岩石剪影）、**程序化彗星**（头 yaw−118/elev16→尾 yaw−55/elev34，紫→蓝长尾）；Sun −40/35/.2/7200K、SkyLight .45、exposure −1.5、flare .4、dome yaw −144；镜面采夜 HDRI；夜机位 pitch +10。迭代 r30a→f（坑：z 钳 0.35→星星竖纹；不钳→岩石剪影）。**默认不改**（已回退，`verify_r28` OK）；素材/脚本入库当备选。图 `docs/reports/shinkai/57`（昼 vs 夜）、`58`（pitch 10）、`59`（pitch 6）；`docs/10` §34、`docs/11` §2.31、`docs/16` §16.24、`docs/03` CC0 credit。
- **R31 候选**：等用户选（蓝天/金色/夜/切换）；Ocean 水色 A/B（近岸浅水更深蓝）；真·光束/丁达尔；湿沙边缘/sparkle 调制；暮色 06；测帧率。
- **R31（2026-12-27 凌晨，已完成 · 水色调研 负结果）**：试「动 Ocean 水色」（Scattering ×.64：.007/.012/.020 → 水区 diff 1.42）与「抬近岸 mirror alpha 底」FADE0 .15→.40（近岸 diff 2.38）→ **都几乎没变化**。原因：镜面层 Alpha .90 盖住 Ocean（只透 ~10%）；近岸亮青来自 `M_ShoreFilm`（AQUA 水膜）+ 浅水。→ 要改深浅蓝得动 mirror grade/gain/alpha / ShoreFilm AQUA / 湿沙底色。已全部还原（`verify_r31` OK：Scattering (.011,.019,.030,.5)/Absorption (10,150,350,8) 读回；`verify_r28` OK）；`r18_mirror.py` 新增 env `R18_FADE0`（默认 .15）。图 `docs/reports/shinkai/60`；`docs/10` §35、`docs/11` §2.32、`docs/16` §16.25。顺带把 docs/10 §29–§34 顺序理回。
- **R32 候选**：等用户选（蓝天/金色/夜/切换）；`M_ShoreFilm` AQUA 色 / 湿沙底色（若想让浅水更深蓝）；真·光束/丁达尔；湿沙边缘/sparkle 调制；暮色 06；测帧率。
- **R32（2026-12-27 凌晨，已完成 · LIFT .45 复测 + 亮带成因）**：近岸亮带普查：AQUA (0.10,0.20,0.40) diff 1.03；FADE0 .05 → 1.30；FADE0 .90 → 只 y370–400 变、亮带 y330–360 不动 → **亮带 = 镜面层反射低空亮天**（更正 R31 猜测）。新 grade 下复测 **LIFT .45**：水 mid 57/157/206 → **44/151/206**，云倒影带更大 → **`MirrorLift` 默认 .30→.45**（图片 61 前后、62–64 A/B/H；`verify_r31` 读回 lift .45 OK；与 R28 差 mean 4.46 / 水区 13.7）。`docs/10` §36、`docs/11` §2.33、`docs/16` §16.26。
- **R33 候选**：等用户选（蓝天/金色/夜/切换）；真·光束/丁达尔；湿沙边缘/sparkle 调制；暮色 06；测帧率。
- **R33（2026-12-27 凌晨，已完成 · 细节修）**：`SPARK_CODE` 加低频 patch（成片闪）；`ALPHA_CODE` wet 外缘加 wob（±13cm，弧/不规则）。与 R32 差 mean 0.95（水 1.65 / 湿沙 1.43）；`verify_r31` OK。图 `docs/reports/shinkai/65–68`；`docs/10` §37、`docs/11` §2.34、`docs/16` §16.27。
- **R34 候选**：等用户选（蓝天/金色/夜/切换）；真·光束/丁达尔；暮色 06；测帧率；mood 切换脚本。
- **R34（2026-12-27 凌晨，已完成 · 三风格一键切换）**：`scripts/Look-Switch.ps1 -Look day|golden|night [-Shot]` + `scripts/ue/r34_look_extras.py`（PPV bloom/thr/flare、day 雾、dome yaw）。day = r17→r22→extras→r18（LIFT .45）；golden = r20→extras→r18（T_KloppenheimSky / gain .52 / alpha .85 / lift .30 / MSAT·MGAM 1.0 / bloom 1.0 / thr .6 / flare .3）；night = r30→extras→r18（T_RoglandNightSky / lift .30）。实测：day vs R33 差 .81、golden vs R20 差 3.36、night vs R30 差 .42；回 day 后 `verify_r31` OK。图 `docs/reports/shinkai/69`（三风格）、`70–72`；`docs/10` §38、`docs/11` §2.35、`docs/16` §16.28。
- **R35 候选**：等用户选（或直接用 `Look-Switch.ps1` 试三风格）；真·光束/丁达尔；暮色 06；测帧率；UI/按键切换。
- **R35（2026-12-27 凌晨，已完成 · 性能实测）**：`DreamBeachGameMode` 加 `Tick()` + `-DreamFpsLog`（默认关；跳过 3s 预热；每 60 帧打 `[DreamFps]` 窗口 avg / slowest / overall）；`Shot-Play.ps1 -FpsLog`；**坑**：GameMode 默认不 Tick → `PrimaryActorTick.bCanEverTick = true`。实测（1366×768）：**day 129.7 fps**（中位窗口 132、稳态 ~141、除截图最慢帧 66.3 fps）、**golden 126.1**、**night 141.6**（稳态 151）；`-ResX 1920 -ResY 1080` 仍出 1280×720（≈131）→ 1920 不生效。图 `docs/reports/shinkai/73`；`docs/10` §39、`docs/11` §2.36、`docs/16` §16.29。
- **R36 候选**：等用户选（用 `Look-Switch.ps1` 试三风格）；真·光束/丁达尔；暮色 06；UI/按键切换；1920 分辨率另想办法（-game 窗口被限）。
- **R36（2026-12-27 凌晨，已完成 · 负结果）**：① 后处理 god rays：探到 PPV `weighted_blendables` + `MD_POST_PROCESS` + `PPI_POST_PROCESS_INPUT0` 可用；建 `M_PP_GodRays`（24× `SceneTextureLookup`）→ **编译失败**（PCD3D_SM6 → Default Material → 画面糊）；最简 `return SC;` 也失败；`M_PP_Test`（无 Custom）能编译但**全黑**（UV 不对）。② 1920：`-ResX 1920`→1280×720、`r.SetRes` 无效、`-RenderOffscreen`→888×500、桌面 1463×914 → 本机最大 1366×768。**已清理**（删 2 材质、清空 blendables；`r36_clean` vs `r34_day` 差 .82；`verify_r31` OK）。图 `docs/reports/shinkai/74`；`docs/10` §40、`docs/11` §2.37、`docs/16` §16.30。
- **R37 候选**：等用户选（用 `Look-Switch.ps1` 试三风格）；暮色 06；UI/按键切换；god rays 换路子（ViewportUV 正确接法 / 屏幕空间条带网格）；等。
- **R37（2026-12-27 凌晨，已完成 · 阶段盘点 #2）**：不改画面；演进长图 `75`（R14→R36 16 格，含 R34 三风格）；`docs/16` §16.31 = R30–R36 新增 / 当前快照（三 look、129.7 fps、1920 出不了、资产脚本）/ 差距表（水 44/151/206 vs 91/149/204；天 112/149/187 vs 83/169/231；缺真光束/真反射/物件/手绘感）/ **等用户定的 3 件事**（默认风格、先追哪个镜头、愿不愿大改）/ 下一步候选。
- **R38 候选**：等用户定（三风格选一个；选 1:1 镜头；大改方向）；不动则做暮色 06 / UI 切换 / god rays v2 / 「1:1 关键帧」构图近似。
- **R38（2026-12-27 凌晨，已完成 · 第四套 look dusk 暮色）**：HDRI Poly Haven **CC0** `qwantani_dusk_2_puresky`（Greg Zaal/Jarod Guest）→ `T_QwantaniDuskSky`；新材质 `M_Sky_ShinkaiDusk`（`scripts/ue/r38_dusk_sky.py`）：sample×.55 → sat 1.28 / gamma 1.12 / tint (.70,.74,1.15)；dome yaw −126；Sun −12/−89/1.6/3600K；SkyLight .8；Fog (.46,.40,.56)/.003；exposure −.65；contrast 1.18 / sat 1.44；bloom 1.4 / thr .5 / flare .8；镜面 T_QwantaniDuskSky + LIFT .30。`Look-Switch.ps1` 新增 `-Look dusk`（r38 → r18）。r38a→**r38b（选）**；`-Look dusk -Shot` 差 .92。图 `docs/reports/shinkai/76–78`（78=4 风格 2×2）；`docs/10` §41、`docs/11` §2.38、`docs/16` §16.32、`docs/03` CC0 credit。已切回 day，`verify_r31` OK。
- **R39 候选**：等用户定；UI/按键切换（4 风格）；暮色深化（云塔/灯/流星/glow）；god rays 换路子；「1:1 关键帧」构图近似。
- **R39（2026-12-27 凌晨，已完成 · 四风格回归验证 QA）**：新脚本 `scripts/ue/verify_looks.py`（读回 dome 材质/yaw、Sun、SkyLight、Fog、PPV、镜面 α/gain/lift、MIC Scattering、actors；`[V39]`）；day/golden/night/dusk 逐套 `Look-Switch` → 读回 → 截图对照：golden 3.36（vs R20）/ night **0.41**（vs 58）/ dusk **0.88**（vs 76）/ day 0.81（vs 66）→ 4 套都对齐。怪癖：`MirrorGain` 读回滞后一拍（night/dusk 读回 .52 实际 .65，以截图为准）；day/golden 重跑一次 r18_mirror 后读回正确。当前 = day；`verify_r31` OK。`docs/10` §42、`docs/11` §2.39、`docs/16` §16.33。
- **R40 候选**：等用户定；UI/按键切换（4 风格）；暮色深化（云塔/灯/流星/glow）；god rays 换路子；「1:1 关键帧」构图近似。
- **R40（2026-12-27 凌晨，已完成 · 状态一页 + README 首页刷新）**：新增 `docs/17-当前状态一页.md`（四 look + 命令 + 数字 + 差距 + 3 件事 + 关键图）；README 首页主图换 `70-r34-look-day.png`、标题改「第四十轮 · 四套 look」、经验条数 45→68、加 docs/17 入口；docs/README 加 17 行；不改画面（当前仍 day，`verify_r31` OK）。`docs/16` §16.34。
- **R41 候选**：等用户定；UI/按键切换（4 风格）；暮色深化（云塔/灯/流星/glow）；god rays 换路子；「1:1 关键帧」构图近似。
- **R41（2026-12-27 凌晨，已完成 · 暮色深化）**：`r38_dusk_sky.py` 的 grade Custom 加 WP 输入 → **暖光晕**（S=太阳方向 yaw−89/elev12；`pow(cd,250)*2.0 + pow(cd,16)*0.5`；暖白 g,.84g,.62g）+ **两条风线**（同 day 公式 × .35）。R41 vs R38 差 **3.53**；`Look-Switch -Look dusk -Shot` 走通；切回 day,`verify_r31` OK。图 `docs/reports/shinkai/79–81`（81=前后）；`docs/10` §43、`docs/11` §2.40、`docs/16` §16.35、`docs/17` 更新。
- **R42 候选**：等用户定；UI/按键切换（4 风格）；暮色深化 #2（云塔/灯/流星）；god rays 换路子；「1:1 关键帧」构图近似。
- **R42（2026-12-27 凌晨，已完成 · 新机位「仰望太阳」）**：不改参数，只改镜头：day `-FollowCam "18,-112"` → `82`（太阳光晕在人物左后方 + 9 光芒 + 风线 + 积云，人物逆光）；`"24,-125"` → `83`（侧逆光、天更大）；dusk `"16,-102"` → `84`（粉紫天+柔光+风线）。说明 `-DreamFollow` pitch 可到 18–24、glow/rays/wind 从低仰角也成立；仍 2D 不进倒影。切回 day；`verify_r31` OK。图 `docs/reports/shinkai/82–84`；`docs/10` §44、`docs/11` §2.41、`docs/16` §16.36、`docs/17` 更新。
- **R43 候选**：等用户定；UI/按键切换（4 风格）；暮色深化 #2（云塔/灯/流星）；god rays 换路子；「1:1 关键帧」构图近似。
- **R43（2026-12-27 凌晨，已完成 · 夜/彗星深化：流星群）**：`r30_night_sky.py` 彗星 Custom 里加 6 条短尾小流星（dot+exp 公式：`mta=exp(-mn²/mw²)*exp(-(1-mh)/.00060)*smoothstep(0,.003,mt)` + 亮白头 `mhe=exp(-((1-mh)/.000004+mn²/.000010))`；6 组方向；env `R30_METEORS`/`R30_METEOR_I` .8）。**坑**：第一版 atan2+pow → 右侧灰色竖带 → 改 dot+exp 后干净。图 `docs/reports/shinkai/85`（pitch10，vs 58 差 9.8）、`86`（pitch24/yaw−100 仰望）；切回 day `verify_r31` OK。`docs/10` §45、`docs/11` §2.42、`docs/16` §16.37、`docs/17` 更新。
- **R44 候选**：等用户定；UI/按键切换（4 风格）；暮色深化 #2（云塔/灯/流星）；god rays 换路子；「1:1 关键帧」构图近似；流星动起来（T）。
- **R44（2026-12-27 凌晨，已完成 · 流星动起来）**：`r30_night_sky.py` 加 `MaterialExpressionTime` → comet Custom 输入 `T`；`mu=sqrt(2(1-mh))`、`uh=frac(T*(.45+.11i)+.37i)*.035`、`mseg=exp(-(mu-uh)^2/.0004)`、`mta*=(0.22+1.15*mseg)`；env `R30_METEOR_ANIM`/`R30_METEOR_SPD`。第一版滑程 .055 → T13.2 帧偏暗 → 改 .035+提亮。效果**很轻**（T13.2 vs 13.9 流星区 diff .71–.90 vs 空白 .47；放大 3× 才看得出）。图 `docs/reports/shinkai/87`（zoom）；切回 day `verify_r31` OK。`docs/10` §46、`docs/11` §2.43、`docs/16` §16.38、`docs/17` 更新。
- **R45 候选**：等用户定；UI/按键切换（4 风格）；暮色深化 #2（云塔/灯/流星）；god rays 换路子；「1:1 关键帧」构图近似；流星动效加强（更亮/更长滑程）。
- **R45（2026-12-27 凌晨，已完成 · 阶段盘点 #3）**：演进长图 `docs/reports/shinkai/88-r45-evolution-filmstrip-3.png`（R14→R44，4×4，含四套 look / 仰望太阳 / 流星群；`_downloads/r45_compose.py`）；`docs/16` §16.39（R38–R44 表 / 当前快照 / 仍等 3 件事 / R46 候选）；`docs/17` 标题改 R45 快照 + 图 `88`；README 首页标题改「第四十五轮 · 阶段盘点 #3」+ 长图；README 补 R44 checklist（漏了）；reports README 加 88；不改画面（状态仍 = day）。
- **R46 候选**：等用户定；UI/按键切换（4 风格）；暮色深化 #2（云塔/灯/流星）；god rays 换路子；「1:1 关键帧」构图近似；流星动效加强。
- **R46（2026-12-27 凌晨，已完成 · golden 仰望 + 沙滩侧机位）**：golden `-FollowCam "16,-90"` → `89`（落日暖云+金色日光+大积云）；`"22,-100"` → `90`（云更高）；`"16,45"` → `91`（沙滩侧：棕榈/太阳伞/躺椅/橙色岩石）；`92` = 四 look 仰望 2×2。不改参数；回 day 时 r18 跑两次才读回 gain .65（老怪癖复现），`verify_r31` OK。图 `docs/reports/shinkai/89–92`；`docs/10` §47、`docs/11` §2.44、`docs/16` §16.40、`docs/17` 更新。
- **R47 候选**：等用户定；UI/按键切换（4 风格）；暮色深化 #2（云塔/灯/流星）；god rays 换路子；「1:1 关键帧」构图近似；流星动效加强。
- **R47（2026-12-27 凌晨，已完成 · 运行时切 look）**：`r18_mirror.py` 加 `R18_MATNAME` → 预生成 `M_ShallowMirror_Golden/Night/Dusk`（各自天空 cube + 参数烤进材质）；C++ `ADreamBeachGameMode::ApplyLook(0..3)` + `GLookDefs[4]`（day/golden/night/dusk 的 sky/mirror 材质、dome yaw、Sun、SkyLight、Fog、PPV），按 actor label 找 7 个 actor 运行时改；`-DreamLook=day|golden|night|dusk`（启动 0.6s 后）+ Tick 里 `EKeys::One..Four` + HUD 3.5s 提示 + `Shot-Play.ps1 -Look`。验证 `-DreamLook=`：day .77 / golden .84 / night .45 / dusk .96（vs 70/71/72/79）；`[DreamLook] applied X (touched=7)`；图 `93`。**按键未验证成功**（SendKeys '2' 无日志、仍 day）→ 待实机确认。保存状态 = day（verify OK）。`docs/10` §48、`docs/11` §2.45、`docs/16` §16.41、`docs/17` 更新。
- **R48 候选**：等用户定；按键实机确认/修（若 1–4 不灵）；暮色深化 #2（云塔/灯/流星）；god rays 换路子；「1:1 关键帧」构图近似；流星动效加强；打包版 actor 查找（不靠 GetActorLabel）。
- **R48（2026-12-27 晚，已完成 · 「01 关键帧」v1：白门 + 残垣）**：用户「按你的建议来吧，1-4 键有效果」→ 默认 day；`scripts/ue/r48_door.py`：28 个 `/Engine/BasicShapes/Cube` actor（门：框3+板1+门芯6+把手2+藤蔓5，中心 (10,30)，底 z=−9.7；残垣 11 + 石 1）+ 6 个 Unlit 纯色材质 `M_Ruin_Door/DoorPanel/DoorFrame/Concrete/Vine/Handle`。坑：Lit → 全黑（太阳在海侧、+Y 面背光）→ Unlit；门 x=150 挡少女 → x=10；门芯同色看不出 → 单独亮色。机位 `-FollowCam "-8,-90" -PlayerAt "250,430"`；图 `docs/reports/shinkai/95`（v1）、`96`（前后）；A 机位也进画面（旧 66–70 过期）。`docs/10` §49、`docs/11` §2.46、`docs/16` §16.42、`docs/17` 更新。**1–4 键已被用户确认有效**。
- **R49 候选**：**01 关键帧 v2**（门/残垣 倒影、位置/比例/细节：门框线脚、石纹、草、星云/彗星映水）；暮色深化 #2；god rays；人物描边/赛璐璐；按键/UI 打磨；打包版 actor 查找。
- **R49（2027-01-02，已完成 · 主线迁移到 UE 5.9）**：5.9 试跑副本 → 切主线（回退 tag `ue54-r48`）。改：uproject EngineAssociation 5.9；Target.cs V8 + Unreal5_9；Water API（GetDynamicWaterInfoCenter(0,Center)、WaterInfoTextureArray、include）；Landscape（删 bCanHaveLayersContent、Import 加 InImportLayers）；VRM4U 5.9（release v1.2026.12.11）；脚本引擎路径→UE_5.9；`L_Beach.umap` 5.9 存一次。验证：build 165.7s OK、verify_r31 OK、verify_looks OK、104 actors、0 Failed compile、保存→重开 OK、`-DreamLook=` 四 look 出图。**色差** mean 5.05（天空 0.91、沙 7.43 偏奶黄、水 5.67）→ R50 重调。图 `97`/`98`。`docs/10` §50、`docs/11` §2.47、`docs/16` §16.43、`docs/17`。
- **R50（2027-01-02，已完成 · 5.9 上手）**：MCP `StartPIE` + `InputToolset.ApplyInput` 在 PIE 里按 2→`[DreamLook] applied golden`、4→`applied dusk` → **1–4 键 5.9 有效**；色差诊断（排除 Lumen/曝光；SkyLight .85 试验方向不对→还原；蓝紫阴影变弱）；不做全局 gain 硬凑；试跑副本已删（备份 `_downloads\vrm4u_backup\`）；树干净 `4fa876e`。`docs/10` §51、`docs/11` §2.48、`docs/16` §16.44、`docs/17`。
- **R51（2027-01-02，已完成 · 5.9 色差收回）**：SkyLight `light_color=(165,180,255)`。A 机位 vs 5.4：mean 5.05→2.32（沙 7.43→1.82、水 5.67→3.95、天空 0.92）；门机位 vs 95 = 2.31；四 look 正常。写入 r17/r20/r30/r38 四脚本；verify_looks 增打 light_color → OK。图 `99–101`。`docs/10` §52、`docs/11` §2.49、`docs/16` §16.45、`docs/17`。
- **R52 候选**：**01 关键帧 v2**（门倒影/线脚/石纹/草/星云）；复核 golden/night/dusk 5.9 色彩；暮色深化 #2；god rays；人物描边；打包版 actor 查找。

### 0t. 第十四轮（R14）：把乳白色泡沫「暂时先全都去掉」（2026-12-26 夜 **已完成**，待用户实机验收）

**用户 12-26 22:48**：发及膝深水里截图（水面一大片乳白团块 + 岸边白泡沫边）→「这种乳白色的效果暂时先全都去掉吧，还有岸边的那部分」→ 需求稿 `docs/15`。
**定位**：乳白团块 = `M_CrestFoam`/`CrestFoamOverlay`（浪冠白沫；岸边看是远海白线，走到水里就是一大片）；岸边 = `M_ShoreFilm` 泡沫。
**改动（只两个默认关的开关；可恢复）**：
- `water52_crestfoam.py`：`DREAM_CREST_ENABLE`（默认 `"0"`）→ 只删 `CrestFoamOverlay` actor、不建材质；`=1` 恢复（读 12 波重建）。
- `water53_shorefilm.py`：`SHORE_FOAM_ENABLE = 1.0 if DREAM_SHORE_FOAM=="1" else 0.0`；main_code `act *= %.1f` → 岸边泡沫/残沫/泡全关；**水膜 AQUA、前缘 e(t)、THIN、FILM_SEA_OP、湿沙保留**。
- 不动：MIC（mask 650 / Scat .011,.019,.030 / Near .60/380 / Spec .65 / Fresnel .55）、Ocean 涌浪+涟漪、隐藏的 R11 浪壁、调色/曝光。
**验收**：图 **87**（深水同机位前后：乳白团块→干净青绿）、**88**（A 机位前后：岸线蕾丝泡沫+远海白线→只剩淡蓝水膜+湿沙）、89–93 全图；`_downloads/verify_r14.py` → OK；未拍新 GIF。详见 `docs/10` §19、`docs/11` §2.16。
**待用户**：实机看是否还有「乳白」残留（水膜/湿沙是否 OK）；以后若想「只在远海出现」可给 `M_CrestFoam` 加距离 gate；想只恢复轻岸边泡沫 → `DREAM_SHORE_FOAM=1`。

---

### 0s. 第十三轮（R13 微调）：泡沫「时有时无」+ 浅水更平静/更清澈（2026-12-22 夜 **已完成**；用户 12-26 反馈 → R14 去掉泡沫，见上）

**用户看 R12 的五条反馈（12-22 22:42）**：「1. 现在挺合适 2. 某些时候干脆没有吧 3. 目前先这样 4. 目前先这样 5. 浅水区再平静一点，清澈一点」→ 需求稿 `docs/14`。
**只改三处（不动节奏/细纹/远海/主涌浪）**：
- **泡沫 36s 慢门**（`water53`）：`FOAM_GATE_PERIOD=36 / PHASE=.9 / X=2400`；`gate=smoothstep(.30,.62,.5+.5sin(2πT/36+.9+x/2400)); act*=gate` → 3 个高潮：**半量（T≈13.2）→ 完全没有（T≈25.2）→ 满量（T≈37.2）**；低潮仍无泡沫；约每 3 轮有 1 轮完全没有。
- **浅水更平静**：`target_wave_mask_depth 450→650`（浅水更早衰减；远带差 ~7 / 中景 ~9.5；主涌浪 2600/60/.32、`M_CrestFoam`、涟漪都不动）。
- **浅水更清澈**：`M_ShoreFilm` 水侧水膜 alpha `1.0→0.55`（新常量 `FILM_SEA_OP`，露出真水面/沙底 → 肉眼可见的主要清澈来源）；`Scattering → (0.011,0.019,0.030,0.5)`（×.55，画面贡献很小）；Fresnel/Spec 恢复 `.55/.65`（试降过，几乎无感）。
- **验收**：图 **79**（A 2×2：半量/无/满量/低潮）、**80**（R12→R13 浅水特写）、**81–86** 全图；`_downloads/verify_r13.py` → OK；未拍新 GIF（36s 慢门 + 静态通透用静帧更合适）；`r12_sweep.ps1`（`Delay=T−0.61`）+ `r13_compose.py`。详见 `docs/10` §18、`docs/11` §2.15。
- **待用户**：实机看「时有时无」节奏顺不顺（半量→无→满量，36s）、浅水是否够静够清；若远海觉得变了可把 mask 回 550。

---

### 0r. 第十二轮：平静海面（2026-12-21 夜 **已完成**；用户 12-22 反馈 → 微调为 R13，见上）

**用户方向（12-21 22:52 截图反馈）**：不做大波浪了——「那种很平静的海，那种没有浪花的小波纹，海水在岸边慢慢起伏」；
远海（红线上方）还行、**中间像粘液**、**黄圈白沫不会消失**；大浪「先保留这一思路」。
**逐项确认（12-22 凌晨）**：Q1 **A** 远海原样保留 / Q2 **B**《轻呼吸》细纹+缓波 8–12cm / Q3 **b** 潮前缘薄软蕾丝边、退潮消失 / Q4 **12s** 可以 / Q5 **A** SoStylized 只当参考自研 / Q6 **可以** 保留 R11。→ 需求稿 `docs/13-第十二轮需求-平静海面.md`。

**结果（已落地；详见 `docs/10` §17、`docs/11` §2.14，图 69–78）**
- **浪壁撤下**：`water54` 加 `DREAM_BRK_ENABLE`（默认 0）→ 只删 `BreakerWall` actor、不建材质；**R11 脚本/网格/材质/图 61–68 全保留**（`=1` 可放回；完整 R11 = 提交 `d78f95b`）。
- **水膜 12s**：`SWASH_PERIOD 12 / RISE .21 / PHASE .0657 / EDGE_XSHIFT .60 / EDGE_MIN 30 / EDGE_SPAN 45`（e 30→75cm；x=250 低潮 T≈10.68、峰值 T≈13.2）；
  泡沫 `AHEAD 24 / RAMP 26 / TAIL 20 / THR .93 / SOFT .20 / OPACITY .82`，`TRAIL_GAIN=0`、`RESIDUAL=0`，加 `act=smoothstep(.06,.45,(E−EDGE_MIN)/EDGE_SPAN)` → `covFront*=act; foam*=act` → **退潮泡沫消失**。
- **细纹**：Ocean 涟漪 `3→6 条 / amp 5→3.0cm / λ420–950→150–520 / steep .12→.08 / spread 30→40`；主涌浪 2600/60/.32 与 mask 450 **不动**（远海原样）；改完重跑 `water52`。
  MIC `Default Near Normal Strength .25→.60`、`Default Near Water Scale 512→380`（Distant 仍 .30/.25）→ 中近景细碎小波纹+微光（远带差~5 / 中景~17）。
- **图 69–78**：69 A 10 相位 / 70 B 8 相位 / 71 岸线慢涨退特写 / **72 GIF 25 帧=12.0s** / 73 R11→R12 对比 / 74–78 全图 & 高机位；`_downloads/verify_r12.py` → **OK**；相位 `Delay=T−0.61`（`_downloads/r12_final.ps1` + `r12_compose.py`）。
- **不动**：`AQUA`/`THIN`/湿沙/粉紫调色/曝光/太阳/雾；Ocean 涌浪 & `M_CrestFoam` 参数；`water54` 的 R11 代码。
- **待用户**：实机看 12s 慢涨慢退、泡沫退干净；中近景细纹够不够、远海是否还满意、要不要更静/更多小波纹。
- **下一步候选**：若中景缓波带还想再平 → `swell_amplitude 60→40`（或 mask 450→600）A/B（会动远海，先看）；泡沫密度微调；真正的焦散/浅水微光（Q5 A 没引入素材）。

---

### 0. 第十一轮：浪壁做软 + 放慢 + 接岸（2026-12-20 深夜 **已完成**；用户已看 → 转 R12 平静海面）

**用户对 R10 的反馈（12-20 00:02）**：① 有卷唇，但**很生硬**（「唇像雕刻的石像」、**塌得太急**、**白沫边缘太硬**）；
② **节奏太快**（速度、频率都快）；③ **到岸不行——浪和沫完全分离**。
**用户拍板**：周期 **~8s**；**做飞沫**；远处 Ocean 主涌浪**先按我建议的不动**（只改近岸浪壁 + 水膜前缘）。

**结果（2026-12-20 深夜 — 已落地；详见 `docs/10` §16、`docs/11` §2.13，图 61–68）**
- **节奏**：`PERIOD` 8.0s、`T0=0`；`yc=−2612·(1−sw)^1.15`（3.75→3.0→2.5 m/s，靠岸减速）；
  `brk` .76–.88（0.96s）、`hfall` .82–.95（1.04s）、`peel` ±.48s、`FADE0 .96`（淡出 .32s）。
- **做软**：x 向三组噪声（波长 61–389cm）→ E×1±.13、dropfac×1±.22、H×1±.055、LF×1±.10；网格 x 1.25→0.5m、u 33→40 行（40,040 顶点）；
  泡沫阈值过渡 .16→.22、`covLip` 起伏、`spill` 加宽。**未做**：唇尖圆钝/内卷加厚（截面没动）。
- **接岸合一**（`water53`）：`SWASH_PERIOD 8.0 / RISE .1375 / PHASE .0431 / EDGE_XSHIFT .40 / EDGE_SPAN 76 / FOAM_EDGE_AHEAD 55 / RAMP 40`；
  e 重定时（T≈7.3 起涨 → T≈8.4 峰值 110 → 慢退 6.9s）；白水 T≈6.9 过水线、7.7 淡尽。
  ⚠ 计划里的「白水基面随沙面上抬（不再被沙埋）」是**误判**：沙面只高 ~1cm、白水没被埋；真因是 swash 时序 → 已改前缘重定时（`docs/10` §16.1）。
- **没交付：飞沫/水雾**——独立 `BreakerSpray` actor（`SM_BreakerSpray`+`M_BreakerSpray`）一进场就**整屏白幕**（原因未定位；
  `DREAM_BRK_SPRAY=1` 才建，默认关；代码/网格保留）。下一步可试：并进同一个 ribbon 网格（追加 u>1 行）或 Niagara。
- **验收**：图 61–68（61/62 相位、63 接岸特写、**64 GIF 21 帧 ≈8.0s**、65 R10↔R11、66–68 全图）；`_downloads/verify_r11.py`；
  相位 `Delay=8.0·sw+7.39`、`sw=frac(WorldTime/8+.0362)`；实际相位 `_downloads/r11_final_times.txt`。
- **不动**：Ocean 9 波仍 4.1s（远浪冠与近岸 8s 不同步——用户同意先不动）、`M_CrestFoam`、远景、水膜配色、调色。
- **待用户**：实机看 8s 节奏/速度合适不、白水接岸顺不顺、石像感还剩多少；飞沫要不要继续折腾（并进 ribbon / Niagara）。
- **12-20 上午：用户买了第三方素材 SoStylized「Stylized Water」→ 已调研（见 `docs/12-素材研究-SoStylized.md`）**：
  高质量明亮动画风水体（5 预设 + 海洋/河流/瀑布/水下/焦散/岸边泡沫/闪光 + Sky Lite）；**没有卷唇/破浪**；
  试装进 L_Beach：颜色自动变粉紫很搭，但海浪（Displace 500cm）会**淹我们的 10cm 干舷沙滩**、太阳反射柱过曝；
  4 个预设（Classic/Lightweight/Retro 的 Ocean MI）在 5.4.4 编译失败（MF_StylizedThreshold 类型错），Fantasy/Pirate 可用。
  **结论：暂不替换；R11 仍按上面计划用我们自己的水**。付费素材 → `Content/SoStylized/` 已 gitignore 不入库。
  可选下一步：把它的焦散/闪光/水线泡沫/涟漪思路借来自研；或以后单开一轮「换水」实验（调小波高适配干舷 + 保留浪壁 + 调色）。

---

### 0a. 第十轮：近岸「浪壁」——会卷的破浪（2026-12-19 深夜已完成，待用户实机验收）

**用户指示**：我给的 R10 计划是「先小步」（P1 浪面明暗 → P2 碎浪白水带 → P3 水膜反射 → P4 飞沫），
并说「若觉得加明暗还救不了，直接说『上浪壁』」→ 用户回：**「直接上浪壁吧」** → 直接做真正的近岸破浪（卷唇）。

**结果（2026-12-19 深夜 — 全部落地，待用户实机验收；详见 `docs/10` §15、`docs/11` §2.12）**
- **新增**：`scripts/gen_breaker_ribbon_obj.py`（`SM_BreakerRibbon.obj`：x±250m×1.25m、33 行 u、**UV.y=u**）；
  `scripts/ue/water54_breaker.py`（`M_BreakerWall`：Unlit/Translucent/TwoSided；WPO + 主着色两个 Custom 各内联同一份 `shape_code()`；
  `T_FoamClump`×3 + `T_ShoreNoise`；actor `BreakerWall`）；`water44` 末尾自动 `water53 → water52 → water54`；
  `DreamBeachGameMode.cpp` 截图日志加 `WorldTime`（相位可复现：`delay ≈ 4.1·sw + 7.438`）。
- **浪壁**：4.1s 一循环（= 主涌浪周期；峰线跟随 bend(x) + 横向弯曲 + peel）：
  远处 d≈−26m 小浪淡入 → 涌起 → **唇前探**（`EMAX=170`、`WF=86`、`DROP_AMP=.19` → 可见 overhang ≈81cm、唇尖可见 +60cm）
  → `sw .795–.905` 唇下砸/白水铺开（`hfall .845–.965` 让 H 晚掉、`BREAK_DROP=.66`、`DROP_BRK=.38`、`WF→132`、`skirt 32→22`）
  → `sw .94–.98` 低白水脊（可见峰高 30–38cm）冲到水线，接第九轮水膜 foam trail（`FADE0=.975`、`wrapFade`）。
  着色：暗青浪面 + 亮青唇顶（`lipGlow` 只留唇顶）+ 唇下暗腔（`under`×0.54）+ 下脸 gloss + 菜花团白沫 + `spill` 白水舌。
  **A/B 四版**：v1 带白帽涌浪（碎后只剩 2cm，白水到不了岸）→ v2 白水到 .92 但卷唇读不出（SKIRT 口径）
  → v3 采纳子代理 `breaker-shape` 离线预览的候选 2（`_downloads/breaker_lab/`，不入库）：卷唇成立
  → v4 只改光照/泡沫：暗腔立体（最终）。
- **新图 53–60**（53 机位A卷唇 / 54 机位B卷唇 / 55–56 相位条带 / 57 白水墙 / 58 到岸 / **59 动图 GIF** / 60 前后对比）；
  verify：`_downloads/verify_r10.py`（新进程读回）。
- **待用户**：实机看动态——卷唇读不读得出、白水到岸顺不顺、浪是否太高/太少、暗面/泡沫团够不够；再定 R11。
- **已知未做 / 下一步候选**：**飞沫/水雾（Niagara 或 sprite）**——唇尖/碎裂处，最有望再提「破浪溅起来」；水膜真实反射；湿沙强镜面；
  第二道更远的浪 / 卷唇喷嘴；白水是贴图不是模拟；从机位 A 俯视时卷唇/暗腔不如机位 B 明显。

---

### 0b. 第九轮：把「水线」做真（2026-12-19 晚已完成，待用户实机验收）

**用户反馈（12-19，附 3 张参考 + 3 张红线截图）**：岸边的海浪视觉上依旧是平面的；**画线处的截断边缘很平滑、很突兀**。
诊断：红线 = `z=−10` 的 Ocean 平面与沙面的**几何交线 `y=bend(x)`**（近岸 WPO→0、SLW 硬边、湿沙太弱、swash 低相位时白沫退走 → 裸交线露出来）。
前几轮一直在加泡沫，**从没替换过这条边**。→ 完整诊断 + 计划见 `docs/10-Water插件.md` **§14**（参考图/划线图不入库，存 `_downloads/user_r9/`）。

**已确认的方案（「就按这个来」）**——第九轮只做水边：
1. **R9-1 水膜条带（核心）**：贴地形走的近岸条带（沿 bend(x)）取代 z 固定的 `ShoreFoam` 平面；半透明浅水膜盖过交线 + 不规则会进退的前缘（4.1s、爬滩 60–90cm、舌瓣/缺口/蕾丝 3 尺度）+ 前缘泡沫团 + 残沫。
2. **R9-2 泡沫团**：程序生成菜花团泡沫（3 尺度、软边、有厚度），不再用阈值切硬边。
3. **R9-3 湿沙镜面**：wet rough 0.42→~0.14、spec 0.32→~0.5，边界随最大爬高 + 不规则。
4. **R9-4 浪冠白线**（有余力）：`M_CrestFoam` → 15–50m 内 2–3 道成排团块浪冠白线 + 压暗浪前脸。
- **验收**：用户同机位（默认第三人称跟随相机）一个周期 6 帧，任何一帧无裸露光滑交线；泡沫是团；湿沙反光；浪冠线；现有光路/淡紫远海不变。
- **不做**：翻卷浪壁（R10 看情况）、不改 mask/振幅、不引入付费插件、参考图不入库。
- **开工先做**：`Shot-Play.ps1` 加默认跟随相机模式；新脚本 `water53_shorefilm.py` + 泡沫团贴图 + 近岸条带网格；旧 `ShoreFoam`/`M_ShoreFoam` 退役（脚本保留可回退）。

**结果（2026-12-19 晚 —— 全部落地，待用户实机验收；详见 `docs/10` §14.5–14.10、`docs/11` §2.11）**
- **R9-1 水膜条带**：`SM_ShoreFilmStrip`（贴地，x±400m，d∈[−170,180]）+ `M_ShoreFilm` + actor `ShoreFilm`；前缘 4.1s 不规则进退（e 18–129cm，永远盖住 d=0 几何切线）；旧 `ShoreFoam` actor 删除（`water50`/`M_ShoreFoam` 留回退）。
- **R9-2 泡沫团**：`T_FoamClump`（1024² 菜花团场：mass/lace/bubbles）+ `T_ShoreNoise`（前缘 1D 噪声）；泡沫由 cov→阈值→团块 + 孔洞 + 小泡；残沫。
- **R9-3 湿沙**：wet 带边界随最大爬高 + 不规则；色×0.66、rough 0.10、spec 0.60 → 湿带更深 + 高光斑（**未到**「整片镜面」）。
- **R9-4 浪冠白线**：`M_CrestFoam` 换 `T_FoamClump` 团块白沫（bias 0.26 / width 0.30 / NEAR 0.22 / gate 25 / opacity 0.92）→ 1–2 道成排浪冠白线。**未做**：压暗浪前脸、翻卷浪壁。
- **新机位**：`Shot-Play.ps1 -FollowCam "pitch,yaw" -PlayerAt "x,y"`（`-DreamFollow`，默认第三人称 SpringArm 相机）；验收 `-FollowCam "-16,-90" -PlayerAt "250,480"`（46 before / 47 after）与 `-FollowCam "-8,-90" -PlayerAt "250,360"`（48/49）。
- **新图 46–52**；verify：`_downloads/verify_r9.py`（新进程读回全 OK）；`water44` 一条命令重建（末尾自动 water53 + water52）。
- **待用户**：实机看动态——前缘爬退节奏、泡沫团大小、湿沙反光强弱、浪冠白线是否够；再定 R10（翻卷浪壁？水膜反射？）。

---

### 1. 动作不够「少女」— M3 遗留

**现状**：角色的动作来自模板自带的 Mannequin（`ABP_Quinn` + `SKM_Quinn`），
通过 VRM4U 的运行时重定向复制过来。动作**功能正确但气质中性**——摆臂幅度大、重心移动硬、
步频偏快，看起来像「工作人员在巡逻」，不像「少女在海边散步」。

**原因**：Mannequin 的动作是为通用游戏角色设计的，不是为二次元少女设计的。

**改善方案**（按性价比排序）：

| 方案 | 做法 | 成本 | 效果 |
| --- | --- | --- | --- |
| A. 调播放速率与混合 | 降低走路动画播放速率（`ABP_Quinn` 里的速度映射），减小摆臂幅度 | 低 | 立刻变「慢一点、柔一点」 |
| B. 换一套女性向动画 | 从 Mixamo 找 "Walking" / "Female Walk" / "Catwalk" 等动作，替换 Mannequin 的动画 | 中 | 明显改善，但要处理重定向 |
| C. 少量关键动画自制定制 | 只重做「海滩漫步」这一个循环动作（Blender 或 Motion Matching） | 高 | 最好，但耗时 |

**建议**：M6 打磨阶段做 A，如果时间允许再考虑 B。**先把场景做出来**，
因为「少女感」很大程度来自**镜头、光线和场景氛围**，不只是动作。

---

### 2. 描边宽度与颜色待调

当前描边用 VRM 原始参数（宽度 0.08），发丝边缘略显脏。
M6 阶段统一调：线宽、颜色、以及是否对头发单独收窄。

---

## 🟡 中优先级（M4/M5 做完再处理）

### 2b. 海面：Water 插件（A 方案）— 已接通，第五轮打磨完成

**现状**（完整过程见 `docs/10-Water插件.md` 第 8–10 节；提炼版见 `docs/11-踩坑与经验手册.md` 第 2 节）：
- **冰凌伪影已解决**：真正直接原因是 `WaterBodyOcean` 的 spline 是「海洋中间的岛洞」，
  默认 ±100 m 的洞正好盖住岸边浅水 → 近岸 WaterInfo 没有水面数据（B=0 → 材质解出离谱的 waterZ）。
  把洞挪到干沙滩下面后伪影消失；`L_Beach` 已换成 **BeachLandscape + 插件 Ocean** 的新基线（自建 Sea 删除）。
- **Landscape 已加**：`UDreamLandscapeBuilder::CreateLandscapeFromYProfile`（C++，游戏模块）建了
  2016 m × 2016 m 的 `BeachLandscape`（沙滩 z=0 → 水线 z=-10 → 海床 z=-620），
  `M_Sand_Final` 改成世界坐标 UV，同一材质铺 Landscape。
- **清澈见底**：材质 `Scattering` 是浑浊度关键（默认 (1,1,1) 时 30 cm 水深就不透明）；
  降到 (0.02,0.035,0.055) 后俯视能看见沙底；`Absorption` 保持默认 (10,150,350)。
- **浪往岸边滚**：`Ocean.target_wave_mask_depth` 是隐藏总开关（同时影响浪强和「深水色/不透明度」出现深度）：
  2000 → 250 浪进浅水，但远水在 30~100 m 就变成深蓝带；第四轮按反馈把 mask 调到 **900**（远水变淡紫/长春花蓝），
  并把 Gerstner 振幅加到 10~40 cm、波长 4~18 m 补偿浪的观感。详见 `docs/10-Water插件.md` 第 9 节。
- **第五轮（2026-12-17）**：
  - **弧形岸线**：C++ 地形工具加 `ShoreBend*`；水线 `y = 180·sin(2πx/70m+0.6) + 55·sin(2πx/19m+1.1)`（±2.35 m）。
  - **岸线白沫带（自建）**：`T_FoamMask` + `M_ShoreFoam` + 平面 `ShoreFoam`（世界 UV + swash 进退，蕾丝溶解边）；
    内置 `Enable Ocean Foam` 实测只出浪尖白沫、染白浅水 → 放弃（A/B 图 23）。
  - **太阳高光带**：`Water Specular 0.225→0.65`、`Water Fresnel Specular 0.225→0.55`、`Water Roughness 0.02→0.06`。
  - 新图 22–29；`water44_landscape.py` 一条命令重建全部（末尾自动调用 `water50_shorefoam.py`）。
- **第六轮（2026-12-17 晚，反馈驱动）**：白沫「立体化」→ `M_ShoreFoam` v2：主纹理改引用插件 `T_WaterFlow_01_Foam_Tiled`
  + `T_FoamMask` 孔洞层；厚度 alpha + 水膜；Unlit 高度梯度假光照浮雕（迎光亮/背光淡紫灰）；新图 30–35、`docs/10` §11。
  （Default Lit + 法线试过偏灰弃用；内置 Ocean Foam `Height Bias=0.75` 略奶白也弃）
- **第七轮（2026-12-17 深夜）**：反馈「动态像跳动的插图、消失生硬、黑一片」→ 白沫动画 v3（非对称 swash 快涨慢退 / 纹理 UV 跟浪头 /
  残沫渐隐 / 明暗下限 0.82）；「替换平面海浪」W1–W3 预实验（大涌浪 / mask 420 / 内置浪尖白沫）定方向。图 36–39、`docs/10` §12。
- **第八轮（2026-12-18，「替换平面海浪」a+b 落地）**：
  - **浪**：自定义 `UDreamShoreWaveGenerator`（C++ `DreamShoreWaves.*`，6 涌浪 + 3 ripple，主涌浪 26m/60cm/陡度 0.32，拍频出 set）；
    `target_wave_mask_depth` 900→**450**；远水仍淡紫。
  - **浪尖白沫**：内置 `Enable Ocean Foam` 经 T3D 导出证实依赖 FluidSim 的 `FoamRT`（不开就只是静态泡沫白纱）→ 放弃、DF 关回 False；
    改自建 `M_CrestFoam` + `SM_CrestFoamGrid`（600m×96m，2m 网格，OBJ 导入）+ `CrestFoamOverlay`：
    与 Ocean 同源的 9 个波算浪高、WPO 跟着真实浪面、`crest=saturate((hn−0.33)/0.26)` 只在浪峰冒白。
  - **湿沙**：`M_Sand_Final` 加 `wet=saturate(d/25)·saturate((115−d)/85)` → 基色×0.74、rough 0.42、spec 0.32。
  - **swash 同步**：周期 6.5→4.1s（= 主涌浪周期）、相位 0.255（峰值晚 0.35s）。
  - 新图 40–45、`docs/10` §13、`docs/11` §0 #21–26 + §2.10；新脚本 `water51_swell.py` / `water52_crestfoam.py` / `gen_foam_grid_obj.py`。
- 自动 Play 截图（`Shot-Play.ps1`，支持 `-PlayerAt "x,y"` 把角色传送到指定位置再拍）、
  `-DreamWaterDump`（WaterInfo 数值反解/RT 导出/spline/材质状态）、
  编辑器脚本运行器（`scripts/ue/Run-EditorScript.ps1`）都已就位；素材/参数可复现（`water44_landscape.py`）。

**下一步（2026-12-19）：第九轮「水线」——见顶部第 0 条与 `docs/10` §14（已确认，待开工）。** 以下为备选/旧条目：
1. 看第六轮白沫：「立体」感够不够（`SHADE_FLOOR/SHADE_RANGE/SHADE_GAIN/GLINT`）、浓淡（`Foam Opacity` / `TEX_GAIN/COV_BIAS/SOLVE_GAIN/WASH`）、
   边缘软硬、纹理平铺（`TILE_P/TILE_P2/TILE_M`）；岸线弯曲幅度（`SHORE_BEND` 两处同步）。
2. 第八轮之后：浪尖白沫的密度/形态（`M_CrestFoam` 的 `CREST_BIAS`/`CREST_WIDTH`/`OPACITY`；现在偏细碎）；
   `Time Offset` 对齐白沫与真实浪面 / `SWASH_PHASE` 对齐 swash（同相是假设，未严格核对）；
   湿沙反光强弱（`M_Sand_Final` 的 wet spec 0.32/rough 0.42）；白沫只覆盖近岸 90m；
   Niagara 浪花粒子/飞沫、碎浪翻卷几何；
   远水淡紫 vs 浪强（mask 450 下远水略深；可试 500–550 + 更大 amplitude）。
3. 远水浓淡 = `target_wave_mask_depth`（900；想更淡用 1200~2000，想浪更强用 600~700）。
4. 浅水通透带加宽 / 沙底色调（改 `CTRL` 剖面 / `Absorption`）；第二道远一点的浪线。
5. 发布前评估性能（Landscape 32×32 组件、WaterInfo 2048²、白沫 1 平面 + 1024² 遮罩 + 引用插件泡沫图 2K）。
- 回退到自建海：`water47_restore_custom.py`（不含白沫/弧形岸线）。

### 2c. 实机确认 M5 交互（E 键 / 躺姿）

`09-M5交互实现.md` 的交互（走近躺椅 → HUD 提示 → E 躺下/起身）已实现，但**还没在 Play 里人工确认**：
- E 键是否被 Enhanced Input 吃掉（我们走的是原生 `BindKey`，IMC 里不能有 E）；
- 躺姿观感（固定 `LieMeshCenterHeight=85`、相机在身体上方是否别扭）。
有空在 Play 里走到躺椅旁试一次，把结果/截图补进 `docs/09`。

### 3. 12 个材质槽 = 12 次 DrawCall

角色 12 个材质（脸/眼/眉/牙/瞳/身体/头发×2/上衣/裙子/鞋…）。
可以对同类材质做**图集合批**（Merge Actors 或手动合并成 1 个材质 + 图集），
预计能降到 4~5 次。对 8GB 显卡有帮助，但不是瓶颈。

### 4. 骨骼 `.uasset` 里残留无用动画

`Content/Characters/Dream/Anims/` 下那 6 个 `Dream_MM_*` 是**重定向失败的产物**
（轨道挂在 `_CONTROL` 骨架上，播不出动作）。当前不用了，但先别删——
等 M3 的正式动画方案定下来再一起清理，免得误删有用的东西。

### 5. 帽子缺失

参考图里的白色宽檐帽（蓝丝带 + 白花）还没做。三个选项：
- VRoid 内置配饰里找
- CC0 草帽模型挂到头部骨骼
- Blender 建模

**M4 末尾处理**，因为它影响的是"造型完整度"，不影响技术流程。

---

## 🟢 低优先级（开源前）

### 5b. M4.5 美术遗留（看海那一轮修完剩下的）

| 问题 | 现状 | 想法 |
| --- | --- | --- |
| 程序化椰子树像「绿蘑菇」 | 圆柱干 + 8 个扁平锥形叶，远看是一顶墨绿伞 | 换 Kenney 的 `tree_palmDetailedTall`（需要检查是否为实体面），或用 12~14 片更细长的叶片 + 下垂弧度 |
| 伞面底面发暗发褐 | 视锥看到的是锥体**内表面**，只有天光照明，没有反弹光 | 给 `M_Umbrella` 加一点自发光（emissive ≈ 0.15）假装 GI 反弹 |
| 海浪只有颜色渐变，没有起伏 | 平面 + 世界坐标渐变，低机位时水面被压缩成一条带 | 需要法线贴图 + 分层的「浪线」；M6 处理 |
| 沙地在 30cm~2m 处有摩尔纹 | 1K 贴图平铺 110 次，高频细节在近处走样 | 降平铺次数 / 打开各向异性过滤 8x |

### 6. VRM 许可证元数据要改

`dream_v1.vrm` 当前是 `OnlyAuthor` + `Disallow 商业使用`。
**开源前必须重导出**，改成「所有人 + 允许商用」（见 docs/06 第 9 节）。

### 7. 仓库里 400MB 模板资源可清理

`Content/Characters/Mannequins/` 里 Mannequin 的高清贴图占了大部分体积。
但**现在不能删**——角色动画依赖 `SKM_Quinn` 作为隐藏驱动源。
等 M6 换成正式动画方案后再评估。

### 8. Git LFS 决策

仓库当前约 **527MB**（2026-12-16；其中 `Content/Characters/Mannequins/` 模板资产约 388MB、`L_Beach.umap` 11.6MB、`dream_v1.vrm` 15.3MB）。
如果继续加资产，克隆会变慢。M6 时决定：启用 LFS / 清理模板资产 / 把大文件放 Release。
（`.gitattributes` 里的 LFS 规则已备好、默认注释；**须在首次大量二进制提交前决定**，事后改要重写历史。）

---

## 已完成（记录一下，别回头返工）

- [x] 环境检查与项目骨架（M0）
- [x] UE 5.4 C++ 工程 + 渲染基线（M1）
- [x] VRoid 角色导入 + MToon 材质修正 + 描边修复（M2）
- [x] 骨骼重定向链路打通 + 运行时重定向跑通（M3）
- [x] 海滩场景 `L_Beach`（沙地/海面/天空/道具/布光/黄昏紫调）（M4）
- [x] 海面 60km + 世界坐标渐变 + 地平线硬带修复 + 沙地真实贴图（M4.5）
- [x] M5 交互：`ADreamInteractableZone` + `ADreamBeachCharacter` + `ADreamBeachHUD`（待 2c 实机确认）
- [x] Water 插件水面：Ocean spline 岛洞真凶 → C++ Landscape → WaterInfo 数值诊断 → 清澈见底 → 淡紫远水
      （docs/10 第 7–9 节；docs/11 第 2 节）
- [x] 经验沉淀（2026-12-16）：`docs/11-踩坑与经验手册.md`、`docs/README.md`、
      `docs/reports/water-plugin/README.md`、`AGENTS.md`、根 README 导航/预览/状态更新
- [x] 自动 Play 截图（`Shot-Play.ps1`：固定机位 / `-WaterDump` / `-PlayerAt`）与编辑器脚本运行器（`Run-EditorScript.ps1`）
- [x] 第五轮（2026-12-17）：弧形岸线（C++ `ShoreBend*`）+ 自建岸线白沫带（`T_FoamMask`/`M_ShoreFoam`/`ShoreFoam`）+
      太阳高光带（Specular/Fresnel/Roughness）；内置 Ocean Foam A/B 后放弃（docs/10 第 10 节；图 22–29）
- [x] 第五轮经验回填：`docs/10` §10、`docs/11` §0/§2.6–2.9/§3.3/§9–10、`AGENTS.md`、本 TODO、图索引
- [x] 第六轮（2026-12-17 晚）：白沫「立体化」v2——插件泡沫图 + 孔洞层 + 厚度 alpha/水膜 + Unlit 假光照浮雕（docs/10 §11；图 30–35）
- [ ] 实机确认 M5 交互（E 键/躺姿）——仍未做（见 2c）

# Water 插件对比图索引（`docs/reports/water-plugin/`）

> 这些图是 **A/B 实验的证据**，不是「好看的截图集」。每张对应一次单变量对照，用来证明/推翻某个结论。
> 完整推理过程见 [`../../10-Water插件.md`](../../10-Water插件.md)（第 2、7、8、9 节）；
> 提炼版经验见 [`../../11-踩坑与经验手册.md`](../../11-踩坑与经验手册.md) 第 2 节。
>
> 说明：
> - 除 `05` 外都是 `-game`（Play）截图，1366×768；`Shot-Play.ps1` 固定机位（参数见 [`10-Water插件.md`](../../10-Water插件.md) §4/§9）。
> - 轮次：**第二轮** = 定位「关 WIT 后干净」；**第三轮** = 找真凶（Ocean spline 岛洞）+ 加 Landscape + 调清；
>   **第四轮** = 远水调成淡紫；**第五轮** = 弧形岸线 + 自建岸线白沫带 + 太阳高光带（22–29）；
>   **第六轮** = 白沫「立体化」重做材质（30–35）；**第七轮** = 白沫动画 v3（36–39）+ 「替换平面海浪」探索；
>   **第八轮** = 自定义朝岸长涌浪 + 浪尖白沫覆盖层 + 湿沙（40–45）；**第九轮** = 水线重做：贴地水膜 + 泡沫团 +
>   湿沙镜面 + 浪冠白线（46–52，见 `../../10-Water插件.md` §14）；**第十轮** = 近岸「浪壁」：会卷的破浪 +
>   白水到岸 + 动图（53–60，见 `../../10-Water插件.md` §15）。
> - 第五轮起「水边玩家机位」的常规构图是 `250,800,165,-8,-90,90` + `-PlayerAt "250,500"`（16/24 同机位，可直接前后对比）。
> - **第九轮起新增「默认第三人称跟随相机」验收机位**：`Shot-Play.ps1 -FollowCam "pitch,yaw" -PlayerAt "x,y"`
>   （用游戏默认的 SpringArm 相机，不再设固定机位；`46/47` 同为 `-FollowCam "-16,-90" -PlayerAt "250,480"`）。
> - 编号 **06–08** 是第三轮中途（沙地法线选错 → 紫斑）的过渡图，已删除，编号保留不复用。
> - 最终参数以 `scripts/ue/water44_landscape.py` 为准；旧图只代表当时状态。

| 文件 | 轮次 | 场景 / 机位 | 证明了什么 |
| --- | --- | --- | --- |
| `01-waterinfo-on-artifact.png` | 第二轮 | `UseWaterInfoTexture=True` + 无 Landscape（Ocean spline 仍是默认 ±100 m 岛洞） | 浅水→深水过渡处的**冰凌伪影**（当时还以为是「无 Landscape」导致） |
| `02-waterinfo-off-clean.png` | 第二轮 | 同一场景，`UseWaterInfoTexture=False` | 伪影消失、水面干净但**发空**（无深度色/无浪纹）→ 冒牌「修好了」 |
| `03-waterinfo-off-wide.png` | 第二轮 | 同上，宽机位 | 同上（大片干净但没信息的水面） |
| `04-baseline-custom-sea.png` | 第二轮 | 自建 `Sea` 基线（玩家机位 `250,4150,150,-4,-90,90`） | 回退后的可玩基线：有海浪纹理、但「假」的内陆海 |
| `05-waterinfo-rt-dump.png` | 第二轮 | 无 Landscape 时导出的 WaterInfo RT（1024²） | 内容基本均匀（fallback `groundZMin=-5010`，depth=5000）→ WaterInfo 无有效地形 |
| `09-landscape-sea-player.png` | 第三轮 | 玩家机位；Landscape + spline 修好 + mask 250 | 冰凌消失；沙底/浅水真实；**远水偏蓝、较浓**（第四轮要改的就是它） |
| `10-landscape-sea-eye.png` | 第三轮 | `250,1500,165,-3,-90,85` | 岸边看海带：近岸青绿、远水蓝紫 |
| `11-landscape-sea-close.png` | 第三轮 | `250,650,110,-12,-90,85` | 贴近水线：清澈度 / 浪纹 / 太阳高光 |
| `12-landscape-sea-wide.png` | 第三轮 | `0,7000,600,-8,-90,75` | 全景：沙地—浅水—远海的过渡 |
| `13-landscape-sea-lookdown-clear.png` | 第三轮 | `250,-1000,250,-30,-90,80`（俯视水面） | **清澈见底**：能看见沙底纹理（Scattering 0.02/0.035/0.055） |
| `14-ab-nolandscape-flooded.png` | 第三轮 A/B | spline 已修好，**删掉 Landscape**，WIT 开 | **没有冰凌**！但整片沙滩被当 5 m 深海淹没（fallback `-5010`/depth 5000）→ 证明「冰凌 ≠ 无 Landscape」；Landscape 负责沙底/水深 |
| `15-ab-scattering-zero-water-clear.png` | 第三轮 A/B | `Scattering=0`，俯视（`250,-1000,250,-30,-90,80`） | 俯视立刻清澈见底 → **Scattering 是浑浊度旋钮**（不是 Absorption） |
| `16-far-lavender-user.png` | 第四轮 | 水边玩家机位 `250,800,165,-8,-90,90` + `-PlayerAt "250,500"` | 新配色：近岸青绿 + 远水**淡紫/长春花蓝**、浪更柔和（对应「远水太浓」的反馈） |
| `17-far-lavender-eye.png` | 第四轮 | `250,1500,165,-3,-90,85` | 平视：近岸青绿 + 远水淡紫 |
| `18-far-lavender-close.png` | 第四轮 | `250,650,110,-12,-90,85` | 贴近水线：柔和浪纹 / 高光 |
| `19-far-lavender-wide.png` | 第四轮 | `0,7000,600,-8,-90,75` | 全景：海色与天空/雾统一 |
| `20-far-lavender-lookdown.png` | 第四轮 | `250,-1000,250,-30,-90,80` | 俯视：仍清澈见底（沙底纹理 + 浪纹） |
| `21-far-lavender-player.png` | 第四轮 | `250,4150,150,-4,-90,90` | 出生点玩家机位最终效果 |
| `22-curved-shore-no-foam-wide.png` | 第五轮 A/B | `0,7000,600,-8,-90,75`（岸线弯曲已生效，**还没加白沫**） | 岸线从「一条直线」变成自然弧线（`SHORE_BEND`，水线 ±2.35m 起伏）；与 `19` 同机位对比 |
| `23-builtin-ocean-foam-crest.png` | 第五轮 A/B | 水边玩家机位；`r.GenerateMeshDistanceFields=True` + `Enable Ocean Foam=True` + `Height Bias=0.8` | 内置海沫**只出浪尖白沫**（整片奶白、浅水青绿被冲淡），不是岸线白沫带 → 放弃内置，改自建（见下） |
| `24-shore-foam-user.png` | 第五轮 | 水边玩家机位 `250,800,165,-8,-90,90` + `-PlayerAt "250,500"` | **最终**：岸线白沫带（自建 `M_ShoreFoam`）+ 弧形岸线 + 太阳高光带；与 `16` 同机位对比 |
| `25-shore-foam-close.png` | 第五轮 | `250,650,110,-12,-90,85` | 贴近水线：白沫蕾丝/孔洞、swash 前缘、高光 |
| `26-shore-foam-eye.png` | 第五轮 | `250,1500,165,-3,-90,85` | 平视：白沫带沿弧线横贯画面，浪/水色/远水淡紫保持 |
| `27-shore-foam-wide.png` | 第五轮 | `0,7000,600,-8,-90,75` | 全景：弧形岸线 + 远处一条白沫线；与 `22` 对比白沫的作用 |
| `28-sun-highlight-lookdown.png` | 第五轮 | `250,-1000,250,-30,-90,80` | 俯视：高光参数调大后的光路更宽更亮；沙底仍清澈可见 |
| `29-shore-foam-player.png` | 第五轮 | `250,4150,150,-4,-90,90` | 出生点玩家机位：整场最终效果（白沫线在远处可见） |
| `30-shore-foam-v2-user.png` | 第六轮 | 水边玩家机位 `250,800,165,-8,-90,90` + `-PlayerAt "250,500"` | **白沫 v2**（插件泡沫图 + 厚度 alpha + 假光照浮雕）：更柔、有明暗；与 `24` 同机位对比 |
| `31-shore-foam-v2-close.png` | 第六轮 | `250,650,110,-12,-90,85` | 贴近水线看白沫质感（与 `25` 对比） |
| `32-shore-foam-v2-side.png` | 第六轮 | **按用户截图构图的侧视**：`-View "-150,500,140,-10,0,60" -PlayerAt "250,500"` | 用户反馈「像贴图/不立体」的同构图对照（太阳在左、人物侧身、大片白沫） |
| `33-shore-foam-v2-wide.png` | 第六轮 | `0,7000,600,-8,-90,75` | 全景：白沫变柔后的整体观感 |
| `34-shore-foam-v2-lookdown.png` | 第六轮 | `250,-1000,250,-30,-90,80` | 俯视：白沫/光路/清澈见底 |
| `35-shore-foam-v2-player.png` | 第六轮 | `250,4150,150,-4,-90,90` | 出生点玩家机位 |
| `36-shore-foam-v3-phases.png` | 第七轮 | 侧视机位 `-View "-150,500,140,-10,0,60"`，Delay 11 / 12.5 / 14 / 15.5 s 四相位 2×2 裁剪 | 动画 v3 的相位对照：非对称 swash + 花纹跟浪头 + 残沫（**动画观感须实机确认**） |
| `37-shore-foam-v3-user.png` | 第七轮 | 水边玩家机位 `250,800,165,-8,-90,90` + `-PlayerAt "250,500"` | 动画 v3 静态观感（与 `30` 对比） |
| `38-shore-foam-v3-side.png` | 第七轮 | 侧视 `-View "-150,500,140,-10,0,60" -PlayerAt "250,500"` | 与用户截图同构图（与 `32` 对比） |
| `39-shore-foam-v3-close.png` | 第七轮 | `250,650,110,-12,-90,85` | 贴近水线（与 `31` 对比） |
| `40-swell-user.png` | 第八轮 | 水边玩家机位 `250,800,165,-8,-90,90` + `-PlayerAt "250,500"` | **第八轮最终**：自定义朝岸涌浪（mask 450 / L=26m / A=60cm）+ 浪尖白沫覆盖层（`M_CrestFoam`）+ 湿沙带 + swash 4.1s；与 `37` 同机位对比 |
| `41-swell-side.png` | 第八轮 | 侧视 `-View "-150,500,140,-10,0,60" -PlayerAt "250,500"` | 与用户截图同构图（与 `38` 对比）：海面波带更明显、岸边有湿沙 |
| `42-swell-eye.png` | 第八轮 | `250,1500,165,-3,-90,85` | 平视：远水淡紫仍在、海面长涌浪 + 细碎浪尖白沫 |
| `43-swell-wide.png` | 第八轮 | `0,7000,600,-8,-90,75` | 全景：整条海岸线的涌浪节奏（与 `33` 对比） |
| `44-swell-close.png` | 第八轮 | `250,650,110,-12,-90,85` | 贴近水线：湿沙/浪尖白沫/水色（与 `39` 对比） |
| `45-swell-phases.png` | 第八轮 | 水边玩家机位，Delay 11 / 12 / 13 / 14 s 四相位 2×2 裁剪（rows 240–600） | swash（4.1s 周期）+ 浪尖白沫随时间的变化（静态图只能看相位；动感需实机确认） |
| `46-shore-before-follow.png` | 第九轮 before | **默认跟随相机**：`-FollowCam "-16,-90" -PlayerAt "250,480"`（= 第八轮结束时的状态） | **对照基线**：水线是一条光滑的几何切线（Ocean 平面 ∩ 沙面）；白沫退走后裸露、突兀（用户划线处） |
| `47-shore-after-follow.png` | 第九轮 **最终** | 同 `46`：`-FollowCam "-16,-90" -PlayerAt "250,480"` | **R9 最终**：贴地水膜条带（`M_ShoreFilm`）+ 不规则进退前缘 + 菜花团泡沫 + 湿沙镜面；水线不再裸露。另有 2–3 道浪冠白线（`M_CrestFoam` 团块化） |
| `48-shore-after-low.png` | 第九轮 **最终** | 低机位靠近水线：`-FollowCam "-8,-90" -PlayerAt "250,360"`（构图接近用户「截断」截图） | 水膜/泡沫团/前缘在近距离的样子（与 `46/47` 同一状态，仅换机位） |
| `49-shore-swash-phases.png` | 第九轮 | 同 `48` 机位，Delay 8.0 / 8.7 / 9.4 / 10.1 / 10.8 / 11.5 s 六相位 2×3 裁剪（rows 390–605） | 一个 4.1s 周期：前缘泡沫带在爬/在退、舌瓣形状在变（静态图只能看相位；动感需实机确认） |
| `50-shore-after-fixed.png` | 第九轮 | 固定机位 `-View "250,800,165,-8,-90,90" -PlayerAt "250,500"`（与 `40` 同机位） | 同机位对比 `40`：岸边青带/硬边 → 水膜+泡沫团；远浪冠白线 |
| `51-shore-after-wide.png` | 第九轮 | `-View "0,7000,600,-8,-90,75"`（与 `43` 同机位） | 全景：岸线水膜带 + 近岸浪冠白线的整体效果 |
| `52-shore-closeup.png` | 第九轮 | 从 `48` 左上裁剪放大（原图 0–760 × 430–590 → 1500×316） | 近看：泡沫团（菜花团 + 孔洞 + 小泡）、水膜渐隐、湿沙过渡（不再是细丝/硬边） |
| `53-breaker-intact-follow.png` | 第十轮 **最终** | `-FollowCam "-16,-90" -PlayerAt "250,480"`，sw≈0.80（实测 0.798） | **R10 最终**：近岸破浪——暗青浪面 + 亮青唇顶 + 唇下暗腔 + 菜花团白帽 + 白水舌；与 `47` 同机位（对比见 `60`）；4.1s 一循环 |
| `54-breaker-intact-low.png` | 第十轮 **最终** | `-FollowCam "-8,-90" -PlayerAt "250,360"`，sw≈0.78（0.779） | 低机位：卷唇/浪壁/暗腔更明显（与 `48` 同机位） |
| `55-breaker-phases-A.png` | 第十轮 | 机位 A；sw=0.45 / 0.58 / 0.66 / 0.74 / 0.80 / 0.84 / 0.88 / 0.94（2×4 裁剪 rows 225–445，每格标 sw） | 一个 4.1s 周期 8 相位：远处小浪 → 涌起 → 卷唇 → 唇下砸白水 → 白水墙 → 白水脊到岸（`Delay = 4.1·sw + 7.438`） |
| `56-breaker-phases-B.png` | 第十轮 | 机位 B；sw=0.30 / 0.42 / 0.54 / 0.66 / 0.78 / 0.84 / 0.90 / 0.96（2×4 裁剪 rows 300–560） | 低机位 8 相位：卷唇/白水墙在低视角下更「墙」 |
| `57-breaker-whitewater-follow.png` | 第十轮 | 机位 A，sw≈0.88（0.881） | 唇下砸完、整面白水 + 暗青水芯（白水墙） |
| `58-breaker-to-shore-follow.png` | 第十轮 | 机位 A，sw≈0.94（0.9395） | 低白水脊（可见峰高 ~38cm）冲到水线，接水膜 foam trail |
| `59-breaker-motion-low.gif` | 第十轮 | 机位 B，**17 帧 ≈ 4.1s 循环**（sw .06→.96 每 .06 一帧 + sw≈.998 收尾；裁剪 rows 280–590 + 标注条，1024×262） | **动图**：一圈完整破浪（比静帧更能判断「像不像浪」）；由 `_downloads/r10_final*.ps1` 逐帧拍 + `_downloads/r10_compose.py` 拼 |
| `60-breaker-before-after.png` | 第十轮 | 左 `47`（R9 最终）/ 右 `53`（R10 最终），同机位 A（缩放 900 宽 + 标注） | 同机位前后：近岸 0–26m 从「平带」→「会卷的破浪」 |
| `61-r11-breaker-phases-A.png` | 第十一轮 **最终** | 机位 A；sw=.45/.58/.70/.78/.84/.88/.92/.95/.98/.99（2×5 裁剪 rows 225–450，每格标实际 sw） | **R11 最终**：8.0s 周期 10 相位——远浪 → 涌起 → 卷唇（唇缘起伏）→ 慢塌（~1s）→ 白水墙 → 白水冲上滩接住泡沫带 → 前缘涨到最高 |
| `62-r11-breaker-phases-B.png` | 第十一轮 **最终** | 机位 B；sw=.62/.70/.78/.84/.88/.91/.93/.95/.97/.98（2×5 裁剪 rows 280–560） | 低机位 10 相位：卷唇 → 碎 → 白水到水线 → 与泡沫带重叠 → 淡出 |
| `63-r11-shore-merge-closeup.png` | 第十一轮 | 机位 A 岸线特写 4 相位（sw≈.92/.95/.98/.99，裁剪 rows 270–480，放大 1.08） | **看接岸**：白水冲上滩、接住并带着前缘泡沫带一起爬（R10 这里两者之间有间隙） |
| `64-r11-motion-low.gif` | 第十一轮 **最终** | 机位 B，**21 帧 ≈ 8.0s 循环**（.05→.68 缓拍 + .74→.988 密拍；裁剪 rows 280–590 + 标注条，1024×约 262） | **动图**：8s 一整轮——放慢后的节奏、先挂后塌、白水→泡沫带一条链（由 `_downloads/r11_final.ps1` 拍 + `_downloads/r11_compose.py` 拼） |
| `65-r11-before-after.png` | 第十一轮 **最终** | 上：`53`（R10）/ R11 A .78；下：`58`（R10）/ R11 A .92（同机位 A） | 同机位前后：上=卷唇从「整齐一条弧」→「唇缘起伏/撕开、塌得慢」；下=到岸从「白水与泡沫带分离」→「白水冲上滩接住泡沫带」 |
| `66-r11-curl-follow.png` | 第十一轮 **最终** | 机位 A，sw≈.78 全图（2.5K 1560 宽） | R11 卷唇（跟随相机 A）：唇前探、唇顶亮青、唇下暗腔、白帽有缺口 |
| `67-r11-curl-low.png` | 第十一轮 **最终** | 机位 B，sw≈.78 全图 | 低机位卷唇（与 `54` 同机位对照） |
| `68-r11-whitewater-follow.png` | 第十一轮 **最终** | 机位 A，sw≈.88 全图 | 白水墙（碎完、铺开）；与 `57` 同相位对照 |
| `69-r12-calm-phases-A.png` | 第十二轮 **最终** | 机位 A；T=10.68/11.4/12.0/12.6/13.2/14.4/16.0/18.2/20.5/21.8（2×5 裁剪 rows 190–450，每格标实际 T） | **R12 平静海面**：12.0s 一轮 10 相位——低潮无泡沫 → 起涨细蕾丝边 → 高潮 e≈75cm → 退潮 → 泡沫消失 |
| `70-r12-calm-phases-B.png` | 第十二轮 **最终** | 机位 B；T≈10.8/11.8/12.8/13.3/14.3/15.8/18.3/20.3（2×4 裁剪 rows 280–590） | 低机位 8 相位：慢涨慢退 + 薄软泡沫边随前缘来去 |
| `71-r12-shore-slow-phases.png` | 第十二轮 **最终** | 机位 A 岸线特写 8 相位（T=11.4→20.5，裁剪 rows 300–520，放大 1.05） | **看退潮泡沫消失**：高潮一圈薄蕾丝白边 → 跟着前缘退 → 变淡 → 几乎没了（`RESIDUAL/TRAIL=0` + `act` 包络） |
| `72-r12-motion-low.gif` | 第十二轮 **最终** | 机位 B，**25 帧 = 12.0s 循环**（T=10.3→22.3 每 0.5s 一帧；裁剪 rows 280–600 + 标注条，1024×约 262） | **动图**：12s 一整轮慢涨慢退——细小波纹 + 缓波；泡沫只在前缘一条薄软白边、退潮消失（`_downloads/r12_final.ps1` + `r12_compose.py`） |
| `73-r12-before-after.png` | 第十二轮 **最终** | 上：`66`（R11）/ R12 A 高潮；下：`58`（R11）/ R12 A 低潮（同机位 A） | R11→R12：大浪卷唇→平静细纹；白水到岸/残沫→低潮干净水线（R11 保留：`DREAM_BRK_ENABLE=1` 可切回） |
| `74-r12-calm-peak-A.png` | 第十二轮 **最终** | 机位 A，T≈13.2s（高潮）全图 | R12 主静帧：细碎小波纹 + 缓长波 + 薄软蕾丝泡沫边 |
| `75-r12-calm-low-A.png` | 第十二轮 **最终** | 机位 A，T≈10.68s（低潮）全图 | 低潮：**无泡沫**——只剩水膜边 + 湿沙（对照用户「白沫不会消失」） |
| `76-r12-calm-peak-B.png` | 第十二轮 **最终** | 机位 B，T≈13.3s（高潮）全图 | 低机位高潮：泡沫薄边 / 细小波纹 / 缓波 |
| `77-r12-calm-high-view.png` | 第十二轮 | 高机位 `-View "250,800,165,-8,-90,90" -PlayerAt "250,500"`，T≈13.2s | 近似用户截图构图：远海不变、中段无浪壁无粘液、岸线泡沫很薄 |
| `78-r12-calm-low-B.png` | 第十二轮 **最终** | 机位 B，T≈10.8s（低潮）全图 | 低潮全图：泡沫消失、水膜边 + 湿沙 + 细纹 |
| `79-r13-foam-sometimes-A.png` | 第十三轮 **最终** | 机位 A 2×2：T≈13.2 高潮（gate .30 半量）/ T≈25.2 高潮（gate 0 **没有泡沫**）/ T≈37.2 高潮（gate 1 满量）/ T≈34.68 低潮 | **R13「时有时无」**：36s 慢门（3 个 12s 浪周期：半量→没有→满量）；裁剪 rows 225–470 |
| `80-r13-shallow-before-after.png` | 第十三轮 **最终** | 机位 A 高潮同潮位：上 R12（图 74）vs 下 R13（T≈37.2），裁剪 rows 290–520 | **R13 浅水更平静/更清澈**：mask 650（浅水更早衰减）+ Scattering×.55 + 水侧水膜 α 1.0→.55 → 水膜更透、可见沙底/湿沙、浅水波更小 |
| `81-r13-calm-peak-A.png` | 第十三轮 **最终** | 机位 A，T≈37.2s 高潮·满量泡沫 全图 | R13 主静帧（满量轮） |
| `82-r13-calm-no-foam-A.png` | 第十三轮 **最终** | 机位 A，T≈25.2s 高潮·**没有泡沫** 全图 | R13：「某些时候干脆没有」——高潮但只有水膜边 |
| `83-r13-calm-low-A.png` | 第十三轮 **最终** | 机位 A，T≈34.68s 低潮 全图 | 低潮：无泡沫、水膜退到最低 |
| `84-r13-calm-peak-B.png` | 第十三轮 **最终** | 机位 B，T≈37.2s 高潮·满量 全图 | 低机位：薄软泡沫边 / 更透的浅水 |
| `85-r13-calm-no-foam-B.png` | 第十三轮 **最终** | 机位 B，T≈25.2s 高潮·无泡沫 全图 | 低机位「没有泡沫」那一轮 |
| `86-r13-calm-low-B.png` | 第十三轮 **最终** | 机位 B，T≈34.68s 低潮 全图 | 低机位低潮 |
| `87-r14-before-after-deep.png` | 第十四轮 **最终** | 深水同机位 `-FollowCam "-16,-90" -PlayerAt "250,-1500" -Delay 12.59`：上 R13（有 `M_CrestFoam`）/ 下 R14（撤掉） | **R14 去掉「乳白色效果」①**：水面上的浪冠白沫覆盖层——走到及膝深水里的一整片乳白团块（用户截图那种）→ 干净青绿水 + 细纹 |
| `88-r14-before-after-A.png` | 第十四轮 **最终** | 机位 A 高潮：上 `81`（R13 满量）/ 下 R14 A 高潮 | **R14 去掉「乳白色效果」②**：岸边 `M_ShoreFilm` 泡沫（蕾丝边）+ 远海浪冠白线 → 只剩淡蓝水膜 + 湿沙；远海白线也没了 |
| `89-r14-nofoam-A-peak.png` | 第十四轮 **最终** | 机位 A，T≈13.2 高潮 全图（无任何泡沫） | R14 主静帧：纯净水色 + 细纹 + 淡蓝水膜边 |
| `90-r14-nofoam-A-low.png` | 第十四轮 **最终** | 机位 A，T≈10.68 低潮 全图 | 低潮无泡沫（水膜边 + 湿沙） |
| `91-r14-nofoam-B-peak.png` | 第十四轮 **最终** | 机位 B，T≈13.2 高潮 全图 | 低机位无泡沫 |
| `92-r14-nofoam-H.png` | 第十四轮 **最终** | 高机位 `-View "250,800,165,-8,-90,90"`，T≈13.2 | 高机位无泡沫 |
| `93-r14-nofoam-shallow.png` | 第十四轮 **最终** | 浅水近景 `-FollowCam "-16,-90" -PlayerAt "250,-160"`，T≈13.2 | 浅水近景：没有泡沫团块，只剩水与细纹+水膜 |

## 复现 / 重拍

```powershell
# 0) 第五轮改了 C++（DreamLandscapeBuilder 加了 ShoreBend 参数；第八轮又加了 DreamShoreWaves / DreamMaterialTools；
#    第十轮 GameMode 截图日志加 WorldTime）→ 先编译一次
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Rebuild-Project.ps1 -Force

# 1) 重建水+地形+岸线水膜+浪尖白沫+浪壁+湿沙（一条命令：Landscape / Ocean / WaterZone / M_Sand_Final /
#    MI_Ocean_Beach_Landscape → 末尾自动 exec water53_shorefilm.py（M_ShoreFilm + SM_ShoreFilmStrip + ShoreFilm）
#    + water52_crestfoam.py（M_CrestFoam + SM_CrestFoamGrid + CrestFoamOverlay）
#    + water54_breaker.py（M_BreakerWall + SM_BreakerRibbon + BreakerWall））
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 `
    -Script scripts\ue\water44_landscape.py -DoneFile _downloads\p93_done.txt

# 1a) 只重做岸线水膜（第九轮；改 water53 常量后）。若改了贴图/网格先重新生成：
#     python scripts\gen_foam_clump.py     -> T_FoamClump.png   （菜花团泡沫，1024²）
#     python scripts\gen_shore_noise.py    -> T_ShoreNoise.png  （前缘 1D 噪声，512×8）
#     python scripts\gen_shore_strip_obj.py-> SM_ShoreFilmStrip.obj（贴地条带）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 `
    -Script scripts\ue\water53_shorefilm.py -DoneFile _downloads\p110_done.txt

# 1b) 旧岸线白沫平面（第八轮及以前；回退用：会重新建 ShoreFoam 平面，需先删 ShoreFilm actor）
#     python scripts\gen_foam_mask.py ; water50_shorefoam.py

# 1c) 只重做浪尖白沫覆盖层（改 M_CrestFoam 常量 / 重生成网格时；网格源 OBJ：python scripts\gen_foam_grid_obj.py）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 `
    -Script scripts\ue\water52_crestfoam.py -DoneFile _downloads\p109_done.txt

# 1d) 只重做近岸浪壁（第十轮；改 water54 常量后）。网格源：python scripts\gen_breaker_ribbon_obj.py → SM_BreakerRibbon.obj
#     env：DREAM_BRK_DEBUG=1..8（u/sw/z/H 灰度、只要水体、隐藏、只要泡沫、灰模）、DREAM_BRK_FREEZE=<秒>、
#     DREAM_BRK_HMAX / EMAX / WF / DROP / BRK0 / BRK1 / T0 …（测完必须不带 env 重跑还原）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 `
    -Script scripts\ue\water54_breaker.py -DoneFile _downloads\p111_done.txt

# 1e) R10 多相位 / GIF 的拍法：Delay ≈ 4.1·sw + 7.438（实测 WorldTime ≈ Delay + 0.61）；
#     sw = (WorldTime + 0.02)/4.1 + 0.0322 (mod 1)。例：sw=0.80 → Delay 10.72；sw=0.78 → 10.64
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -FollowCam "-16,-90" -PlayerAt "250,480" -Name "r10_A80" -Delay 10.72
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 -FollowCam "-8,-90" -PlayerAt "250,360" -Name "r10_B78" -Delay 10.64
# 55/56 相位条带：A sw=.45/.58/.66/.74/.80/.84/.88/.94；B sw=.30/.42/.54/.66/.78/.84/.90/.96
# 59 GIF：B sw=.06→.96 每 .06 一帧 + sw≈.998 收尾共 17 帧；_downloads\r10_compose.py 按实测 sw 的
#         Δsw×4.1s 设帧时长、裁剪/缩放/加标注条 → 59-breaker-motion-low.gif

# 1e2) R11（第十一轮，2026-12-20 深夜）：
#   water54 周期 8.0s + 非线性 yc + 唇形噪声；water53 前缘重定时（SWASH_PERIOD 8.0 / RISE .1375 / PHASE .0431 / EDGE_SPAN 76 / FOAM_EDGE_AHEAD 55）；
#   网格 x 0.5m×40 行（重生成：python scripts\gen_breaker_ribbon_obj.py → SM_BreakerRibbon.obj，40,040 顶点）
#   相位：Delay ≈ 8.0·sw + 7.39（WorldTime≈Delay+.61；x=250 peel=.0362 → sw=frac(WorldTime/8+.0362)）
#   重拍 61–68：powershell -File _downloads\r11_final.ps1（A 10 相位 + B 10 相位 + B GIF 21 帧）
#                python _downloads\r11_compose.py（拼图/对比/GIF）
#   飞沫带（试验、默认关）：DREAM_BRK_SPRAY=1 才会建 SM_BreakerSpray/M_BreakerSpray/BreakerSpray；默认只清理旧 actor
#   （原因未定位：独立 spray actor 一进场整屏白幕 → docs/10 §16.5；不要在没有把关截图的情况下打开它）

# 1e3) R12（第十二轮「平静海面」，2026-12-21 夜）：
#   浪壁默认撤下：water54 默认（DREAM_BRK_ENABLE != 1）只删 BreakerWall actor、不建材质；=1 可放回 R11 浪壁
#   （完整 R11 = 提交 d78f95b；R12 的 water53 已改 12s 时序，单放浪壁会不同步）
#   water53：SWASH_PERIOD 12.0 / RISE .21 / PHASE .0657 / EDGE_XSHIFT .60 / EDGE_MIN 30 / EDGE_SPAN 45；
#            FOAM_EDGE_AHEAD 24 / RAMP 26 / TAIL 20 / THR .93 / SOFT .20 / OPACITY .82；TRAIL_GAIN 0 / RESIDUAL 0；
#            main_code 加 act=smoothstep(.06,.45,(E−EDGE_MIN)/EDGE_SPAN) → covFront*=act; foam*=act
#   Ocean 涟漪：DREAM_SWELL="swell_wavelength=2600;swell_amplitude=60;swell_steepness=0.32;direction_spread_scale=1;ripple_count=6;ripple_min_wavelength=150;ripple_max_wavelength=520;ripple_amplitude=3.0;ripple_steepness=0.08;ripple_direction_spread_deg=40;wind_angle_deg=90;seed=17"
#               → water51_swell.py → water52_crestfoam.py（读 12 条波）
#   MIC 近景法线：DREAM_MIC2="sc:Default Near Normal Strength=0.60;sc:Default Near Water Scale=380"
#               （Distant 保持 .30/.25；只传 DREAM_MIC2 时 water51 不重建波）
#   相位：Delay = T − 0.61（T 为 12s 周期的小数秒；低潮 T≈10.68、峰值 T≈13.2；<6 加 12）
#   拍法：powershell -File _downloads\r12_final.ps1（A 10 相位 + B GIF 25 帧 + 高机位 2 张）
#         python _downloads\r12_compose.py（69–78 拼图/对比/GIF）
#   verify：_downloads\verify_r12.py（BreakerWall=False、ripple 6/150/520/3.0/.08/40、MIC .60/380、mask 450）

# 1e4) R13（第十三轮微调，2026-12-22 夜）：
#   water53：泡沫 36s 慢门 FOAM_GATE_PERIOD=36 / PHASE=.9 / X=2400
#            （gate=smoothstep(.30,.62,.5+.5sin(2πT/36+.9+WP.x/2400)); act*=gate → T13.2 半量 / 25.2 没有 / 37.2 满量）
#            FILM_SEA_OP=.55（filmA = filmSea*filmEdge*lerp(FILM_SEA_OP, THIN, …)：水侧水膜 alpha 1→.55）
#   Ocean：target_wave_mask_depth 450→650（DREAM_MASK_DEPTH=650 跑 water51）
#   MIC：vec:Scattering=0.011,0.019,0.030,0.5（×.55）；Fresnel .55 / Spec .65 / Roughness .06 不动；
#        Near .60 / 380 不动；主涌浪 2600/60/.32、涟漪 6/150–520/3.0/.08/40 不动
#   拍法：r12_sweep.ps1 -Cam A -Times "13.2,25.2,37.2,34.68" -Tag r13；-Cam B -Times "25.2,34.68,37.2" -Tag r13b
#         （Delay=T−0.61；T=37.2 → Delay 36.6 → 截图耗时 ~48s）
#   python _downloads\r13_compose.py（79–86）；verify：_downloads\verify_r13.py（mask 650 / Scattering / actors）
#   本轮没拍新 GIF（36s 慢门 + 静态通透用静帧更合适；R12 GIF 72 仍作 12s 水膜节奏参考）

# 1e5) R14（第十四轮，2026-12-26 夜）：「乳白色效果暂时先全都去掉」——只两个默认关的开关
#   water52_crestfoam.py：DREAM_CREST_ENABLE（默认 0）→ 只删 CrestFoamOverlay actor、不建材质；=1 重建（读 12 波）
#   water53_shorefilm.py：SHORE_FOAM_ENABLE=1.0 if DREAM_SHORE_FOAM=="1" else 0.0（默认 0）→ act*=0，岸边泡沫全关；水膜/湿沙/前缘保留
#   复现用户截图机位：-FollowCam "-16,-90" -PlayerAt "250,-1500" -Delay 12.59（及膝深）
#   拍 before：$env:DREAM_CREST_ENABLE="1"; water52 → 拍 → 不带 env 再跑 water52（撤）
#   拍 after：r12_sweep.ps1 -Cam A/B/H -Times "13.2"(A 加 10.68) -Tag r14；Shot-Play -PlayerAt "250,-1500"/"250,-160"
#   python _downloads\r14_compose.py → 87/88 + 89–93；verify：_downloads\verify_r14.py
#   恢复：DREAM_CREST_ENABLE=1 → water52；DREAM_SHORE_FOAM=1 → water53

# 1f) 调浪/ mask / MIC 的单步调参器（env 驱动；例：换涌浪参数、改 mask）—— 不会重建地形
$env:DREAM_SWELL="swell_wavelength=2600;swell_amplitude=60;swell_steepness=0.32"
$env:DREAM_MASK_DEPTH="450"
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 `
    -Script scripts\ue\water51_swell.py -DoneFile _downloads\p101_done.txt
# （用 water51 改完浪之后，要再跑一次 water52，让 M_CrestFoam 的 HLSL 跟上新的波列；water52 会自动读 Ocean 的波）

# 2) 固定机位截图（例：第五轮的水边玩家机位）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 `
    -View "250,800,165,-8,-90,90" -Name "shore_foam_user" -Delay 12 -PlayerAt "250,500"

# 2b) 第九轮起：默认第三人称跟随相机（-View 换成 -FollowCam "pitch,yaw"）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 `
    -FollowCam "-16,-90" -PlayerAt "250,480" -Name "r9_follow" -Delay 8
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 `
    -FollowCam "-8,-90" -PlayerAt "250,360" -Name "r9_low" -Delay 8

# 3) 加 -WaterDump 可同时打印 WaterInfo 数值 / spline / MID 参数，并导出 Saved/WaterDump/waterinfo.png
```

各机位含义见 [`../../10-Water插件.md`](../../10-Water插件.md) §4；调参入口见 [`../../10-Water插件.md`](../../10-Water插件.md) §9 与
[`../../11-踩坑与经验手册.md`](../../11-踩坑与经验手册.md) §10。

> 这些截图由项目内的 `Shot-Play.ps1` 自动生成，随文档以 CC BY 4.0 发布（见根目录 License）；如引用请注明项目。

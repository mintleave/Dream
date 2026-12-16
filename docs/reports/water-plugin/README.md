# Water 插件对比图索引（`docs/reports/water-plugin/`）

> 这些图是 **A/B 实验的证据**，不是「好看的截图集」。每张对应一次单变量对照，用来证明/推翻某个结论。
> 完整推理过程见 [`../../10-Water插件.md`](../../10-Water插件.md)（第 2、7、8、9 节）；
> 提炼版经验见 [`../../11-踩坑与经验手册.md`](../../11-踩坑与经验手册.md) 第 2 节。
>
> 说明：
> - 除 `05` 外都是 `-game`（Play）截图，1366×768；`Shot-Play.ps1` 固定机位（参数见 [`10-Water插件.md`](../../10-Water插件.md) §4/§9）。
> - 轮次：**第二轮** = 定位「关 WIT 后干净」；**第三轮** = 找真凶（Ocean spline 岛洞）+ 加 Landscape + 调清；
>   **第四轮** = 远水调成淡紫。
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

## 复现 / 重拍

```powershell
# 1) 重建水+地形（会删除并重建 BeachLandscape / Ocean / WaterZone，重建 M_Sand_Final、MI_Ocean_Beach_Landscape）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ue\Run-EditorScript.ps1 `
    -Script scripts\ue\water44_landscape.py -DoneFile _downloads\p93_done.txt

# 2) 固定机位截图（例：第四轮的水边玩家机位）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Shot-Play.ps1 `
    -View "250,800,165,-8,-90,90" -Name "far_lavender_user" -Delay 12 -PlayerAt "250,500"

# 3) 加 -WaterDump 可同时打印 WaterInfo 数值 / spline / MID 参数，并导出 Saved/WaterDump/waterinfo.png
```

各机位含义见 [`../../10-Water插件.md`](../../10-Water插件.md) §4；调参入口见 [`../../10-Water插件.md`](../../10-Water插件.md) §9 与
[`../../11-踩坑与经验手册.md`](../../11-踩坑与经验手册.md) §10。

> 这些截图由项目内的 `Shot-Play.ps1` 自动生成，随文档以 CC BY 4.0 发布（见根目录 License）；如引用请注明项目。

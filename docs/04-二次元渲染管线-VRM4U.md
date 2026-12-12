# 二次元渲染管线（VRoid → VRM4U → UE 5.4）

> 这一段是整个项目**最容易卡住**的地方，也是新手放弃率最高的地方。
> 本文按「先能正确显示 → 再调出风格」两阶段写，别一开始就追求最终效果。

---

## 一、原理：为什么需要 VRM4U

| 名词 | 是什么 |
| --- | --- |
| **VRM** | 日本 VR 社区的标准 3D 人形格式（`.vrm`），本质是「glTF + 人形骨骼规范 + 卡通材质（MToon）」。 |
| **MToon** | VRM 专用的卡通着色模型：只有明暗两阶、有描边、有边缘光，**不是** UE 的 PBR 材质。 |
| **VRM4U** | 开源插件（MIT），把 `.vrm` 翻译成 UE 能懂的：骨骼网格 + 骨骼 + 材质 + 表情（Morph Target）+ 头发物理。 |

**如果没有 VRM4U**：你得用 Blender 手工烘焙、重做材质、重绑骨骼，工作量翻十倍。

GitHub：https://github.com/ruyo/VRM4U

---

## 二、阶段 A：先让角色正确显示（M2 的前半段）

### A1. 装 VRM4U

**已经帮你装好了**（2026-12-13，版本 `v1.2026.12.11`，对应 UE 5.4）。

装在哪：`DreamBeach\Plugins\VRM4U\`（175MB，**不进 Git 仓库**）

换电脑或别人克隆了仓库怎么装？一条命令：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Install-VRM4U.ps1
```

脚本会自动：读 `.uproject` 的引擎版本 → 探测 Clash 代理 → 从 GitHub 拉最新对应版本的包 → 解压到位。

> 手动装也行：从 https://github.com/ruyo/VRM4U/releases 下 `VRM4U_5_4_*.zip`，
> 解压后把 `Plugins\VRM4U` 放到 `DreamBeach\` 下。
> **注意**：不要放进引擎安装目录（`D:\Epic Games\UE_5.4\Engine\Plugins`），
> 放工程目录才能随仓库/换机一起带走。

启用：工程里已写入 `DreamBeach.uproject`（`"Name": "VRM4U", "Enabled": true`），
首次打开编辑器会提示「VRM4U 模块缺失，是否重新编译」→ 选**是** → 等 1~3 分钟。

### A2. VRoid Studio 导出（关键设置）

在 VRoid 里捏完人后：**导出（Export）→ VRM**

| 设置 | 建议 | 原因 |
| --- | --- | --- |
| 格式 | **VRM 0.x**（若只有 1.0 也行） | 0.x 兼容性最好，MToon 参数最全 |
| 纹理尺寸 | 2048 | 4096 会吃显存，2048 已经够清晰 |
| 面数 | 标准（不要拉到最高） | 8GB 显存，角色 3~5 万面足够 |
| 表情（Expression） | 至少保留：眨眼、笑、怒、悲、惊讶 | 后续做表情演出 |
| 头发物理（SpringBone） | 开启 | VRM4U 会转成 UE 的物理资产 |
| 材质数 | 尽量合并（≤ 8 个） | 每个材质一次 DrawCall，多了掉帧 |

> 导出后得到一个 `.vrm`，一般 10~40MB。**这个文件可以进仓库**（你自己做的，有权发布）。
> 但建议超过 20MB 时启用 Git LFS，见 `.gitattributes`。

### A3. 导入 UE

> **试过并放弃了自动化**：用 `UnrealEditor-Cmd.exe -run=pythonscript` 无界面导入会崩溃。
> 崩溃点固定在同一处：`UVRM4UImporterFactory::FactoryCreateBinary()` → `UnrealEditor-TextureEditor.dll`。
> VRM4U 生成纹理时要调用编辑器模块，而 commandlet 模式里没有这些模块。
> **所以导入这一步必须在图形界面里手动拖**，一次 3 秒，别去自动化它。

操作：

1. 打开工程（`scripts\Open-Project.cmd`）
2. 内容浏览器（Content Browser）里展开 `Content/Characters/Dream`
3. 从资源管理器把 `D:\Project\Dream\SourceArt\Character\dream_v1.vrm` **拖进**这个文件夹
4. 弹出导入选项，**重点勾这几个**：

| 选项 | 值 | 说明 |
| --- | --- | --- |
| Skeleton / 骨骼 | 新建 | 第一次导入新建一套 |
| Import Uniform Scale | **100**（若角色只有拇指大小就改成 100） | VRM 用米，UE 用厘米 |
| Material Type | **MToon**（VRM4U 提供的卡通材质） | 不要选 PBR，会变成塑料感 |
| Generate Physics Asset | 勾选 | 头发/裙子物理 |
| Import Morph Target | 勾选（默认） | 表情依赖它 |

3. 导入后你会得到这些资产（名字可能带前缀）：
   - `XXX_SkeletalMesh`（角色本体）
   - `XXX_Skeleton`
   - `XXX_PhysicsAsset`
   - 一堆 `MI_XXX` 材质实例
   - `XXX_AnimBP`（VRM4U 给的示例动画蓝图，可选）

### A4. 正确性检查表（导入完立刻过一遍）

在场景里拖一个角色进去，逐项确认：

- [ ] **大小正常**：身高约 1.5~1.6 米（跟 UE 第三人称小人对比）
- [ ] **颜色正常**：皮肤不发灰、头发不是纯黑、衣服颜色与 VRoid 里一致
- [ ] **脸没有翻面**：从正面能看到五官，不是后脑勺
- [ ] **描边存在**：轮廓有一圈深色线（VRoid 里通常默认开）
- [ ] **头发半透明正常**：没有黑块 / 排序错乱
- [ ] **表情能驱动**：在 Skeletal Mesh 编辑器里拖动 Morph Target，脸会变

> **任何一项不对，先别继续往下做。** 把截图发我，我按 `docs/04` 末尾的排查表一个个定位。

---

## 三、阶段 B：调出「动画截图」的质感

参考图的关键特征（我拆给你们的美术目标）：

| 特征 | 技术手段 |
| --- | --- |
| 明暗只有 2~3 阶，色块干净 | 卡通 ramp 材质 / MToon 的 shade 参数 |
| 轮廓有一圈深色描边 | 反向法线壳（Inverted Hull）或材质描边 |
| 边缘有亮光（头发、肩膀） | 边缘光（Rim Light / Fresnel） |
| 整体柔和、不过曝 | 固定曝光 + 轻微 Bloom + 低对比 |
| 阴影偏蓝紫，不是纯黑 | 阴影色染色（Shade Color 设成低饱和蓝紫） |
| 背景虚化 | 大光圈景深（后处理 Depth of Field） |

### B1. 卡通材质的两条实现路线

**路线一：直接用 VRM4U 的 MToon 材质（推荐先走这条）**

导入后每个材质实例（`MI_*`）上通常有这些参数可调：

- `Shade Color` / 阴影色：设成低饱和的蓝紫（例如 `#8a8fb5`），不要纯黑
- `Shading Toony` / 色阶硬度：调高 → 分界更硬，更像动画
- `Shading Shift` / 明暗偏移：微调整体亮度
- `Outline` 相关：宽度、颜色
- `Rim` 相关：边缘光强度、颜色

> 打开材质实例，勾选「参数」全部显示，逐个试。**改动微调后再看，不要一次拉满。**

**路线二：自建 Unlit 卡通材质（M4 打磨阶段再做）**

适合「完全可控」的需求：用 `Unlit` + `VertexNormalWS` 做菲涅尔边缘光 + `Custom` 节点写色阶函数。
好处是不受 MToon 参数限制，坏处是要自己写。到那一步我给你完整的材质节点图。

### B2. 描边：三种做法，按复杂度排

| 做法 | 效果 | 成本 | 建议 |
| --- | --- | --- | --- |
| **反向法线壳** | 最稳，风格化强 | 每个模型多一次 DrawCall | ✅ **首选** |
| 后处理边缘检测（Sobel） | 场景整体描边 | 一次全屏 Pass | 可选，适合整体统一 |
| 材质内菲涅尔 | 只在边缘出现，容易糊 | 便宜 | 仅作辅助 |

反向法线壳的做法（M4 再实现）：
1. 复制角色网格 → 材质设为 `Unlit` + 纯色（深蓝黑，如 `#1b1f3a`）
2. 材质里让顶点沿法线外扩：`World Position Offset = Normal * OutlineWidth`
3. 剔除正面（Two Sided + 只渲染背面），打开「反转剔除」
4. 描边颜色的明度要跟背景协调，纯黑会显得脏

### B3. 灯光：三点布光就够

| 灯 | 类型 | 参数建议 |
| --- | --- | --- |
| 主光 Key | 定向光（Directional） | 强度 3~5，暖白（#fff4e6），角度 35° 侧上方 |
| 补光 Fill | 定向光或天光 | 强度 0.5~1，冷蓝（#cfe3ff），从反方向 |
| 轮廓光 Rim | 定向光（从背后打） | 强度 2~3，纯白，勾出发丝边缘 |
| 环境 | 天空光（Sky Light）+ 体积云天空 | 见 M4 |

> 卡通渲染**不需要**真实 GI。把天光强度压低，靠这三盏灯定调，画面立刻「动画」起来。

---

## 四、表情与口型（M5 之后可选）

1. 导入后 `Morph Target` 列表里会有 `Fcl_*` 之类的名字（VRoid 命名）。
2. 用动画蓝图（AnimBP）的 `Modify Curve` 或蓝图 `Set Morph Target` 驱动。
3. 眨眼：做一个 3~5 秒循环的 Timeline，随机间隔触发眨眼 Morph。
4. 说话：把口型 Morph 与音频振幅挂钩（可选，本项目优先级低）。

---

## 五、常见问题排查表

| 现象 | 最可能的原因 | 处理 |
| --- | --- | --- |
| 角色只有拇指大小 | VRM 用米、UE 用厘米 | 重新导入，`Import Uniform Scale = 100` |
| 角色巨大（像怪兽） | 同上，方向相反 | 缩放改 1 或 0.01 试 |
| 整体发灰、发白 | 曝光过高 / Bloom 过强 / 纹理色彩空间错 | 关自动曝光，Bloom 降到 0.3，检查纹理是否 sRGB |
| 全身纯黑 | 材质没转换成功 | 确认导入时 Material Type 选的是 MToon |
| 头发/裙子边缘有黑块 | 半透明排序 + 背面剔除 | 材质改 `Masked`，勾 `Two Sided` |
| 脸是后脑勺 | 导入朝向问题 | 旋转角色 180°，或在 VRoid 里确认朝向 -Z |
| 描边消失 | VRM4U 描边参数为 0 | 材质实例里找 Outline 相关参数拉起来 |
| 表情不动 | Morph Target 没导入 / AnimBP 没驱动 | 检查 Skeletal Mesh 的 Morph 列表 |
| 头发穿模（不动） | 物理资产没生成 | 确认 import 时勾了 Generate Physics Asset |
| 动画抖动/滑步 | 重定向后根运动设置错 | 见 M3 的 IK Retarget 章节 |

---

## 六、这一阶段的验收（M2 结束标志）

- [ ] 角色能在场景里走动，脚踩在沙子上不悬空也不陷进地面
- [ ] 正对着看，五官清晰、颜色正确、有描边
- [ ] 转身时头发和裙子有物理摆动
- [ ] 表情 Morph 能驱动
- [ ] 1080p 下帧率不低于 55

达成这五条，M2 就算过。**先别管"够不够美"，M4 才是调美术的时候。**

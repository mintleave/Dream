# CREDITS · 第三方资产致谢

> 本项目**只收录**可以随开源工程一起分发的资产。
> Mixamo 动画、Megascans 材质、Epic 商城资产等「不能再分发」的内容不在此列，
> 它们的使用方式写在 `docs/assets/` 的获取说明里。

---

## 当前使用的第三方资产

| 资产 | 作者 | 来源 | 许可证 | 修改说明 |
| --- | --- | --- | --- | --- |
| VRM4U（插件，不随仓库分发） | ruyo | https://github.com/ruyo/VRM4U | MIT | 未修改，由 `scripts/Install-VRM4U.ps1` 自动安装 |
| Epic 第三人称模板（Mannequin 等） | Epic Games | UE 5.4 内置模板 | Unreal Engine EULA | 用作开发期占位角色，发布前替换为 VRoid 角色 |
| 椰子树 ×3（tree_palm / tree_palmBend / tree_palmDetailedTall） | Kenney | https://kenney.nl/assets/nature-kit | **CC0 1.0** | 仅放大 4 倍适配比例 |
| 岩石（rock_largeA） | Kenney | https://kenney.nl/assets/nature-kit | **CC0 1.0** | 仅缩放与旋转 |
| 长椅带坐垫（benchCushionLow） | Kenney | https://kenney.nl/assets/furniture-kit | **CC0 1.0** | 仅缩放 |
| 沙滩贴图（Ground054 Color / NormalGL） | ambientCG | https://ambientcg.com/view?id=Ground054 | **CC0 1.0** | 平铺 110 次、基色向白沙提亮、乘暖色补偿 |

> Kenney 的素材为 CC0（公共领域），**不强制署名**，此处列出仅为尊重作者与方便追溯。
> 源文件位置：`SourceArt/Environment/kenney/`，导入目标：`/Game/Environment/Meshes`
>
> ambientCG 的贴图为 CC0，源文件位置：`SourceArt/Environment/ambientcg/Ground054/`，
> 导入目标：`/Game/Environment/Textures`（1K JPG，只取了 Color 与 NormalGL 两张）。

---

## 贡献者

| 名字 | 角色 |
| --- | --- |
| （你的名字） | 项目经理 / 美术总监 |
| DeepSeek Harness | 技术总监 / 自动化工程 |

---

## 规则（给未来的贡献者看）

1. 新增任何第三方资产，必须在本表加一行：**作者名 + 原始链接 + 许可证 + 你改了什么**。
2. 许可证必须是 CC0 / CC BY / MIT / Apache-2.0 之一，或你有明确的书面授权。
3. 不接受来源不明的模型、贴图、音频（包括"网上找的"）。
4. 详细判定规则见 [docs/03-资产合规清单.md](docs/03-资产合规清单.md)。

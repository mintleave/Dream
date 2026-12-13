# Dream · 二次元少女的海滩漫步

一个用 **Unreal Engine 5.4** 制作的「二次元风格角色在海滩自由漫步」的可交互演示工程。

角色由 **VRoid Studio** 制作，通过 **VRM4U** 导入引擎，采用赛璐璐卡通渲染；
场景里有一把沙滩躺椅，走到跟前按 **E** 就能躺下休息。

> 这个项目的另一半目标是：**给第一次接触 UE5 的人一条能走通的路。**
> 所有踩过的坑都写进 `docs/`，所有能自动化的都写进 `scripts/`。

---

仓库地址：<https://github.com/mintleave/Dream>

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

**M4 · 海滩场景**（下一步）

- [ ] 沙地、海面、天空
- [ ] 遮阳伞、躺椅等道具
- [ ] 三点布光 + 卡通投影
- [ ] 对照参考图调氛围

路线图见 [docs/00-项目启动方案.md](docs/00-项目启动方案.md)。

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
├─ docs/                         设计文档与决策记录
│  ├─ 00-项目启动方案.md
│  ├─ 01-硬件评估与性能预算.md
│  ├─ 02-环境配置与代理.md
│  ├─ 03-资产合规清单.md
│  ├─ 04-二次元渲染管线-VRM4U.md
│  ├─ 05-交互设计-躺椅.md
│  ├─ 06-安装与排错.md
│  └─ reports/                   环境自检报告存档
├─ scripts/                      自动化脚本
│  ├─ Check-UE5Environment.ps1   环境自检
│  ├─ Install-VRM4U.ps1          一键装 VRM4U 插件
│  ├─ Rebuild-Project.ps1        命令行重新编译
│  ├─ Open-Project.cmd           用 UE 5.4 打开工程（推荐入口）
│  └─ Run-EnvCheck.cmd           环境自检的双击入口
├─ SourceArt/                    美术源文件（角色 .vrm 等）
├─ art-reference/                美术参考（本地用，不进仓库）
└─ DreamBeach/                   UE 工程（M1 创建）
```

---

## 开发约定

- **提交信息**遵循 Conventional Commits：`feat:` / `fix:` / `docs:` / `chore:` / `art:`
- **每个里程碑结束打一个 tag**：`git tag m1-hello`
- **资产进仓库前先过一遍** [资产合规清单](docs/03-资产合规清单.md)

---

## License

- 源代码：[MIT](LICENSE)
- 原创美术与文档：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 第三方资产：见 [CREDITS.md](CREDITS.md)

本项目不包含 Unreal Engine 源代码。使用本项目需自行安装 Unreal Engine
并遵守 Epic Games 的许可协议。

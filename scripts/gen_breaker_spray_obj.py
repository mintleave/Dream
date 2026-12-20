# -*- coding: utf-8 -*-
"""生成「浪壁飞沫 / 水雾带」参数化 ribbon 网格 SM_BreakerSpray.obj（第十一轮 R11）。

用途：`M_BreakerSpray` 的「飞沫带」——从浪唇尖端向上/向前喷起来的半透明水雾 + 白色飞沫团。
  * X ∈ [-250m, +250m]，每 1.0m 一列（501 列）；
  * v ∈ [0,1]（9 段）→ 写进 UV.y：0 = 唇尖（贴在浪唇上）/ 1 = 飞沫顶端；
  * 顶点底稿只是包围盒（y −15m..+15m、z 0..6m）；真正位置由 M_BreakerSpray 的 WPO 用
    (x=WP.x, v=UV.y, T) 算：从唇尖（yc+LF+E, −10+lipZ−skirt）向上喷 h≈18–96cm、向岸/向前飘一点、加噪声。
  * ★ 飞沫带的**着色只依赖世界位置 (x, z)**（alpha 由世界 z 相对唇尖高度算），不依赖 v →
    UV 被 UE 翻转（v'=1−v）也不影响：带状点集不变、明暗/淡出仍在正确的世界高度。
  * OBJ 的 Y 按老约定取反（UE 导入会把 Y 再翻回来，见 gen_foam_grid_obj.py）。
运行：python scripts/gen_breaker_spray_obj.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "SourceArt", "Environment", "Generated", "SM_BreakerSpray.obj")

X_MIN, X_MAX, X_STEP = -25000.0, 25000.0, 100.0   # 500m 宽，1m 一列 → 501 列
NV = 9                                            # v 0..1，9 段 → 10 行


def main():
    nx = int(round((X_MAX - X_MIN) / X_STEP))
    lines = ["# SM_BreakerSpray: R11 breaker spray/mist ribbon (%d cols x %d rows; x %.0f..%.0f cm)" % (
        nx, NV, X_MIN, X_MAX)]
    lines.append("o BreakerSpray")
    for j in range(NV + 1):
        v = j / NV
        yb = -1500.0 + 3000.0 * v
        zb = 600.0 * v
        for i in range(nx + 1):
            x = X_MIN + i * X_STEP
            lines.append("v %.2f %.2f %.2f" % (x, -yb, zb))     # OBJ Y 取反 → 导入后世界 y=yb
    for j in range(NV + 1):
        v = j / NV
        for i in range(nx + 1):
            lines.append("vt %.6f %.6f" % (i / nx, v))           # UV.y = v（0 唇尖 → 1 飞沫顶）
    lines.append("vn 0.0 0.0 1.0")
    lines.append("s off")
    for j in range(NV):
        for i in range(nx):
            a = j * (nx + 1) + i + 1
            b = a + 1
            c = a + nx + 2
            d = a + nx + 1
            lines.append("f %d/%d/1 %d/%d/1 %d/%d/1 %d/%d/1" % (a, a, d, d, c, c, b, b))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="ascii") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, "%d verts, %d quads" % ((nx + 1) * (NV + 1), nx * NV))


if __name__ == "__main__":
    main()

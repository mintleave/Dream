# -*- coding: utf-8 -*-
"""生成「近岸浪壁」参数化 ribbon 网格 SM_BreakerRibbon.obj（第十轮 R10）。

为什么需要它：浪壁要有一道**会卷的浪唇（overhang）**——高度场（z=f(x,y)）做不出
「浪唇向前探出、悬在浪面之上」的截面。所以用一块 ribbon：
  * X ∈ [-250m, +250m]，每 0.5m 一列（R11：1.25m → 0.5m，才装得下 60–390cm 的唇形噪声）；
  * 每一行是一个截面参数 u∈[0,1]（0=海侧后脚 → 0.26=峰顶 → 0.40=唇顶 →
    0.58=唇尖 → 1.0=岸侧浪脚）。u 写进 UV.y（`vt i/nx, u`）；
  * 网格顶点本身只是一张「斜板」（y = -3200+3600u，z = -1000+2000u）——只为
    给包围盒一个大致范围；真正的世界位置全由 M_BreakerWall 的 WPO（Custom HLSL）
    从 (x=WP.x, u=UV.y, T) 算出来（见 scripts/ue/water54_breaker.py 的 shape_prelude）。

★ 材质里 WPO 与像素着色都从 TexCoord.y 取 u——**UV 被 UE 翻转也没关系**（u'=1-u 只是
  把截面重参数化，点集不变，两端点对调；因为顶点与像素读的是同一份 UV，形状/着色自洽）。
★ x 用世界坐标（WPO 不移动 x）→ 不受 UV 影响。
★ OBJ 的 Y 仍按老约定取反（UE 导入会把 Y 再翻回来；见 gen_foam_grid_obj.py）。
★ 网格的基座 y 范围 [−3200,400] 覆盖浪壁目标 y 范围（dC −2612..0 + bend ±235 + waviness），
  z∈[−1000,1000] 让包围盒覆盖水面上下 → 不会被视锥剔除（另在 actor 上设 bounds_scale=2）。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "SourceArt", "Environment", "Generated", "SM_BreakerRibbon.obj")

X_MIN, X_MAX, X_STEP = -25000.0, 25000.0, 50.0      # cm（500m 宽，0.5m 一列 → 1001 列；R11 加密）
# 截面行：在后坡 / 峰顶 / 唇 / 浪面分段加密（唇与浪面是主角）
U_SEGS = [(0.00, 0.26, 7), (0.26, 0.40, 6), (0.40, 0.58, 12), (0.58, 1.00, 14)]   # R11：33→40 行（唇/浪面更细）
Y_BASE0, Y_BASE1 = -3200.0, 400.0                    # 基座 y（世界，给包围盒用）
Z_BASE0, Z_BASE1 = -1000.0, 1000.0


def u_values():
    out = []
    for a, b, n in U_SEGS:
        for i in range(n + 1):
            u = a + (b - a) * i / n
            if out and abs(u - out[-1]) < 1e-9:
                continue
            out.append(u)
    return out


def main():
    us = u_values()
    nx = int(round((X_MAX - X_MIN) / X_STEP))
    nu = len(us) - 1
    lines = ["# SM_BreakerRibbon: R10 breaking-wave ribbon (%d cols x %d rows; x %.0f..%.0f cm)" % (
        nx, nu, X_MIN, X_MAX)]
    lines.append("o BreakerRibbon")
    for j, u in enumerate(us):
        yb = Y_BASE0 + (Y_BASE1 - Y_BASE0) * u
        zb = Z_BASE0 + (Z_BASE1 - Z_BASE0) * u
        for i in range(nx + 1):
            x = X_MIN + i * X_STEP
            lines.append("v %.2f %.2f %.2f" % (x, -yb, zb))     # OBJ Y 取反 → 导入后世界 y=yb
    for j, u in enumerate(us):
        for i in range(nx + 1):
            lines.append("vt %.6f %.6f" % (i / nx, u))           # UV.y = u（截面参数）
    lines.append("vn 0.0 0.0 1.0")
    lines.append("s off")
    for j in range(nu):
        for i in range(nx):
            a = j * (nx + 1) + i + 1
            b = a + 1
            c = a + nx + 2
            d = a + nx + 1
            lines.append("f %d/%d/1 %d/%d/1 %d/%d/1 %d/%d/1" % (a, a, d, d, c, c, b, b))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="ascii") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, "%d verts, %d quads, u rows=%d" % ((nx + 1) * len(us), nx * nu, len(us)))
    print("u:", ", ".join("%.3f" % u for u in us))


if __name__ == "__main__":
    main()

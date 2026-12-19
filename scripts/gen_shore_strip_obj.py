# -*- coding: utf-8 -*-
"""生成「岸线水膜条带」网格 SM_ShoreFilmStrip.obj（第九轮 R9-1）。

为什么需要它：岸线那层「浅水膜 + 泡沫团」必须**贴着地形走**（z = 沙面 + 2.5cm），
而且沿弯岸线 y = bend(x) 铺开 —— 现在的 `ShoreFoam` 是一个 z=-9.75 的大平面，
平面和沙坡相交，产生自己的硬边（用户红线看到的「截断」之一）。这条带子取代它。

几何：
  * X ∈ [-400m, +400m]，每 2.5m 一列
  * d = y − bend(x) ∈ [-170cm, +180cm]，每 10cm 一行（水线以上 1.8m 到水线下 1.7m）
  * 世界 y = bend(x) + d
  * 世界 z = max(profile(d), -10) + 2.5cm   （水下段夹在水面 -10 之上 2.5cm，防 z-fighting；沙上段贴沙面）
  * profile(d) 与 water44_landscape.py 的 CTRL 同一套剖面
  * 顶点写进 OBJ 时 Y 取反（UE 的 OBJ 导入会把 Y 再翻回来，见 gen_foam_grid_obj.py 的坑）

材质不依赖 UV（全部用 WorldPosition 算 d），vt 只是给导入器看的。
运行：python scripts/gen_shore_strip_obj.py
"""
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "SourceArt", "Environment", "Generated", "SM_ShoreFilmStrip.obj")

X_MIN, X_MAX, X_STEP = -40000.0, 40000.0, 250.0     # cm
D_MIN, D_MAX, D_STEP = -170.0, 180.0, 10.0         # cm
OFFSET_Z = 2.5                                      # cm above sand/water

BEND = dict(A1=180.0, L1=7000.0, P1=0.6, A2=55.0, L2=1900.0, P2=1.1)

# 必须与 water44_landscape.py 的 CTRL 一致（只列水线附近那段即可）
CTRL = [
    (80800.0, 0.0), (6000.0, 0.0), (2000.0, -1.5), (800.0, -4.5), (300.0, -8.0),
    (0.0, -10.0), (-150.0, -13.0), (-400.0, -20.0), (-800.0, -34.0),
    (-1500.0, -62.0), (-3000.0, -112.0), (-6000.0, -195.0),
]


def bend(x):
    return (BEND["A1"] * math.sin(2 * math.pi * x / BEND["L1"] + BEND["P1"]) +
            BEND["A2"] * math.sin(2 * math.pi * x / BEND["L2"] + BEND["P2"]))


def profile_z(d):
    if d >= CTRL[0][0]:
        return CTRL[0][1]
    if d <= CTRL[-1][0]:
        return CTRL[-1][1]
    for i in range(len(CTRL) - 1):
        y0, z0 = CTRL[i]
        y1, z1 = CTRL[i + 1]
        if y1 <= d <= y0:
            t = (d - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t
    return CTRL[-1][1]


def main():
    nx = int(round((X_MAX - X_MIN) / X_STEP))
    nd = int(round((D_MAX - D_MIN) / D_STEP))
    verts = []
    for j in range(nd + 1):
        d = D_MIN + j * D_STEP
        z = max(profile_z(d), -10.0) + OFFSET_Z
        for i in range(nx + 1):
            x = X_MIN + i * X_STEP
            y = bend(x) + d
            verts.append((x, y, z))
    lines = ["# SM_ShoreFilmStrip: shore film strip following y=bend(x)+d  (%d x %d quads, x %.0f..%.0f cm, d %.0f..%.0f cm)" % (
        nx, nd, X_MIN, X_MAX, D_MIN, D_MAX)]
    lines.append("o ShoreFilmStrip")
    for (x, y, z) in verts:
        lines.append("v %.2f %.2f %.2f" % (x, -y, z))      # OBJ Y 取反 → 导入后回到世界 y
    for j in range(nd + 1):
        for i in range(nx + 1):
            lines.append("vt %.5f %.5f" % (i / nx, j / nd))
    lines.append("vn 0.0 0.0 1.0")
    lines.append("s off")
    for j in range(nd):
        for i in range(nx):
            a = j * (nx + 1) + i + 1
            b = a + 1
            c = a + nx + 2
            d_ = a + nx + 1
            lines.append("f %d/%d/1 %d/%d/1 %d/%d/1 %d/%d/1" % (a, a, d_, d_, c, c, b, b))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="ascii") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, "%d verts, %d quads" % ((nx + 1) * (nd + 1), nx * nd))


if __name__ == "__main__":
    main()

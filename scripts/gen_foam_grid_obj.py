# -*- coding: utf-8 -*-
"""生成「浪尖白沫覆盖层」用的细分平面网格（OBJ）。

为什么需要它：M_ShoreFoam 的平面（/Engine/BasicShapes/Plane）只有 1 个四边形 → 没法做逐顶点 WPO。
浪尖白沫要贴着真实浪面起伏，必须有一块足够密的网格，让材质里的 WPO（用同一套 Gerstner 公式）
把每个顶点抬到实际水面高度。

坐标：X ∈ [-XSize/2, +XSize/2]，Y ∈ [-YSize/2, +YSize/2]（单位 cm，原点在网格中心），Z=0。
Actor 的摆放位置在 water52_crestfoam.py（放在 (0, -3000, -10) 左右，覆盖近岸 60~100m）。
默认 2m 一格：600m × 100m → 300 × 50 quads = 15000 quads（30k tris）。
"""
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "SourceArt", "Environment", "Generated", "SM_CrestFoamGrid.obj")

X_MIN, X_MAX = -30000.0, 30000.0   # cm
Y_MIN, Y_MAX = -9000.0, 600.0      # cm  (水线在 y≈0，向海 90m，向岸留 6m 余量)
STEP = 200.0                        # cm per quad → 2m


def main():
    nx = int(round((X_MAX - X_MIN) / STEP))
    ny = int(round((Y_MAX - Y_MIN) / STEP))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = ["# SM_CrestFoamGrid: crest foam overlay grid (%d x %d quads, %.0f x %.0f cm)" % (nx, ny, X_MAX - X_MIN, Y_MAX - Y_MIN)]
    lines.append("o CrestFoamGrid")
    # vertices (1-based in OBJ)
    # 注意：UE 的 OBJ 导入会把 Y 取反（实测 bounds 从 [-9000,600] 变成 [-600,9000]），
    # 所以这里写反号，导入后才是世界坐标 y∈[-9000,600]（水线 y≈0，向海 90m）。
    for j in range(ny + 1):
        y = -(Y_MIN + j * STEP)
        for i in range(nx + 1):
            x = X_MIN + i * STEP
            lines.append("v %.1f %.1f 0.0" % (x, y))
    for j in range(ny + 1):
        for i in range(nx + 1):
            lines.append("vt %.4f %.4f" % (i / nx, j / ny))
    lines.append("vn 0.0 0.0 1.0")
    lines.append("s off")
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i + 1
            b = a + 1
            c = a + nx + 2
            d = a + nx + 1
            # CCW seen from +Z (UE's front face is clockwise, but material is two-sided)
            lines.append("f %d/%d/1 %d/%d/1 %d/%d/1 %d/%d/1" % (a, a, d, d, c, c, b, b))
    with open(OUT, "w", encoding="ascii") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, "%d verts, %d quads" % ((nx + 1) * (ny + 1), nx * ny))


if __name__ == "__main__":
    main()

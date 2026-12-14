# -*- coding: utf-8 -*-
"""可平铺的水面法线贴图（v3：Perlin 梯度噪声）

v2 用的是「值噪声」，cells 太少时每个噪声格就是一块方块 -> 运行时水面变成方块纹。
改用 Perlin 梯度噪声：每个格子放一个随机方向的梯度，平滑插值，
低格数也不会出现方块；同时叠加 4 个倍频。

另外：每个倍频在取梯度前把坐标旋转一个角度，避免所有层都沿 x/y 轴对齐。
"""

import math
import os
import numpy as np
from PIL import Image

SIZE = 1024
OUT = r"D:\Project\Dream\SourceArt\Environment\Generated"
NAME = "T_WaterNormal.png"

rng = np.random.default_rng(20241214)


def fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def perlin_layer(size, cells, cell_scale=1.0, angle=0.0, flip=False):
    """一层可平铺 Perlin 噪声（首尾相接，可无缝平铺）"""
    # 每格一个梯度向量（随机角度）
    angles = rng.uniform(0, 2 * math.pi, (cells, cells))
    gx = np.cos(angles)
    gy = np.sin(angles)

    u = np.linspace(0.0, cells, size, endpoint=False)
    v = np.linspace(0.0, cells, size, endpoint=False)
    uu, vv = np.meshgrid(u, v)

    # 旋转采样坐标（在格子空间里旋转）
    ca, sa = math.cos(angle), math.sin(angle)
    ur = uu * ca - vv * sa
    vr = uu * sa + vv * ca

    i0 = np.floor(ur).astype(int) % cells
    j0 = np.floor(vr).astype(int) % cells
    i1 = (i0 + 1) % cells
    j1 = (j0 + 1) % cells

    fx = ur - np.floor(ur)
    fy = vr - np.floor(vr)
    sx = fade(fx)
    sy = fade(fy)

    # 四个角的梯度与距离向量点积
    d00 = gx[j0, i0] * fx + gy[j0, i0] * fy
    d10 = gx[j0, i1] * (fx - 1.0) + gy[j0, i1] * fy
    d01 = gx[j1, i0] * fx + gy[j1, i0] * (fy - 1.0)
    d11 = gx[j1, i1] * (fx - 1.0) + gy[j1, i1] * (fy - 1.0)

    top = d00 + (d10 - d00) * sx
    bot = d01 + (d11 - d01) * sx
    n = top + (bot - top) * sy
    if flip:
        n = -n
    return n * cell_scale


height = np.zeros((SIZE, SIZE))
for cells, amp, angle in [
    (4, 1.00, 0.42),
    (8, 0.55, 1.13),
    (16, 0.30, 0.27),
    (32, 0.15, 0.81),
]:
    height += perlin_layer(SIZE, cells, amp, angle)

height -= height.min()
height /= height.max()

# Sobel 梯度（循环卷绕）
kx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64) / 8.0
ky = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float64) / 8.0
padded = np.pad(height, 1, mode="wrap")
gx = np.zeros_like(height)
gy = np.zeros_like(height)
for dy in range(3):
    for dx in range(3):
        patch = padded[dy:dy + SIZE, dx:dx + SIZE]
        gx += kx[dy, dx] * patch
        gy += ky[dy, dx] * patch

scale = 110.0
nx = -gx * scale
ny = gy * scale
limit = np.percentile(np.abs(np.concatenate([nx.ravel(), ny.ravel()])), 97)
nx = np.clip(nx, -limit, limit)
ny = np.clip(ny, -limit, limit)

nz = np.ones_like(nx)
length = np.sqrt(nx * nx + ny * ny + nz * nz)
nx /= length
ny /= length
nz /= length

rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
img = Image.fromarray((np.clip(rgb, 0, 1) * 255.0 + 0.5).astype(np.uint8), mode="RGB")
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, NAME)
img.save(path)
print("saved", path, img.size, "slope max", float(np.abs(nx).max()))


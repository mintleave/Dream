# -*- coding: utf-8 -*-
"""生成可平铺的水面法线贴图（v2：改用可平铺的值噪声叠加，去掉正弦叠加的「鳞片感」）

上一版是整数波数正弦叠加 -> 形状太规整，运行时近处看像鱼鳞。
这版用「可平铺值噪声」：随机网格 + smoothstep 插值 + 4 个倍频，
再把梯度转成切线空间法线。
"""

import os
import numpy as np
from PIL import Image

SIZE = 1024
OUT = r"D:\Project\Dream\SourceArt\Environment\Generated"
NAME = "T_WaterNormal.png"

rng = np.random.default_rng(777)

def value_noise(size, cells):
    """可平铺值噪声：网格首尾相接，返回 [0,1] 的 size x size 高度场"""
    grid = rng.random((cells, cells))
    xs = np.linspace(0.0, cells, size, endpoint=False)
    i0 = np.floor(xs).astype(int) % cells
    i1 = (i0 + 1) % cells
    f = xs - np.floor(xs)
    f = f * f * (3.0 - 2.0 * f)

    # 双线性插值（用网格索引）
    g00 = grid[np.ix_(i0, i0)]
    g10 = grid[np.ix_(i1, i0)]
    g01 = grid[np.ix_(i0, i1)]
    g11 = grid[np.ix_(i1, i1)]
    fx = f[None, :]
    fy = f[:, None]
    top = g00 * (1 - fx) + g10 * fx
    bot = g01 * (1 - fx) + g11 * fx
    return top * (1 - fy) + bot * fy

height = np.zeros((SIZE, SIZE))
amp = 1.0
for cells, mult in [(6, 1.0), (12, 0.55), (24, 0.30), (48, 0.16), (96, 0.08)]:
    height += value_noise(SIZE, cells) * amp * mult
    amp *= 1.0

height -= height.min()
height /= height.max()

# Sobel 梯度（循环卷绕，保持无缝）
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

# 归一化梯度，让绝大多数坡度落在可控范围（不要像鳞片那么陡）
scale = 55.0
nx = -gx * scale
ny = gy * scale

# 用 95 分位裁剪，避免极端尖峰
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
img.save(os.path.join(OUT, NAME))
print("saved", os.path.join(OUT, NAME), img.size)
print("slope stats: max|n| =", float(np.abs(nx).max()), float(np.abs(ny).max()), "limit", float(limit))

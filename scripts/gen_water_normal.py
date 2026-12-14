# -*- coding: utf-8 -*-
"""生成可平铺的水面法线贴图（808x808 -> 1024x1024）

做法：用若干「整数波数」的正弦波叠加成高度场 —— 整数波数保证在边界处首尾相接，
天然可平铺，不需要做任何边缘混合。

输出：方向切线空间法线（DirectX 约定，绿通道向下），UE 用这个。
"""

import math
import os
import numpy as np
from PIL import Image

SIZE = 1024
OUT = r"D:\Project\Dream\SourceArt\Environment\Generated"
NAME = "T_WaterNormal.png"

rng = np.random.default_rng(20241214)

# (波数kx, 波数ky, 振幅)  —— 波数必须是整数才能无缝平铺
waves = []
for i in range(14):
    kx = int(rng.integers(-9, 10))
    ky = int(rng.integers(-9, 10))
    if kx == 0 and ky == 0:
        kx = 1
    k = max(1.0, math.hypot(kx, ky))
    amp = 1.0 / (k ** 1.15)
    phase = float(rng.uniform(0, 2 * math.pi))
    waves.append((kx, ky, amp, phase))

# 再加一层更细的「碎波」
for i in range(10):
    kx = int(rng.integers(-24, 25))
    ky = int(rng.integers(-24, 25))
    if kx == 0 and ky == 0:
        ky = 1
    k = max(1.0, math.hypot(kx, ky))
    amp = 0.28 / (k ** 1.25)
    phase = float(rng.uniform(0, 2 * math.pi))
    waves.append((kx, ky, amp, phase))

x = np.linspace(0.0, 2 * np.pi, SIZE, endpoint=False)
xx, yy = np.meshgrid(x, x)

height = np.zeros((SIZE, SIZE), dtype=np.float64)
for kx, ky, amp, phase in waves:
    height += amp * np.sin(kx * xx + ky * yy + phase)

# 归一化到 0..1
height -= height.min()
height /= height.max()

# 用 Sobel 求梯度
kx_sobel = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64) / 8.0
ky_sobel = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float64) / 8.0

# 用循环拼接实现无缝卷积
padded = np.pad(height, 1, mode="wrap")
gx = np.zeros_like(height)
gy = np.zeros_like(height)
for dy in range(3):
    for dx in range(3):
        patch = padded[dy:dy + SIZE, dx:dx + SIZE]
        gx += kx_sobel[dy, dx] * patch
        gy += ky_sobel[dy, dx] * patch

STRENGTH = 26.0
nx = -gx * STRENGTH
ny = gy * STRENGTH          # DirectX：绿通道向下
nz = np.ones_like(nx)
length = np.sqrt(nx * nx + ny * ny + nz * nz)
nx /= length
ny /= length
nz /= length

rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
rgb = np.clip(rgb, 0.0, 1.0)
img = Image.fromarray((rgb * 255.0 + 0.5).astype(np.uint8), mode="RGB")

os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, NAME)
img.save(path)
print("saved", path, img.size)

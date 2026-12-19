# -*- coding: utf-8 -*-
"""生成「岸线前缘噪声」贴图 T_ShoreNoise（512×8 RGBA，可平铺）。

第九轮：水膜前缘的形状（舌瓣 / 缺口 / 蕾丝）与泡沫覆盖率 patchiness 需要一个沿 x 的 1D 噪声。
为什么不用 HLSL 里的 hash 噪声：UE 的 Custom 节点代码被插进函数体里，**不能在 Custom 里定义辅助函数**
（编译报 `function definition is not allowed here`）→ 改成采样一张小噪声贴图（更便宜、可控）。

通道（都做「秩归一化」→ 均匀分布 0..1）：
  R = 舌瓣   ~5 个波 / tile（tile=1400cm → ~280cm）
  G = 缺口   ~14 个波（~100cm）
  B = 蕾丝   ~40 个波（~35cm）
  A = patchiness ~4 个波（~350cm，泡沫覆盖率沿岸疏密）
每个通道是「带限随机 Fourier 级数」（随机相位/幅度，频率集中在目标 lobes 附近）→ 周期、平滑、无重复感。
8 行相同（材质里 v 取 0.5 采样）。

运行：python scripts/gen_shore_noise.py
"""
import os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "SourceArt", "Environment", "Generated", "T_ShoreNoise.png")
N = 512
ROWS = 8
SEED = 20261219


def band_noise(n, lobes, rng, width=2.2):
    x = np.arange(n, dtype=np.float64) / n
    y = np.zeros(n, np.float64)
    for f in range(1, n // 2):
        w = np.exp(-((f - lobes) ** 2) / (2.0 * width ** 2))
        if w < 1e-3:
            continue
        ph = rng.random() * 2 * np.pi
        y += w * np.cos(2 * np.pi * f * x + ph)
    return y


def to_uniform(y):
    """rank-normalize → uniform [0,1] (periodic because input is periodic)"""
    order = np.argsort(np.argsort(y))
    return (order + 0.5) / len(y)


def main():
    rng = np.random.default_rng(SEED)
    chans = []
    for lobes in (5, 14, 40, 4):
        chans.append(to_uniform(band_noise(N, lobes, rng)))
    img = np.zeros((ROWS, N, 4), np.uint8)
    for c in range(4):
        v = (chans[c] * 255).astype(np.uint8)
        img[:, :, c] = v[None, :]
    img[:, :, 3] = (chans[3] * 255).astype(np.uint8)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(img, "RGBA").save(OUT)
    print("wrote", OUT, "shape", img.shape)
    for nm, ch in zip(("lobe", "notch", "lace", "patch"), chans):
        print("  %-6s mean %.3f std %.3f" % (nm, ch.mean(), ch.std()))


if __name__ == "__main__":
    main()

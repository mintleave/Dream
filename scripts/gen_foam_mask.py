# -*- coding: utf-8 -*-
"""生成可平铺的白沫遮罩 T_FoamMask.png（给 M_ShoreFoam 岸线泡沫带用）。

做法（全部是可平铺的周期噪声 → 四边无缝）：
  1. 中频噪声 f（谱指数 2.2，波数 3~30）阈值化成「密集的泡沫网」——白多黑少、带不规则孔洞；
  2. 再叠一层更细的噪声 h 做「小孔」→ 白沫不是一块死白，而是蕾丝状；
  3. 输出 1024x1024 8bit 灰度：白 = 泡沫，黑 = 孔洞。
配合材质里的 coverage 溶解（alpha = saturate((cov + tex - 1) * gain)）：
  cov=1 时是「带孔洞的泡沫片」，cov 越小孔洞越大、只剩最密的细丝，cov=0 处完全消失。

输出：SourceArt/Environment/Generated/T_FoamMask.png
运行：python scripts/gen_foam_mask.py
"""
import os
import numpy as np
from PIL import Image

SIZE = 1024
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SourceArt", "Environment", "Generated")
OUT = os.path.normpath(os.path.join(OUT_DIR, "T_FoamMask.png"))


def spectral_noise(n, beta, seed, fmin=2, fmax=80):
    """周期噪声：频域按 k^(-beta/2) 衰减 + 随机相位 → 天然可平铺。"""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(n) * n
    fx = np.fft.fftfreq(n) * n
    k = np.sqrt(fx[None, :] ** 2 + fy[:, None] ** 2)
    amp = np.zeros_like(k)
    sel = (k >= fmin) & (k <= fmax)
    amp[sel] = k[sel] ** (-beta / 2.0)
    phase = rng.uniform(0, 2 * np.pi, size=k.shape)
    F = amp * np.exp(1j * phase)
    F[0, 0] = 0
    x = np.real(np.fft.ifft2(F))
    x -= x.min()
    x /= x.max()
    return x


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def make_mask(seed=5, beta=2.2, fmin=3, fmax=30, lo=0.46, hi=0.56,
              hseed=11, hbeta=2.0, hfmin=8, hfmax=55, hlo=0.35, hhi=0.55, hmix=0.8):
    f = spectral_noise(SIZE, beta, seed, fmin=fmin, fmax=fmax)
    m = smoothstep(lo, hi, f)
    h = spectral_noise(SIZE, hbeta, seed + hseed, fmin=hfmin, fmax=hfmax)
    holes = smoothstep(hlo, hhi, h)
    return np.clip(m * (1 - hmix + hmix * holes), 0, 1)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    m = make_mask()
    Image.fromarray((m * 255).astype(np.uint8), mode="L").save(OUT)
    print("saved", OUT, "mean", round(float(m.mean()), 3), "max", round(float(m.max()), 3))

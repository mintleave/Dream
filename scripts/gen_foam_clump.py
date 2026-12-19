# -*- coding: utf-8 -*-
"""生成「菜花状泡沫团」贴图 T_FoamClump（1024²，RGBA，可平铺）。

第九轮（R9-2）：用户参考里的泡沫是**团块**（圆润的菜花/云团 + 孔隙 + 零星小泡），
不是均匀细丝。旧泡沫来自插件的 `T_WaterFlow_01_Foam_Tiled`（很细的漩涡纹）+ 阈值切边。
这里自己生成一张「团块场」——程序化、可平铺、固定 seed，可复现：

  R = mass   大/中团块场（阈值随覆盖率 cov 变化 → cov 高时连成片，cov 低时只剩小团）
  G = lace   中细孔的「腐蚀」层（0..1，用来在团块里挖孔、打散）
  B = bubbles 细泡（稀疏亮点，边缘/残沫的碎泡）
  A = 1

材料 `M_ShoreFilm` 的 HLSL 里用：
  clump = smoothstep(0, 1, (mass - (1 - cov*0.92)) / 0.16)
  foam  = clump * (0.55 + 0.45*lace) + bubbles*...

平铺：所有噪声都是周期格（value noise / worley 都按 cells 取模）→ 无接缝。
预览：_downloads/foam_lab/final_preview.png（把 R/G/B 按假设的公式合成到蓝色底上的示意图）

运行：python scripts/gen_foam_clump.py
"""
import os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "SourceArt", "Environment", "Generated", "T_FoamClump.png")
PREVIEW = os.path.join(ROOT, "_downloads", "foam_lab", "final_preview.png")
N = 1024
SEED = 20261219


def sstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def vnoise(n, cells, rng):
    """periodic value noise in [0,1]"""
    g = rng.random((cells, cells)).astype(np.float32)
    xs = (np.arange(n, dtype=np.float32) + 0.5) / n * cells
    i0 = np.floor(xs).astype(int) % cells
    i1 = (i0 + 1) % cells
    f = sstep(xs - np.floor(xs))
    fy = f[:, None]
    fx = f[None, :]
    return (g[i0][:, i0] * (1 - fy) * (1 - fx) + g[i1][:, i0] * fy * (1 - fx) +
            g[i0][:, i1] * (1 - fy) * fx + g[i1][:, i1] * fy * fx)


def fbm(n, cells, octaves, rng, gain=0.5):
    out = np.zeros((n, n), np.float32)
    amp, tot, c = 1.0, 0.0, cells
    for _ in range(octaves):
        out += amp * vnoise(n, int(c), rng)
        tot += amp
        amp *= gain
        c *= 2
    return out / tot


def worley(n, cells, rng):
    """periodic worley: F1 (cell units)"""
    pts = rng.random((cells, cells, 2)).astype(np.float32)
    xs = (np.arange(n, dtype=np.float32) + 0.5) / n * cells
    X, Y = np.meshgrid(xs, xs)
    cx = np.floor(X).astype(np.int32)
    cy = np.floor(Y).astype(np.int32)
    f1 = np.full((n, n), 9.0, np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            nx = (cx + dx) % cells
            ny = (cy + dy) % cells
            px = cx + dx + pts[ny, nx, 0]
            py = cy + dy + pts[ny, nx, 1]
            f1 = np.minimum(f1, np.sqrt((X - px) ** 2 + (Y - py) ** 2))
    return f1


def norm(a):
    lo, hi = float(a.min()), float(a.max())
    return ((a - lo) / max(hi - lo, 1e-6)).astype(np.float32)


def build():
    rng = np.random.default_rng(SEED)
    # ---- R: mass — 菜花团：worley 圆团 + 大尺度密度 ----
    f = fbm(N, 5, 4, rng, 0.55)
    w1 = worley(N, 9, rng)      # 大团（每格 ≈ 1/9 tile）
    w2 = worley(N, 18, rng)     # 中团
    w3 = worley(N, 36, rng)     # 小团（团块内部的颗粒）
    lumps1 = np.clip(1.0 - w1 / 0.62, 0, 1)
    lumps2 = np.clip(1.0 - w2 / 0.55, 0, 1)
    lumps3 = np.clip(1.0 - w3 / 0.55, 0, 1)
    mass = 0.46 * lumps1 + 0.28 * lumps2 + 0.16 * lumps3 + 0.42 * f
    mass = norm(mass)
    mass = sstep((mass - 0.10) / 0.80)          # 拉一点对比、压掉两端空区
    # ---- G: lace — 中细孔 / 腐蚀结构 ----
    wl = worley(N, 46, rng)
    lace = 0.50 * fbm(N, 20, 3, rng, 0.55) + 0.44 * (1.0 - np.clip(wl / 0.85, 0, 1)) + 0.06
    lace = norm(lace)
    # ---- B: bubbles — 细泡（稀疏） ----
    wb = worley(N, 96, rng)
    gate = fbm(N, 10, 2, rng)
    bub = np.clip(1.0 - wb / 0.26, 0, 1) ** 2.2
    bub = np.where(gate > 0.46, bub, 0.0).astype(np.float32)
    bub = np.clip(bub * 1.6, 0, 1)
    return mass, lace, bub


def preview(mass, lace, bub, path):
    """示意图：R/G/B 按材料里计划的公式合成到青蓝底上（不是最终画面）。"""
    bg = np.array([0.30, 0.60, 0.70], np.float32)
    col = np.array([0.95, 0.94, 0.99], np.float32)
    panels = []
    for cov, flip in ((1.0, False), (0.70, False), (0.42, False), (0.70, True)):
        m, l, b = mass, lace, bub
        if flip:
            m, l, b = m[:, ::-1], l[:, ::-1], b[:, ::-1]
        clump = sstep((m - (1.0 - cov * 0.92)) / 0.16)
        holes = np.clip(0.30 + 1.5 * l, 0, 1)
        foam = np.clip(clump * (0.55 + 0.45 * holes) + b * (0.35 + 0.65 * cov) * 0.9, 0, 1)
        img = bg[None, None, :] * (1 - foam[..., None]) + col[None, None, :] * foam[..., None]
        panels.append((np.clip(img, 0, 1) * 255).astype(np.uint8)[::2, ::2])
    out = np.concatenate(panels, axis=1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out).save(path)
    print("preview ->", path, out.shape)


def main():
    mass, lace, bub = build()
    rgba = np.zeros((N, N, 4), np.uint8)
    rgba[..., 0] = (np.clip(mass, 0, 1) * 255).astype(np.uint8)
    rgba[..., 1] = (np.clip(lace, 0, 1) * 255).astype(np.uint8)
    rgba[..., 2] = (np.clip(bub, 0, 1) * 255).astype(np.uint8)
    rgba[..., 3] = 255
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(OUT)
    print("wrote", OUT, "mass mean/std %.3f/%.3f  lace %.3f/%.3f  bub mean %.4f  max %.2f" % (
        mass.mean(), mass.std(), lace.mean(), lace.std(), bub.mean(), bub.max()))
    preview(mass, lace, bub, PREVIEW)


if __name__ == "__main__":
    main()

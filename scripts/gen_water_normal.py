# -*- coding: utf-8 -*-
"""可平铺水面法线（v4）：加「横向浪脊」-> 经典的一排排滚来的波浪

在 Perlin 噪声上叠一层沿 Y 方向的波浪（每张图 3 道浪，按 6m 平铺 = 浪距 2m），
浪脊的位置用噪声扭曲，免得像规则条纹。
"""
import math, os
import numpy as np
from PIL import Image

SIZE = 1024
OUT = r"D:\Project\Dream\SourceArt\Environment\Generated"
NAME = "T_WaterNormal.png"
rng = np.random.default_rng(20241214)

def fade(t): return t*t*t*(t*(t*6-15)+10)

def perlin_layer(size, cells, cell_scale=1.0, angle=0.0):
    angles = rng.uniform(0, 2*math.pi, (cells, cells))
    gx, gy = np.cos(angles), np.sin(angles)
    u = np.linspace(0.0, cells, size, endpoint=False)
    uu, vv = np.meshgrid(u, u)
    ca, sa = math.cos(angle), math.sin(angle)
    ur = uu*ca - vv*sa
    vr = uu*sa + vv*ca
    i0 = np.floor(ur).astype(int) % cells
    j0 = np.floor(vr).astype(int) % cells
    i1 = (i0+1) % cells
    j1 = (j0+1) % cells
    fx = ur - np.floor(ur); fy = vr - np.floor(vr)
    sx = fade(fx); sy = fade(fy)
    d00 = gx[j0,i0]*fx + gy[j0,i0]*fy
    d10 = gx[j0,i1]*(fx-1) + gy[j0,i1]*fy
    d01 = gx[j1,i0]*fx + gy[j1,i0]*(fy-1)
    d11 = gx[j1,i1]*(fx-1) + gy[j1,i1]*(fy-1)
    top = d00 + (d10-d00)*sx
    bot = d01 + (d11-d01)*sx
    return (top + (bot-top)*sy) * cell_scale

noise = np.zeros((SIZE, SIZE))
for cells, amp, ang in [(4,1.0,0.42),(8,0.55,1.13),(16,0.30,0.27),(32,0.15,0.81)]:
    noise += perlin_layer(SIZE, cells, amp, ang)
noise -= noise.min(); noise /= noise.max()

# 横向浪：3 道 / 图，浪脊被噪声扭曲
yy = np.linspace(0, 1, SIZE, endpoint=False)[:, None]
xx = np.linspace(0, 1, SIZE, endpoint=False)[None, :]
phase = 2*math.pi*3.0*yy + 1.6*(noise-0.5) + 0.9*np.sin(2*math.pi*xx*2)
band = 0.5 + 0.5*np.sin(phase)

height = 0.55*noise + 0.45*band
height -= height.min(); height /= height.max()

kx = np.array([[-1,0,1],[-2,0,2],[-1,0,1]], float)/8.0
ky = np.array([[-1,-2,-1],[0,0,0],[1,2,1]], float)/8.0
padded = np.pad(height, 1, mode="wrap")
gx = np.zeros_like(height); gy = np.zeros_like(height)
for dy in range(3):
    for dx in range(3):
        patch = padded[dy:dy+SIZE, dx:dx+SIZE]
        gx += kx[dy,dx]*patch; gy += ky[dy,dx]*patch

scale = 90.0
nx = -gx*scale; ny = gy*scale
lim = np.percentile(np.abs(np.concatenate([nx.ravel(), ny.ravel()])), 97)
nx = np.clip(nx, -lim, lim); ny = np.clip(ny, -lim, lim)
nz = np.ones_like(nx)
l = np.sqrt(nx*nx+ny*ny+nz*nz)
nx/=l; ny/=l; nz/=l
rgb = np.stack([nx*0.5+0.5, ny*0.5+0.5, nz*0.5+0.5], axis=-1)
img = Image.fromarray((np.clip(rgb,0,1)*255+0.5).astype(np.uint8), mode="RGB")
os.makedirs(OUT, exist_ok=True)
p = os.path.join(OUT, NAME); img.save(p)
print("saved", p, "slope max", float(np.abs(nx).max()))

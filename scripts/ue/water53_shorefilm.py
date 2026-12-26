# -*- coding: utf-8 -*-
"""第九轮（R9-1 / R9-2）：岸线「水膜」条带 —— 把水线藏进会动的浅水膜 + 泡沫团。

为什么：用户红线标出的「截断」= Ocean 平面与沙面的几何交线 `y=bend(x)` 被露出来
（诊断见 docs/10 §14）。旧的白沫带 `M_ShoreFoam` 是一张 z=-9.75 的水平面 + 只在 cov 窗口里出泡沫，
低相位时泡沫退走 → 裸交线露出来；而且它与沙坡自己还有一条交线。

本脚本建：
  1) `SM_ShoreFilmStrip`（OBJ 导入，scripts/gen_shore_strip_obj.py 生成）：
     沿 y=bend(x)+d 贴地的条带，d∈[-170,+180]cm；z = max(profile(d),-10)+2.5cm；
     x∈[-400m,400m]，10cm 一行。**取代 ShoreFoam 平面**。
  2) 贴图 `T_FoamClump`（SourceArt/Environment/Generated/T_FoamClump.png，scripts/gen_foam_clump.py）：
     R=mass 菜花团场 / G=lace 孔洞 / B=bubbles 细泡；
     另 `T_ShoreNoise`（gen_shore_noise.py，512×8）：R 舌瓣 / G 缺口 / B 蕾丝 / A 疏密 —— 前缘 1D 噪声。
     ★ 坑：UE 的 Custom 节点代码被插进函数体，**不能在里面定义辅助函数**（hash/vn 会报
       `function definition is not allowed here`）→ 噪声改成采样这张小贴图。
  3) 材质 `M_ShoreFilm`（Unlit / Translucent / TwoSided），一个主 Custom(HLSL) 输出 float4=rgb+alpha：
     - 前缘 e(x,t)：4.1s 同主涌浪周期、0.34 快涨 0.66 慢退（同旧 swash），叠加 3 个尺度的 x 向噪声
       （~270cm 舌瓣 / 78cm 缺口 / 24cm 蕾丝），并沿 x 有 0.32s 的到达时间差 → 不是一条直/正弦线。
       e 的范围：min≈18cm（低潮时也 > 0）～ max≈129cm（永远盖过 d=0 的几何切线）。
     - 水膜 film：d∈[-60,-30]cm 渐入 → 在 d=0 处 alpha=1（盖住切线）→ 沙上变薄（alpha 降到 THIN），
       在前缘 e 处 16cm 内淡出。颜色 AQUA 对准当前浅水色（线性 ≈ 0.35,0.55,0.68）。
     - 泡沫团：cov 在前缘最高（u=e-d ∈ [0,16]cm），向海侧 78cm 渐隐 → 用 T_FoamClump 的 mass 做
       阈值（阈值随 cov 变：cov 高连成片、cov 低只剩小团）+ lace 挖孔 + bubbles 碎泡；
       前缘以上还有 55cm 的残沫（res）。
     - 假光照：CS = 同一纹理 v 方向偏 SHIFT_V（≈15cm）再采一次 → dh = CS.r − C.r → 明暗浮雕。
  4) Actor `ShoreFilm`（StaticMeshActor @ (0,0,0)，SM_ShoreFilmStrip，M_ShoreFilm，无阴影）。
     同时删除旧 `ShoreFoam`（旧材质 M_ShoreFoam 资产保留作回退，不再被引用）。

可调标量参数：`Time Offset`（秒，默认 0）。其余常量见下（可用环境变量 DREAM_FILM_* 临时覆盖做 A/B，如
DREAM_FILM_THIN=0.15 / DREAM_FILM_AQUA=0.35,0.55,0.68 / DREAM_FILM_DEBUG=1|2）。
调完写回常量再重跑本脚本。

运行：Run-EditorScript.ps1 -Script scripts/ue/water53_shorefilm.py -DoneFile _downloads/p110_done.txt
"""
import math
import os
import traceback
import unreal

log = lambda m: unreal.log("[W53] {}".format(m))
MEL = unreal.MaterialEditingLibrary
MAP = "/Game/Maps/L_Beach"
MATDIR = "/Game/Materials"
MAT = MATDIR + "/M_ShoreFilm"
MESHDIR = "/Game/Environment/Meshes"
MESHNAME = "SM_ShoreFilmStrip"
MESH = MESHDIR + "/" + MESHNAME
OBJ = r"D:\Project\Dream\SourceArt\Environment\Generated\SM_ShoreFilmStrip.obj"
TEXDIR = "/Game/Environment/Textures"
TEXNAME = "T_FoamClump"
TEX = TEXDIR + "/" + TEXNAME
SRC_PNG = r"D:\Project\Dream\SourceArt\Environment\Generated\T_FoamClump.png"
NOISENAME = "T_ShoreNoise"
NOISE = TEXDIR + "/" + NOISENAME
NOISE_PNG = r"D:\Project\Dream\SourceArt\Environment\Generated\T_ShoreNoise.png"
DONE = r"D:\Project\Dream\_downloads\p110_done.txt"

# ★★ 必须与 water44_landscape.py 的 SHORE_BEND 一致（水线 y = bend(x)）★★
BEND = dict(A1=180.0, L1=7000.0, P1=0.6, A2=55.0, L2=1900.0, P2=1.1)


def envf(key, default):
    v = os.environ.get("DREAM_FILM_" + key, "")
    try:
        return float(v) if v != "" else float(default)
    except Exception:
        return float(default)


def envc(key, default):
    v = os.environ.get("DREAM_FILM_" + key, "")
    try:
        return tuple(float(x) for x in v.split(",")) if v else tuple(default)
    except Exception:
        return tuple(default)


# ---------------- swash 前缘（R12「平静海面」：12s 慢涨慢退；e 30→75cm；沿 x 到达差 ±0.6s） ----------------
# 时序（x=250，含 xshift ≈0.532s）：T≈10.68 最低（e=30）→ 涨 2.52s → T≈13.2（即 T=1.2+12）最高 e=75 →
# 慢慢退 9.48s → T≈22.68 回到最低。一个来回 12s；没有白水/浪壁来「接岸」，只是水膜自己慢慢呼吸。
# （R11 的 8s 浪沫合一已存档；R11 的浪壁 actor 默认撤下、脚本保留，DREAM_BRK_ENABLE=1 切回。）
SWASH_PERIOD = 12.0
SWASH_PHASE = 0.0657                  # ph=0 在 T≈10.68（x=250，含 xshift 0.532）；峰值 T≈13.2 → 1.2
SWASH_RISE = 0.21                     # 涨 2.52s（12s×0.21）→ 峰值；之后 9.48s 慢慢退
EDGE_MIN = envf("EDGE_MIN", 30.0)     # 低潮时前缘也在水线以上（cm）→ 永远盖住 d=0 的几何切线
EDGE_SPAN = envf("EDGE_SPAN", 45.0)   # 高潮时 +45 → 75cm（R11 是 110；平静海爬得浅一点）
EDGE_XSHIFT = 0.60                    # 不同 x 处前缘到达时间差（秒）→ ±0.6s
EDGE_AMP1 = 32.0                      # 舌瓣（~280cm 波长）
EDGE_AMP2 = 14.0                      # 缺口（~100cm）
EDGE_AMP3 = 5.0                       # 蕾丝（~35cm）
# 前缘/覆盖率噪声贴图 T_ShoreNoise（scripts/gen_shore_noise.py）：512×8，R 舌瓣/G 缺口/B 蕾丝/A 疏密
NOISE_SPAN = 1400.0                   # 贴图在 x 方向覆盖的世界宽度（cm）
NOISE_DRIFT = 0.006                   # 贴图沿 x 的缓慢漂移（tile/s）→ 噪声随时间缓慢变形

# ---------------- 水膜 ----------------
AQUA = envc("AQUA", (0.26, 0.34, 0.45))        # 线性色（v3：对准浅水边缘的淡青紫，别做成饱和青带；v1 0.35/0.55/0.68 太亮，v2 0.20/0.43/0.56 太青）
FILM_SEA0 = 60.0          # d ≤ -60 → 膜 alpha 0
FILM_SEA1 = 30.0          # d ≥ -30 → 膜 alpha 满
FILM_EDGE = 16.0          # 前缘处 16cm 内淡出
THIN = envf("THIN", 0.34)      # 沙上水膜最薄处 alpha（v1 0.24 太实、v2 0.10 断成一条青带 → 0.42：薄水膜一直铺到泡沫前缘）
THIN_START = 6.0
THIN_LEN = 30.0
FILM_SEA_OP = envf("FILM_SEA_OP", 0.55)   # R13：水侧（d<0，水线上方）水膜 alpha 1.0→0.55 → 露出真水面/沙底，浅水更「清澈」

# ---------------- 泡沫团 ----------------
TILE1 = 340.0             # 菜花团贴图平铺（cm）
TILE2 = 132.0             # 细一层
DRIFT_U1 = 0.010
DRIFT_V1 = 0.020
SHIFT_V = 0.045           # 假光照：v 偏 0.045 个 tile（≈15cm）
FOAM_OPACITY = envf("FOAM_OPACITY", 0.82)     # R12：0.95→0.82（薄一点、软一点）
FOAM_COLOR = envc("FOAM", (0.95, 0.93, 0.99))
FOAM_THR = envf("FOAM_THR", 0.93)      # thr = 1 − cov*FOAM_THR（R12：0.98→0.93 → 覆盖少一点、更稀更蕾丝）
FOAM_SOFT = 0.20                       # R12：0.16→0.20（边缘更软）
FOAM_HOLE0 = 0.28
FOAM_HOLE1 = 1.45
FOAM_EDGE_AHEAD = envf("FOAM_EDGE_AHEAD", 24.0)   # R12：55→24（只在涨潮前缘一条窄带，不再向海铺一大片）
FOAM_EDGE_RAMP = envf("FOAM_EDGE_RAMP", 26.0)     # 40→26
FOAM_TAIL = 20.0          # R12：34→20（前缘向海侧的浓泡沫带 u=8..28）
FOAM_TAIL_START = 8.0
FOAM_TRAIL_GAIN = 0.0     # R12：0.50→0（**关掉**拖尾残沫——黄圈白斑「不会消失」的元凶之一）
FOAM_TRAIL_START = 34.0
FOAM_TRAIL_LEN = 85.0
RESIDUAL = 0.0            # R12：0.55→0（**关掉**前缘前的残沫——另一个「不会消失」的元凶）
RESIDUAL_LEN = 48.0
SHADE_FLOOR = 0.84
SHADE_RANGE = 0.34
SHADE_GAIN = 2.6
GLINT = 0.22
BUB_GAIN = 0.85
# ---- R13：泡沫「时有时无」——36s 慢包络（3 个浪周期里大约 1 个高潮没有泡沫、1 个半量、1 个全量） ----
FOAM_GATE_PERIOD = envf("FOAM_GATE_PERIOD", 36.0)
FOAM_GATE_PHASE = envf("FOAM_GATE_PHASE", 0.9)
FOAM_GATE_X = envf("FOAM_GATE_X", 2400.0)   # 沿 x 的相位偏移（cm）→ 南/北段不同时出现
# R14（2026-12-26 用户：「这种乳白色的效果暂时先全都去掉吧，还有岸边的那部分」）：
# 默认 **0** → 岸边泡沫（前缘蕾丝边 + 残沫）全部关掉；水膜（AQUA）/湿沙/前缘 e 都保留。
# 想恢复 R13 的泡沫：$env:DREAM_SHORE_FOAM="1"（或把默认改回 1.0）再跑本脚本。
SHORE_FOAM_ENABLE = 1.0 if os.environ.get("DREAM_SHORE_FOAM", "0") == "1" else 0.0
FOAM_DEBUG = os.environ.get("DREAM_FILM_DEBUG", "")


def edge_code():
    # 注意：Custom 节点代码被插进函数体 → 不能定义辅助函数；噪声走 T_ShoreNoise 采样（N）
    return (
        "float2 p = WP.xy;\n"
        "float bend = %.3f*sin(p.x*(6.2831853/%.1f)+%.3f) + %.3f*sin(p.x*(6.2831853/%.1f)+%.3f);\n"
        "float ph = frac((T + %.3f*sin(p.x/640.0 + 0.7))/%.3f + %.3f);\n"
        "float up = sin(1.5707963*saturate(ph/%.3f));\n"
        "float down = cos(1.5707963*saturate((ph-%.3f)/%.3f));\n"
        "float wave = up*down;\n"
        "float e = %.2f + %.2f*wave;\n"
        "e += ((N.r-0.5)*%.1f + (N.g-0.5)*%.1f + (N.b-0.5)*%.1f)*(0.55+0.45*wave);\n"
        "return e;\n"
    ) % (BEND["A1"], BEND["L1"], BEND["P1"], BEND["A2"], BEND["L2"], BEND["P2"],
         EDGE_XSHIFT, SWASH_PERIOD, SWASH_PHASE, SWASH_RISE, SWASH_RISE, 1.0 - SWASH_RISE,
         EDGE_MIN, EDGE_SPAN, EDGE_AMP1, EDGE_AMP2, EDGE_AMP3)


def d_code():
    return (
        "float2 p = WP.xy;\n"
        "float bend = %.3f*sin(p.x*(6.2831853/%.1f)+%.3f) + %.3f*sin(p.x*(6.2831853/%.1f)+%.3f);\n"
        "return p.y - bend;\n"
    ) % (BEND["A1"], BEND["L1"], BEND["P1"], BEND["A2"], BEND["L2"], BEND["P2"])


def main_code():
    dbg = ""
    tail = ("float a = 1.0 - (1.0 - filmA) * (1.0 - foam);\n"
            "float3 col = (filmCol * filmA * (1.0 - foam) + foamCol * foam) / max(a, 0.001);\n"
            "return float4(col, a);\n")
    if FOAM_DEBUG == "0":
        dbg = "filmA = 0.0;\nfoam = 0.0;\n"   # 全关（看没有水膜/泡沫时的原始海面 = 基线对照）
    elif FOAM_DEBUG == "1":
        dbg = "foam = 0.0;\n"        # 只看水膜
    elif FOAM_DEBUG == "2":
        dbg = "filmA = 0.0;\n"       # 只看泡沫
    elif FOAM_DEBUG == "3":
        # 调试：把 d 画成灰度（-100cm→0，+150cm→1）→ 标定屏幕上的 d 分布
        tail = "float g = saturate((D + 100.0) / 250.0); return float4(g, g, g, 1.0);\n"
    elif FOAM_DEBUG == "4":
        # 调试：把前缘 e 画成灰度（0→0，150cm→1）
        tail = "float g = saturate(E / 150.0); return float4(g, g, g, 1.0);\n"
    return (
        "float d = D, e = E;\n"
        "float u = e - d;\n"
        "float filmSea  = saturate((d + %.1f) / %.1f);\n"
        "float filmEdge = saturate(u / %.1f);\n"
        "float filmA = filmSea * filmEdge * lerp(%.3f, %.3f, saturate((d - %.1f) / %.1f));\n"
        "float covFront = saturate((u + %.1f) / %.1f) * saturate(1.0 - (u - %.1f) / %.1f);\n"
        # R12：潮汐活跃度包络——前缘涨到 e≳52cm 才有泡沫，退下去就归零 →「黄圈白沫会消失」
        "float act = smoothstep(0.06, 0.45, (E - %.1f) / %.1f);\n"
        # R13：慢门 → 某些高潮干脆没有泡沫（36s 周期 ≈ 3 轮：无 / 半 / 满）
        "float gate = smoothstep(0.30, 0.62, 0.5 + 0.5*sin(6.2831853*T/%.2f + %.3f + WP.x/%.1f));\n"
        "act *= gate;\n"
        "act *= %.1f;\n"
        "covFront *= act;\n"
        "float covTrail = %.3f * saturate(1.0 - (u - %.1f) / %.1f) * saturate(u / 18.0);\n"
        "float res = %.3f * saturate(1.0 + u / %.1f) * saturate(-u / 8.0);\n"
        "float cov = max(max(covFront, covTrail), res);\n"
        "cov *= 0.70 + 0.60 * NA;\n"
        "cov = saturate(cov);\n"
        "float thr = 1.0 - cov * %.2f;\n"
        "float clump = saturate((C.r - thr) / %.2f);\n"
        "clump = clump*clump*(3.0 - 2.0*clump);\n"
        "float holes = saturate(%.2f + %.2f * C2.g);\n"
        "float foam = clump * (0.50 + 0.50 * holes);\n"
        "float bub = saturate(C.b + 0.55 * C2.b);\n"
        "foam = saturate(foam + bub * (0.25 + 0.75 * cov) * %.2f);\n"
        "foam *= %.2f;\n"
        "foam *= act;\n"
        "float dh = CS.r - C.r;\n"
        "float sh = saturate(0.5 + dh * %.2f);\n"
        "float glint = saturate(dh * 3.4);\n"
        "float shade = %.2f + %.2f * sh + %.2f * glint;\n"
        "shade *= 0.88 + 0.16 * holes;\n"
        "%s"
        "float3 filmCol = float3(%.4f, %.4f, %.4f) * (0.94 + 0.12 * N.g);\n"
        "float3 foamCol = float3(%.4f, %.4f, %.4f) * shade;\n"
        "%s"
    ) % (FILM_SEA0, FILM_SEA1, FILM_EDGE, FILM_SEA_OP, THIN, THIN_START, THIN_LEN,
         FOAM_EDGE_AHEAD, FOAM_EDGE_RAMP, FOAM_TAIL_START, FOAM_TAIL,
         EDGE_MIN, EDGE_SPAN,
         FOAM_GATE_PERIOD, FOAM_GATE_PHASE, FOAM_GATE_X,
         SHORE_FOAM_ENABLE,
         FOAM_TRAIL_GAIN, FOAM_TRAIL_START, FOAM_TRAIL_LEN,
         RESIDUAL, RESIDUAL_LEN, FOAM_THR, FOAM_SOFT,
         FOAM_HOLE0, FOAM_HOLE1, BUB_GAIN, FOAM_OPACITY,
         SHADE_GAIN, SHADE_FLOOR, SHADE_RANGE, GLINT,
         dbg,
         AQUA[0], AQUA[1], AQUA[2], FOAM_COLOR[0], FOAM_COLOR[1], FOAM_COLOR[2],
         tail)


def import_texture(name, src, asset_path):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", src)
    task.set_editor_property("destination_path", TEXDIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    log("imported: {}".format(list(task.get_editor_property("imported_object_paths"))))
    tex = unreal.load_asset(asset_path)
    if tex is None:
        raise RuntimeError("找不到导入后的贴图 " + asset_path)
    try:
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        log("texture {} srgb=False TC_MASKS size={}x{}".format(
            name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y()))
    except Exception as ex:
        log("texture settings fail: {}".format(ex))
    unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    return tex


def import_mesh():
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", OBJ)
    task.set_editor_property("destination_path", MESHDIR)
    task.set_editor_property("destination_name", MESHNAME)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    log("imported: {}".format(list(task.get_editor_property("imported_object_paths"))))
    mesh = unreal.load_asset(MESH)
    if mesh is None:
        raise RuntimeError("mesh 导入失败 " + MESH)
    try:
        bb = mesh.get_bounds()
        log("mesh {} bounds origin={} extent={}".format(mesh.get_name(), bb.origin, bb.box_extent))
    except Exception as ex:
        log("mesh bounds fail: {}".format(ex))
    return mesh


def make_material(tex, tex_noise):
    if unreal.EditorAssetLibrary.does_asset_exist(MAT):
        mat = unreal.load_asset(MAT)
    else:
        at = unreal.AssetToolsHelpers.get_asset_tools()
        mat = at.create_asset("M_ShoreFilm", MATDIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError("M_ShoreFilm 创建失败")
    try:
        mat.modify()
    except Exception:
        pass
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)

    counter = [0]

    def new(cls, **props):
        e = MEL.create_material_expression(mat, cls, -3600 + (counter[0] % 14) * 270, (counter[0] // 14) * 190)
        counter[0] += 1
        if e is None:
            raise RuntimeError("create_material_expression 失败: {}".format(cls))
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def C(v):
        return new(unreal.MaterialExpressionConstant, r=float(v))

    def parts(v):
        return v if isinstance(v, tuple) else (v, "")

    def link(src, dst, out="", pin=None):
        names = [pin] if pin is not None else None
        if names is None:
            names = []
            for n in MEL.get_material_expression_input_names(dst):
                s = str(n)
                names += ["", "None"] if s == "None" else [s]
        for p in names:
            try:
                if MEL.connect_material_expressions(src, out, dst, p):
                    return p
            except Exception:
                pass
        raise RuntimeError("连线失败 {} -> {} ({})".format(src.get_name(), dst.get_class().get_name(), pin))

    def BIN(cls, a, b, pin_a="A", pin_b="B"):
        if isinstance(a, (int, float)):
            a = C(a)
        if isinstance(b, (int, float)):
            b = C(b)
        e = new(cls)
        na, oa = parts(a)
        nb, ob = parts(b)
        link(na, e, oa, pin_a)
        link(nb, e, ob, pin_b)
        return e

    def MUL(a, b):
        return BIN(unreal.MaterialExpressionMultiply, a, b)

    def ADD(a, b):
        return BIN(unreal.MaterialExpressionAdd, a, b)

    def SUB(a, b):
        return BIN(unreal.MaterialExpressionSubtract, a, b)

    wp = new(unreal.MaterialExpressionWorldPosition)
    tm0 = new(unreal.MaterialExpressionTime)
    toff = new(unreal.MaterialExpressionScalarParameter, parameter_name="Time Offset", default_value=0.0)
    tm = ADD(tm0, toff)

    def sample(tex, uv):
        ts = new(unreal.MaterialExpressionTextureSample, texture=tex)
        link(uv, ts, "", "UVs")
        return ts

    xm = new(unreal.MaterialExpressionComponentMask, r=True, g=False, b=False, a=False)
    link(wp, xm)

    # ---- 前缘噪声 T_ShoreNoise（R 舌瓣 / G 缺口 / B 蕾丝 / A 疏密）：沿 x 平铺 + 缓慢漂移 ----
    uN = ADD(MUL(xm, 1.0 / NOISE_SPAN), MUL(tm, NOISE_DRIFT))
    uvN = BIN(unreal.MaterialExpressionAppendVector, uN, 0.5)
    N_ = sample(tex_noise, uvN)

    # ---- Custom: 前缘 e(x,t) 与 d = y - bend(x) ----
    ce = new(unreal.MaterialExpressionCustom)
    ce.set_editor_property("code", edge_code())
    ce.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    ce.set_editor_property("description", "Edge e(x,t)")
    cd = new(unreal.MaterialExpressionCustom)
    cd.set_editor_property("code", d_code())
    cd.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cd.set_editor_property("description", "d = y - bend(x)")
    for node, names in ((ce, ("WP", "T", "N")), (cd, ("WP",))):
        ins = []
        for nm in names:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm)
            ins.append(ci)
        node.set_editor_property("inputs", ins)
        if not MEL.connect_material_expressions(wp, "", node, "WP"):
            raise RuntimeError("WP -> custom 失败")
        if "T" in names and not MEL.connect_material_expressions(tm, "", node, "T"):
            raise RuntimeError("T -> custom 失败")
        if "N" in names and not MEL.connect_material_expressions(N_, "", node, "N"):
            raise RuntimeError("N -> custom 失败")

    # ---- 水位相对前缘：d - e ----
    dme = SUB(cd, ce)

    # ---- UVs：图案绑在前缘上（v 用 d-e），沿 x 平铺 + 缓慢漂移 ----
    u1 = ADD(MUL(xm, 1.0 / TILE1), MUL(tm, DRIFT_U1))
    v1 = ADD(MUL(dme, 1.0 / TILE1), ADD(MUL(tm, DRIFT_V1), 0.11))
    uv1 = BIN(unreal.MaterialExpressionAppendVector, u1, v1)
    v1s = ADD(v1, SHIFT_V)
    uv1s = BIN(unreal.MaterialExpressionAppendVector, u1, v1s)
    u2 = ADD(MUL(xm, 1.0 / TILE2), MUL(tm, 0.020))
    v2 = ADD(MUL(dme, 1.0 / TILE2), ADD(MUL(tm, 0.035), 0.53))
    uv2 = BIN(unreal.MaterialExpressionAppendVector, u2, v2)

    C_ = sample(tex, uv1)
    CS_ = sample(tex, uv1s)
    C2_ = sample(tex, uv2)

    # ---- 主 Custom：返回 float4(rgb, alpha) ----
    cm = new(unreal.MaterialExpressionCustom)
    cm.set_editor_property("code", main_code())
    cm.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cm.set_editor_property("description", "Shore film + foam clumps")
    ins = []
    for nm in ("WP", "T", "D", "E", "C", "CS", "C2", "N", "NA"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cm.set_editor_property("inputs", ins)
    # 注意：Custom 的输入（连 TextureSample 默认输出时）是 float3 —— 取不到 .a → 噪声的 A 通道单独用 "A" 输出连成标量 NA
    conns = (("WP", wp, ""), ("T", tm, ""), ("D", cd, ""), ("E", ce, ""),
             ("C", C_, ""), ("CS", CS_, ""), ("C2", C2_, ""), ("N", N_, ""), ("NA", N_, "A"))
    for nm, src, out in conns:
        try:
            ok = MEL.connect_material_expressions(src, out, cm, nm)
        except Exception as ex:
            ok = False
            log("connect {} ex: {}".format(nm, ex))
        if not ok:
            raise RuntimeError("custom input {} 连线失败".format(nm))

    rgb = new(unreal.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False)
    link(cm, rgb)
    alpha = new(unreal.MaterialExpressionComponentMask, r=False, g=False, b=False, a=True)
    link(cm, alpha)
    ok_e = MEL.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ok_o = MEL.connect_material_property(alpha, "", unreal.MaterialProperty.MP_OPACITY)
    log("connect emissive={} opacity={} nodes={}  debug={!r} aqua={} thin={}".format(
        ok_e, ok_o, counter[0], FOAM_DEBUG, AQUA, THIN))
    if not (ok_e and ok_o):
        raise RuntimeError("材质属性连接失败")
    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    log("M_ShoreFilm 重建完成 -> {}".format(MAT))
    return mat


def place_actor(mesh, mat):
    acting = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    gone = 0
    for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        if a.get_actor_label() in ("ShoreFoam", "ShoreFilm"):
            a.destroy_actor()
            gone += 1
    log("removed old ShoreFoam/ShoreFilm actors: {}".format(gone))
    try:
        smse = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        smse.set_material(mesh, 0, mat)
        log("StaticMeshEditorSubsystem.set_material ok")
    except Exception as ex:
        log("set_material via subsystem fail: {}".format(ex))
    unreal.EditorAssetLibrary.save_loaded_asset(mesh, only_if_is_dirty=False)

    a = acting.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0),
                                      unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label("ShoreFilm")
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    smc.set_material(0, mat)
    try:
        smc.set_editor_property("cast_shadow", False)
    except Exception as ex:
        log("cast_shadow fail: {}".format(ex))
    loc = a.get_actor_location()
    log("ShoreFilm at ({:.0f},{:.0f},{:.0f}) mesh={} mat={}".format(
        loc.x, loc.y, loc.z, smc.static_mesh.get_name() if smc.static_mesh else None, smc.get_material(0)))
    return a


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    tex = import_texture(TEXNAME, SRC_PNG, TEX)
    tex_noise = import_texture(NOISENAME, NOISE_PNG, NOISE)
    mesh = import_mesh()
    mat = make_material(tex, tex_noise)
    place_actor(mesh, mat)
    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

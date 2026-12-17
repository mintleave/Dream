# -*- coding: utf-8 -*-
"""第五轮：岸线白沫带（自建，可控、可复现）。

背景：Water 插件自带的 `Enable Ocean Foam` 实测只有 Height Bias >= ~0.7 时才会出现「浪尖白沫」，
分布在开阔水面、不是岸线白沫带，还会把青绿浅水染成奶白（A/B 图见 docs/10 第 10 节）→ 不用内置海沫。
这里自己做一个贴在水面上的半透明「白沫带」：

  * 贴图 `T_FoamMask`（scripts/gen_foam_mask.py 生成，可平铺蕾丝白沫遮罩）
  * 材质 `M_ShoreFoam`（Unlit + Translucent，世界坐标 UV，两层白沫纹理反向漂移 + swash 进退）
  * 平面 Actor `ShoreFoam`（/Engine/BasicShapes/Plane，1600m x 14m，放在 z=-9.75 = 水面 -10 上方 2.5cm）

白沫带跟随岸线：d = 世界Y - bend(世界X)（bend 与 water44_landscape.py 的 SHORE_BEND 完全一致），
  d>0 是沙滩方向；「冲上岸的前缘」edge = 10 + 35*sin(2πt/5.5) cm 随时间来回；
  前缘向海一侧 55cm 内泡沫迅速变密（coverage），130cm 内保持，再往外 135cm 渐隐；
  用「coverage + 蕾丝纹理 - 1」做溶解（dissolve），所以前缘是自然的破碎蕾丝边，不是一条硬线。

可调标量参数（改 MIC 即可，不用重建材质）：Foam Opacity / Foam Brightness。
其余参数（swash 幅度/周期、纹理平铺尺寸、漂移速度、溶解系数）在下面常量里，改完重跑本脚本。

运行：Run-EditorScript.ps1 -Script scripts/ue/water50_shorefoam.py -DoneFile _downloads/p99_done.txt
（water44_landscape.py 末尾会自动调用本脚本；单独重跑也可以）
"""
import math
import traceback
import unreal

log = lambda m: unreal.log("[W50] {}".format(m))
MEL = unreal.MaterialEditingLibrary
MAP = "/Game/Maps/L_Beach"
MATDIR = "/Game/Materials"
MAT = MATDIR + "/M_ShoreFoam"
TEXDIR = "/Game/Environment/Textures"
TEX = TEXDIR + "/T_FoamMask"
SRC_PNG = r"D:\Project\Dream\SourceArt\Environment\Generated\T_FoamMask.png"
DONE = r"D:\Project\Dream\_downloads\p99_done.txt"

# ★★ 必须与 water44_landscape.py 的 SHORE_BEND 一致（水线 y = bend(x)）★★
BEND = dict(A1=180.0, L1=7000.0, P1=0.6, A2=55.0, L2=1900.0, P2=1.1)

# ---- 白沫带参数（世界单位 cm / 秒）
TILE_A = 200.0      # 主泡沫纹理平铺尺寸（cm）
TILE_B = 70.0      # 细碎泡沫纹理平铺尺寸（cm）
PAN_A = (0.010, -0.045)   # 主纹理 (u/s, v/s) → v 为负 = 图案总体朝岸（+Y）漂
PAN_B = (0.021, -0.060)
W_A, W_B = 0.72, 0.50       # 两层纹理权重
SWASH_PERIOD = 5.5          # swash 周期（秒）
SWASH_AMP = 35.0            # 前缘上下摆幅（cm）
SWASH_BASE = 10.0           # 前缘基准位置（cm，>0 = 到沙滩上）
BAND_RAMP = 55.0            # 从前缘向海一侧多快变密（cm）
BAND_TAIL_START = 130.0     # 从这里之后开始渐隐（cm）
BAND_TAIL_LEN = 135.0       # 渐隐长度（cm）→ 前缘向海 265cm 处完全消失
SOLVE_GAIN = 1.5            # 溶解锐度（越大边缘越硬；1.5 边缘更柔）
COV_GAIN = 1.0              # coverage 预乘（1.0：cov=1 时 alpha≈tex，孔洞可见）
FOAM_COLOR = (0.93, 0.90, 0.98)   # 淡紫白
FOAM_OPACITY = 0.92
FOAM_BRIGHTNESS = 1.0


def build_material(tex):
    if unreal.EditorAssetLibrary.does_asset_exist(MAT):
        mat = unreal.load_asset(MAT)
    else:
        at = unreal.AssetToolsHelpers.get_asset_tools()
        mat = at.create_asset("M_ShoreFoam", MATDIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError("M_ShoreFoam 创建失败")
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
        e = MEL.create_material_expression(mat, cls, -3200 + (counter[0] % 14) * 260, (counter[0] // 14) * 190)
        counter[0] += 1
        if e is None:
            raise RuntimeError("create_material_expression 失败: {}".format(cls))
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def C(v):
        return new(unreal.MaterialExpressionConstant, r=float(v))

    def P(name, default):
        return new(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=float(default))

    def link(src, dst, out="", pin=None):
        names = []
        if pin is not None:
            names = [pin]
        else:
            for n in MEL.get_material_expression_input_names(dst):
                s = str(n)
                if s == "None":
                    names += ["", "None"]
                else:
                    names.append(s)
        for p in names:
            try:
                if MEL.connect_material_expressions(src, out, dst, p):
                    return p
            except Exception:
                pass
        raise RuntimeError("连线失败 {}.{} -> {} ({})".format(src.get_name(), out, dst.get_class().get_name(), pin))

    def parts(v):
        return v if isinstance(v, tuple) else (v, "")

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

    def UN(cls, a):
        e = new(cls)
        na, oa = parts(a)
        link(na, e, oa)
        return e

    def SAT(a):
        return UN(unreal.MaterialExpressionSaturate, a)

    def SINE(a):
        return UN(unreal.MaterialExpressionSine, a)

    # ---- 世界坐标拆分 x / y
    wp = new(unreal.MaterialExpressionWorldPosition)
    mx = new(unreal.MaterialExpressionComponentMask, r=True, g=False, b=False, a=False)
    link(wp, mx)
    my = new(unreal.MaterialExpressionComponentMask, r=False, g=True, b=False, a=False)
    link(wp, my)
    x = mx
    y = my
    log("WorldPosition -> masks ok")

    # ---- 岸线弯曲 bend(x) 与 d = y - bend(x)
    k1 = 2.0 * math.pi / BEND["L1"]
    k2 = 2.0 * math.pi / BEND["L2"]
    b1 = MUL(SINE(ADD(MUL(x, k1), BEND["P1"])), BEND["A1"])
    b2 = MUL(SINE(ADD(MUL(x, k2), BEND["P2"])), BEND["A2"])
    bend = ADD(b1, b2)
    d = SUB(y, bend)

    # ---- swash 前缘 & 泡沫覆盖度
    tm = new(unreal.MaterialExpressionTime)
    sw = SINE(MUL(tm, 2.0 * math.pi / SWASH_PERIOD))
    edge = ADD(MUL(sw, SWASH_AMP), SWASH_BASE)
    u = SUB(edge, d)
    c1 = SAT(MUL(u, 1.0 / BAND_RAMP))
    tail = ADD(MUL(SUB(u, BAND_TAIL_START), -1.0 / BAND_TAIL_LEN), 1.0)
    c2 = SAT(tail)
    cov = MUL(c1, c2)

    # ---- 两层可平铺蕾丝白沫（世界坐标 UV + 时间漂移）
    def sample_layer(tile, pan):
        ux = ADD(MUL(x, 1.0 / tile), MUL(tm, pan[0]))
        uy = ADD(MUL(y, 1.0 / tile), MUL(tm, pan[1]))
        uv = BIN(unreal.MaterialExpressionAppendVector, ux, uy, "A", "B")
        ts = new(unreal.MaterialExpressionTextureSample, texture=tex)
        link(uv, ts, "", "UVs")
        return (ts, "R")

    ta = sample_layer(TILE_A, PAN_A)
    tb = sample_layer(TILE_B, PAN_B)
    texmix = SAT(ADD(MUL(ta, W_A), MUL(tb, W_B)))

    # ---- 溶解：alpha = saturate((cov*COV_GAIN + tex - 1) * SOLVE_GAIN) * opacity
    a0 = MUL(cov, COV_GAIN)
    a1 = ADD(a0, texmix)
    a2 = SUB(a1, 1.0)
    a3 = MUL(a2, SOLVE_GAIN)
    a4 = SAT(a3)
    op = MUL(a4, P("Foam Opacity", FOAM_OPACITY))

    # ---- 颜色（用纹理给白沫一点明暗起伏：泡沫密的地方更亮）
    col = new(unreal.MaterialExpressionConstant3Vector,
              constant=unreal.LinearColor(FOAM_COLOR[0], FOAM_COLOR[1], FOAM_COLOR[2], 1.0))
    shade = ADD(MUL(texmix, 0.22), 0.82)     # 0.82 .. 1.04
    emis = MUL(MUL(col, shade), P("Foam Brightness", FOAM_BRIGHTNESS))

    ok1 = MEL.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ok2 = MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    log("connect emissive={} opacity={} nodes={}".format(ok1, ok2, counter[0]))
    if not (ok1 and ok2):
        raise RuntimeError("材质属性连接失败")
    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    log("M_ShoreFoam 重建完成 -> {}".format(MAT))
    return mat


def import_texture():
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", SRC_PNG)
    task.set_editor_property("destination_path", TEXDIR)
    task.set_editor_property("destination_name", "T_FoamMask")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    log("imported: {}".format(list(task.get_editor_property("imported_object_paths"))))
    tex = unreal.load_asset(TEX)
    if tex is None:
        raise RuntimeError("找不到导入后的贴图 " + TEX)
    try:
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        log("texture set srgb=False TC_MASKS")
    except Exception as ex:
        log("texture settings fail: {}".format(ex))
    unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    return tex


def place_actor(mat):
    acting = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    gone = 0
    for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        if a.get_actor_label() == "ShoreFoam":
            a.destroy_actor()
            gone += 1
    log("removed old ShoreFoam actors: {}".format(gone))
    plane = unreal.load_asset("/Engine/BasicShapes/Plane")
    a = acting.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, -100.0, -9.75),
                                      unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label("ShoreFoam")
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(plane)
    a.set_actor_scale3d(unreal.Vector(1600.0, 14.0, 1.0))
    smc.set_material(0, mat)
    try:
        smc.set_editor_property("cast_shadow", False)
    except Exception as ex:
        log("cast_shadow fail: {}".format(ex))
    loc = a.get_actor_location()
    sc = a.get_actor_scale3d()
    log("ShoreFoam actor at ({:.1f},{:.1f},{:.2f}) scale ({:.0f},{:.0f},{:.0f}) mat={}".format(
        loc.x, loc.y, loc.z, sc.x, sc.y, sc.z, smc.get_material(0)))
    return a


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    tex = import_texture()
    mat = build_material(tex)
    place_actor(mat)
    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

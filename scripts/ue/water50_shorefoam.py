# -*- coding: utf-8 -*-
"""岸线白沫带（自建，可控、可复现）—— 第六轮改为「立体」版本。

背景：Water 插件自带的 `Enable Ocean Foam` 实测只出浪尖白沫（Height Bias>=~0.7 + global DF），
不是岸线白沫带（A/B 见 docs/10 第 10 节）→ 岸线白沫自己用平面 + 材质做。

第六轮（用户反馈「很生硬、像贴图、不够立体」，docs/10 第 11 节）改动：
  * 纹理：主纹理改用 Water 插件自带的 `T_WaterFlow_01_Foam_Tiled`（2048² 泡沫漩涡图，**引用插件资产不拷贝**）；
    我们的 `T_FoamMask` 退为「孔洞/腐蚀」层。**注意插件泡沫图是 sRGB → 材质里采出是线性值（均值≈0.478），
    阈值按线性统计做**（`(R-0.20)*1.9`），否则 alpha 直接归零、泡沫「消失」。
  * 透明度：从硬溶解 → 「厚度」思路：`body = cov*saturate((tex*1.4 - (1-cov*0.8))*2.2)`，
    再叠一层 `cov*0.18` 的半透明「水膜」wash → 厚处白实、薄处透蓝、边缘柔和。
    （公式用 numpy 模拟调过：cov=1→α≈0.9、0.7→0.47、0.4→0.18）
  * 着色：Unlit + **假光照浮雕**：沿 +Y（朝太阳）偏移 13.3cm 再采一次高度，
    `dh = h(y+13cm)-h(y)` → `shade = 0.76 + 0.46*saturate(0.5+dh*2.1) + 0.28*saturate(dh*3)`，
    再乘 `(0.85+0.20*tex)` → 迎光面亮、背光是淡紫灰，有「鼓起来」的明暗。
    （试过 Default Lit + 法线贴图：半透明光照偏灰、方向感弱，弃；见 docs/10 11.4）
  * 其余（岸线跟随 bend、swash 进退、两层漂移）沿用第五轮。

第七轮（反馈「静态还行，动态像跳动的插图、消失生硬」）动画 v3：
  * swash：单正弦 → 非对称（34% 时间快涨、66% 慢退），周期 5.5→6.5s，前缘范围 -20..+60cm；
  * 纹理 UV 的 v 改用 `d − edge`：泡沫花纹绑在浪头上跟着进退（不再是固定贴图 + 滑动窗口）；
  * 退潮残沫：前缘以上 70cm 的「残沫」随前缘退去逐渐淡出（~3.7s），不再整片啪一下消失；
  * 明暗下限 0.76→0.82、厚度对明暗的影响减小：薄处淡出时不再偏灰「发黑」。
  （海浪替换：更大涌浪 / mask / 内置浪尖白沫的探索见 docs/10 §12，尚未定稿）

第八轮（2026-12-18，替换平面海浪）对白沫带的两处小改：
  * swash 周期 6.5→4.1s，与主涌浪（L=26m → T=4.08s）同周期；加 SWASH_PHASE=0.255 让「白沫涨到最高」
    比「波峰到岸」晚约 0.35s → 白沫的涨落跟着涌浪的节奏；
  * 浪尖白沫交给新的 M_CrestFoam 覆盖层（water52_crestfoam.py，长在真实浪面上），本平面白沫带仍负责岸线洗沙。

材质 `M_ShoreFoam`（/Game/Materials/M_ShoreFoam）· 贴图 `T_FoamMask`（/Game/Environment/Textures）·
平面 Actor `ShoreFoam`（/Engine/BasicShapes/Plane，1600m x 14m @ (0,-100,-9.75)，无阴影）。
`load_plugin_foam()` 仍会检查 `T_WaterFlow_01_Foam_Tiled_N` 是否存在（当前 Unlit 版不用它）。

可调标量参数：`Foam Opacity`、`Foam Brightness`（在 MIC 里改，不用重建材质）。
其余常量在下面，改完重跑本脚本。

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
FOAM_TEX = "/Water/Textures/Foam/T_WaterFlow_01_Foam_Tiled"
FOAM_NRM = "/Water/Textures/Foam/T_WaterFlow_01_Foam_Tiled_N"
DONE = r"D:\Project\Dream\_downloads\p99_done.txt"

# ★★ 必须与 water44_landscape.py 的 SHORE_BEND 一致（水线 y = bend(x)）★★
BEND = dict(A1=180.0, L1=7000.0, P1=0.6, A2=55.0, L2=1900.0, P2=1.1)

# ---- 白沫带参数（世界单位 cm / 秒）
TILE_P = 380.0            # 插件泡沫图（主层）平铺尺寸
TILE_P2 = 170.0           # 插件泡沫图（次层，打散重复感）
TILE_M = 190.0            # 我们的蕾丝遮罩（孔洞层）平铺尺寸
PAN_P = (0.006, -0.022)   # 主层漂移 (u/s, v/s)，v<0 = 朝岸
PAN_P2 = (0.013, -0.031)
PAN_M = (0.010, -0.045)
W_P, W_P2 = 0.82, 0.45    # 两层泡沫图权重（各自先拉对比度）
MASK_MIX = 0.55           # 遮罩对 tex 的调制：tex *= (0.55 + 0.55*mask)
SWASH_PERIOD = 4.1        # swash 周期（秒）——第八轮：改成和主涌浪同周期（L=26m → T=sqrt(2πL/g)=4.08s）
SWASH_RISE_FRAC = 0.34    # 涨潮占周期的比例：快涨（34%）慢退（66%）→ 不再机械地来回平移
SWASH_PHASE = 0.255       # 相位：让白沫涨到最高比「波峰到岸」晚约 0.35s（ph=frac(t/T+P) 时 wave 在 ph=RISE 处最大）
SWASH_AMP = 80.0          # 前缘上下摆幅（cm）
SWASH_BASE = -20.0        # 前缘最低位置（cm，负 = 退到水线以下）
RESIDUAL = 0.65           # 退潮后留在沙滩上的「残沫」强度（0 = 关）
RESIDUAL_LEN = 70.0       # 残沫向前缘以上延伸多长（cm）→ 前缘退 70cm 后完全淡出
BAND_RAMP = 55.0          # 从前缘向海一侧多快变密（cm）
BAND_TAIL_START = 130.0   # 从这里之后开始渐隐（cm）
BAND_TAIL_LEN = 135.0     # 渐隐长度（cm）→ 前缘向海 265cm 处完全消失
TEX_GAIN = 1.4            # 厚度纹理进 alpha 前的增益
COV_BIAS = 0.8            # cov 对「稀薄处」的补偿：alpha 阈值 = 1 - cov*COV_BIAS，再被 tex*TEX_GAIN 顶掉
SOLVE_GAIN = 2.2          # 厚度→alpha 的增益
WASH = 0.18               # 「水膜」半透明底：alpha >= cov*WASH
FOAM_COLOR = (0.95, 0.93, 0.99)   # 淡紫白
FOAM_OPACITY = 0.95
FOAM_BRIGHTNESS = 1.0
SHADE_SHIFT_V = 0.035     # 朝太阳（-Y）偏 0.035 个 tile = 13.3 cm，用高度差做浮雕感
SHADE_FLOOR = 0.82        # 背光面最低亮度（淡紫灰，不脏黑；第七轮 0.76→0.82：薄处淡出时不再发灰发黑）
SHADE_RANGE = 0.40        # 明暗跨度：0.82 .. 1.22
SHADE_GAIN = 1.9          # 高度差 → 明暗的灵敏度
GLINT = 0.22              # 向光坡的「高光」加成（= dh>0 的峰）


def build_material(tex_mask, tex_foam, tex_nrm):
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

    def COSINE(a):
        return UN(unreal.MaterialExpressionCosine, a)

    def FRAC(a):
        return UN(unreal.MaterialExpressionFrac, a)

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

    # ---- 非对称 swash：快涨（占 R 的时间）慢退 → 不再机械地来回平移
    #      ph = frac(t/T); up = sin(π/2·sat(ph/R)); down = cos(π/2·sat((ph-R)/(1-R))); wave = up·down
    tm = new(unreal.MaterialExpressionTime)
    # 第八轮：和主涌浪同周期 + 相位对齐（波峰 t=0 到岸 → 白沫峰值在 t≈0.35s）→ 白沫的涨落跟着涌浪的节奏走
    ph = FRAC(ADD(MUL(tm, 1.0 / SWASH_PERIOD), SWASH_PHASE))
    up = SINE(MUL(SAT(MUL(ph, 1.0 / SWASH_RISE_FRAC)), math.pi * 0.5))
    down = COSINE(MUL(SAT(MUL(SUB(ph, SWASH_RISE_FRAC), 1.0 / (1.0 - SWASH_RISE_FRAC))), math.pi * 0.5))
    wave = MUL(up, down)
    edge = ADD(SWASH_BASE, MUL(wave, SWASH_AMP))
    u = SUB(edge, d)
    c1 = SAT(MUL(u, 1.0 / BAND_RAMP))
    tail = ADD(MUL(SUB(u, BAND_TAIL_START), -1.0 / BAND_TAIL_LEN), 1.0)
    c2 = SAT(tail)
    cov_main = MUL(c1, c2)

    # ---- 退潮后的「残沫」：d > edge（u<0，前缘以上的沙滩）向上 RESIDUAL_LEN 内残留，随前缘退去而渐隐
    neg = SAT(MUL(u, -1.0 / 10.0))                                # u < -10cm → 1，u→0 渐 0
    res = MUL(SAT(ADD(1.0, MUL(u, 1.0 / RESIDUAL_LEN))), neg)     # 距前缘越远越小，70cm 处 0
    cov = SAT(BIN(unreal.MaterialExpressionMax, cov_main, MUL(res, RESIDUAL), "A", "B"))

    # ---- UV 采样：泡沫纹理的 v 用 d−edge（图案绑在浪头上、跟着进退），x 照旧；遮罩层仍用世界 y
    dd = SUB(d, edge)

    def world_uv(tile, pan, off=(0.0, 0.0), front=False):
        ux = ADD(ADD(MUL(x, 1.0 / tile), MUL(tm, pan[0])), off[0])
        src = dd if front else y
        uy = ADD(ADD(MUL(src, 1.0 / tile), MUL(tm, pan[1])), off[1])
        return BIN(unreal.MaterialExpressionAppendVector, ux, uy, "A", "B")

    def sample(tex, tex_uv, sampler=None):
        ts = new(unreal.MaterialExpressionTextureSample, texture=tex)
        if sampler is not None:
            ts.set_editor_property("sampler_type", sampler)
        link(tex_uv, ts, "", "UVs")
        return ts

    uvA = world_uv(TILE_P, PAN_P, front=True)
    uvB = world_uv(TILE_P2, PAN_P2, front=True)
    uvM = world_uv(TILE_M, PAN_M)
    uvAS = world_uv(TILE_P, PAN_P, (0.0, SHADE_SHIFT_V), front=True)   # 朝太阳（-Y）方向偏移一点，用来算高度梯度
    tsA = sample(tex_foam, uvA)
    tsB = sample(tex_foam, uvB)
    tsM = sample(tex_mask, uvM)
    tsAS = sample(tex_foam, uvAS)

    # ---- 泡沫「厚度」纹理：插件泡沫图拉对比 → 两层加权 → 用我们的遮罩挖孔
    # 注意：插件泡沫图是 sRGB，材质里采出来是线性值（均值≈0.48、σ≈0.21，见 numpy 统计）→ 用 0.20/1.9 拉对比
    fA = SAT(MUL(SUB((tsA, "R"), 0.20), 1.9))
    fB = SAT(MUL(SUB((tsB, "R"), 0.20), 1.9))
    fcomb = ADD(MUL(fA, W_P), MUL(fB, W_P2))
    mask_mod = ADD(MUL((tsM, "R"), MASK_MIX), 1.0 - MASK_MIX)   # 0.55 .. 1.10
    tex = SAT(MUL(fcomb, mask_mod))
    log("foam texture chain ok")

    # ---- 透明度：「厚度」思路（数值模拟校准过：cov=1→α≈0.9、0.7→0.47、0.4→0.18）
    #   body = cov * saturate((tex*TEX_GAIN - (1 - cov*COV_BIAS)) * SOLVE_GAIN)
    #   alpha = max(body, cov*WASH)   —— 厚处白实，薄处透蓝，边缘柔和
    t2 = ADD(SUB(MUL(tex, TEX_GAIN), 1.0), MUL(cov, COV_BIAS))
    body = MUL(SAT(MUL(t2, SOLVE_GAIN)), cov)
    wash = MUL(cov, WASH)
    alpha0 = SAT(BIN(unreal.MaterialExpressionMax, body, wash, "A", "B"))
    op = MUL(alpha0, P("Foam Opacity", FOAM_OPACITY))

    # ---- 假光照（Unlit + 高度梯度浮雕）：太阳在 -Y（海那边、低角度）
    #   高度 h 沿 Y 的梯度 dh = h(y+dy) - h(y)：朝向太阳的坡更亮 → 泡沫有「鼓起来」的明暗。
    #   t = saturate(0.5 + dh*SHADE_GAIN) ∈ [0,1]；shade = SHADE_FLOOR + SHADE_RANGE*t ∈ [0.72,1.14]
    #   （背光只到淡紫灰 0.72，不会脏黑）；再乘厚度明暗 (0.85 + 0.20*tex)。
    hshift = (tsAS, "R")
    dh = SUB(hshift, (tsA, "R"))
    tsh = SAT(ADD(0.5, MUL(dh, SHADE_GAIN)))
    glint = SAT(MUL(dh, 3.0))
    shade = ADD(ADD(SHADE_FLOOR, MUL(SHADE_RANGE, tsh)), MUL(glint, GLINT))
    shade2 = MUL(shade, ADD(0.88, MUL(tex, 0.14)))
    col = new(unreal.MaterialExpressionConstant3Vector,
              constant=unreal.LinearColor(FOAM_COLOR[0], FOAM_COLOR[1], FOAM_COLOR[2], 1.0))
    emis = MUL(MUL(col, shade2), P("Foam Brightness", FOAM_BRIGHTNESS))
    ok2 = MEL.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ok3 = MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    log("connect emissive={} opacity={} nodes={}".format(ok2, ok3, counter[0]))
    if not (ok2 and ok3):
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


def load_plugin_foam():
    tf = unreal.load_asset(FOAM_TEX)
    tn = unreal.load_asset(FOAM_NRM)
    if tf is None or tn is None:
        raise RuntimeError("找不到插件泡沫贴图: {} / {}".format(FOAM_TEX, FOAM_NRM))
    log("plugin foam textures: {} ({}x{}), normal={}".format(tf.get_name(), tf.blueprint_get_size_x(), tf.blueprint_get_size_y(), tn.get_name()))
    return tf, tn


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
    tf, tn = load_plugin_foam()
    mat = build_material(tex, tf, tn)
    place_actor(mat)
    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

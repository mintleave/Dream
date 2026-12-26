# -*- coding: utf-8 -*-
"""第八轮：浪尖白沫覆盖层（M_CrestFoam + SM_CrestFoamGrid + CrestFoamOverlay）。
第九轮 R9-4：白沫从「插件细丝 + 稀疏阈值」→「T_FoamClump 团块贴图」的**团块状浪冠白线**
（crest 阈值 0.33→0.26、宽度 0.26→0.30，覆盖率→团块阈值；假光照浮雕；见 crest_foam_code）。

为什么自建：把插件的 BeachFoam 材质层导出成 T3D 后看清了它的公式——所谓 Height Bias 并不是「浪高阈值」，
而是加在一张 tiled 泡沫贴图上的偏移：`foam = saturate(TS2 + HeightBias - 1) * saturate(depth/64) * FoamOpacity`
（TransitionPhase 来自 FluidSim 的 FoamRT，我们没开 FluidSim → 它是 0）。
→ 不开 FluidSim 时内置 Ocean Foam = 一层静态泡沫纹理「白纱」，跟浪高无关（A/B 见 docs/10 §13）。

所以自己做：一块 2m 一格的细分网格（SM_CrestFoamGrid，OBJ 导入），材质里
  1) 用**和 Ocean 完全相同的 6 个 Gerstner 涌浪 + 同一套深度衰减**算每个像素的浪高 h（Custom HLSL）；
  2) WPO = (hx, hy, h+1.5cm) → 整块白沫跟着真实浪面起伏（不再是平面贴纸）；
  3) crest = saturate((hn − bias)/width)（hn = 归一化浪高），只在浪峰附近出白沫；
  4) 用插件泡沫图 `T_WaterFlow_01_Foam_Tiled` 打散成蕾丝状；
  5) 时间读 MPC_Water 的 `Time`（和海水波浪同一个时钟，保证同步）。

注意：浪参数（SWELL / RECIPE / BEND / MASK_DEPTH）必须与 `water44_landscape.py` 的最终值一致！
改浪之后重跑本脚本即可（会重新生成 HLSL 常量）。
"""
import math
import os
import traceback
import unreal

log = lambda m: unreal.log("[W52] {}".format(m))
MEL = unreal.MaterialEditingLibrary
MAP = "/Game/Maps/L_Beach"
MATDIR = "/Game/Materials"
MAT = MATDIR + "/M_CrestFoam"
MESHDIR = "/Game/Environment/Meshes"
MESHNAME = "SM_CrestFoamGrid"
MESH = MESHDIR + "/" + MESHNAME
OBJ = r"D:\Project\Dream\SourceArt\Environment\Generated\SM_CrestFoamGrid.obj"
FOAM_TEX = "/Water/Textures/Foam/T_WaterFlow_01_Foam_Tiled"
MPC = "/Water/Materials/MPC/MPC_Water"
DONE = r"D:\Project\Dream\_downloads\p109_done.txt"

# ★★ 必须与 water44_landscape.py / DreamShoreWaves.cpp 的最终值一致 ★★
SWELL = dict(wavelength=2600.0, amplitude=60.0, steepness=0.32, wind=90.0, spread=1.0)
RECIPE = [
    (1.00, 1.00, 1.00, 0.0),
    (0.68, 0.50, 0.62, 6.0),
    (0.42, 0.26, 0.45, -9.0),
    (1.35, 0.60, 0.60, -3.0),
    (0.26, 0.12, 0.30, 14.0),
    (0.18, 0.06, 0.20, -16.0),
]
BEND = dict(A1=180.0, L1=7000.0, P1=0.6, A2=55.0, L2=1900.0, P2=1.1)
MASK_DEPTH = 450.0     # 与 Ocean.target_wave_mask_depth 一致
RIPPLE_SUM_A = 14.0    # 3 个细碎波纹的振幅和（约 5cm × 3 × 0.95）——归一化用

# ---- 白沫外观常量（第九轮 R9-4：改成「团块浪冠白线」）
# 旧版：插件泡沫图细丝 + 稀疏阈值 → 零散小点（用户说 「海边还是平」）。
# 新版：用与岸线同一张 T_FoamClump 团块贴图；浪高覆盖率 cov 决定团块阈值 → 浪冠上出现
#       较连续的白色团块带（有孔洞/碎泡），阈值 0.33→0.26、宽度 0.26→0.30 让白线更明显。
CLUMP_TEX = "/Game/Environment/Textures/T_FoamClump"
TILE = 420.0               # 团块贴图平铺（cm）
TILE2 = 160.0              # 细一层（孔洞/碎泡）
UV_DRIFT = (0.004, -0.018)
FOAM_COLOR = (0.95, 0.94, 0.99)
CREST_BIAS = 0.26          # 浪高阈值（归一化浪高 hn ∈ [-1,1]）
NEAR_BONUS = 0.22          # 浅水区把阈值降一点 → 近岸更容易冒白
NEAR_DEPTH = 120.0         # 阈值变化的深度范围（cm）
CREST_WIDTH = 0.30
DEPTH_GATE = 25.0          # depth < 25cm 不出白沫（水线附近浪太小）
OPACITY = 0.92
Z_OFFSET = 1.5             # WPO +1.5cm，防 z-fighting
SHIFT_V = 0.045            # 假光照：v 偏 0.045 个 tile（≈19cm）再采一次


def wave_terms():
    """优先从关卡里的 Ocean 读「真正送去 GPU 的」波列（含 ripple → WPO 才能和浪面完全对齐）；失败再退回 RECIPE。"""
    try:
        for a in unreal.EditorLevelLibrary.get_all_level_actors():
            if a.get_actor_label() == "Ocean":
                waves = a.get_editor_property("water_waves")
                out = []
                for w in waves.get_editor_property("gerstner_waves"):
                    L = float(w.get_editor_property("wave_length"))
                    A = float(w.get_editor_property("amplitude"))
                    S = float(w.get_editor_property("steepness"))
                    d = w.get_editor_property("direction")
                    k = 2.0 * math.pi / L
                    out.append(dict(L=L, A=A, S=S, dx=float(d.x), dy=float(d.y), k=k, w=math.sqrt(k * 980.0)))
                if out:
                    log("read {} waves from Ocean (incl. ripples)".format(len(out)))
                    return out
    except Exception as ex:
        log("read ocean waves fail (fallback to RECIPE): {}".format(ex))
    g = 980.0
    terms = []
    for lr, ar, sr, da in RECIPE:
        L = SWELL["wavelength"] * lr
        A = SWELL["amplitude"] * ar
        S = SWELL["steepness"] * sr
        ang = math.radians(SWELL["wind"] + da * SWELL["spread"])
        k = 2.0 * math.pi / L
        terms.append(dict(L=L, A=A, S=S, dx=math.cos(ang), dy=math.sin(ang), k=k, w=math.sqrt(k * g)))
    return terms


def hls_common(terms):
    """浪高 + 位移 + 深度衰减（与 GerstnerWaveFunctions.ush / DreamShoreWaves 一致）。"""
    lines = []
    lines.append("float2 p = WP.xy;")
    lines.append("float bend = %.3f*sin(p.x*(6.2831853/%.1f)+%.3f) + %.3f*sin(p.x*(6.2831853/%.1f)+%.3f);" % (
        BEND["A1"], BEND["L1"], BEND["P1"], BEND["A2"], BEND["L2"], BEND["P2"]))
    lines.append("float yy = p.y - bend;")
    lines.append("float gz = -10.0;")
    lines.append("if (yy < 0.0) {")
    lines.append("  if (yy > -150.0) gz = lerp(-10.0, -13.0, -yy/150.0);")
    lines.append("  else if (yy > -400.0) gz = lerp(-13.0, -20.0, (-yy-150.0)/250.0);")
    lines.append("  else if (yy > -800.0) gz = lerp(-20.0, -34.0, (-yy-400.0)/400.0);")
    lines.append("  else if (yy > -1500.0) gz = lerp(-34.0, -62.0, (-yy-800.0)/700.0);")
    lines.append("  else if (yy > -3000.0) gz = lerp(-62.0, -112.0, (-yy-1500.0)/1500.0);")
    lines.append("  else if (yy > -6000.0) gz = lerp(-112.0, -195.0, (-yy-3000.0)/3000.0);")
    lines.append("  else if (yy > -12000.0) gz = lerp(-195.0, -300.0, (-yy-6000.0)/6000.0);")
    lines.append("  else gz = -300.0 - (-yy-12000.0)*0.01;")
    lines.append("}")
    lines.append("float depth = max(0.0, -10.0 - gz);")
    lines.append("float att = 1.0 - exp(-depth/%.3f);" % (MASK_DEPTH * 0.5))
    lines.append("float w = 0.0; float hx = 0.0; float hy = 0.0;")
    for t in terms:
        qk = t["S"] / t["k"]
        lines.append("  { float ph = %.6f*(%.5f*p.x + %.5f*p.y) - %.5f*T; float s, c; sincos(ph, s, c);" % (
            t["k"], t["dx"], t["dy"], t["w"]))
        lines.append("    w += %.3f*c; hx -= %.3f*s*%.5f; hy -= %.3f*s*%.5f; }" % (
            t["A"], qk, t["dx"], qk, t["dy"]))
    return "\n".join(lines)


def build_code(terms):
    common = hls_common(terms)
    sum_a = sum(t["A"] for t in terms)
    wpo = ("// crest foam overlay WPO: same Gerstner waves as the Ocean\n"
           + common + "\n"
           "float k = att;\n"
           "return float3(hx*k, hy*k, w*k + %.2f);\n" % Z_OFFSET)
    crest = ("// crest mask from normalized wave height\n"
             + common + "\n"
             + "float hn = w / %.2f;\n" % sum_a
             + "float bias = %.3f - %.3f*saturate(1.0 - depth/%.1f);\n" % (CREST_BIAS, NEAR_BONUS, NEAR_DEPTH)
             + "float crest = saturate((hn - bias) / %.3f);\n" % CREST_WIDTH
             + "crest *= saturate(depth / %.1f);\n" % DEPTH_GATE
             + "return crest;\n")
    if os.environ.get("DREAM_CREST_DEBUG", "") == "1":
        # 调试：恒定 alpha=0.8、抬高 60cm → 确认网格/材质到底有没有画出来
        crest = "return 0.8;\n"
        wpo = "return float3(0, 0, 60.0);\n"
    elif os.environ.get("DREAM_CREST_DEBUG", "") == "2":
        # 调试：保留 crest 公式，但把整块平面抬到水面上方 40cm（不跟浪）→ 看 crest 是否出白沫
        wpo = "return float3(0, 0, 40.0);\n"
    elif os.environ.get("DREAM_CREST_DEBUG", "") == "3":
        # 调试：输出平滑的 hn 场（0..1）→ 检查 WP/T 输入到底有没有值
        crest = ("// debug: smooth hn field\n" + common + "\n"
                 + "float hn = w / %.2f;\n" % sum_a
                 + "return saturate(hn*0.5 + 0.5);\n")
        wpo = "return float3(0, 0, 40.0);\n"
    elif os.environ.get("DREAM_CREST_DEBUG", "") == "4":
        # 调试：只看 WP.x 梯度（左 0 → 右 1）
        crest = "float2 p = WP.xy; return saturate(p.x/15000.0 + 0.5);\n"
        wpo = "return float3(0, 0, 40.0);\n"
    elif os.environ.get("DREAM_CREST_DEBUG", "") == "5":
        # 调试：只看 T（0..1 随时间闪）
        crest = "return saturate(frac(T*0.1));\n"
        wpo = "return float3(0, 0, 40.0);\n"
    return wpo, crest


def crest_foam_code():
    """Custom(float4)：浪冠白沫团块 —— rgb + alpha。
    CREST = 浪高覆盖率（0..1，由 build_code 的 crest 公式给出）
    CR/CB = T_FoamClump 的 mass/bubbles；CSR = 偏 v 再采的 mass（假光照）；CL/C2B = 细层 lace/bubbles
    """
    return (
        "float cov = CREST;\n"
        "float thr = 1.0 - cov * 0.95;\n"
        "float clump = saturate((CR - thr) / 0.16);\n"
        "clump = clump*clump*(3.0-2.0*clump);\n"
        "float holes = saturate(0.25 + 1.5*CL);\n"
        "float foam = clump * (0.45 + 0.55*holes);\n"
        "float bub = saturate(CB + 0.5*C2B);\n"
        "foam = saturate(foam + bub * (0.25 + 0.75*cov) * 0.8);\n"
        "foam *= %.2f;\n"
        "float dh = CSR - CR;\n"
        "float sh = saturate(0.5 + dh * 2.6);\n"
        "float glint = saturate(dh * 3.4);\n"
        "float shade = 0.85 + 0.35*sh + 0.22*glint;\n"
        "shade *= 0.88 + 0.16*holes;\n"
        "float3 col = float3(%.3f, %.3f, %.3f) * shade;\n"
        "return float4(col, foam);\n"
    ) % (OPACITY, FOAM_COLOR[0], FOAM_COLOR[1], FOAM_COLOR[2])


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


def make_material(terms):
    if unreal.EditorAssetLibrary.does_asset_exist(MAT):
        mat = unreal.load_asset(MAT)
    else:
        at = unreal.AssetToolsHelpers.get_asset_tools()
        mat = at.create_asset("M_CrestFoam", MATDIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError("M_CrestFoam 创建失败")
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
        e = MEL.create_material_expression(mat, cls, -3400 + (counter[0] % 12) * 280, (counter[0] // 12) * 210)
        counter[0] += 1
        if e is None:
            raise RuntimeError("create_material_expression 失败: {}".format(cls))
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def C(v):
        return new(unreal.MaterialExpressionConstant, r=float(v))

    def BIN(cls, a, b):
        if isinstance(a, (int, float)):
            a = C(a)
        if isinstance(b, (int, float)):
            b = C(b)
        e = new(cls)
        na, oa = (a if isinstance(a, tuple) else (a, ""))
        nb, ob = (b if isinstance(b, tuple) else (b, ""))
        if not MEL.connect_material_expressions(na, oa, e, "A"):
            raise RuntimeError("连线 A 失败 " + cls.get_name() if hasattr(cls, "get_name") else "连线A失败")
        if not MEL.connect_material_expressions(nb, ob, e, "B"):
            raise RuntimeError("连线 B 失败")
        return e

    def MUL(a, b):
        return BIN(unreal.MaterialExpressionMultiply, a, b)

    def ADD(a, b):
        return BIN(unreal.MaterialExpressionAdd, a, b)

    def SUB(a, b):
        return BIN(unreal.MaterialExpressionSubtract, a, b)

    def SAT(a):
        e = new(unreal.MaterialExpressionSaturate)
        na, oa = (a if isinstance(a, tuple) else (a, ""))
        MEL.connect_material_expressions(na, oa, e, "")
        return e

    wp = new(unreal.MaterialExpressionWorldPosition)

    # ---- 时间：MaterialExpressionTime + 可调相位补偿（Time Offset 秒）
    # （MPC_Water 的 Time 也能读，但 CollectionParameter 的 ParameterId 是 protected、
    #   Python 设不了 → 找不到参数 → 读出来是 0。改用 Time 节点：它和 WaterSubsystem
    #   累加的 NonSmoothedWorldTimeSeconds 都是「世界开始后经过的秒数」，实测同相。）
    tm = new(unreal.MaterialExpressionTime)
    toff = new(unreal.MaterialExpressionScalarParameter, parameter_name="Time Offset", default_value=0.0)
    tm = ADD(tm, toff)

    # ---- 两个 Custom 节点：WPO（float3）/ crest（float）
    wpo_code, crest_code = build_code(terms)
    cw = new(unreal.MaterialExpressionCustom)
    cw.set_editor_property("code", wpo_code)
    cw.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cc = new(unreal.MaterialExpressionCustom)
    cc.set_editor_property("code", crest_code)
    cc.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    for node in (cw, cc):
        ins = []
        for nm in ("WP", "T"):
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm)
            ins.append(ci)
        node.set_editor_property("inputs", ins)
        if not MEL.connect_material_expressions(wp, "", node, "WP"):
            raise RuntimeError("WP -> custom 失败")
        if not MEL.connect_material_expressions(tm, "", node, "T"):
            raise RuntimeError("T -> custom 失败")
    log("custom nodes ok (wpo {} chars, crest {} chars)".format(len(wpo_code), len(crest_code)))

    # ---- 泡沫团贴图 T_FoamClump（与岸线同一张；世界 UV + 漂移）→ 三个采样（团块 / 假光照偏移 / 细层）
    xm = new(unreal.MaterialExpressionComponentMask, r=True, g=False, b=False, a=False)
    MEL.connect_material_expressions(wp, "", xm, "")
    ym = new(unreal.MaterialExpressionComponentMask, r=False, g=True, b=False, a=False)
    MEL.connect_material_expressions(wp, "", ym, "")

    def append2(a, b):
        v = new(unreal.MaterialExpressionAppendVector)
        if not MEL.connect_material_expressions(a, "", v, "A"):
            raise RuntimeError("AppendVector A 连线失败")
        if not MEL.connect_material_expressions(b, "", v, "B"):
            raise RuntimeError("AppendVector B 连线失败")
        return v

    ux = ADD(MUL(xm, 1.0 / TILE), MUL(tm, UV_DRIFT[0]))
    uy = ADD(MUL(ym, 1.0 / TILE), MUL(tm, UV_DRIFT[1]))
    uv = append2(ux, uy)
    uvS = append2(ux, ADD(uy, SHIFT_V))
    u2x = ADD(MUL(xm, 1.0 / TILE2), MUL(tm, 0.012))
    u2y = ADD(MUL(ym, 1.0 / TILE2), MUL(tm, 0.031))
    uv2 = append2(u2x, u2y)

    clump_tex = unreal.load_asset(CLUMP_TEX)
    if clump_tex is None:
        raise RuntimeError("找不到 " + CLUMP_TEX)

    def sample(tex, uv_):
        ts = new(unreal.MaterialExpressionTextureSample)
        ts.set_editor_property("texture", tex)
        if not MEL.connect_material_expressions(uv_, "", ts, "UVs"):
            raise RuntimeError("UV -> texture fail")
        return ts

    ts = sample(clump_tex, uv)
    tsS = sample(clump_tex, uvS)
    ts2 = sample(clump_tex, uv2)

    # ---- 浪冠白沫：浪高覆盖率 cc → 团块阈值；一个 Custom(float4) 出 rgb + alpha
    cf = new(unreal.MaterialExpressionCustom)
    cf.set_editor_property("code", crest_foam_code())
    cf.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cf.set_editor_property("description", "Crest whitecap clumps")
    ins = []
    for nm in ("CREST", "CR", "CB", "CSR", "CL", "C2B"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cf.set_editor_property("inputs", ins)
    for nm, src, out in (("CREST", cc, ""), ("CR", ts, "R"), ("CB", ts, "B"),
                         ("CSR", tsS, "R"), ("CL", ts2, "G"), ("C2B", ts2, "B")):
        if not MEL.connect_material_expressions(src, out, cf, nm):
            raise RuntimeError("crest foam input {} 连线失败".format(nm))

    rgb = new(unreal.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False)
    if not MEL.connect_material_expressions(cf, "", rgb, ""):
        raise RuntimeError("crest foam -> RGB mask 失败")
    am = new(unreal.MaterialExpressionComponentMask, r=False, g=False, b=False, a=True)
    if not MEL.connect_material_expressions(cf, "", am, ""):
        raise RuntimeError("crest foam -> alpha mask 失败")
    emis = rgb
    alpha = am

    # MP_WorldPositionOffset 在 C++ 枚举里是 UMETA(Hidden) → Python 枚举里没有它
    # → 用我们自己 C++ 的 UDreamMaterialTools.ConnectWorldPositionOffset（DreamMaterialTools.cpp）。
    ok_w = unreal.DreamMaterialTools.connect_world_position_offset(mat, cw, 0)
    ok_e = MEL.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ok_o = MEL.connect_material_property(alpha, "", unreal.MaterialProperty.MP_OPACITY)
    log("connect wpo={} emissive={} opacity={} nodes={}".format(ok_w, ok_e, ok_o, counter[0]))
    if not (ok_w and ok_e and ok_o):
        raise RuntimeError("材质属性连接失败")
    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    log("M_CrestFoam 重建完成")
    return mat


def place_actor(mesh, mat):
    acting = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    # 删旧 actor
    for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        if a.get_actor_label() == "CrestFoamOverlay":
            a.destroy_actor()
    # 给 mesh 设材质（静态网格资产只 1 个 slot）
    try:
        smse = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        smse.set_material(mesh, 0, mat)
        log("StaticMeshEditorSubsystem.set_material ok")
    except Exception as ex:
        log("set_material via subsystem fail: {}".format(ex))
        try:
            mats = mesh.get_editor_property("static_materials")
            log("static_materials before: {}".format(mats))
        except Exception as ex2:
            log("read static_materials fail: {}".format(ex2))
    unreal.EditorAssetLibrary.save_loaded_asset(mesh, only_if_is_dirty=False)

    a = acting.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, -10.0),
                                      unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label("CrestFoamOverlay")
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    smc.set_static_mesh(mesh)
    smc.set_material(0, mat)
    try:
        smc.set_editor_property("cast_shadow", False)
    except Exception as ex:
        log("cast_shadow fail: {}".format(ex))
    loc = a.get_actor_location()
    log("CrestFoamOverlay at ({:.0f},{:.0f},{:.0f}) mesh={} mat={}".format(
        loc.x, loc.y, loc.z, smc.static_mesh.get_name() if smc.static_mesh else None, smc.get_material(0)))
    return a


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    # ------------------------------------------------------------------
    # R14（2026-12-26 用户：「这种乳白色的效果暂时先全都去掉吧」）：
    # 默认从场景撤下浪冠白沫覆盖层（水面上那大片乳白泡沫 = 它）；脚本/材质/网格/图保留。
    # 想恢复：$env:DREAM_CREST_ENABLE="1"; 跑本脚本（会重读 Ocean 波列并重建 CrestFoamOverlay）。
    # ------------------------------------------------------------------
    if os.environ.get("DREAM_CREST_ENABLE", "0") != "1":
        n_rm = 0
        for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
            if a.get_actor_label() == "CrestFoamOverlay":
                a.destroy_actor(); n_rm += 1
        log("R14 crest foam DISABLED (DREAM_CREST_ENABLE!=1); removed actors: {}".format(n_rm))
        if n_rm > 0:
            log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
    else:
        terms = wave_terms()
        log("waves: " + "; ".join("L={:.0f} A={:.1f} S={:.2f} dir=({:.3f},{:.3f})".format(t["L"], t["A"], t["S"], t["dx"], t["dy"]) for t in terms))
        mesh = import_mesh()
        mat = make_material(terms)
        place_actor(mesh, mat)
        log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

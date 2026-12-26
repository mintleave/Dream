# -*- coding: utf-8 -*-
"""R18 · 路线 B：自建「浅水镜面层」——在浅水面上盖一层 unlit 半透明平面，
   反射方向 = 视线关于水平面镜像 → 采样 HDRI（T_KloofendalSky）→ 云/天的倒影直接出现在水里。
   覆盖：x±300m、y +2..-600m（水面）；alpha 用岸线 bend(x) 做遮罩（只在水侧），可调。
   env：R18_MIRROR=0 删 actor；R18_ALPHA（默认 .55）/ R18_GAIN（默认 .45）改 MIC 参数（会保存）。
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R18] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r18_done.txt"
MAT_DIR = "/Game/Materials"
# R47: R18_MATNAME 可写到别的材质名（做 golden/night/dusk 的镜面材质变体，供游戏内切换用）
MAT_NAME = os.environ.get("R18_MATNAME", "M_ShallowMirror")
MAT_PATH = MAT_DIR + "/" + MAT_NAME
ACTOR = "MirrorSheet"


def envf(k, d):
    v = os.environ.get("R18_" + k, "")
    try:
        return float(v) if v != "" else float(d)
    except Exception:
        return float(d)


ALPHA_CODE = (
    "float bend = 180.0*sin(6.2831853*WP.x/7000.0 + 0.6) + 55.0*sin(6.2831853*WP.x/1900.0 + 1.1);\n"
    "float d = WP.y - bend;\n"
    "float mask = saturate((5.0 - d) / 30.0);\n"
    "float shallow = saturate((-d - 20.0) / 130.0);\n"
    "float fade = {f0:.3f} + {f1:.3f} * shallow;\n"
    "float wob = 9.0*sin(WP.x*0.047 + 0.8) + 4.0*sin(WP.x*0.11 + 2.0);\n"
    "float wet = saturate((110.0 - d + wob) / 22.0) * saturate((d + 5.0) / 15.0);\n"
    "return A * (mask * fade + wet * 0.55);\n"
).format(f0=envf("FADE0", 0.15), f1=1.0 - envf("FADE0", 0.15))
REFLECT_CODE = (
    "float3 v = normalize(V);\n"
    "float3 r = float3(v.x, v.y, -v.z);\n"
    "r = normalize(r + float3({amp:.3f}*sin(WP.y*0.06 + WP.x*0.02 + T*{s1:.2f}), {amp:.3f}*sin(WP.x*0.05 + T*{s2:.2f}), 0.0));\n"
    "r = normalize(r + float3(0.0, 0.0, LIFT));\n"
    "return r;\n"
).format(amp=envf("RIPPLE", 0.028), s1=envf("TSPD1", 1.1), s2=envf("TSPD2", 1.5))
# R24 波光 sparkle：世界网格里的稀疏亮点，闪烁（T）+ 近景区（y > −900cm）才有
SPARK_CODE = (
    "float2 p = WP.xy * float2({cx:.4f}, {cy:.4f});\n"
    "float2 c = floor(p); float2 f = frac(p);\n"
    "float h = frac(sin(dot(c, float2(127.1, 311.7)))*43758.5453);\n"
    "float tw = 0.5 + 0.5*sin(T*{spd:.2f}*(1.0 + 1.7*h) + h*6.2831);\n"
    "float near = saturate((WP.y + 900.0) / 700.0);\n"
    "float patch = 0.30 + 0.70 * saturate(0.5 + 0.5*sin(WP.x*0.018 + 1.3)*sin(WP.y*0.031 + 0.4));\n"
    "float s = step({thr:.3f}, h) * pow(tw, 6.0) * smoothstep(0.45, 0.0, length(f - 0.5)) * near * patch;\n"
    "float g = s * {inten:.2f};\n"
    "return float3(g*1.0, g*0.98, g*0.90);\n"
).format(cx=envf("SPKX", 0.09), cy=envf("SPKY", 0.13), spd=envf("SPKSPD", 2.2),
         thr=envf("SPKTHR", 0.96), inten=envf("SPKI", 3.2))


def new_expr(mel, m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None:
        raise RuntimeError("create expr failed: {}".format(cls))
    return e


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    mel = unreal.MaterialEditingLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    actors = list(unreal.EditorLevelLibrary.get_all_level_actors())

    if os.environ.get("R18_MIRROR", "1") == "0":
        for a in actors:
            if a.get_actor_label() == ACTOR:
                a.destroy_actor(); log("MirrorSheet destroyed")
        log("save -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
        raise SystemExit

    # ---------------------------------------------------------------- 1) 材质
    if unreal.EditorAssetLibrary.does_asset_exist(MAT_PATH):
        m = unreal.load_asset(MAT_PATH)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)

    wp = new_expr(mel, m, unreal.MaterialExpressionWorldPosition, -1700, 0)
    cam = new_expr(mel, m, unreal.MaterialExpressionCameraPositionWS, -1700, 250)
    sub = new_expr(mel, m, unreal.MaterialExpressionSubtract, -1400, 50)
    log("sub inputs: {}".format(list(mel.get_material_expression_input_names(sub))))
    mel.connect_material_expressions(wp, "", sub, "A")
    mel.connect_material_expressions(cam, "", sub, "B")

    # 反射方向：v=normalize(WP-Cam); R=(v.x,v.y,-v.z)
    c1 = new_expr(mel, m, unreal.MaterialExpressionCustom, -1100, 0)
    c1.set_editor_property("code", REFLECT_CODE)
    c1.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c1.set_editor_property("description", "Reflect view dir about horizontal water plane")
    ins = []
    for nm in ("V", "WP", "LIFT", "T"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    c1.set_editor_property("inputs", ins)
    mel.connect_material_expressions(sub, "", c1, "V")
    mel.connect_material_expressions(wp, "", c1, "WP")
    tm = new_expr(mel, m, unreal.MaterialExpressionTime, -1400, 500)
    mel.connect_material_expressions(tm, "", c1, "T")
    lift = new_expr(mel, m, unreal.MaterialExpressionScalarParameter, -1400, 300)
    lift.set_editor_property("parameter_name", "MirrorLift")
    lift.set_editor_property("default_value", envf("LIFT", 0.45))
    mel.connect_material_expressions(lift, "", c1, "LIFT")

    sky_tex_path = os.environ.get("R18_SKY_TEX", "/Game/Environment/Sky/T_KloofendalSky")
    tex = unreal.load_asset(sky_tex_path)
    if tex is None:
        raise RuntimeError("sky texture missing: " + sky_tex_path)
    log("mirror sky texture = {}".format(sky_tex_path))
    log("env: GAIN={} ALPHA={} LIFT={} MSAT={} MGAM={} FADE0={}".format(
        envf("GAIN", 0.65), envf("ALPHA", 0.90), envf("LIFT", 0.45),
        envf("MSAT", 1.5), envf("MGAM", 1.18), envf("FADE0", 0.15)))
    ts = new_expr(mel, m, unreal.MaterialExpressionTextureSample, -800, 0)
    ts.set_editor_property("texture", tex)
    mel.connect_material_expressions(c1, "", ts, "UVs")

    gain = new_expr(mel, m, unreal.MaterialExpressionScalarParameter, -800, 300)
    gain.set_editor_property("parameter_name", "MirrorGain")
    gain.set_editor_property("default_value", envf("GAIN", 0.65))
    mul = new_expr(mel, m, unreal.MaterialExpressionMultiply, -450, 0)
    mel.connect_material_expressions(ts, "RGB", mul, "A")
    mel.connect_material_expressions(gain, "", mul, "B")
    # R27: 倒影 grade（与天空的 sky grade 对齐：同样 SAT/gamma）→ 倒影里的天跟真天一样蓝
    mg_code = (
        "float3 c = C;\n"
        "float lum = dot(c, float3(0.299, 0.587, 0.114));\n"
        "c = lerp(float3(lum, lum, lum), c, {:.3f});\n"
        "c = max(c, float3(0.0, 0.0, 0.0));\n"
        "c = pow(max(c, float3(1e-4, 1e-4, 1e-4)), {:.3f});\n"
        "return c;\n"
    ).format(envf("MSAT", 1.5), envf("MGAM", 1.18))
    mg = new_expr(mel, m, unreal.MaterialExpressionCustom, -330, -120)
    mg.set_editor_property("code", mg_code)
    mg.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    mg.set_editor_property("description", "Mirror reflection grade (match sky grade)")
    ins = []
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", "C"); ins.append(ci)
    mg.set_editor_property("inputs", ins)
    mel.connect_material_expressions(mul, "", mg, "C")
    # R24 波光 sparkle（稀疏亮点闪烁）→ Add 进 Emissive
    spk = new_expr(mel, m, unreal.MaterialExpressionCustom, -450, 380)
    spk.set_editor_property("code", SPARK_CODE)
    spk.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    spk.set_editor_property("description", "Wave sparkles (world-grid twinkle)")
    ins = []
    for nm in ("WP", "T"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    spk.set_editor_property("inputs", ins)
    mel.connect_material_expressions(wp, "", spk, "WP")
    mel.connect_material_expressions(tm, "", spk, "T")
    add_em = new_expr(mel, m, unreal.MaterialExpressionAdd, -200, 0)
    mel.connect_material_expressions(mg, "", add_em, "A")
    mel.connect_material_expressions(spk, "", add_em, "B")
    mel.connect_material_property(add_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    # alpha：岸线 bend(x) 遮罩 × MirrorAlpha
    c2 = new_expr(mel, m, unreal.MaterialExpressionCustom, -800, 500)
    c2.set_editor_property("code", ALPHA_CODE)
    c2.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    c2.set_editor_property("description", "Mask: water side of shoreline x MirrorAlpha")
    ins = []
    for nm in ("WP", "A"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    c2.set_editor_property("inputs", ins)
    mel.connect_material_expressions(wp, "", c2, "WP")
    ap = new_expr(mel, m, unreal.MaterialExpressionScalarParameter, -800, 800)
    ap.set_editor_property("parameter_name", "MirrorAlpha")
    ap.set_editor_property("default_value", envf("ALPHA", 0.90))
    mel.connect_material_expressions(ap, "", c2, "A")
    mel.connect_material_property(c2, "", unreal.MaterialProperty.MP_OPACITY)

    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("material saved: {}".format(MAT_PATH))

    # ---------------------------------------------------------------- 2) 平面 actor
    plane = next((a for a in actors if a.get_actor_label() == ACTOR), None)
    if plane is None:
        plane = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(250.0, -29750.0, -9.7),
                                                 unreal.Rotator(0.0, 0.0, 0.0))
        plane.set_actor_label(ACTOR)
    smc = plane.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    smc.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    smc.set_material(0, m)
    smc.set_editor_property("cast_shadow", False)
    try:
        smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    except Exception as ex:
        log("collision off fail: {}".format(ex))
    try:
        smc.set_editor_property("translucency_sort_priority", 10)
    except Exception as ex:
        log("sort priority fail: {}".format(ex))
    plane.set_actor_location(unreal.Vector(250.0, -29750.0, -9.7), False, False)
    plane.set_actor_scale3d(unreal.Vector(600.0, 605.0, 1.0))
    log("MirrorSheet loc={} scale={}".format(plane.get_actor_location(), plane.get_actor_scale3d()))

    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except SystemExit:
    pass
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

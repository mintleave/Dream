# -*- coding: utf-8 -*-
"""R38 · 暮色（参考 06《你的名字》的暮色/蓝紫天）第四套 look 候选：
   HDRI = Poly Haven CC0 qwantani_dusk_2_puresky（粉紫暮色 + 低太阳 12°）；
   新材质 M_Sky_ShinkaiDusk：direction sample → gain → grade(tint/sat/gamma) → emissive。
   env: R38_GAIN / R38_TINT / R38_SAT / R38_GAMMA / R38_DOME_YAW / R38_SUN_PITCH / R38_SUN_YAW /
        R38_SUN_INT / R38_SUN_TEMP / R38_SKY_INT / R38_EXPOSURE / R38_CONTRAST / R38_SAT_PPV /
        R38_FOG_RGB / R38_FOG_DENSITY / R38_FLARE / R38_BLOOM
"""
import os, math, traceback
import unreal

log = lambda m: unreal.log("[R38] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r38_done.txt"
HDR_SRC = r"D:\Project\Dream\_downloads\shinkai_hdri\qwantani_dusk_2_puresky_4k.hdr"
TEX_NAME = "T_QwantaniDuskSky"
TEX_DIR = "/Game/Environment/Sky"
MAT_DIR = "/Game/Materials"
MAT_NAME = "M_Sky_ShinkaiDusk"


def envf(k, d):
    v = os.environ.get("R38_" + k, "")
    try:
        return float(v) if v != "" else float(d)
    except Exception:
        return float(d)


def envc(k, d):
    v = os.environ.get("R38_" + k, "")
    try:
        return tuple(float(x) for x in v.split(",")) if v else tuple(d)
    except Exception:
        return tuple(d)


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    mel = unreal.MaterialEditingLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    actors = list(unreal.EditorLevelLibrary.get_all_level_actors())

    tex_path = TEX_DIR + "/" + TEX_NAME
    tex = unreal.load_asset(tex_path)
    if tex is None:
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", HDR_SRC)
        task.set_editor_property("destination_path", TEX_DIR)
        task.set_editor_property("destination_name", TEX_NAME)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", True)
        tools.import_asset_tasks([task])
        log("imported -> {}".format(list(task.get_editor_property("imported_object_paths"))))
        tex = unreal.load_asset(tex_path)
    if tex is None:
        raise RuntimeError("dusk HDRI import failed")
    try:
        tex.set_editor_property("srgb", False)
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    except Exception as ex:
        log("tex tweak fail {}".format(ex))
    log("texture {} class={}".format(TEX_NAME, tex.get_class().get_name()))

    mat_path = MAT_DIR + "/" + MAT_NAME
    if unreal.EditorAssetLibrary.does_asset_exist(mat_path):
        m = unreal.load_asset(mat_path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    try:
        m.set_editor_property("is_sky", True)
    except Exception as ex:
        log("is_sky fail {}".format(ex))

    wp = mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1100, 0)
    ts = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -800, 0)
    ts.set_editor_property("texture", tex)
    mel.connect_material_expressions(wp, "", ts, "UVs")
    gain = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -800, 260)
    gain.set_editor_property("r", envf("GAIN", 0.55))
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -520, 0)
    mel.connect_material_expressions(ts, "RGB", mul, "A")
    mel.connect_material_expressions(gain, "", mul, "B")

    tint = envc("TINT", (0.70, 0.74, 1.15))
    sat = envf("SAT", 1.28)
    gam = envf("GAMMA", 1.12)
    # R41: dusk 深化 —— 低太阳光晕（暖色）+ 两条世界方向风线（跟 day 的风线同一套公式）
    yr, er = math.radians(envf("SUN_YAW", -89.0)), math.radians(-envf("SUN_PITCH", -12.0))
    sx, sy2, sz = math.cos(er) * math.cos(yr), math.cos(er) * math.sin(yr), math.sin(er)
    gl_i1, gl_p1 = envf("GLOW_I1", 2.0), envf("GLOW_P1", 250.0)
    gl_i2, gl_p2 = envf("GLOW_I2", 0.5), envf("GLOW_P2", 16.0)
    wind_i = envf("WIND_I", 0.35) if envf("WIND", 1.0) >= 0.5 else 0.0
    gcode = (
        "float3 c = C;\n"
        "float lum = dot(c, float3(0.299, 0.587, 0.114));\n"
        "c = lerp(float3(lum, lum, lum), c, {:.3f});\n"
        "c = max(c, float3(0.0, 0.0, 0.0));\n"
        "c = pow(max(c, float3(1e-4, 1e-4, 1e-4)), {:.3f});\n"
        "c = c * float3({:.3f}, {:.3f}, {:.3f});\n"
        "float3 d = normalize(WP);\n"
        "float3 S = float3({:.5f}, {:.5f}, {:.5f});\n"
        "float cd = saturate(dot(d, S));\n"
        "float g = pow(cd, {:.1f})*{:.3f} + pow(cd, {:.1f})*{:.3f};\n"
        "c += float3(g*1.00, g*0.84, g*0.62);\n"
        "float f1 = d.z - (0.115 + 0.05*sin(d.x*4.5 + 0.6) + 0.02*sin((d.x + d.y)*7.0));\n"
        "float f2 = d.z - (0.060 + 0.03*sin(d.x*3.0 + 2.1) + 0.02*sin(d.y*6.0 + 1.0));\n"
        "float w1 = exp(-pow(f1/0.0045, 2.0));\n"
        "float w2 = exp(-pow(f2/0.0035, 2.0));\n"
        "float wind = (w1 + 0.7*w2) * smoothstep(0.02, 0.12, d.z) * {:.3f};\n"
        "c += float3(wind*1.00, wind*0.95, wind*0.90);\n"
        "return c;\n"
    ).format(sat, gam, tint[0], tint[1], tint[2],
             sx, sy2, sz, gl_p1, gl_i1, gl_p2, gl_i2, wind_i)
    sg = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    sg.set_editor_property("code", gcode)
    sg.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    sg.set_editor_property("description", "Dusk sky grade + tint + glow + wind")
    ins = []
    for nm in ("C", "WP"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    sg.set_editor_property("inputs", ins)
    mel.connect_material_expressions(mul, "", sg, "C")
    mel.connect_material_expressions(wp, "", sg, "WP")
    mel.connect_material_property(sg, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("material saved: {} (gain {:.2f} tint {} sat {:.2f} gamma {:.2f})".format(mat_path, envf("GAIN", 0.55), tint, sat, gam))

    dome = next(a for a in actors if a.get_actor_label() == "SkyDomeHDRI")
    dome.static_mesh_component.set_material(0, m)
    dyaw = envf("DOME_YAW", -126.0)
    dome.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=dyaw), False)
    log("SkyDomeHDRI -> {} yaw={:.0f}".format(MAT_NAME, dyaw))

    sun = next(a for a in actors if a.get_actor_label() == "Sun")
    sp, sy = envf("SUN_PITCH", -12.0), envf("SUN_YAW", -89.0)
    sun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=sp, yaw=sy), False)
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_editor_property("intensity", envf("SUN_INT", 1.6))
    sc.set_editor_property("use_temperature", True)
    sc.set_editor_property("temperature", envf("SUN_TEMP", 3600.0))
    log("Sun pitch={:.1f} yaw={:.1f} int={:.2f} temp={:.0f}".format(sp, sy, envf("SUN_INT", 1.6), envf("SUN_TEMP", 3600.0)))

    sl = next(a for a in actors if a.get_actor_label() == "SkyLight")
    kc = sl.get_component_by_class(unreal.SkyLightComponent)
    kc.set_editor_property("intensity", envf("SKY_INT", 0.8))
    # R51: 5.9 的 SkyLight 蓝 tint（与 r17 一致）
    kc.set_editor_property("light_color", unreal.Color(r=165, g=180, b=255, a=255))

    fg = next(a for a in actors if a.get_actor_label() == "HeightFog")
    fc = fg.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fog = envc("FOG_RGB", (0.46, 0.40, 0.56))
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(fog[0], fog[1], fog[2], 1.0))
    fc.set_editor_property("fog_density", envf("FOG_DENSITY", 0.003))

    pp = next(a for a in actors if a.get_actor_label() == "GlobalPPL")
    st = pp.get_editor_property("settings")
    st.set_editor_property("override_auto_exposure_bias", True)
    st.set_editor_property("auto_exposure_bias", envf("EXPOSURE", -0.65))
    st.set_editor_property("override_color_contrast", True)
    cc = envf("CONTRAST", 1.18)
    st.set_editor_property("color_contrast", unreal.Vector4(cc, cc, cc, 1.0))
    st.set_editor_property("override_color_saturation", True)
    ps = envf("SAT_PPV", 1.44)
    st.set_editor_property("color_saturation", unreal.Vector4(ps, ps, ps, 1.0))
    st.set_editor_property("override_color_gain", True)
    st.set_editor_property("color_gain", unreal.Vector4(1.0, 1.0, 1.0, 1.0))
    st.set_editor_property("override_lens_flare_intensity", True)
    st.set_editor_property("lens_flare_intensity", envf("FLARE", 0.8))
    st.set_editor_property("override_bloom_intensity", True)
    st.set_editor_property("bloom_intensity", envf("BLOOM", 1.4))
    st.set_editor_property("override_bloom_threshold", True)
    st.set_editor_property("bloom_threshold", envf("THR", 0.5))
    pp.set_editor_property("settings", st)
    log("PPV exposure={:.2f} contrast={:.2f} sat={:.2f} flare={:.2f} bloom={:.2f}".format(
        envf("EXPOSURE", -0.65), cc, ps, envf("FLARE", 0.8), envf("BLOOM", 1.4)))

    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try: open(DONE, "w").write("ok")
except Exception: pass
log("完成")

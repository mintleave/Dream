# -*- coding: utf-8 -*-
"""R22 · 「光感」pass：给 HDRI 天空材质加一团「太阳光晕」（世界方向上的 glow），并推高 Bloom/镜头光晕。
   目的：参考 01/05 的太阳眩光/光晕感（现 HDRI 的太阳在 48.5° 高处、入不了画 → 在画面上方偏左加一团暖白光晕）。
   env：R22_GLOW=0 关光晕；R22_YAW/ R22_ELEV 光晕方向（世界 yaw/elev 度）；R22_I1/R22_P1 核心；R22_I2/R22_P2 外晕；
        R22_GAIN 天空增益（默认 .45）；R22_BLOOM/.THR/.FLARE 后期；R22_NO_PPV=1 只改材质。
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R22] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r22_done.txt"
MAT_PATH = "/Game/Materials/M_Sky_ShinkaiHDRI"
TEX_PATH = "/Game/Environment/Sky/T_KloofendalSky"


def envf(k, d):
    v = os.environ.get("R22_" + k, "")
    try:
        return float(v) if v != "" else float(d)
    except Exception:
        return float(d)


def build_material(mel, m, tex, gain_v, glow_on, yaw, elev, i1, p1, i2, p2):
    mel.delete_all_material_expressions(m)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    try:
        m.set_editor_property("is_sky", True)
    except Exception as ex:
        log("is_sky set fail {}".format(ex))
    ts = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -700, 0)
    ts.set_editor_property("texture", tex)
    wp = mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1000, 120)
    mel.connect_material_expressions(wp, "", ts, "UVs")
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 0)
    gain = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 260)
    gain.set_editor_property("r", gain_v)
    mel.connect_material_expressions(ts, "RGB", mul, "A")
    mel.connect_material_expressions(gain, "", mul, "B")
    # R26: sky grade（可选）——饱和度/伽马，让天更蓝更深（默认 1.0=不变）
    sky_sat, sky_gam = envf("SKY_SAT", 1.5), envf("SKY_GAMMA", 1.18)
    gcode = (
        "float3 c = C;\n"
        "float lum = dot(c, float3(0.299, 0.587, 0.114));\n"
        "c = lerp(float3(lum, lum, lum), c, {:.3f});\n"
        "c = max(c, float3(0.0, 0.0, 0.0));\n"
        "c = pow(max(c, float3(1e-4, 1e-4, 1e-4)), {:.3f});\n"
        "return c;\n"
    ).format(sky_sat, sky_gam)
    sg = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -520, 120)
    sg.set_editor_property("code", gcode)
    sg.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    sg.set_editor_property("description", "Sky grade (saturation/gamma)")
    ins = []
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", "C"); ins.append(ci)
    sg.set_editor_property("inputs", ins)
    mel.connect_material_expressions(mul, "", sg, "C")
    sky_out = sg
    if not glow_on:
        mel.connect_material_property(sky_out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        return
    # glow = pow(saturate(dot(dir,S)), P1)*I1 + pow(...,P2)*I2
    import math
    yr, er = math.radians(yaw), math.radians(elev)
    sx, sy, sz = math.cos(er) * math.cos(yr), math.cos(er) * math.sin(yr), math.sin(er)
    rn, ri, rp = envf("RAYS_N", 9.0), envf("RAYS_I", 0.5), envf("RAYS_P", 6.0)
    wind_i = envf("WIND_I", 0.45) if envf("WIND", 1.0) >= 0.5 else 0.0
    code = (
        "float3 d = normalize(WP);\n"
        "float3 S = float3({:.5f}, {:.5f}, {:.5f});\n"
        "float c = saturate(dot(d, S));\n"
        "float g = pow(c, {:.1f})*{:.3f} + pow(c, {:.1f})*{:.3f};\n"
        "float3 rt = normalize(cross(S, float3(0.0, 0.0, 1.0)));\n"
        "float3 up2 = cross(rt, S);\n"
        "float ang = atan2(dot(d, up2), dot(d, rt));\n"
        "float rays = pow(c, 6.0) * pow(saturate(0.5 + 0.5*cos(ang*{:.1f} + 0.7)), {:.1f}) * {:.3f};\n"
        "g += rays;\n"
        "float f1 = d.z - (0.125 + 0.055*sin(d.x*4.5 + 0.6) + 0.025*sin((d.x + d.y)*7.0));\n"
        "float f2 = d.z - (0.070 + 0.035*sin(d.x*3.0 + 2.1) + 0.02*sin(d.y*6.0 + 1.0));\n"
        "float w1 = exp(-pow(f1/0.0045, 2.0));\n"
        "float w2 = exp(-pow(f2/0.0035, 2.0));\n"
        "float wind = (w1 + 0.7*w2) * smoothstep(0.02, 0.12, d.z) * {:.3f};\n"
        "g += wind;\n"
        "return float3(g*1.00, g*0.96, g*0.86);\n"
    ).format(sx, sy, sz, p1, i1, p2, i2, rn, rp, ri, wind_i)
    cu = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -700, 500)
    cu.set_editor_property("code", code)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("description", "Sun glow in world direction")
    ins = []
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", "WP"); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    mel.connect_material_expressions(wp, "", cu, "WP")
    add = mel.create_material_expression(m, unreal.MaterialExpressionAdd, -250, 0)
    mel.connect_material_expressions(sky_out, "", add, "A")
    mel.connect_material_expressions(cu, "", add, "B")
    mel.connect_material_property(add, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    log("sky grade sat={:.2f} gamma={:.2f}".format(sky_sat, sky_gam))


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    mel = unreal.MaterialEditingLibrary
    m = unreal.load_asset(MAT_PATH)
    tex = unreal.load_asset(TEX_PATH)
    if m is None or tex is None:
        raise RuntimeError("material/texture missing")
    glow_on = envf("GLOW", 1.0) >= 0.5
    yaw, elev = envf("YAW", -123.0), envf("ELEV", 10.0)
    i1, p1, i2, p2 = envf("I1", 4.0), envf("P1", 250.0), envf("I2", 0.65), envf("P2", 16.0)
    gain_v = envf("GAIN", 0.45)
    build_material(mel, m, tex, gain_v, glow_on, yaw, elev, i1, p1, i2, p2)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("sky material rebuilt: glow={} yaw={:.0f} elev={:.0f} I1={:.2f} P1={:.0f} I2={:.2f} P2={:.0f} gain={:.2f} rays(N={:.0f},I={:.2f},P={:.0f})".format(
        glow_on, yaw, elev, i1, p1, i2, p2, gain_v, envf("RAYS_N", 9.0), envf("RAYS_I", 0.6), envf("RAYS_P", 6.0)))

    if envf("NO_PPV", 0.0) < 0.5:
        actors = list(unreal.EditorLevelLibrary.get_all_level_actors())
        pp = next(a for a in actors if a.get_actor_label() == "GlobalPPL")
        st = pp.get_editor_property("settings")
        st.set_editor_property("override_bloom_intensity", True)
        st.set_editor_property("bloom_intensity", envf("BLOOM", 1.5))
        st.set_editor_property("override_bloom_threshold", True)
        st.set_editor_property("bloom_threshold", envf("THR", 0.5))
        st.set_editor_property("override_lens_flare_intensity", True)
        st.set_editor_property("lens_flare_intensity", envf("FLARE", 1.2))
        pp.set_editor_property("settings", st)
        log("PPV bloom={:.2f} thr={:.2f} flare={:.2f}".format(envf("BLOOM", 1.5), envf("THR", 0.5), envf("FLARE", 1.2)))

    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

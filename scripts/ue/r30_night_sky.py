# -*- coding: utf-8 -*-
"""R30 · 夜 / 彗星 备选（参考 02《你的名字》）：夜空调成深蓝星空 + 程序化彗星；
   HDRI = Poly Haven CC0 rogland_clear_night（银河+星空）；sample 方向把 z 钳到 ≥2° 避免地面/岩石剪影。
   env: R30_GAIN / R30_TINT / R30_SAT / R30_DOME_YAW（穹顶 yaw）/ R30_COMET（1 开）/
        R30_EXPOSURE / R30_SUN_INT / R30_SUN_TEMP / R30_SKY_INT / R30_FOG_RGB / R30_CONTRAST / R30_SAT_PPV
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R30] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r30_done.txt"
HDR_SRC = r"D:\Project\Dream\_downloads\shinkai_hdri\rogland_clear_night_4k.hdr"
TEX_NAME = "T_RoglandNightSky"
TEX_DIR = "/Game/Environment/Sky"
MAT_DIR = "/Game/Materials"
MAT_NAME = "M_Sky_ShinkaiNight"


def envf(k, d):
    v = os.environ.get("R30_" + k, "")
    try:
        return float(v) if v != "" else float(d)
    except Exception:
        return float(d)


def envc(k, d):
    v = os.environ.get("R30_" + k, "")
    try:
        return tuple(float(x) for x in v.split(",")) if v else tuple(d)
    except Exception:
        return tuple(d)


def dirv(yaw, elev):
    import math
    yr, er = math.radians(yaw), math.radians(elev)
    return (math.cos(er) * math.cos(yr), math.cos(er) * math.sin(yr), math.sin(er))


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    import math
    l = math.sqrt(dot(a, a))
    return (a[0] / l, a[1] / l, a[2] / l)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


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
        raise RuntimeError("night HDRI import failed")
    try:
        tex.set_editor_property("srgb", False)
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    except Exception as ex:
        log("tex tweak fail {}".format(ex))
    log("texture {} class={}".format(TEX_NAME, tex.get_class().get_name()))

    # ---------------- material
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

    wp = mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1300, 0)
    # clamp z ≥ zmin，避免夜 HDRI 下半的地面/岩石剪影
    zmin = envf("ZMIN", 0.02)
    dc = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -1000, 0)
    dc.set_editor_property("code",
        "float3 d = normalize(WP);\n"
        "float z = max(d.z, {:.4f});\n"
        "return normalize(float3(d.x, d.y, z));\n".format(zmin))
    dc.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    dc.set_editor_property("description", "Sky sample dir (z clamped)")
    ins = []
    ci = unreal.CustomInput(); ci.set_editor_property("input_name", "WP"); ins.append(ci)
    dc.set_editor_property("inputs", ins)
    mel.connect_material_expressions(wp, "", dc, "WP")

    ts = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -750, 0)
    ts.set_editor_property("texture", tex)
    mel.connect_material_expressions(dc, "", ts, "UVs")

    gain = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -750, 260)
    gain.set_editor_property("r", envf("GAIN", 0.55))
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, 0)
    mel.connect_material_expressions(ts, "RGB", mul, "A")
    mel.connect_material_expressions(gain, "", mul, "B")

    tint = envc("TINT", (0.62, 0.78, 1.18))
    sat = envf("SAT", 1.25)
    gam = envf("GAMMA", 1.0)
    m0, m1 = envf("MASK0", 0.10), envf("MASK1", 0.42)
    mask_code = ""
    if m0 >= 0.0:
        mask_code = (
            "float m = smoothstep({:.3f}, {:.3f}, normalize(WP).z);\n"
            "c = lerp(float3(0.010, 0.017, 0.040), c, m);\n"
        ).format(m0, m1)
    gcode = (
        "float3 c = C;\n"
        "float lum = dot(c, float3(0.299, 0.587, 0.114));\n"
        "c = lerp(float3(lum, lum, lum), c, {:.3f});\n"
        "c = max(c, float3(0.0, 0.0, 0.0));\n"
        "c = pow(max(c, float3(1e-4, 1e-4, 1e-4)), {:.3f});\n"
        "c = c * float3({:.3f}, {:.3f}, {:.3f});\n"
        "{}"
        "return c;\n"
    ).format(sat, gam, tint[0], tint[1], tint[2], mask_code)
    sg = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    sg.set_editor_property("code", gcode)
    sg.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    sg.set_editor_property("description", "Night sky grade + tint")
    ins = []
    for nm in ("C", "WP"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    sg.set_editor_property("inputs", ins)
    mel.connect_material_expressions(mul, "", sg, "C")
    mel.connect_material_expressions(wp, "", sg, "WP")

    if envf("COMET", 1.0) >= 0.5:
        # 彗星：头在 (yaw -125°, elev 4°)，尾巴朝 (yaw -58°, elev 22°) 扫过
        H = dirv(envf("H_YAW", -118.0), envf("H_ELEV", 16.0))
        T = dirv(envf("T_YAW", -55.0), envf("T_ELEV", 34.0))
        Td = norm(sub(T, tuple(H[i] * dot(T, H) for i in range(3))))
        Nn = norm(cross(H, Td))
        ccode = (
            "float a = dot(d, float3({:.5f}, {:.5f}, {:.5f}));\n"
            "float b = dot(d, float3({:.5f}, {:.5f}, {:.5f}));\n"
            "float side = dot(d, float3({:.5f}, {:.5f}, {:.5f}));\n"
            "float u = atan2(b, a);\n"
            "float w2 = 0.005 + 0.035*max(u, 0.0);\n"
            "float tail = (u > 0.0) ? exp(-pow(side/w2, 2.0)) * exp(-u/{tau:.3f}) : 0.0;\n"
            "float head = exp(-(a < 0.0 ? 1.0 : (u*u + side*side) / {hs:.5f}));\n"
            "float3 colTail = lerp(float3(1.00, 0.55, 1.00), float3(0.40, 0.78, 1.50), saturate(u/0.30));\n"
            "float3 comet = colTail * tail * {tailI:.3f} + float3(1.0, 0.95, 1.0) * head * {headI:.3f};\n"
        ).format(H[0], H[1], H[2], Td[0], Td[1], Td[2], Nn[0], Nn[1], Nn[2],
                 tau=envf("TAIL_TAU", 0.22), hs=envf("HEAD_S2", 0.00003),
                 tailI=envf("TAIL_I", 1.6), headI=envf("HEAD_I", 4.0))
        # R43: 流星群（6 条短尾小流星，参考 02 的满天流星）；env R30_METEORS / R30_METEOR_I
        if envf("METEORS", 1.0) >= 0.5:
            mi = envf("METEOR_I", 0.8)
            anim = envf("METEOR_ANIM", 1.0)
            mlist = [
                (-128.0, 26.0, -112.0, 36.0, (0.80, 0.90, 1.20)),
                (-104.0, 31.0, -90.0, 38.5, (1.00, 0.85, 0.95)),
                (-72.0, 24.0, -58.0, 33.0, (0.80, 0.90, 1.20)),
                (-58.0, 12.0, -46.0, 19.0, (1.00, 0.88, 0.95)),
                (-140.0, 11.0, -128.0, 16.0, (0.85, 0.92, 1.15)),
                (-95.0, 6.0, -86.0, 11.0, (1.00, 0.90, 1.00)),
            ]
            mcode = "float3 met = float3(0.0, 0.0, 0.0);\n"
            for i, (myaw, mele, tyaw, tele, col) in enumerate(mlist):
                Mh = dirv(myaw, mele)
                Mt = dirv(tyaw, tele)
                MTd = norm(sub(Mt, tuple(Mh[k] * dot(Mt, Mh) for k in range(3))))
                MN = norm(cross(Mh, MTd))
                mcode += (
                    "float mh{i}=dot(d,float3({h0:.5f},{h1:.5f},{h2:.5f}));\n"
                    "float mt{i}=dot(d,float3({t0:.5f},{t1:.5f},{t2:.5f}));\n"
                    "float mn{i}=dot(d,float3({n0:.5f},{n1:.5f},{n2:.5f}));\n"
                    "float mw{i}=0.0012+0.0025*max(mt{i},0.0);\n"
                    "float mta{i}=exp(-(mn{i}*mn{i})/(mw{i}*mw{i}))*exp(-(1.0-mh{i})/0.00060)*smoothstep(0.0,0.003,mt{i});\n"
                    "float mhe{i}=exp(-((1.0-mh{i})/0.000004+(mn{i}*mn{i})/0.000010));\n"
                ).format(i=i, h0=Mh[0], h1=Mh[1], h2=Mh[2], t0=MTd[0], t1=MTd[1], t2=MTd[2],
                         n0=MN[0], n1=MN[1], n2=MN[2])
                if anim >= 0.5:
                    # R44: 流星动起来 —— 一个亮段沿流星 u 轴滑动（frac 周期）
                    spd = envf("METEOR_SPD", 1.0) * (0.45 + 0.11 * i)
                    ph = (0.37 * i) % 1.0
                    mcode += (
                        "float mu{i}=sqrt(max(2.0*(1.0-mh{i}),0.0));\n"
                        "float muh{i}=frac(T*{spd:.3f}+{ph:.3f})*0.035;\n"
                        "float mdd{i}=mu{i}-muh{i};\n"
                        "float mseg{i}=exp(-(mdd{i}*mdd{i})/0.000400);\n"
                        "mta{i} *= (0.22+1.15*mseg{i});\n"
                    ).format(i=i, spd=spd, ph=ph)
                mcode += (
                    "met += (float3({c0:.2f},{c1:.2f},{c2:.2f})*mta{i} + float3(1.0,0.97,0.95)*mhe{i}*1.4) * {mi:.2f};\n"
                ).format(i=i, c0=col[0], c1=col[1], c2=col[2], mi=mi)
            ccode = ccode + mcode + "return comet + met;\n"
            log("meteors: {} x {:.2f}".format(len(mlist), mi))
        else:
            ccode = ccode + "return comet;\n"
        cu = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 300)
        cu.set_editor_property("code", ccode)
        cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        cu.set_editor_property("description", "Comet (head + tail) + meteors")
        tm = mel.create_material_expression(m, unreal.MaterialExpressionTime, -520, 420)
        ins = []
        for nm in ("d", "T"):
            ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
        cu.set_editor_property("inputs", ins)
        mel.connect_material_expressions(dc, "", cu, "d")
        mel.connect_material_expressions(tm, "", cu, "T")
        add = mel.create_material_expression(m, unreal.MaterialExpressionAdd, -80, 0)
        mel.connect_material_expressions(sg, "", add, "A")
        mel.connect_material_expressions(cu, "", add, "B")
        mel.connect_material_property(add, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        log("comet: H={} Td={} N={}".format(H, Td, Nn))
    else:
        mel.connect_material_property(sg, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("material saved: {} (gain {:.2f} tint {} sat {:.2f})".format(mat_path, envf("GAIN", 0.55), tint, sat))

    # ---------------- actors / environment
    dome = next(a for a in actors if a.get_actor_label() == "SkyDomeHDRI")
    dome.static_mesh_component.set_material(0, m)
    dyaw = envf("DOME_YAW", -144.0)
    dome.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=dyaw), False)
    log("SkyDomeHDRI -> {} yaw={:.0f}".format(MAT_NAME, dyaw))

    sun = next(a for a in actors if a.get_actor_label() == "Sun")
    sp, sy = envf("SUN_PITCH", -40.0), envf("SUN_YAW", 35.0)
    sun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=sp, yaw=sy), False)
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_editor_property("intensity", envf("SUN_INT", 0.2))
    sc.set_editor_property("use_temperature", True)
    sc.set_editor_property("temperature", envf("SUN_TEMP", 7200.0))
    log("Sun pitch={:.1f} yaw={:.1f} int={:.2f} temp={:.0f}".format(sp, sy, envf("SUN_INT", 0.2), envf("SUN_TEMP", 7200.0)))

    sl = next(a for a in actors if a.get_actor_label() == "SkyLight")
    kc = sl.get_component_by_class(unreal.SkyLightComponent)
    kc.set_editor_property("intensity", envf("SKY_INT", 0.45))
    # R51: 5.9 的 SkyLight 蓝 tint（与 r17 一致）
    kc.set_editor_property("light_color", unreal.Color(r=165, g=180, b=255, a=255))

    fg = next(a for a in actors if a.get_actor_label() == "HeightFog")
    fc = fg.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fog = envc("FOG_RGB", (0.03, 0.05, 0.11))
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(fog[0], fog[1], fog[2], 1.0))
    fc.set_editor_property("fog_density", envf("FOG_DENSITY", 0.0025))

    pp = next(a for a in actors if a.get_actor_label() == "GlobalPPL")
    st = pp.get_editor_property("settings")
    st.set_editor_property("override_auto_exposure_bias", True)
    st.set_editor_property("auto_exposure_bias", envf("EXPOSURE", -1.5))
    st.set_editor_property("override_color_contrast", True)
    cc = envf("CONTRAST", 1.10)
    st.set_editor_property("color_contrast", unreal.Vector4(cc, cc, cc, 1.0))
    st.set_editor_property("override_color_saturation", True)
    ps = envf("SAT_PPV", 1.28)
    st.set_editor_property("color_saturation", unreal.Vector4(ps, ps, ps, 1.0))
    st.set_editor_property("override_color_gain", True)
    st.set_editor_property("color_gain", unreal.Vector4(1.0, 1.0, 1.0, 1.0))
    st.set_editor_property("override_lens_flare_intensity", True)
    st.set_editor_property("lens_flare_intensity", envf("FLARE", 0.4))
    pp.set_editor_property("settings", st)
    log("PPV exposure={:.2f} contrast={:.2f} sat={:.2f}".format(envf("EXPOSURE", -1.5), cc, ps))

    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

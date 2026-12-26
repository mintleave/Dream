# -*- coding: utf-8 -*-
"""R15 · 新海诚式黄昏天空原型（第一版）：VolumetricCloud + 低角度暖阳 + 后期。
只改 L_Beach 的天/光/雾/PPV（水/岸线/角色不动）。
所有可调项走 env（R15_*），方便快速 A/B；满意后把数值写死为默认。
运行：Run-EditorScript.ps1 -Script scripts\\ue\\r15_shinkai_sky.py -DoneFile _downloads\\r15_done.txt
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R15] {}".format(m))
MEL = unreal.MaterialEditingLibrary
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r15_done.txt"
MIC_DIR = "/Game/Environment/Sky"
MIC_PATH = MIC_DIR + "/MI_ShinkaiCloud"
BASE_CLOUD_MIC = "/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst"
DEFAULT_MIC = "/Game/Environment/Sky/MI_ShinkaiCloud"  # 若不存在则用引擎默认


def envf(k, d):
    v = os.environ.get("R15_" + k, "")
    try:
        return float(v) if v != "" else float(d)
    except Exception:
        return float(d)


def envc(k, d):
    v = os.environ.get("R15_" + k, "")
    try:
        return tuple(float(x) for x in v.split(",")) if v else tuple(d)
    except Exception:
        return tuple(d)


def get_label(actors, label):
    for a in actors:
        if a.get_actor_label() == label:
            return a
    return None


def col(r, g, b, a=255):
    return unreal.Color(r=int(r), g=int(g), b=int(b), a=int(a))


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(unreal.EditorLevelLibrary.get_all_level_actors())

    # ------------------------------------------------------------ 1) 体积云
    cloud = get_label(actors, "ShinkaiCloud")
    if cloud is None:
        cloud = actor_sub.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0.0, 0.0, 0.0),
                                                 unreal.Rotator(0.0, 0.0, 0.0))
        cloud.set_actor_label("ShinkaiCloud")
        log("spawned ShinkaiCloud")
    ccomp = cloud.get_component_by_class(unreal.VolumetricCloudComponent)
    ccomp.set_editor_property("layer_bottom_altitude", envf("CLOUD_BOTTOM", 2.2))
    ccomp.set_editor_property("layer_height", envf("CLOUD_HEIGHT", 7.0))
    for k, envk in (("tracing_max_distance", "CLOUD_TMAX"), ("tracing_start_max_distance", "CLOUD_TSMAX"),
                    ("view_sample_count_scale", "CLOUD_VSAMPLES"), ("shadow_view_sample_count_scale", "CLOUD_SSAMPLES"),
                    ("planet_radius", "CLOUD_PLANET")):
        v = os.environ.get("R15_" + envk, "")
        if v != "":
            try:
                ccomp.set_editor_property(k, float(v))
            except Exception as ex:
                log("cloud {} fail {}".format(k, ex))
    # 云材质：src=simple（引擎 m_SimpleVolumetricCloud_Inst 的实例）/ billowy / soft（Volumetrics 插件的积云材质）
    src = os.environ.get("R15_CLOUD_SRC", "simple")
    if src == "plugin":
        mat_path = os.environ.get("R15_CLOUD_MAT_PATH",
                                  "/Volumetrics/Content/Sky/Materials/M_VolumetricCloud_03_MultipleProfiles_CF_Midday")
        mat = unreal.load_asset(mat_path)
        if mat is not None:
            ccomp.set_editor_property("material", mat)
            log("cloud material = {} (plugin direct)".format(mat_path))
        else:
            log("plugin material not found: " + mat_path)
    elif src in ("billowy", "soft"):
        plugin_mat = ("/Volumetrics/Content/Sky/Materials/M_VolumetricCloud_03_Profiles_Billowy"
                      if src == "billowy" else
                      "/Volumetrics/Content/Sky/Materials/M_VolumetricCloud_02_Profiles_Soft")
        cmic_path = "/Game/Environment/Sky/MI_ShinkaiCloud_" + src
        cmic = unreal.load_asset(cmic_path) if unreal.EditorAssetLibrary.does_asset_exist(cmic_path) else None
        if cmic is None:
            parent = unreal.load_asset(plugin_mat)
            fac = unreal.MaterialInstanceConstantFactoryNew()
            cmic = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                "MI_ShinkaiCloud_" + src, MIC_DIR, unreal.MaterialInstanceConstant, fac)
            if cmic is not None and parent is not None:
                cmic.set_editor_property("parent", parent)
                unreal.EditorAssetLibrary.save_asset(cmic_path, False)
                log("created {} from {}".format(cmic_path, plugin_mat))
        if cmic is not None:
            ccomp.set_editor_property("material", cmic)
            log("cloud material = {} (src={})".format(cmic_path, src))
        else:
            log("failed to create plugin cloud MIC: " + plugin_mat)
    elif os.environ.get("R15_CLOUD_MAT", "") == "default":
        cmic = unreal.load_asset(BASE_CLOUD_MIC)
        ccomp.set_editor_property("material", cmic)
        log("cloud material = engine default (diagnostic)")
    else:
        if unreal.EditorAssetLibrary.does_asset_exist(MIC_PATH):
            cmic = unreal.load_asset(MIC_PATH)
        else:
            cmic = unreal.EditorAssetLibrary.duplicate_asset(BASE_CLOUD_MIC, MIC_PATH)
        if cmic is not None:
            try:
                cmic.modify()
            except Exception:
                pass
            for name, envk, d in (("ExtinctionScale", "CLOUD_EXT", 0.15),
                                  ("WeatherUVScale", "CLOUD_WEATHER", 0.00035),
                                  ("BaseNoiseScale", "CLOUD_BASENOISE", 0.05),
                                  ("ErosionNoiseScale", "CLOUD_EROSIONNOISE", 0.00001),
                                  ("ErosionStength", "CLOUD_EROSION", 0.2),
                                  ("NoiseHeightExp", "CLOUD_HEIGHTEXP", 3.0),
                                  ("NoiseHeightRange", "CLOUD_HEIGHTRANGE", 2.5),
                                  ("BeerPowder", "CLOUD_BEERPOWDER", 20.0),
                                  ("PhaseBlend", "CLOUD_PHASEBLEND", 0.2),
                                  ("MultiScatteringContribution", "CLOUD_MULTI", 1.0)):
                try:
                    MEL.set_material_instance_scalar_parameter_value(cmic, name, envf(envk, d))
                except Exception as ex:
                    log("cloud param {} fail {}".format(name, ex))
            try:
                alb = envc("CLOUD_ALBEDO", (1.0, 1.0, 1.0))
                MEL.set_material_instance_vector_parameter_value(cmic, "Albedo", unreal.LinearColor(alb[0], alb[1], alb[2], 0.0))
            except Exception as ex:
                log("cloud albedo fail {}".format(ex))
            unreal.EditorAssetLibrary.save_asset(MIC_PATH, False)
            ccomp.set_editor_property("material", cmic)
            log("cloud material = {}".format(MIC_PATH))

    # ------------------------------------------------------------ 2) Sun 低角度暖阳
    sun = get_label(actors, "Sun")
    if sun is None:
        raise RuntimeError("no Sun actor")
    spitch = envf("SUN_PITCH", -7.0)
    syaw = envf("SUN_YAW", 95.0)
    sun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=spitch, yaw=syaw), False)
    scomp = sun.get_component_by_class(unreal.DirectionalLightComponent)
    scomp.set_editor_property("intensity", envf("SUN_INT", 6.0))
    if "SUN_RGB" in os.environ:
        c = envc("SUN_RGB", (255, 200, 150))
        scomp.set_editor_property("use_temperature", False)
        scomp.set_editor_property("light_color", col(c[0], c[1], c[2]))
    else:
        scomp.set_editor_property("use_temperature", True)
        scomp.set_editor_property("temperature", envf("SUN_TEMP", 4000.0))
    for k, envk in (("source_angle", "SUN_ANGLE"), ("enable_light_shaft", "SUN_SHAFT"),
                    ("light_shaft_cone_angle", "SUN_SHAFT_CONE"), ("light_shaft_length", "SUN_SHAFT_LEN")):
        v = os.environ.get("R15_" + envk, "")
        if v != "":
            try:
                if k == "enable_light_shaft":
                    scomp.set_editor_property(k, v == "1")
                else:
                    scomp.set_editor_property(k, float(v))
            except Exception as ex:
                log("sun {} fail {}".format(k, ex))
    log("Sun pitch={:.1f} yaw={:.1f} int={:.2f} temp={} warm_rgb={}".format(
        spitch, syaw, envf("SUN_INT", 6.0), scomp.get_editor_property("temperature"), ""))

    # FillLight（补光）：调暗/调色，让冷暖对比出来
    fill = get_label(actors, "FillLight")
    if fill is not None:
        fcomp = fill.get_component_by_class(unreal.DirectionalLightComponent)
        fcomp.set_editor_property("intensity", envf("FILL_INT", 0.25))
        fc = envc("FILL_RGB", (120, 140, 220))
        fcomp.set_editor_property("light_color", col(fc[0], fc[1], fc[2]))
        log("FillLight int={:.2f} rgb={}".format(envf("FILL_INT", 0.25), fc))

    # ------------------------------------------------------------ 3) SkyLight / Fog / SkyAtmosphere
    sky = get_label(actors, "SkyLight")
    if sky is not None:
        kcomp = sky.get_component_by_class(unreal.SkyLightComponent)
        kcomp.set_editor_property("intensity", envf("SKY_INT", 1.15))
        sc = envc("SKY_RGB", (190, 200, 255))
        kcomp.set_editor_property("light_color", col(sc[0], sc[1], sc[2]))
        log("SkyLight int={:.2f}".format(envf("SKY_INT", 1.15)))

    fog = get_label(actors, "HeightFog")
    if fog is not None:
        fogc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fogc.set_editor_property("fog_density", envf("FOG_DENSITY", 0.0055))
        fogc.set_editor_property("fog_height_falloff", envf("FOG_FALLOFF", 0.06))
        fc = envc("FOG_RGB", (0.62, 0.34, 0.42))
        fogc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(fc[0], fc[1], fc[2], 1.0))
        for k, envk in (("fog_max_opacity", "FOG_MAXOP"), ("volumetric_fog_distance", "FOG_VOLDIST")):
            v = os.environ.get("R15_" + envk, "")
            if v != "":
                try:
                    fogc.set_editor_property(k, float(v))
                except Exception as ex:
                    log("fog {} fail {}".format(k, ex))
        log("Fog density={:.4f} rgb={}".format(envf("FOG_DENSITY", 0.0055), fc))

    atm = get_label(actors, "SkyAtmosphere")
    if atm is not None:
        acomp = atm.get_component_by_class(unreal.SkyAtmosphereComponent)
        for k, envk in (("mie_scattering_scale", "MIE"), ("mie_anisotropy", "MIE_ANISO"),
                        ("rayleigh_scattering_scale", "RAYLEIGH"), ("mie_absorption_scale", "MIE_ABS"),
                        ("height_fog_contribution", "HEIGHTFOG"), ("multi_scattering_factor", "MULTISCAT")):
            v = os.environ.get("R15_" + envk, "")
            if v != "":
                try:
                    acomp.set_editor_property(k, float(v))
                except Exception as ex:
                    log("atm {} fail {}".format(k, ex))

    # ------------------------------------------------------------ 4) 后期 PPV（GlobalPPL）
    ppv = get_label(actors, "GlobalPPL")
    if ppv is None:
        raise RuntimeError("no GlobalPPL")
    st = ppv.get_editor_property("settings")
    # (override 名, 值属性名, env 名, 默认值)
    scal = [("bloom_intensity", "BLOOM", 1.7), ("bloom_threshold", "BLOOM_THR", 0.35),
            ("film_grain_intensity", "GRAIN", 0.16),
            ("scene_fringe_intensity", "FRINGE", 0.55),
            ("lens_flare_intensity", "FLARE", 2.0), ("lens_flare_bokeh_size", "FLARE_BOKEH", 4.5),
            ("vignette_intensity", "VIGNETTE", 0.38),
            ("white_temp", "WHITE_TEMP", 5600.0),
            ("auto_exposure_bias", "EXPOSURE", 1.0),
            ("film_slope", "FILM_SLOPE", 0.92), ("film_toe", "FILM_TOE", 0.50), ("film_shoulder", "FILM_SHOULDER", 0.30),
            ("depth_of_field_fstop", "DOF_FSTOP", 4.0), ("depth_of_field_focal_distance", "DOF_FOCAL", 550.0),
            ("ambient_occlusion_intensity", "AO", 0.5)]
    overrides = {}
    for valname, envk, d in scal:
        oname = "override_" + valname
        v = envf(envk, d)
        try:
            st.set_editor_property(oname, True)
            st.set_editor_property(valname, v)
            overrides[oname] = True
        except Exception as ex:
            log("PPV {} fail: {}".format(valname, ex))
    # 向量：对比/饱和/增益（分 4 通道 R,G,B, ?）
    st.set_editor_property("override_color_contrast", True)
    st.set_editor_property("color_contrast", unreal.Vector4(envf("CONTRAST_R", 1.14), envf("CONTRAST_G", 1.12), envf("CONTRAST_B", 1.10), 1.0))
    st.set_editor_property("override_color_saturation", True)
    st.set_editor_property("color_saturation", unreal.Vector4(envf("SAT_R", 1.16), envf("SAT_G", 1.06), envf("SAT_B", 1.12), 1.0))
    st.set_editor_property("override_color_gain", True)
    st.set_editor_property("color_gain", unreal.Vector4(envf("GAIN_R", 1.05), envf("GAIN_G", 0.96), envf("GAIN_B", 1.08), 1.0))
    st.set_editor_property("override_color_gain_shadows", True)
    sc = envc("GAIN_SHADOWS", (0.90, 0.94, 1.14))
    st.set_editor_property("color_gain_shadows", unreal.Vector4(sc[0], sc[1], sc[2], 1.0))
    st.set_editor_property("override_color_gain_highlights", True)
    hc = envc("GAIN_HIGHLIGHTS", (1.10, 1.04, 0.94))
    st.set_editor_property("color_gain_highlights", unreal.Vector4(hc[0], hc[1], hc[2], 1.0))
    ppv.set_editor_property("settings", st)
    log("PPV set: bloom={} thr={} contrast={} sat={} grain={} fringe={} flare={}".format(
        envf("BLOOM", 1.7), envf("BLOOM_THR", 0.35), envf("CONTRAST_R", 1.14), envf("SAT_R", 1.16),
        envf("GRAIN", 0.16), envf("FRINGE", 0.55), envf("FLARE", 2.0)))

    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

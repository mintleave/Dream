# -*- coding: utf-8 -*-
"""R20 · 金色黄昏备选（试验）：把 HDRI 天空换成 Poly Haven CC0 `kloppenheim_06_puresky`（低太阳 7.7°），
   Sun 对齐（pitch −7.7 / yaw 39）+ 暖色温 → 金色逆光；SkyDomeHDRI 材质换成 M_Sky_ShinkaiSunset。
   配套：R18_SKY_TEX=/Game/Environment/Sky/T_KloppenheimSky 跑 r18_mirror.py（倒影也采新天空）。
   env: R20_GAIN / R20_SUN_PITCH / R20_SUN_YAW / R20_SUN_INT / R20_SUN_TEMP / R20_EXPOSURE / R20_FOG_RGB / R20_FOG_DENSITY / R20_SKY_INT
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R20] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r20_done.txt"
HDR_SRC = r"D:\Project\Dream\_downloads\shinkai_hdri\kloppenheim_06_puresky_4k.hdr"
TEX_NAME = "T_KloppenheimSky"
TEX_DIR = "/Game/Environment/Sky"
MAT_DIR = "/Game/Materials"
MAT_NAME = "M_Sky_ShinkaiSunset"


def envf(k, d):
    v = os.environ.get("R20_" + k, "")
    try:
        return float(v) if v != "" else float(d)
    except Exception:
        return float(d)


def envc(k, d):
    v = os.environ.get("R20_" + k, "")
    try:
        return tuple(float(x) for x in v.split(",")) if v else tuple(d)
    except Exception:
        return tuple(d)


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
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
        raise RuntimeError("sunset HDRI import failed")
    try:
        tex.set_editor_property("srgb", False)
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    except Exception as ex:
        log("tex tweak fail {}".format(ex))
    log("texture: {} class={}".format(TEX_NAME, tex.get_class().get_name()))

    # ---- material（与 M_Sky_ShinkaiHDRI 同一套路）
    mat_path = "{}/{}".format(MAT_DIR, MAT_NAME)
    if unreal.EditorAssetLibrary.does_asset_exist(mat_path):
        m = unreal.load_asset(mat_path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    for prop in ("is_sky", "b_is_sky"):
        try:
            m.set_editor_property(prop, True); log("material {} = True".format(prop)); break
        except Exception:
            pass
    ts = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0)
    ts.set_editor_property("texture", tex)
    wp = mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -900, 120)
    mel.connect_material_expressions(wp, "", ts, "UVs")
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    gain = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 260)
    gain.set_editor_property("r", envf("GAIN", 1.1))
    mel.connect_material_expressions(ts, "RGB", mul, "A")
    mel.connect_material_expressions(gain, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("material saved: {} (gain {:.2f})".format(mat_path, envf("GAIN", 1.1)))

    dome = next(a for a in actors if a.get_actor_label() == "SkyDomeHDRI")
    dome.static_mesh_component.set_material(0, m)
    log("SkyDomeHDRI material -> {}".format(MAT_NAME))

    # ---- Sun 对齐低太阳 + 暖色
    sun = next(a for a in actors if a.get_actor_label() == "Sun")
    sp, sy = envf("SUN_PITCH", -14.0), envf("SUN_YAW", 39.0)
    sun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=sp, yaw=sy), False)
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_editor_property("intensity", envf("SUN_INT", 10.0))
    sc.set_editor_property("use_temperature", True)
    sc.set_editor_property("temperature", envf("SUN_TEMP", 3000.0))
    log("Sun pitch={:.1f} yaw={:.1f} int={:.2f} temp={:.0f}".format(sp, sy, envf("SUN_INT", 10.0), envf("SUN_TEMP", 3000.0)))

    sl = next(a for a in actors if a.get_actor_label() == "SkyLight")
    kc = sl.get_component_by_class(unreal.SkyLightComponent)
    kc.set_editor_property("intensity", envf("SKY_INT", 0.55))
    # R51: 5.9 的 SkyLight 蓝 tint（与 r17 一致；5.4 参考的阴影更蓝）
    kc.set_editor_property("light_color", unreal.Color(r=165, g=180, b=255, a=255))

    fg = next(a for a in actors if a.get_actor_label() == "HeightFog")
    fc = fg.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fog = envc("FOG_RGB", (0.80, 0.62, 0.52))
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(fog[0], fog[1], fog[2], 1.0))
    fc.set_editor_property("fog_density", envf("FOG_DENSITY", 0.003))
    log("Fog rgb={} density={:.4f}".format(fog, envf("FOG_DENSITY", 0.003)))

    pp = next(a for a in actors if a.get_actor_label() == "GlobalPPL")
    st = pp.get_editor_property("settings")
    st.set_editor_property("override_auto_exposure_bias", True)
    st.set_editor_property("auto_exposure_bias", envf("EXPOSURE", -0.35))
    st.set_editor_property("override_white_temp", True)
    st.set_editor_property("white_temp", envf("WHITE_TEMP", 6500.0))
    st.set_editor_property("override_color_contrast", True)
    st.set_editor_property("color_contrast", unreal.Vector4(1.22, 1.20, 1.18, 1.0))
    st.set_editor_property("override_color_saturation", True)
    st.set_editor_property("color_saturation", unreal.Vector4(1.42, 1.32, 1.36, 1.0))
    pp.set_editor_property("settings", st)
    log("PPV exposure={:.2f} white={:.0f}".format(envf("EXPOSURE", -0.35), envf("WHITE_TEMP", 6500.0)))

    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

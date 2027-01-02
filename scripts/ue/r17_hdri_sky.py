# -*- coding: utf-8 -*-
"""R17 · 路线 A：HDRI 天空（Poly Haven CC0 `kloofendal_48d_partly_cloudy_puresky` 4k）替换体积云天空 → 看
   ① 云型是否更像参考 01/05；② 水面/SkyLight 反射能不能反出云。
   做法：导入 HDR 为 Texture2D → 建 unlit 材质 M_Sky_ShinkaiHDRI（IsSky）→ SkyDome 球（半径 100km）→ 关掉体积云 actor
   → Sun 对齐 HDRI 的太阳（elev ≈ 48.5°）。
   env：R17_SKY_GAIN（发光倍率）/ R17_DOME_YAW / R17_SUN_PITCH / R17_SUN_YAW / R17_SUN_INT / R17_SUN_TEMP /
        R17_CLOUD（=1 保留体积云，默认 0 隐藏）/ R17_DOME_OFF=1（删 SkyDome）
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R17] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r17_done.txt"
HDR_SRC = r"D:\Project\Dream\_downloads\shinkai_hdri\kloofendal_48d_partly_cloudy_puresky_4k.hdr"
TEX_NAME = "T_KloofendalSky"
TEX_DIR = "/Game/Environment/Sky"
MAT_DIR = "/Game/Materials"
MAT_NAME = "M_Sky_ShinkaiHDRI"


def envf(k, d):
    v = os.environ.get("R17_" + k, "")
    try:
        return float(v) if v != "" else float(d)
    except Exception:
        return float(d)


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    mel = unreal.MaterialEditingLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    actors = list(unreal.EditorLevelLibrary.get_all_level_actors())

    if os.environ.get("R17_DOME_OFF", "") == "1":
        for a in actors:
            if a.get_actor_label() == "SkyDomeHDRI":
                a.destroy_actor(); log("SkyDomeHDRI destroyed")
        log("save -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
        raise SystemExit

    # ---------------------------------------------------------------- 1) 导入 HDR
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
        paths = list(task.get_editor_property("imported_object_paths"))
        log("imported -> {}".format(paths))
        tex = unreal.load_asset(tex_path)
    if tex is not None:
        try:
            tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
            log("texture srgb=False, size={}".format((tex.blueprint_get_size_x() if hasattr(tex, "blueprint_get_size_x") else "?")))
        except Exception as ex:
            log("tex tweak fail: {}".format(ex))
    else:
        log("texture MISSING after import")

    # ---------------------------------------------------------------- 2) 天空材质
    mat_path = "{}/{}".format(MAT_DIR, MAT_NAME)
    if unreal.EditorAssetLibrary.does_asset_exist(mat_path):
        m = unreal.load_asset(mat_path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(MAT_NAME, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    if envf("IS_SKY", 1.0) >= 1.0:
        for prop in ("is_sky", "b_is_sky"):
            try:
                m.set_editor_property(prop, True)
                log("material {} = True".format(prop))
                break
            except Exception:
                pass
    else:
        try:
            m.set_editor_property("is_sky", False)
            log("material is_sky = False")
        except Exception as ex:
            log("is_sky false fail: {}".format(ex))
    ts = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0)
    ts.set_editor_property("texture", tex)
    is_cube = tex.get_class().get_name() == "TextureCube"
    log("texture class={} cube={}".format(tex.get_class().get_name(), is_cube))
    if is_cube:
        # .hdr 被 UE 导入成 TextureCube：用「世界位置(以穹顶中心为原点)方向」采样
        wp = mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -900, 120)
        mel.connect_material_expressions(wp, "", ts, "UVs")
    else:
        tc = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 120)
        tc.set_editor_property("u_tiling", 1.0)
        tc.set_editor_property("v_tiling", 1.0)
        mel.connect_material_expressions(tc, "", ts, "UVs")
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    gain = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 260)
    gain.set_editor_property("r", envf("SKY_GAIN", 0.45))
    mel.connect_material_expressions(ts, "RGB", mul, "A")
    mel.connect_material_expressions(gain, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("material saved: {}".format(mat_path))

    # ---------------------------------------------------------------- 3) SkyDome
    dome = next((a for a in actors if a.get_actor_label() == "SkyDomeHDRI"), None)
    if dome is None:
        dome = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0),
                                                unreal.Rotator(roll=0.0, pitch=0.0, yaw=envf("DOME_YAW", 0.0)))
        dome.set_actor_label("SkyDomeHDRI")
    smc = dome.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    dome_mesh = os.environ.get("R17_DOME_MESH", "/Engine/EngineSky/SM_SkySphere")
    smc.set_static_mesh(unreal.load_asset(dome_mesh))
    dome.set_actor_location(unreal.Vector(0.0, 0.0, 0.0), False, False)
    smc.set_material(0, m)
    smc.set_editor_property("cast_shadow", False)
    try:
        smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        log("dome collision -> NoCollision")
    except Exception as ex:
        log("collision off fail: {}".format(ex))
    dscale = envf("DOME_SCALE", 10000.0)
    dome.set_actor_scale3d(unreal.Vector(dscale, dscale, dscale))
    dome.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=envf("DOME_YAW", 0.0)), False)
    log("SkyDomeHDRI yaw={:.1f} scale={:.0f} (r={:.0f}m)".format(envf("DOME_YAW", 0.0), dscale, dscale * 0.5))

    # ---------------------------------------------------------------- 4) 体积云：隐藏（默认）
    cloud = next((a for a in actors if a.get_actor_label() == "ShinkaiCloud"), None)
    if cloud is not None and os.environ.get("R17_CLOUD", "0") != "1":
        cloud.destroy_actor(); log("ShinkaiCloud destroyed (HDRI sky instead)")
    elif cloud is not None:
        log("ShinkaiCloud kept")

    # SkyAtmosphere 在 IsSky 材质之上/之后画，会把 HDRI 穹顶盖掉 → HDRI 模式默认把 SkyAtmosphere 撤掉
    if os.environ.get("R17_NO_ATM", "1") == "1":
        atm = next((a for a in actors if a.get_class().get_name() == "SkyAtmosphere"), None)
        if atm is not None:
            atm.destroy_actor(); log("SkyAtmosphere destroyed (HDRI sky instead)")

    # ---------------------------------------------------------------- 5) Sun 对齐 HDRI（elev≈48.5°）
    sun = next((a for a in actors if a.get_actor_label() == "Sun"), None)
    if sun is not None:
        sun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=envf("SUN_PITCH", -48.5), yaw=envf("SUN_YAW", 35.0)), False)
        sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
        sc.set_editor_property("intensity", envf("SUN_INT", 4.0))
        sc.set_editor_property("use_temperature", True)
        sc.set_editor_property("temperature", envf("SUN_TEMP", 5600.0))
        log("Sun pitch={:.1f} yaw={:.1f} int={:.2f} temp={:.0f}".format(
            envf("SUN_PITCH", -48.5), envf("SUN_YAW", 35.0), envf("SUN_INT", 4.0), envf("SUN_TEMP", 5600.0)))

    # 关掉现在的体积云之后，把雾/天光按 HDRI 特点改一点（先保守）
    sl = next((a for a in actors if a.get_actor_label() == "SkyLight"), None)
    if sl is not None:
        kc = sl.get_component_by_class(unreal.SkyLightComponent)
    kc.set_editor_property("intensity", envf("SKY_INT", 1.0))
    # R51: UE 5.9 下要这层蓝 tint 才能复现 5.4 的蓝紫阴影（5.4 默认 200,215,255 在 5.9 效果变弱；165,180,255 与 5.4 参考最接近）
    kc.set_editor_property("light_color", unreal.Color(r=165, g=180, b=255, a=255))
        try:
            kc.set_editor_property("real_time_capture", True)
        except Exception:
            pass
        log("SkyLight int={:.2f} realtime={}".format(envf("SKY_INT", 1.0), kc.get_editor_property("real_time_capture")))

    # PPV：曝光/白平衡（HDRI 自带的亮度跟我们原来不一样）
    pp = next((a for a in actors if a.get_actor_label() == "GlobalPPL"), None)
    if pp is not None:
        try:
            st = pp.get_editor_property("settings")
            st.set_editor_property("override_auto_exposure_bias", True)
            st.set_editor_property("auto_exposure_bias", envf("EXPOSURE", -0.45))
            st.set_editor_property("override_white_temp", True)
            st.set_editor_property("white_temp", envf("WHITE_TEMP", 6500.0))
            # R18/R19 调色（比 R15 更有对比/更鲜一点）
            st.set_editor_property("override_color_contrast", True)
            st.set_editor_property("color_contrast", unreal.Vector4(1.24, 1.22, 1.20, 1.0))
            st.set_editor_property("override_color_saturation", True)
            st.set_editor_property("color_saturation", unreal.Vector4(1.60, 1.46, 1.52, 1.0))
            st.set_editor_property("override_color_gain", True)
            st.set_editor_property("color_gain", unreal.Vector4(1.03, 1.00, 1.03, 1.0))
            pp.set_editor_property("settings", st)
            log("PPV exposure={:.2f} white_temp={:.0f}".format(envf("EXPOSURE", -0.45), envf("WHITE_TEMP", 6500.0)))
        except Exception as ex:
            log("PPV tweak fail: {}".format(ex))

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

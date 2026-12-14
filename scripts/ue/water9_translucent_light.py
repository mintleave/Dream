import unreal, traceback
log = lambda m: unreal.log("[WATER9] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    m = unreal.load_asset("/Game/Materials/M_Sea_Gradient")
    # 半透明材质默认的照明模式「Volumetric NonDirectional」会忽略太阳方向 -> 高光带消失。
    # 改成 Surface ForwardShading 才能拿到方向光的镜面高光。
    for prop, val in [
        ("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING),
    ]:
        try:
            m.set_editor_property(prop, val)
            log("{} -> {}".format(prop, val))
        except Exception as e:
            log("{} 失败: {}".format(prop, e))
    try:
        m.set_editor_property("translucency_directional_lighting_intensity", 1.0)
    except Exception as e:
        log("directional intensity: {}".format(e))
    unreal.MaterialEditingLibrary.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    for name, loc, pitch, yaw, fov in [
        ("w9_eye", (250.0, 900.0, 150.0), -8.0, -90.0, 85.0),
    ]:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
        comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        comp.set_editor_property("fov_angle", fov)
        comp.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, OUT, name + ".png")
        cap.destroy_actor(); log("截图 " + name)
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p57_done.txt","w").write("ok")

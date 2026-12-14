import unreal, traceback
log = lambda m: unreal.log("[WATER3] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() == "DirectionalLight" and a.get_actor_label().startswith("Sun"):
            r = a.get_actor_rotation()
            a.set_actor_rotation(unreal.Rotator(roll=r.roll, pitch=-14.0, yaw=95.0), False)
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            c.set_editor_property("intensity", 4.0)
            c.set_editor_property("light_color", unreal.Color(r=255, g=205, b=165, a=255))
            log("太阳 -> 14°，强度 4.0，暖橙")
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
    for name, loc, pitch, yaw, fov in [
        ("x_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
        ("x_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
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
open(r"D:\Project\Dream\_downloads\p50_done.txt","w").write("ok")

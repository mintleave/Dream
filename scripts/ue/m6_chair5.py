import unreal, traceback
log = lambda m: unreal.log("[CHAIR5] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    found = [a for a in unreal.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label() == "BeachChair"]
    log("找到 BeachChair: {}".format(len(found)))
    if found:
        a = found[0]
        log("位置 {} 旋转 {} 缩放 {}".format(a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()))
    for name, loc, pitch, yaw, fov in [
        ("d_front", (300.0, 2800.0, 120.0), -8.0, 90.0, 45.0),
        ("d_side",  (300.0, 3600.0, 120.0), -8.0, -90.0, 45.0),
        ("d_top",   (300.0, 3200.0, 400.0), -88.0, 0.0, 45.0),
    ]:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
        comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        comp.set_editor_property("fov_angle", fov)
        comp.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, "D:\\Project\\Dream\\_downloads", name + ".png")
        cap.destroy_actor(); log("截图 " + name)
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p44_done.txt","w").write("ok")

import unreal, traceback
log = lambda m: unreal.log("[W13] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Water/FluidSimulation/Fluidsim_Terrain")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    # 找水面：Lake 在 (158,-415,-1536)
    for name, loc, pitch, yaw, fov in [
        ("ex_lake_high", (158.0, 1200.0, 300.0), -12.0, -90.0, 80.0),
        ("ex_lake_low", (500.0, -400.0, -1200.0), -5.0, 180.0, 80.0),
    ]:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc),
                                               unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
        comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        comp.set_editor_property("fov_angle", fov)
        comp.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, OUT, name + ".png")
        cap.destroy_actor()
        log("截图 " + name)
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p69_done.txt", "w").write("ok")

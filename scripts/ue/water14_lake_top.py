import unreal, traceback
log = lambda m: unreal.log("[W14] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Water/FluidSimulation/Fluidsim_Terrain")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        cls = a.get_class().get_name()
        if "Water" in cls or cls == "Landscape":
            loc = a.get_actor_location()
            log("{} '{}' loc=({:.0f},{:.0f},{:.0f}) scale={}".format(cls, a.get_actor_label(), loc.x, loc.y, loc.z, a.get_actor_scale3d()))
    def shot(name, loc, pitch, yaw, fov):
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
    # 俯瞰整个关卡
    shot("ex_top", (0.0, 0.0, 30000.0), -85.0, -90.0, 85.0)
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p70_done.txt", "w").write("ok")

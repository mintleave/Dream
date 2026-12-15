import unreal, traceback
log = lambda m: unreal.log("[OCEAN2] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    acts = list(unreal.EditorLevelLibrary.get_all_level_actors())
    for a in acts:
        lb = a.get_actor_label()
        if lb == "Sea":
            a.set_actor_hidden_in_game(True)
            log("先隐藏自建 Sea 平面，看插件水体能不能出来")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    for name, loc, pitch, yaw, fov in [
        ("o2_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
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
open(r"D:\Project\Dream\_downloads\p61_done.txt","w").write("ok")

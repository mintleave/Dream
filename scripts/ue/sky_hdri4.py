import unreal
log = lambda m: unreal.log("[SKY4] {}".format(m))
MAP="/Game/Maps/L_Beach"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if a.get_actor_label() == "SkyDome":
        # 天空球必须"反面朝内"才能被天空通道画出来：一个轴取负值翻转绕序
        a.set_actor_scale3d(unreal.Vector(-4000.0, 4000.0, 4000.0))
        log("SkyDome 缩放 -> (-4000, 4000, 4000)，翻转绕序")
log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("k_up", (250.0, 1500.0, 165.0), 8.0, -90.0, 85.0),
    ("k_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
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
open("D:\\Project\\Dream\\_downloads\\p33_done.txt", "w").write("ok")

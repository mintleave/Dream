import unreal
log = lambda m: unreal.log("[BIG] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

for a in unreal.EditorLevelLibrary.get_all_level_actors():
    lb = a.get_actor_label()
    if lb == "Ground_Sand":
        a.set_actor_scale3d(unreal.Vector(400, 400, 1))
        log("沙地扩到 400m x 400m")
    elif lb == "Sea":
        a.set_actor_scale3d(unreal.Vector(8000, 8000, 1))
        a.set_actor_location(unreal.Vector(0, -500000, -25), False, False)
        log("海面扩到 8km")
log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("cam_play", (250.0, 4900.0, 200.0), -8.0, -90.0, 78.0),
    ("cam_eye", (250.0, 4300.0, 165.0), -5.0, -90.0, 80.0),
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
    log("截图 {}".format(name))
open(OUT + "\\big_done.txt", "w").write("ok")
log("完成")
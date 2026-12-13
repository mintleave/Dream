import unreal
log = lambda m: unreal.log("[SHORE] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

for a in unreal.EditorLevelLibrary.get_all_level_actors():
    lb = a.get_actor_label()
    if lb == "Ground_Sand":
        # 400m 见方，中心放到 y=200m -> 覆盖 y = 0..400m
        a.set_actor_location(unreal.Vector(0, 20000, 0), False, False)
        log("沙地: y 0..400m")
    elif lb == "Sea":
        # 8km 见方，中心放 y=-2000m -> 覆盖到很远处，与沙地在 y=0 相接
        a.set_actor_location(unreal.Vector(0, -200000, -25), False, False)
        log("海面: 从 y=0 一直延伸到 -4km")
log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))

for name, loc, pitch, yaw, fov in [
    ("shore_play", (250.0, 4900.0, 200.0), -8.0, -90.0, 78.0),
    ("shore_water", (250.0, 1500.0, 165.0), -5.0, -90.0, 85.0),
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
open(OUT + "\\shore_done.txt", "w").write("ok")
log("完成")
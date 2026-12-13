import unreal
log = lambda m: unreal.log("[SKY2] {}".format(m))
unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if a.get_actor_label() == "SkyDome":
        # 100km 太大了，视锥剔除后盖不满屏幕 -> 收到 2km
        a.set_actor_scale3d(unreal.Vector(4000.0, 4000.0, 4000.0))
        smc = a.static_mesh_component
        for prop in ("ld_max_draw_distance", "max_draw_distance"):
            try:
                a.set_editor_property(prop, 0.0); log("actor " + prop + " = 0")
                break
            except Exception: pass
        try:
            smc.set_editor_property("cull_distance", 0.0)
        except Exception: pass
        log("天空球缩到半径 2km")
    elif a.get_class().get_name() == "SkyLight":
        c = a.get_component_by_class(unreal.SkyLightComponent)
        if c:
            c.set_editor_property("intensity", 0.8)
            log("天光 -> 0.8（HDRI 比原来的程序化天空亮得多）")
log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("i_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("i_up", (250.0, 1500.0, 165.0), 12.0, -90.0, 85.0),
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
open("D:\\Project\\Dream\\_downloads\\p31_done.txt", "w").write("ok")

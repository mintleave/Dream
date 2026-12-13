import unreal
log = lambda m: unreal.log("[ANIME3] {}".format(m))
unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    cn = a.get_class().get_name()
    if cn == "SkyLight":
        c = a.get_component_by_class(unreal.SkyLightComponent)
        if c:
            c.set_editor_property("intensity", 2.9)
            log("天光 -> 2.9（把阴影提亮成蓝调）")
    elif cn == "DirectionalLight":
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        if c and not a.get_actor_label().startswith("Sun"):
            c.set_editor_property("intensity", 0.9)
            log("补光 -> 0.9")
    elif cn == "PostProcessVolume":
        s = a.get_editor_property("settings")
        s.set_editor_property("color_contrast", unreal.Vector4(0.98, 0.98, 0.98, 1.0))
        a.set_editor_property("settings", s)
        log("对比度 -> 0.98（压一下死黑）")
log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [("c_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0)]:
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
    rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
    cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    comp.set_editor_property("texture_target", rt)
    comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    comp.set_editor_property("fov_angle", fov)
    comp.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, "D:\\Project\\Dream\\_downloads", name + ".png")
    cap.destroy_actor()
    log("截图 " + name)
open("D:\\Project\\Dream\\_downloads\\p25_done.txt", "w").write("ok")

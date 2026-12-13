import unreal
log = lambda m: unreal.log("[FIX3] {}".format(m))
unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
acts = list(unreal.EditorLevelLibrary.get_all_level_actors())

for a in acts:
    lb = a.get_actor_label()
    cn = a.get_class().get_name()
    if lb == "Sea":
        smc = a.static_mesh_component
        log("Sea 组件: shadow={} two_sided_mat".format(smc.get_editor_property("cast_shadow")))
        smc.set_editor_property("cast_shadow", False)
        smc.set_editor_property("cast_dynamic_shadow", False)
        log("Sea 关闭投影（巨型平面在掠射光下会自阴影成黑片）")
    elif lb == "Ground_Sand":
        smc = a.static_mesh_component
        smc.set_editor_property("cast_shadow", True)
        mats = [smc.get_material(i).get_name() if smc.get_material(i) else None for i in range(smc.get_num_materials())]
        log("Ground_Sand 材质: {}".format(mats))
        log("Ground_Sand 变换: {}".format(a.get_actor_transform()))
    elif cn == "DirectionalLight":
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        if c:
            if lb.startswith("Sun"):
                c.set_editor_property("light_color", unreal.Color(r=255, g=226, b=196, a=255))
                c.set_editor_property("intensity", 3.6)
                log("太阳 -> 更白一点 (255,226,196)，3.6")
            else:
                c.set_editor_property("intensity", 0.6)

for a in acts:
    if a.get_class().get_name() == "PostProcessVolume":
        s = a.get_editor_property("settings")
        s.set_editor_property("color_saturation", unreal.Vector4(1.0, 0.99, 1.04, 1.0))
        s.set_editor_property("color_gain", unreal.Vector4(1.02, 1.0, 1.03, 1.0))
        a.set_editor_property("settings", s)
        log("后处理 -> 饱和度 1.0，去掉橙味")
        break

log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("f_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("f_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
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
    cap.destroy_actor()
    log("截图 " + name)
open("D:\\Project\\Dream\\_downloads\\p28_done.txt", "w").write("ok")

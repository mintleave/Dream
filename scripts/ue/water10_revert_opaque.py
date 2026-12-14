import unreal, traceback
log = lambda m: unreal.log("[WATER10] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    m = unreal.load_asset("/Game/Materials/M_Sea_Gradient")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("two_sided", False)
    log("blend_mode 回退到 Opaque（半透明版整片发粉，高光也没了）")
    # 删掉海床（不透明时看不见，留着浪费一次绘制）
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Seabed":
            a.destroy_actor(); log("删除 Seabed")
    unreal.MaterialEditingLibrary.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    for name, loc, pitch, yaw, fov in [("w10_eye", (250.0, 900.0, 150.0), -8.0, -90.0, 85.0)]:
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
open(r"D:\Project\Dream\_downloads\p58_done.txt","w").write("ok")

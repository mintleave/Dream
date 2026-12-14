import unreal, traceback
log = lambda m: unreal.log("[FBX] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    DST = "/Game/Environment/Props"
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", r"D:\Project\Dream\DreamBeach\Plugins\Beach chair-e26e7f1e\beach-chair\source\Beach.fbx")
    task.set_editor_property("destination_path", DST)
    task.set_editor_property("destination_name", "BeachFBX")
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    imported = list(task.get_editor_property("imported_object_paths") or [])
    log("导入 {} 个".format(len(imported)))
    for p in imported:
        a = unreal.load_asset(p)
        log("  {} [{}]".format(p, a.get_class().get_name() if a else "?"))

    mesh = None
    for p in imported:
        a = unreal.load_asset(p)
        if isinstance(a, (unreal.StaticMesh, unreal.SkeletalMesh)):
            mesh = a
            break
    if mesh is None:
        log("!! 没有找到网格")
    else:
        is_skel = isinstance(mesh, unreal.SkeletalMesh)
        b = mesh.get_bounds() if is_skel else mesh.get_bounding_box()
        if is_skel:
            ext, org = b.box_extent, b.origin
        else:
            org = (b.min + b.max) * 0.5
            ext = (b.max - b.min) * 0.5
        log("网格 {} 类={} 尺寸=({:.0f},{:.0f},{:.0f})".format(
            mesh.get_name(), mesh.get_class().get_name(), ext.x*2, ext.y*2, ext.z*2))
        longest = max(ext.x, ext.y, ext.z) * 2.0
        scale = 195.0 / longest if longest else 1.0
        # 删掉上一版 GLB 摆的那个
        for a in unreal.EditorLevelLibrary.get_all_level_actors():
            if a.get_actor_label() in ("BeachChair", "BeachFBXPreview"):
                a.destroy_actor()
        if is_skel:
            actor = actor_sub.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0,0,0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            actor.skeletal_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            actor.skeletal_mesh_component.set_skeletal_mesh_asset(mesh)
        else:
            actor = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0,0,0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            smc = actor.static_mesh_component
            smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
            smc.set_static_mesh(mesh)
        actor.set_actor_label("BeachFBXPreview")
        actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        # 让包围盒中心落在 (300,3200,底部贴地)
        s_org = org * scale
        bottom = s_org.z - ext.z * scale
        loc = unreal.Vector(300.0 - s_org.x, 3200.0 - s_org.y, -bottom)
        actor.set_actor_location(loc, False, False)
        log("放置于 {} 缩放 {:.5f}".format(loc, scale))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    for name, loc, pitch, yaw, fov in [
        ("e_front", (300.0, 2500.0, 160.0), -10.0, 90.0, 55.0),
        ("e_side",  (1000.0, 3200.0, 160.0), -10.0, 180.0, 55.0),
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
open(r"D:\Project\Dream\_downloads\p45_done.txt","w").write("ok")

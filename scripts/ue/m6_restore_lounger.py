import unreal, traceback
log = lambda m: unreal.log("[FIX] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    acts = list(unreal.EditorLevelLibrary.get_all_level_actors())

    # 1. 把摆错位置的预览删掉
    for a in acts:
        if a.get_actor_label() in ("BeachFBXPreview", "BeachChair", "ChairPreview", "ChairPreview2"):
            a.destroy_actor(); log("删除 " + a.get_actor_label())

    # 2. 把当初被删掉的方块躺椅恢复（Fab 那个其实是遮阳伞，不是椅子）
    m_wood = unreal.load_asset("/Game/Materials/M_Wood")
    m_fabric = unreal.load_asset("/Game/Materials/M_Fabric")
    mesh_cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    def cube(name, loc, rot, scale, mat):
        a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc),
            unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
        a.set_actor_label(name)
        smc = a.static_mesh_component
        smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        smc.set_static_mesh(mesh_cube)
        a.set_actor_scale3d(unreal.Vector(*scale))
        if mat: smc.set_material(0, mat)
        return a
    for i, (dx, dy) in enumerate([(-30, -80), (-30, 80), (30, -80), (30, 80)]):
        cube("Deck_Leg{}".format(i), (300 + dx, 3200 + dy, 24), (0,0,0), (0.06,0.06,0.48), m_wood)
    cube("Deck_Frame", (300, 3200, 50), (0,0,0), (0.72, 1.95, 0.05), m_wood)
    cube("Deck_Cushion", (300, 3200, 58), (0,0,0), (0.66, 1.88, 0.06), m_fabric)
    log("躺椅已恢复")

    # 3. Fab 的遮阳伞摆到躺椅旁边当新道具
    umb = unreal.load_asset("/Game/Environment/Props/Cylinder_002")
    if umb:
        b = umb.get_bounds()
        ext, org = b.box_extent, b.origin
        longest = max(ext.x, ext.y, ext.z) * 2.0
        scale = 230.0 / longest          # 伞高约 2.3m
        a = actor_sub.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0,0,0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=25.0))
        a.set_actor_label("Parasol")
        a.skeletal_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        a.skeletal_mesh_component.set_skeletal_mesh_asset(umb)
        a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        s_org = org * scale
        bottom = s_org.z - ext.z * scale
        a.set_actor_location(unreal.Vector(560.0 - s_org.x, 3520.0 - s_org.y, -bottom), False, False)
        log("遮阳伞摆到 (560, 3520)，高 230cm")
    else:
        log("!! 找不到 Cylinder_002")

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("保存完成")
    for name, loc, pitch, yaw, fov in [
        ("g_lounger", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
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
open(r"D:\Project\Dream\_downloads\p46_done.txt","w").write("ok")

import unreal
log = lambda m: unreal.log("[P13] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

m_leaf = unreal.load_asset("/Game/Materials/M_Leaf")
m_trunk = unreal.load_asset("/Game/Materials/M_Trunk")

fixed = 0
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    lb = a.get_actor_label()
    if lb.startswith("KenneyPalm"):
        a.set_actor_scale3d(unreal.Vector(4.0, 4.0, 4.0))
        fixed += 1
        smc = a.static_mesh_component
        n = smc.get_num_materials()
        log("{} 材质槽数 {}".format(lb, n))
        for i in range(n):
            mi = smc.get_material(i)
            log("   槽{}: {}".format(i, mi.get_name() if mi else "None"))
    elif lb.startswith("Rock"):
        a.set_actor_scale3d(unreal.Vector(4.0, 4.0, 4.0))
    elif lb == "KenneyBench":
        a.set_actor_scale3d(unreal.Vector(3.6, 3.6, 3.6))

log("已放大 {} 棵椰子树".format(fixed))
log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))

for name, loc, pitch, yaw, fov in [("kenney_c", (700.0, 4600.0, 220.0), -8.0, -105.0, 70.0)]:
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
open(OUT + "\\p13_done.txt", "w").write("ok")
log("完成")
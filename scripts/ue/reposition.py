import unreal
log = lambda m: unreal.log("[POS] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

targets = {
    "KenneyPalm0": (1150, 4100),
    "KenneyPalm1": (-1250, 3950),
    "KenneyPalm2": (700, 5100),
    "Rock0": (1900, 900),
    "Rock1": (-1800, 1100),
    "Rock2": (2600, 2500),
}
moved = 0
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    lb = a.get_actor_label()
    if lb in targets:
        x, y = targets[lb]
        a.set_actor_location(unreal.Vector(x, y, 0), False, False)
        moved += 1
log("移动了 {} 个物体".format(moved))
log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))

for name, loc, pitch, yaw, fov in [
    ("final_play", (250.0, 5000.0, 210.0), -7.0, -90.0, 72.0),
    ("final_wide", (0.0, 6200.0, 380.0), -12.0, -90.0, 68.0),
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
open(OUT + "\\pos_done.txt", "w").write("ok")
log("完成")
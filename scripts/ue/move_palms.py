import unreal
log = lambda m: unreal.log("[PALM] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

# 每棵树：树干 + 8 片叶子，整体平移到新位置
import math
targets = [(900, 2700), (-900, 2600), (1400, 3400)]
groups = {}
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    lb = a.get_actor_label()
    if lb.startswith("Palm"):
        idx = int(lb[4])
        groups.setdefault(idx, []).append(a)

for idx, actors in groups.items():
    if idx >= len(targets):
        continue
    tx, ty = targets[idx]
    # 用该组第一个（树干）当前 x,y 作为基准
    base = actors[0].get_actor_location()
    dx, dy = tx - base.x, ty - base.y
    for a in actors:
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x + dx, loc.y + dy, loc.z), False, False)
    log("Palm{} 移动到 ({}, {})，含 {} 个部件".format(idx, tx, ty, len(actors)))

log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("palm_play", (250.0, 4900.0, 200.0), -6.0, -90.0, 78.0),
    ("palm_wide", (250.0, 4900.0, 260.0), -10.0, -90.0, 85.0),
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
open(OUT + "\\palm_done.txt", "w").write("ok")
log("完成")
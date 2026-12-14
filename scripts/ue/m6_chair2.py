# -*- coding: utf-8 -*-
"""M6：Beach chair 导入的是 SkeletalMesh（带骨架 + 3 段动画）
用 SkeletalMeshActor 摆出来看看
"""

import unreal

log = lambda m: unreal.log("[CHAIR2] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p41_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

asset = unreal.load_asset("/Game/Environment/Props/beach_chair")
log("类: {}".format(asset.get_class().get_name() if asset else None))

# 清掉上轮预览
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if a.get_actor_label() in ("ChairPreview", "ChairPreview2"):
        a.destroy_actor()

if asset and isinstance(asset, unreal.SkeletalMesh):
    try:
        b = asset.get_bounds()
        log("包围盒 origin={} extent={} radius={}".format(b.origin, b.box_extent, b.sphere_radius))
    except Exception as e:
        log("取包围盒失败: {}".format(e))

    a = actor_sub.spawn_actor_from_class(
        unreal.SkeletalMeshActor, unreal.Vector(1600.0, 1800.0, 0.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label("ChairPreview2")
    smc = a.skeletal_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    smc.set_skeletal_mesh_asset(asset)
    a.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
    log("已放置 ChairPreview2，scale=1")
else:
    log("!! 不是 SkeletalMesh，实际类={}".format(asset.get_class().get_name() if asset else "None"))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("c2_chair", (1600.0, 1100.0, 150.0), -12.0, 90.0, 60.0),
]:
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
    rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
    cap = actor_sub.spawn_actor_from_class(
        unreal.SceneCapture2D, unreal.Vector(*loc),
        unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    comp.set_editor_property("texture_target", rt)
    comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    comp.set_editor_property("fov_angle", fov)
    comp.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, OUT, name + ".png")
    cap.destroy_actor()
    log("截图 {}".format(name))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

# -*- coding: utf-8 -*-
"""M6：把 Fab 的 Beach chair 摆到躺椅位置（替换前几轮用方块拼的躺椅）

导入结果是 SkeletalMesh，而且单位是「米当厘米」——包围盒大 100 倍（2.3km）。
所以要按包围盒算出正确缩放，并把「包围盒中心」对齐到目标点。
"""

import unreal

log = lambda m: unreal.log("[CHAIR3] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p42_done.txt"

TARGET = unreal.Vector(300.0, 3200.0, 0.0)   # 躺椅原来的位置
TARGET_YAW = 0.0
TARGET_LEN = 195.0                            # 想让它最长边大约是 195cm

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
acts = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())

asset = unreal.load_asset("/Game/Environment/Props/beach_chair")
b = asset.get_bounds()
ext = b.box_extent
org = b.origin

longest = max(ext.x, ext.y, ext.z) * 2.0
scale = TARGET_LEN / longest
log("包围盒 extent=({:.0f},{:.0f},{:.0f}) -> 缩放 {:.5f}".format(ext.x, ext.y, ext.z, scale))

# 清掉预览 + 旧的方块躺椅
removed = []
for a in acts():
    lb = a.get_actor_label()
    if lb in ("ChairPreview", "ChairPreview2") or lb.startswith("Deck"):
        a.destroy_actor()
        removed.append(lb)
log("删除旧躺椅部件: {}".format(removed))

# 让包围盒中心落在 target 上；Z 方向让底边贴地
scaled_org = org * scale
bottom_z = scaled_org.z - ext.z * scale
center_world = unreal.Vector(TARGET.x, TARGET.y, -bottom_z)
loc = center_world - scaled_org

chair = actor_sub.spawn_actor_from_class(
    unreal.SkeletalMeshActor, loc,
    unreal.Rotator(roll=0.0, pitch=0.0, yaw=TARGET_YAW))
chair.set_actor_label("BeachChair")
smc = chair.skeletal_mesh_component
smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
smc.set_skeletal_mesh_asset(asset)
chair.set_actor_scale3d(unreal.Vector(scale, scale, scale))
log("BeachChair 放置于 {}，缩放 {}".format(loc, round(scale, 5)))

# 把交互区域挪到新躺椅上
for a in acts():
    if isinstance(a, unreal.DreamInteractableZone):
        a.set_actor_location(unreal.Vector(TARGET.x, TARGET.y, 0.0), False, False)
        a.set_editor_property("lie_location",
                              unreal.Vector(TARGET.x, TARGET.y, bottom_z + 32.0))
        a.set_editor_property("lie_yaw", 90.0)
        log("Zone_Lounger 落点 -> {}".format(a.get_editor_property("lie_location")))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("c3_lounger", (300.0, 2500.0, 260.0), -18.0, 90.0, 75.0),
    ("c3_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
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

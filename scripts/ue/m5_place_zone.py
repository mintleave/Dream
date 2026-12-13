# -*- coding: utf-8 -*-
"""M5：在躺椅旁放一个可交互区域（ADreamInteractableZone）

躺椅（Deck_Cushion）中心 (300, 3200, 58)，尺寸 66 x 188 x 6cm，长轴沿 Y。
角色躺下时身体沿 Actor 的 +X 铺开，所以 LieYaw = 90 让身体沿世界 Y。
"""

import unreal

log = lambda m: unreal.log("[M5] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p22_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

ZONE_CLASS = unreal.load_class(None, "/Script/DreamBeach.DreamInteractableZone")
log("区域类: {}".format(ZONE_CLASS))
if ZONE_CLASS is None:
    raise RuntimeError("找不到 ADreamInteractableZone，C++ 没编译进去？")

# 先清掉旧的
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if isinstance(a, unreal.DreamInteractableZone):
        a.destroy_actor()
        log("删除旧区域 {}".format(a.get_actor_label()))

zone = actor_sub.spawn_actor_from_class(
    ZONE_CLASS, unreal.Vector(300.0, 3200.0, 0.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
zone.set_actor_label("Zone_Lounger")
zone.set_editor_property("prompt", unreal.Text("躺下"))
zone.set_editor_property("radius", 300.0)
zone.set_editor_property("lie_location", unreal.Vector(300.0, 3200.0, 75.0))
zone.set_editor_property("lie_yaw", 90.0)
zone.set_editor_property("lie_mesh_pitch", -90.0)
log("躺椅区域已放置: {} 半径 {}".format(zone.get_actor_label(), zone.get_editor_property("radius")))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

# 从躺椅侧上方看一眼，确认躺椅位置对不对
for name, loc, pitch, yaw, fov in [
    ("m5_lounger", (300.0, 2500.0, 260.0), -20.0, 90.0, 75.0),
    ("m5_lounger2", (900.0, 3200.0, 220.0), -25.0, 180.0, 75.0),
]:
    try:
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
    except Exception as e:
        log("截图失败: {}".format(e))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

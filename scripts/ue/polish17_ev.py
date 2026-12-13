# -*- coding: utf-8 -*-
"""M4.5 第十轮：上一步 -0.9 过头了（画面变成傍晚）。
UE 的 auto_exposure_bias 默认是 1.0，不是 0；-0.9 相当于 -1.9 档。
按「运行时比编辑器亮约 0.4 档」的实测差距，取 0.7。
"""

import unreal

log = lambda m: unreal.log("[EV2] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p21_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())

for a in actors():
    if a.get_class().get_name() != "PostProcessVolume":
        continue
    s = a.get_editor_property("settings")
    s.set_editor_property("override_auto_exposure_bias", True)
    s.set_editor_property("auto_exposure_bias", 0.7)
    s.set_editor_property("override_auto_exposure_min_brightness", True)
    s.set_editor_property("auto_exposure_min_brightness", 0.0)
    s.set_editor_property("override_auto_exposure_max_brightness", True)
    s.set_editor_property("auto_exposure_max_brightness", 0.0)
    a.set_editor_property("settings", s)
    log("auto_exposure_bias = {}".format(s.get_editor_property("auto_exposure_bias")))
    break

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("y_play", (250.0, 4900.0, 200.0), -8.0, -90.0, 78.0),
    ("y_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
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
        log("截图失败 {}: {}".format(name, e))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

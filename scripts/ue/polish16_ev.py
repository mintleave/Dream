# -*- coding: utf-8 -*-
"""M4.5 第九轮：UE5 的曝光补偿属性叫 auto_exposure_bias（不是 exposure_compensation）
先列出 PostProcessSettings 里所有曝光相关字段，再按实际名字设置。
"""

import unreal

log = lambda m: unreal.log("[EV] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p20_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())

for a in actors():
    if a.get_class().get_name() != "PostProcessVolume":
        continue
    s = a.get_editor_property("settings")
    names = [n for n in dir(s) if "exposure" in n.lower()]
    log("可用曝光字段: {}".format(names))
    for n in names:
        try:
            log("  {} = {}".format(n, s.get_editor_property(n)))
        except Exception as e:
            log("  {} 读失败 ({})".format(n, e))

    # 优先 auto_exposure_bias
    applied = []
    for cand, val in [("auto_exposure_bias", -0.9), ("exposure_compensation", -0.9)]:
        if hasattr(s, cand):
            try:
                setattr(s, "override_" + cand, True)
            except Exception:
                pass
            try:
                s.set_editor_property(cand, val)
                applied.append("{}={}".format(cand, val))
            except Exception as e:
                log("  {} 设置失败: {}".format(cand, e))
    for k, v in [("override_auto_exposure_min_brightness", True),
                 ("auto_exposure_min_brightness", 0.0),
                 ("override_auto_exposure_max_brightness", True),
                 ("auto_exposure_max_brightness", 0.0)]:
        try:
            s.set_editor_property(k, v)
        except Exception as e:
            log("  {} 失败: {}".format(k, e))
    a.set_editor_property("settings", s)
    log("已应用: {}".format(applied))
    # 回读
    for n in names:
        try:
            log("  回读 {} = {}".format(n, s.get_editor_property(n)))
        except Exception:
            pass
    break

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("x_play", (250.0, 4900.0, 200.0), -8.0, -90.0, 78.0),
    ("x_umb", (900.0, 4200.0, 190.0), -10.0, -135.0, 80.0),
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

# -*- coding: utf-8 -*-
"""
修复 L_Beach 的光照方向（Rotator 参数顺序踩坑），并尝试用 SceneCapture 截图自检
"""

import unreal

def log(m): unreal.log("[FIX5] {}".format(m))

MAP = "/Game/Maps/L_Beach"
SHOT = "D:/Project/Dream/_downloads/beach_shot.png"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

log("===== 修正光照与道具朝向 =====")
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    label = a.get_actor_label()
    cn = a.get_class().get_name()

    if cn == "DirectionalLight":
        # 用关键字参数，杜绝顺序错误：pitch 为负 = 从斜上方往下照
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-45.0, yaw=30.0), False)
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        c.set_editor_property("intensity", 10.0)
        log("太阳方向修正: {}".format(a.get_actor_rotation()))

    elif cn == "PostProcessVolume":
        s = a.get_editor_property("settings")
        for k, v in [("override_auto_exposure_min_brightness", True),
                     ("auto_exposure_min_brightness", 0.0),
                     ("override_auto_exposure_max_brightness", True),
                     ("auto_exposure_max_brightness", 0.0),
                     ("override_bloom_intensity", True),
                     ("bloom_intensity", 0.5),
                     ("override_vignette_intensity", True),
                     ("vignette_intensity", 0.25)]:
            try:
                s.set_editor_property(k, v)
            except Exception:
                pass
        a.set_editor_property("settings", s)
        log("后处理曝光锁定 EV100=0（与模板一致）")

    elif label == "Chair_Back":
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-35.0, yaw=0.0), False)
        log("椅背角度修正")

    elif cn == "StaticMeshActor" and "_Leaf" in label:
        # 叶子：roll=0, pitch=25（向外斜）, yaw 按序号分布
        idx = int(label.split("Leaf")[-1])
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=25.0, yaw=idx * 60.0), False)
        log("叶片朝向修正: {}".format(label))

saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
log("保存: {}".format(saved))

# ---------------------------------------------------------------- 截图自检
log("===== 尝试截图 =====")
try:
    world = unreal.EditorLevelLibrary.get_editor_world()
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1280, 720)
    log("渲染目标: {}".format(rt))

    cam_loc = unreal.Vector(0.0, 5200.0, 180.0)
    cam_rot = unreal.Rotator(roll=0.0, pitch=-5.0, yaw=-90.0)

    cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, cam_loc, cam_rot)
    cap_comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    cap_comp.set_editor_property("texture_target", rt)
    cap_comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    cap_comp.set_editor_property("fov_angle", 75.0)
    cap_comp.capture_scene()
    log("已捕获场景")

    ok = unreal.RenderingLibrary.export_render_target(world, rt, SHOT.replace("/", "\\"))
    log("导出结果: {}".format(ok))
    cap.destroy_actor()
except Exception as e:
    log("截图失败: {}".format(e))

log("完成")

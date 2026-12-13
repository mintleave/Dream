# -*- coding: utf-8 -*-
"""从几个机位渲染 L_Beach 截图，便于自动验收画面"""

import unreal

def log(m): unreal.log("[SHOT] {}".format(m))

MAP = "/Game/Maps/L_Beach"
OUT_DIR = "D:\\Project\\Dream\\_downloads"

VIEWS = [
    # 名称, 位置, 旋转(roll,pitch,yaw), FOV
    ("beach_main", (0.0, 5200.0, 200.0), (-5.0, -90.0), 75.0),
    ("beach_wide", (0.0, 7500.0, 420.0), (-12.0, -90.0), 60.0),
    ("beach_sea",  (0.0, 1200.0, 220.0), (-5.0, -90.0), 80.0),
]

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

for name, loc, (pitch, yaw), fov in VIEWS:
    try:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        try:
            rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        except Exception as e:
            log("设置 RGBA8 失败: {}".format(e))
        cam_rot = unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw)
        cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc), cam_rot)
        comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        comp.set_editor_property("fov_angle", fov)
        comp.capture_scene()
        ok = unreal.RenderingLibrary.export_render_target(world, rt, OUT_DIR, name + ".png")
        log("{} -> {}".format(name, ok))
        cap.destroy_actor()
    except Exception as e:
        log("{} 失败: {}".format(name, e))

log("完成")

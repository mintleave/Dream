# -*- coding: utf-8 -*-
"""M4.5 第三轮：海沫改成扁平椭球「白沫团」，替掉像白色胶带的长条"""

import math
import unreal

log = lambda m: unreal.log("[FOAM] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p14_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())

m_foam = unreal.load_asset("{}/M_Foam".format(MAT))
try:
    gone = 0
    for a in actors():
        lb = a.get_actor_label()
        if lb == "FoamLine" or lb.startswith("Foam"):
            a.destroy_actor()
            gone += 1
    log("清掉旧海沫 {}".format(gone))

    mesh = unreal.load_asset("/Engine/BasicShapes/Sphere")
    n = 0
    x = -28000.0
    i = 0
    while x <= 28000.0:
        i += 1
        # 岸线本身是 y=0，沫线在 y≈-3m 附近摆动
        base = -300.0 + 260.0 * math.sin(x * 0.0009) + 130.0 * math.sin(x * 0.0031)
        for k in range(2):
            jx = x + 700.0 * k + 300.0 * math.sin(i * 2.1 + k)
            jy = base + 180.0 * math.sin(i * 1.7 + k * 2.0)
            w = 1.4 + 0.9 * abs(math.sin(i * 0.9 + k * 1.3))
            d = 0.9 + 0.5 * abs(math.sin(i * 1.4 + k))
            a = actor_sub.spawn_actor_from_class(
                unreal.StaticMeshActor, unreal.Vector(jx, jy, -26.0),
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=i * 37.0))
            a.set_actor_label("FoamP_{}".format(n))
            smc = a.static_mesh_component
            smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
            smc.set_static_mesh(mesh)
            a.set_actor_scale3d(unreal.Vector(w, d, 0.07))
            smc.set_material(0, m_foam)
            n += 1
        x += 1400.0
    log("海沫团 {} 个".format(n))
except Exception as e:
    log("海沫失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("f_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
    ("f_shore", (250.0, 700.0, 130.0), -12.0, -90.0, 80.0),
]
for name, loc, pitch, yaw, fov in VIEWS:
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

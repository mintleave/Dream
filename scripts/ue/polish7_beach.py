# -*- coding: utf-8 -*-
"""M4 第九轮：躺椅简化为平躺式（去掉悬浮靠背），补一张干净场景图"""

import unreal

log = lambda m: unreal.log("[P11] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p11_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())

m_wood = unreal.load_asset("{}/M_Wood".format(MAT))
m_fabric = unreal.load_asset("{}/M_Fabric".format(MAT))


def spawn(name, shape, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None):
    mesh = unreal.load_asset("/Engine/BasicShapes/{}".format(shape))
    if not mesh:
        return None
    a = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(*loc),
        unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label(name)
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(*scale))
    if mat:
        smc.set_material(0, mat)
    return a


# 简化躺椅：木质框架 + 白色垫子，全部平放
try:
    for a in all_actors():
        lb = a.get_actor_label()
        if lb.startswith("Lounger") or lb.startswith("Deck"):
            a.destroy_actor()

    # 四条腿
    for i, (dx, dy) in enumerate([(-30, -80), (-30, 80), (30, -80), (30, 80)]):
        spawn("Deck_Leg{}".format(i), "Cube", (300 + dx, 3200 + dy, 24), (0, 0, 0), (0.06, 0.06, 0.48), m_wood)
    # 框架（比垫子略大）
    spawn("Deck_Frame", "Cube", (300, 3200, 50), (0, 0, 0), (0.72, 1.95, 0.05), m_wood)
    # 白色垫子
    spawn("Deck_Cushion", "Cube", (300, 3200, 58), (0, 0, 0), (0.66, 1.88, 0.06), m_fabric)
    log("躺椅简化为平躺式")
except Exception as e:
    log("躺椅失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("scene_a", (700.0, 4600.0, 220.0), -8.0, -105.0, 70.0),
    ("scene_b", (-300.0, 4300.0, 190.0), -6.0, -75.0, 72.0),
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

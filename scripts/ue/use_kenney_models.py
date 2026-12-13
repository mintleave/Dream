# -*- coding: utf-8 -*-
"""用 Kenney 模型替换原始几何体椰子树，并加入岩石与长椅"""

import unreal

log = lambda m: unreal.log("[P12] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MESH = "/Game/Environment/Meshes"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p12_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())


def spawn_from_mesh(name, mesh_path, loc, rot=(0, 0, 0), scale=(1, 1, 1)):
    mesh = unreal.load_asset(mesh_path)
    if not mesh:
        log("缺模型 {}".format(mesh_path)); return None
    a = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(*loc),
        unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label(name)
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(*scale))
    return a


# 清理旧椰子与岩石
try:
    for a in all_actors():
        lb = a.get_actor_label()
        if lb.startswith("Palm") or lb.startswith("Kenney") or lb.startswith("Rock"):
            a.destroy_actor()
    log("旧模型已清理")
except Exception as e:
    log("清理失败: {}".format(e))

# 打印模型尺寸，判断缩放
for n in ["tree_palmDetailedTall", "tree_palmBend", "rock_largeA", "benchCushionLow"]:
    m = unreal.load_asset("{}/{}".format(MESH, n))
    if m:
        try:
            b = m.get_bounds()
            log("{}: 包围盒 X{:.0f} Y{:.0f} Z{:.0f} cm".format(
                n, b.box_extent.x * 2, b.box_extent.y * 2, b.box_extent.z * 2))
        except Exception as e:
            log("{} 尺寸读取失败: {}".format(n, e))

# 种椰子树（先按 1.0 缩放，看包围盒再调）
palms = [
    ("KenneyPalm0", "tree_palmDetailedTall", (900, 3900), 0, 1.0),
    ("KenneyPalm1", "tree_palmBend", (-900, 4100), 35, 1.0),
    ("KenneyPalm2", "tree_palm", (1600, 5600), -20, 1.0),
]
try:
    for name, mesh, (px, py), yaw, s in palms:
        spawn_from_mesh(name, "{}/{}".format(MESH, mesh), (px, py, 0), (0, 0, yaw), (s, s, s))
    log("3 棵椰子树已放置")
except Exception as e:
    log("椰子树失败: {}".format(e))

# 岩石
try:
    for i, (px, py, s) in enumerate([(2400, 300, 1.0), (-2600, 500, 1.4), (3200, 1800, 0.8)]):
        spawn_from_mesh("Rock{}".format(i), "{}/rock_largeA".format(MESH), (px, py, 0), (0, i * 40, 0), (s, s, s))
    log("3 块岩石已放置")
except Exception as e:
    log("岩石失败: {}".format(e))

# 长椅（第二把伞下）
try:
    spawn_from_mesh("KenneyBench", "{}/benchCushionLow".format(MESH), (-1100, 3400, 0), (0, 0, -90), (1.0, 1.0, 1.0))
    log("长椅已放置")
except Exception as e:
    log("长椅失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("kenney_a", (700.0, 4600.0, 220.0), -8.0, -105.0, 70.0),
    ("kenney_b", (-800.0, 4800.0, 200.0), -6.0, -60.0, 72.0),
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

# -*- coding: utf-8 -*-
"""M4 第七轮（回退+收敛）：恢复已验证的沙地材质，海面改平色青蓝"""

import unreal

log = lambda m: unreal.log("[P9] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p9_done.txt"

MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())


def C3(m, rgb, x, y):
    e = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return e


def CF(m, v, x, y):
    e = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v)
    return e


def flat_mat(name, rgb, rough, spec):
    path = "{}/{}".format(MAT, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    m = AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.connect_material_property(C3(m, rgb, -400, 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(CF(m, rough, -400, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(CF(m, spec, -400, 300), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("材质: {}".format(name))
    return m


# 回退到已验证的沙地材质
m_sand = unreal.load_asset("{}/M_Sand_Final".format(MAT))
if not m_sand:
    log("!! M_Sand_Final 丢了，重建一个")
    m_sand = flat_mat("M_Sand_Final", (0.87, 0.79, 0.62), 0.95, 0.12)

# 海面：平色青蓝（最保险，没有节点依赖）
m_sea = flat_mat("M_Sea_Flat", (0.10, 0.50, 0.62), 0.35, 0.3)

for a in all_actors():
    lb = a.get_actor_label()
    if lb == "Ground_Sand" and m_sand:
        a.static_mesh_component.set_material(0, m_sand)
        log("沙地 -> M_Sand_Final")
    elif lb == "Sea" and m_sea:
        a.static_mesh_component.set_material(0, m_sea)
        log("海面 -> M_Sea_Flat")

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("beach_main", (250.0, 4720.0, 200.0), -7.0, -90.0, 75.0),
    ("beach_life", (300.0, 2900.0, 165.0), -5.0, -90.0, 85.0),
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

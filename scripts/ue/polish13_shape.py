# -*- coding: utf-8 -*-
"""M4.5 第六轮：
- 伞面从深棕改成奶白帆布（当前像干草帽）
- 棕榈叶提亮 + 压扁拉宽（当前像绿蘑菇）
- SkyLight 提一点，柔化死黑阴影
"""

import unreal

log = lambda m: unreal.log("[SHAPE] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p17_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def flat_mat(name, rgb, rough, spec, two_sided=False):
    path = "{}/{}".format(MAT, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        m = unreal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("two_sided", two_sided)
    e = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    e.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    mel.connect_material_property(e, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for cls, v, prop, y in [(unreal.MaterialExpressionConstant, rough, unreal.MaterialProperty.MP_ROUGHNESS, 200),
                            (unreal.MaterialExpressionConstant, spec, unreal.MaterialProperty.MP_SPECULAR, 300)]:
        c = mel.create_material_expression(m, cls, -400, y)
        c.set_editor_property("r", float(v))
        mel.connect_material_property(c, "", prop)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    return m


m_umb = flat_mat("M_Umbrella", (0.90, 0.88, 0.82), 0.75, 0.25)
m_leaf = flat_mat("M_Leaf_Bright", (0.13, 0.38, 0.08), 0.65, 0.25)

try:
    n_umb = n_leaf = 0
    for a in actors():
        lb = a.get_actor_label()
        if lb.endswith("_Canopy"):
            a.static_mesh_component.set_material(0, m_umb)
            n_umb += 1
        elif "_Leaf" in lb and lb.startswith("Palm"):
            a.static_mesh_component.set_material(0, m_leaf)
            s = a.get_actor_scale3d()
            a.set_actor_scale3d(unreal.Vector(s.x * 1.25, s.y * 1.25, s.z * 0.45))
            n_leaf += 1
    log("伞面 {} 个 / 棕榈叶 {} 片".format(n_umb, n_leaf))
except Exception as e:
    log("重上色失败: {}".format(e))

try:
    for a in actors():
        c = a.get_component_by_class(unreal.SkyLightComponent)
        if c:
            log("SkyLight 原强度 {}".format(c.get_editor_property("intensity")))
            c.set_editor_property("intensity", 1.15)
            c.set_editor_property("real_time_capture", True)
            log("SkyLight -> 1.15")
except Exception as e:
    log("SkyLight 失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("u_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
    ("u_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
    ("u_umb", (900.0, 4200.0, 190.0), -12.0, -140.0, 80.0),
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

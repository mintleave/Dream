# -*- coding: utf-8 -*-
"""M4.5 第七轮（依据用户 Play 截图校准）：
- 运行时光照比 SceneCapture 亮很多，海面接近纯白 -> 基色压回去、粗糙度提高、高光降低
- 水面浮现两个白色椭圆 = 海沫椭球，删掉
"""

import unreal

log = lambda m: unreal.log("[SEA3] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p18_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())
mel = unreal.MaterialEditingLibrary


def expr(m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None:
        raise RuntimeError("建节点失败: {}".format(cls))
    return e


def const(m, v, x, y):
    e = expr(m, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", float(v))
    return e


def vec3(m, r, g, b, x, y):
    e = expr(m, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(r, g, b, 1.0))
    return e


def link(a, a_out, b, b_in):
    if not mel.connect_material_expressions(a, a_out, b, b_in):
        raise RuntimeError("连线失败 {} -> {}".format(a.get_name(), b_in))


try:
    m = unreal.load_asset("{}/M_Sea_Gradient".format(MAT))
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", False)

    wp = expr(m, unreal.MaterialExpressionWorldPosition, -1800, 0)
    axis = vec3(m, 0.0, -1.0, 0.0, -1800, 160)
    dot = expr(m, unreal.MaterialExpressionDotProduct, -1550, 0)
    link(wp, "", dot, "A")
    link(axis, "", dot, "B")

    div = expr(m, unreal.MaterialExpressionDivide, -1350, 0)
    link(dot, "", div, "A")
    link(const(m, 60000.0, -1550, 240), "", div, "B")
    add = expr(m, unreal.MaterialExpressionAdd, -1150, 0)
    link(div, "", add, "A")
    link(const(m, 1.0, -1350, 240), "", add, "B")
    inv = expr(m, unreal.MaterialExpressionDivide, -950, 0)
    link(const(m, 1.0, -1150, 240), "", inv, "A")
    link(add, "", inv, "B")
    om = expr(m, unreal.MaterialExpressionSubtract, -750, 0)
    link(const(m, 1.0, -950, 240), "", om, "A")
    link(inv, "", om, "B")

    near = vec3(m, 0.10, 0.50, 0.62, -950, 380)   # 回到「中等青」，不再发白
    far = vec3(m, 0.015, 0.14, 0.36, -950, 540)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 200)
    link(near, "", lerp, "A")
    link(far, "", lerp, "B")
    link(om, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.35, -450, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.25, -450, 520), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("海面压暗：基色 (0.10,0.50,0.62)，粗糙度 0.35，高光 0.25")
except Exception as e:
    log("海面失败: {}".format(e))

try:
    gone = 0
    for a in actors():
        lb = a.get_actor_label()
        if lb.startswith("Foam") or lb == "FoamLine":
            a.destroy_actor()
            gone += 1
    log("删除海沫 {} 个".format(gone))
except Exception as e:
    log("删海沫失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("v_play", (250.0, 4900.0, 200.0), -8.0, -90.0, 78.0),
    ("v_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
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

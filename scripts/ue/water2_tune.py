# -*- coding: utf-8 -*-
"""M6：海面第二轮
- 底色偏暗、远处太黑 -> 提亮，远处往天空的淡紫靠（掠射角反射天空）
- 用 Fresnel 让「看远 = 亮（反射天），看近 = 深（看进水里）」更自然
- 粗糙度 0.10 -> 0.13，高光带铺开一点
"""

import traceback
import unreal

log = lambda m: unreal.log("[WATER2] {}".format(m))
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p49_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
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

    wp = expr(m, unreal.MaterialExpressionWorldPosition, -2400, 0)

    # --- 离岸距离渐变 ---
    axis = vec3(m, 0.0, -1.0, 0.0, -2400, 160)
    dot = expr(m, unreal.MaterialExpressionDotProduct, -2150, 0)
    link(wp, "", dot, "A")
    link(axis, "", dot, "B")
    div = expr(m, unreal.MaterialExpressionDivide, -1950, 0)
    link(dot, "", div, "A")
    link(const(m, 60000.0, -2150, 240), "", div, "B")
    add = expr(m, unreal.MaterialExpressionAdd, -1750, 0)
    link(div, "", add, "A")
    link(const(m, 1.0, -1950, 240), "", add, "B")
    inv = expr(m, unreal.MaterialExpressionDivide, -1550, 0)
    link(const(m, 1.0, -1750, 240), "", inv, "A")
    link(add, "", inv, "B")
    om = expr(m, unreal.MaterialExpressionSubtract, -1350, 0)
    link(const(m, 1.0, -1550, 240), "", om, "A")
    link(inv, "", om, "B")

    near = vec3(m, 0.10, 0.24, 0.34, -1350, 380)
    far = vec3(m, 0.05, 0.11, 0.22, -1350, 540)
    grad = expr(m, unreal.MaterialExpressionLinearInterpolate, -950, 200)
    link(near, "", grad, "A")
    link(far, "", grad, "B")
    link(om, "", grad, "Alpha")

    # --- Fresnel：掠射角往天空淡紫靠 ---
    fres = expr(m, unreal.MaterialExpressionFresnel, -1350, 700)
    try:
        fres.set_editor_property("exponent", 3.0)
    except Exception as e:
        log("fresnel exponent: {}".format(e))
    sky = vec3(m, 0.34, 0.28, 0.42, -1350, 880)
    col = expr(m, unreal.MaterialExpressionLinearInterpolate, -650, 200)
    link(grad, "", col, "A")
    link(sky, "", col, "B")
    link(fres, "", col, "Alpha")
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # --- 法线 ---
    xaxis = vec3(m, 1.0, 0.0, 0.0, -2400, 1100)
    yaxis = vec3(m, 0.0, 1.0, 0.0, -2400, 1220)
    ux = expr(m, unreal.MaterialExpressionDotProduct, -2150, 1100)
    link(wp, "", ux, "A")
    link(xaxis, "", ux, "B")
    uy = expr(m, unreal.MaterialExpressionDotProduct, -2150, 1220)
    link(wp, "", uy, "A")
    link(yaxis, "", uy, "B")
    uxs = expr(m, unreal.MaterialExpressionDivide, -1950, 1100)
    link(ux, "", uxs, "A")
    link(const(m, 600.0, -2150, 1340), "", uxs, "B")
    uys = expr(m, unreal.MaterialExpressionDivide, -1950, 1220)
    link(uy, "", uys, "A")
    link(const(m, 600.0, -2150, 1440), "", uys, "B")
    uv = expr(m, unreal.MaterialExpressionAppendVector, -1750, 1160)
    link(uxs, "", uv, "A")
    link(uys, "", uv, "B")

    ts = expr(m, unreal.MaterialExpressionTextureSample, -1500, 1160)
    ts.set_editor_property("texture", unreal.load_asset(TEXDIR + "/T_WaterNormal"))
    link(uv, "", ts, "UVs")
    mel.connect_material_property(ts, "RGB", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.13, -650, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.95, -650, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("海面：底色提亮 + Fresnel 反射天光 + 法线")
except Exception:
    log(traceback.format_exc())

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

for name, loc, pitch, yaw, fov in [
    ("w3_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("w3_wide", (0.0, 7000.0, 600.0), -6.0, -90.0, 75.0),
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
    except Exception:
        log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

# -*- coding: utf-8 -*-
"""M6：水面第七轮（按运行时截图反馈）
"近看有很强的分割感，波纹和质感太假"

三个原因：
1) 10m 平铺 + 4 格 Perlin = 每个波纹 2.5m，近看是巨大的团块 -> 缩小到 3m 平铺
2) Fresnel 让每个法线起伏都在「深蓝」和「粉紫」之间跳 -> 斑块感。抬高指数，压暗反射色
3) 法线整体系数偏大 -> 和「平面」混合一半，保留一点高光
"""

import traceback
import unreal

log = lambda m: unreal.log("[WATER7] {}".format(m))
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p55_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
mel = unreal.MaterialEditingLibrary


def expr(m, cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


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

    wp = expr(m, unreal.MaterialExpressionWorldPosition, -2600, 0)

    axis = vec3(m, 0.0, -1.0, 0.0, -2600, 160)
    dot = expr(m, unreal.MaterialExpressionDotProduct, -2350, 0)
    link(wp, "", dot, "A")
    link(axis, "", dot, "B")
    div = expr(m, unreal.MaterialExpressionDivide, -2150, 0)
    link(dot, "", div, "A")
    link(const(m, 60000.0, -2350, 240), "", div, "B")
    add = expr(m, unreal.MaterialExpressionAdd, -1950, 0)
    link(div, "", add, "A")
    link(const(m, 1.0, -2150, 240), "", add, "B")
    inv = expr(m, unreal.MaterialExpressionDivide, -1750, 0)
    link(const(m, 1.0, -1950, 240), "", inv, "A")
    link(add, "", inv, "B")
    om = expr(m, unreal.MaterialExpressionSubtract, -1550, 0)
    link(const(m, 1.0, -1750, 240), "", om, "A")
    link(inv, "", om, "B")

    near = vec3(m, 0.09, 0.22, 0.32, -1550, 380)
    far = vec3(m, 0.04, 0.09, 0.20, -1550, 540)
    grad = expr(m, unreal.MaterialExpressionLinearInterpolate, -1150, 200)
    link(near, "", grad, "A")
    link(far, "", grad, "B")
    link(om, "", grad, "Alpha")

    # Fresnel：指数抬高 -> 只有很斜的视角才反射，近处不再斑驳
    fres = expr(m, unreal.MaterialExpressionFresnel, -1550, 700)
    try:
        fres.set_editor_property("exponent", 5.0)
    except Exception as e:
        log("fresnel: {}".format(e))
    sky = vec3(m, 0.26, 0.22, 0.32, -1550, 880)
    col = expr(m, unreal.MaterialExpressionLinearInterpolate, -800, 200)
    link(grad, "", col, "A")
    link(sky, "", col, "B")
    link(fres, "", col, "Alpha")
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # ---- 法线：3m 平铺 + 与平面混合 55% ----
    xaxis = vec3(m, 1.0, 0.0, 0.0, -2600, 1100)
    yaxis = vec3(m, 0.0, 1.0, 0.0, -2600, 1220)
    ux = expr(m, unreal.MaterialExpressionDotProduct, -2350, 1100)
    link(wp, "", ux, "A")
    link(xaxis, "", ux, "B")
    uy = expr(m, unreal.MaterialExpressionDotProduct, -2350, 1220)
    link(wp, "", uy, "A")
    link(yaxis, "", uy, "B")
    us = expr(m, unreal.MaterialExpressionDivide, -2100, 1100)
    link(ux, "", us, "A")
    link(const(m, 300.0, -2350, 1340), "", us, "B")
    vs = expr(m, unreal.MaterialExpressionDivide, -2100, 1220)
    link(uy, "", vs, "A")
    link(const(m, 300.0, -2350, 1440), "", vs, "B")

    t = expr(m, unreal.MaterialExpressionTime, -2600, 1600)
    mu = expr(m, unreal.MaterialExpressionMultiply, -1900, 1100)
    link(t, "", mu, "A")
    link(const(m, 0.030, -2100, 1340), "", mu, "B")
    mv = expr(m, unreal.MaterialExpressionMultiply, -1900, 1220)
    link(t, "", mv, "A")
    link(const(m, 0.012, -2100, 1440), "", mv, "B")
    au = expr(m, unreal.MaterialExpressionAdd, -1700, 1100)
    link(us, "", au, "A")
    link(mu, "", au, "B")
    av = expr(m, unreal.MaterialExpressionAdd, -1700, 1220)
    link(vs, "", av, "A")
    link(mv, "", av, "B")
    uv = expr(m, unreal.MaterialExpressionAppendVector, -1500, 1160)
    link(au, "", uv, "A")
    link(av, "", uv, "B")

    ts = expr(m, unreal.MaterialExpressionTextureSample, -1300, 1160)
    ts.set_editor_property("texture", unreal.load_asset(TEXDIR + "/T_WaterNormal"))
    link(uv, "", ts, "UVs")

    flat = vec3(m, 0.0, 0.0, 1.0, -1300, 1450)
    nb = expr(m, unreal.MaterialExpressionLinearInterpolate, -1000, 1250)
    link(ts, "RGB", nb, "A")
    link(flat, "", nb, "B")
    link(const(m, 0.55, -1250, 1550), "", nb, "Alpha")
    mel.connect_material_property(nb, "", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.10, -800, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.75, -800, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("海面：3m 平铺 / 法线与平面混合 55% / Fresnel 指数 5")
except Exception:
    log(traceback.format_exc())

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

for name, loc, pitch, yaw, fov in [
    ("w7_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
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

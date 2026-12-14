# -*- coding: utf-8 -*-
"""M6 第三轮：
1) 水面加时间流动（两层法线往不同方向滚）
2) 法线换成值噪声版（去掉鱼鳞感），并且双层混合
3) 沙地法线削弱（压成「平涂 + 一点点沙感」），去掉沙漠感
"""

import traceback
import unreal

log = lambda m: unreal.log("[WATER4] {}".format(m))
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
SRC = r"D:\Project\Dream\SourceArt\Environment\Generated\T_WaterNormal.png"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p51_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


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


# ---------------------------------------------------------------- 1. 重新导入法线贴图
try:
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", SRC)
    task.set_editor_property("destination_path", TEXDIR)
    task.set_editor_property("destination_name", "T_WaterNormal")
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)
    tools.import_asset_tasks([task])
    tex = unreal.load_asset(TEXDIR + "/T_WaterNormal")
    if tex:
        try:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb", False)
        except Exception as e:
            log("参数: {}".format(e))
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    log("法线贴图 v2 已导入")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 2. 海面材质（带流动）
try:
    m = unreal.load_asset("{}/M_Sea_Gradient".format(MAT))
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", False)

    wp = expr(m, unreal.MaterialExpressionWorldPosition, -2600, 0)

    # ---- 离岸距离渐变 ----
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

    near = vec3(m, 0.10, 0.24, 0.34, -1550, 380)
    far = vec3(m, 0.05, 0.11, 0.22, -1550, 540)
    grad = expr(m, unreal.MaterialExpressionLinearInterpolate, -1150, 200)
    link(near, "", grad, "A")
    link(far, "", grad, "B")
    link(om, "", grad, "Alpha")

    fres = expr(m, unreal.MaterialExpressionFresnel, -1550, 700)
    try:
        fres.set_editor_property("exponent", 3.0)
    except Exception as e:
        log("fresnel: {}".format(e))
    sky = vec3(m, 0.34, 0.28, 0.42, -1550, 880)
    col = expr(m, unreal.MaterialExpressionLinearInterpolate, -800, 200)
    link(grad, "", col, "A")
    link(sky, "", col, "B")
    link(fres, "", col, "Alpha")
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # ---- 世界坐标 XY -> 基础 UV ----
    xaxis = vec3(m, 1.0, 0.0, 0.0, -2600, 1100)
    yaxis = vec3(m, 0.0, 1.0, 0.0, -2600, 1220)
    ux = expr(m, unreal.MaterialExpressionDotProduct, -2350, 1100)
    link(wp, "", ux, "A")
    link(xaxis, "", ux, "B")
    uy = expr(m, unreal.MaterialExpressionDotProduct, -2350, 1220)
    link(wp, "", uy, "A")
    link(yaxis, "", uy, "B")

    t = expr(m, unreal.MaterialExpressionTime, -2600, 1400)

    def uv_layer(scalef, speed_u, speed_v, y_off):
        us = expr(m, unreal.MaterialExpressionDivide, -2100, 1100 + y_off)
        link(ux, "", us, "A")
        link(const(m, scalef, -2350, 1340 + y_off), "", us, "B")
        vs = expr(m, unreal.MaterialExpressionDivide, -2100, 1220 + y_off)
        link(uy, "", vs, "A")
        link(const(m, scalef, -2350, 1440 + y_off), "", vs, "B")
        mu = expr(m, unreal.MaterialExpressionMultiply, -1900, 1100 + y_off)
        link(t, "", mu, "A")
        link(const(m, speed_u, -2100, 1340 + y_off), "", mu, "B")
        mv = expr(m, unreal.MaterialExpressionMultiply, -1900, 1220 + y_off)
        link(t, "", mv, "A")
        link(const(m, speed_v, -2100, 1440 + y_off), "", mv, "B")
        au = expr(m, unreal.MaterialExpressionAdd, -1700, 1100 + y_off)
        link(us, "", au, "A")
        link(mu, "", au, "B")
        av = expr(m, unreal.MaterialExpressionAdd, -1700, 1220 + y_off)
        link(vs, "", av, "A")
        link(mv, "", av, "B")
        uv = expr(m, unreal.MaterialExpressionAppendVector, -1500, 1160 + y_off)
        link(au, "", uv, "A")
        link(av, "", uv, "B")
        ts = expr(m, unreal.MaterialExpressionTextureSample, -1300, 1160 + y_off)
        ts.set_editor_property("texture", unreal.load_asset(TEXDIR + "/T_WaterNormal"))
        link(uv, "", ts, "UVs")
        return ts

    ts1 = uv_layer(600.0, 0.018, 0.007, 0)
    ts2 = uv_layer(420.0, -0.011, 0.015, 600)
    blend = expr(m, unreal.MaterialExpressionLinearInterpolate, -950, 1200)
    link(ts1, "RGB", blend, "A")
    link(ts2, "RGB", blend, "B")
    link(const(m, 0.5, -1150, 1500), "", blend, "Alpha")
    mel.connect_material_property(blend, "", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.13, -800, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.95, -800, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("海面：两层法线随时间反向滚动")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 3. 沙地：削弱法线
try:
    t_color = t_norm = None
    for a in unreal.EditorAssetLibrary.list_assets(TEXDIR, recursive=False):
        p = a.split(".")[0]
        if "Color" in p and "Water" not in p:
            t_color = p
        if "Normal" in p and "Water" not in p:
            t_norm = p

    m = unreal.load_asset("{}/M_Sand_Final".format(MAT))
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", False)

    tex = expr(m, unreal.MaterialExpressionTextureSample, -800, 0)
    tex.set_editor_property("texture", unreal.load_asset(t_color))
    tc = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 120)
    tc.set_editor_property("u_tiling", 110.0)
    tc.set_editor_property("v_tiling", 110.0)
    link(tc, "", tex, "UVs")

    pale = vec3(m, 0.94, 0.87, 0.80, -800, 340)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -520, 60)
    link(tex, "RGB", lerp, "A")
    link(pale, "", lerp, "B")
    link(const(m, 0.82, -520, 260), "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)

    if t_norm:
        nm = expr(m, unreal.MaterialExpressionTextureSample, -800, 620)
        nm.set_editor_property("texture", unreal.load_asset(t_norm))
        tc2 = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 740)
        tc2.set_editor_property("u_tiling", 110.0)
        tc2.set_editor_property("v_tiling", 110.0)
        link(tc2, "", nm, "UVs")
        # 压平法线：只留 30% 强度
        flat = vec3(m, 0.0, 0.0, 1.0, -800, 900)
        flatblend = expr(m, unreal.MaterialExpressionLinearInterpolate, -500, 700)
        link(nm, "RGB", flatblend, "A")
        link(flat, "", flatblend, "B")
        link(const(m, 0.70, -700, 1000), "", flatblend, "Alpha")
        mel.connect_material_property(flatblend, "", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.93, -520, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.10, -520, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("沙地：法线压到 30%，颜色 (0.94,0.87,0.80)")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 4. 太阳稍微减橙
try:
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() == "DirectionalLight" and a.get_actor_label().startswith("Sun"):
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            c.set_editor_property("light_color", unreal.Color(r=255, g=222, b=196, a=255))
            c.set_editor_property("intensity", 4.1)
            log("太阳 -> (255,222,196)，4.1")
except Exception:
    log(traceback.format_exc())

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

for name, loc, pitch, yaw, fov in [
    ("w4_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("w4_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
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

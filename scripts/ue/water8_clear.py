# -*- coding: utf-8 -*-
"""M6：海面改成「清澈见底 + 一排排滚向岸边的浪」

- 海床：在 z=-60 放一层沙地平面，水变透明后能看见底
- 水面：blend_mode 改 Translucent，透明度随离岸距离从 0.2 -> 0.95
- 法线：v4（Perlin + 横向浪脊，每张 3 道浪，按 6m 平铺 = 浪距 2m）
- 滚动方向反过来：样本坐标 v 随时间减小 -> 花纹朝 +Y（岸边）移动
"""

import traceback
import unreal

log = lambda m: unreal.log("[WATER8] {}".format(m))
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
SRC = r"D:\Project\Dream\SourceArt\Environment\Generated\T_WaterNormal.png"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p56_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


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


# ---------------------------------------------------------------- 1. 贴图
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
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    log("法线 v4（带横向浪脊）已导入")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 2. 海床
try:
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Seabed":
            a.destroy_actor()
    mesh = unreal.load_asset("/Engine/BasicShapes/Plane")
    m_sand = unreal.load_asset("{}/M_Sand_Final".format(MAT))
    a = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(0.0, -20000.0, -60.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label("Seabed")
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(400.0, 400.0, 1.0))
    smc.set_material(0, m_sand)
    log("海床：400m 见方，z=-60")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 3. 水面材质（半透明）
try:
    m = unreal.load_asset("{}/M_Sea_Gradient".format(MAT))
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    log("blend_mode -> Translucent")

    wp = expr(m, unreal.MaterialExpressionWorldPosition, -2600, 0)

    axis = vec3(m, 0.0, -1.0, 0.0, -2600, 160)
    dot = expr(m, unreal.MaterialExpressionDotProduct, -2350, 0)
    link(wp, "", dot, "A")
    link(axis, "", dot, "B")

    # 远处的 alpha（用 6万 的慢衰减：决定颜色深浅）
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

    # 近处透明度（用 1.5万=150m 的短衰减：决定能不能看见沙底）
    div2 = expr(m, unreal.MaterialExpressionDivide, -2150, 700)
    link(dot, "", div2, "A")
    link(const(m, 15000.0, -2350, 940), "", div2, "B")
    add2 = expr(m, unreal.MaterialExpressionAdd, -1950, 700)
    link(div2, "", add2, "A")
    link(const(m, 1.0, -2150, 940), "", add2, "B")
    inv2 = expr(m, unreal.MaterialExpressionDivide, -1750, 700)
    link(const(m, 1.0, -1950, 940), "", inv2, "A")
    link(add2, "", inv2, "B")
    om2 = expr(m, unreal.MaterialExpressionSubtract, -1550, 700)
    link(const(m, 1.0, -1750, 940), "", om2, "A")
    link(inv2, "", om2, "B")

    near = vec3(m, 0.06, 0.34, 0.42, -1550, 380)
    far = vec3(m, 0.02, 0.10, 0.24, -1550, 540)
    grad = expr(m, unreal.MaterialExpressionLinearInterpolate, -1150, 200)
    link(near, "", grad, "A")
    link(far, "", grad, "B")
    link(om, "", grad, "Alpha")
    mel.connect_material_property(grad, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # 不透明度：近 0.18 -> 远 0.95
    op = expr(m, unreal.MaterialExpressionLinearInterpolate, -1150, 700)
    link(const(m, 0.18, -1550, 900), "", op, "A")
    link(const(m, 0.95, -1550, 1000), "", op, "B")
    link(om2, "", op, "Alpha")
    mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)

    # ---- 法线：6m 平铺，浪往岸边滚 ----
    xaxis = vec3(m, 1.0, 0.0, 0.0, -2600, 1300)
    yaxis = vec3(m, 0.0, 1.0, 0.0, -2600, 1420)
    ux = expr(m, unreal.MaterialExpressionDotProduct, -2350, 1300)
    link(wp, "", ux, "A")
    link(xaxis, "", ux, "B")
    uy = expr(m, unreal.MaterialExpressionDotProduct, -2350, 1420)
    link(wp, "", uy, "A")
    link(yaxis, "", uy, "B")
    us = expr(m, unreal.MaterialExpressionDivide, -2100, 1300)
    link(ux, "", us, "A")
    link(const(m, 600.0, -2350, 1540), "", us, "B")
    vs = expr(m, unreal.MaterialExpressionDivide, -2100, 1420)
    link(uy, "", vs, "A")
    link(const(m, 600.0, -2350, 1640), "", vs, "B")

    t = expr(m, unreal.MaterialExpressionTime, -2600, 1800)
    mu = expr(m, unreal.MaterialExpressionMultiply, -1900, 1300)
    link(t, "", mu, "A")
    link(const(m, 0.015, -2100, 1540), "", mu, "B")
    mv = expr(m, unreal.MaterialExpressionMultiply, -1900, 1420)
    link(t, "", mv, "A")
    link(const(m, -0.10, -2100, 1640), "", mv, "B")
    au = expr(m, unreal.MaterialExpressionAdd, -1700, 1300)
    link(us, "", au, "A")
    link(mu, "", au, "B")
    av = expr(m, unreal.MaterialExpressionAdd, -1700, 1420)
    link(vs, "", av, "A")
    link(mv, "", av, "B")
    uv = expr(m, unreal.MaterialExpressionAppendVector, -1500, 1360)
    link(au, "", uv, "A")
    link(av, "", uv, "B")

    ts = expr(m, unreal.MaterialExpressionTextureSample, -1300, 1360)
    ts.set_editor_property("texture", unreal.load_asset(TEXDIR + "/T_WaterNormal"))
    link(uv, "", ts, "UVs")
    flat = vec3(m, 0.0, 0.0, 1.0, -1300, 1650)
    nb = expr(m, unreal.MaterialExpressionLinearInterpolate, -1000, 1450)
    link(ts, "RGB", nb, "A")
    link(flat, "", nb, "B")
    link(const(m, 0.35, -1250, 1750), "", nb, "Alpha")
    mel.connect_material_property(nb, "", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.08, -800, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.95, -800, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("水面：半透明 / 3 道浪 / 往岸边滚")
except Exception:
    log(traceback.format_exc())

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

for name, loc, pitch, yaw, fov in [
    ("w8_eye", (250.0, 900.0, 150.0), -8.0, -90.0, 85.0),
    ("w8_low", (250.0, -300.0, 40.0), -6.0, -90.0, 80.0),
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

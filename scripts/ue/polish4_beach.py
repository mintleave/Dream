# -*- coding: utf-8 -*-
"""M4 第六轮：湿沙改材质渐变、海面提亮、清理灰带"""

import unreal

log = lambda m: unreal.log("[P8] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p8_done.txt"

MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())


def N(mat, cls, x, y): return MEL.create_material_expression(mat, cls, x, y)
def C3(mat, rgb, x, y):
    e = N(mat, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0)); return e
def CF(mat, v, x, y):
    e = N(mat, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v); return e
def LK(s, o, d, p):
    try:
        MEL.connect_material_expressions(s, o, d, p); return True
    except Exception as e:
        log("连线失败 {}: {}".format(p, e)); return False
def new_mat(name):
    path = "{}/{}".format(MAT, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    return AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
def finish(m, rough, spec):
    MEL.connect_material_property(CF(m, rough, -300, 500), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(CF(m, spec, -300, 600), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)


def mask_y(mat, x, y):
    wp = N(mat, unreal.MaterialExpressionWorldPosition, x - 300, y)
    mk = N(mat, unreal.MaterialExpressionComponentMask, x, y)
    try:
        mk.set_editor_property("r", False)
        mk.set_editor_property("g", True)
        mk.set_editor_property("b", False)
        mk.set_editor_property("a", False)
    except Exception:
        pass
    LK(wp, "", mk, "Input")
    return mk


# ---------------- 沙地：沙纹 + 近水湿沙 ----------------
def make_sand():
    m = new_mat("M_Sand_V2")
    if not m:
        return None
    dark = C3(m, (0.84, 0.75, 0.57), -1200, -200)
    light = C3(m, (0.92, 0.84, 0.67), -1200, -20)
    noise = N(m, unreal.MaterialExpressionNoise, -1200, 180)
    try:
        noise.set_editor_property("scale", 0.06)
        noise.set_editor_property("quality", 0)
        noise.set_editor_property("levels", 2)
    except Exception:
        pass
    sandCol = N(m, unreal.MaterialExpressionLinearInterpolate, -950, -100)
    LK(dark, "", sandCol, "A"); LK(light, "", sandCol, "B"); LK(noise, "", sandCol, "Alpha")

    # 湿度：y 从 0 到 1800 由深到浅
    mk = mask_y(m, -1200, 400)
    div = N(m, unreal.MaterialExpressionDivide, -950, 400)
    LK(mk, "", div, "A")
    LK(CF(m, 1800.0, -1200, 520), "", div, "B")
    sat = N(m, unreal.MaterialExpressionSaturate, -800, 400)
    LK(div, "", sat, "Input")
    inv = N(m, unreal.MaterialExpressionOneMinus, -650, 400)
    LK(sat, "", inv, "Input")

    wetTint = N(m, unreal.MaterialExpressionLinearInterpolate, -450, 250)
    LK(C3(m, (1.0, 1.0, 1.0), -650, 200), "", wetTint, "A")
    LK(C3(m, (0.68, 0.62, 0.50), -650, 330), "", wetTint, "B")
    LK(inv, "", wetTint, "Alpha")

    mul = N(m, unreal.MaterialExpressionMultiply, -200, 0)
    LK(sandCol, "", mul, "A")
    LK(wetTint, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    finish(m, 0.9, 0.2)
    log("沙地：沙纹 + 近水湿沙渐变")
    return m


# ---------------- 海面：更亮的蓝 ----------------
def make_sea():
    m = new_mat("M_Sea_V2")
    if not m:
        return None
    shallow = C3(m, (0.22, 0.74, 0.80), -1200, -150)
    deep = C3(m, (0.05, 0.34, 0.60), -1200, 60)

    mk = mask_y(m, -1500, 300)
    mul = N(m, unreal.MaterialExpressionMultiply, -1200, 300)
    LK(mk, "", mul, "A")
    LK(CF(m, -1.0, -1400, 430), "", mul, "B")
    div = N(m, unreal.MaterialExpressionDivide, -1000, 300)
    LK(mul, "", div, "A")
    LK(CF(m, 15000.0, -1200, 470), "", div, "B")
    sat = N(m, unreal.MaterialExpressionSaturate, -820, 300)
    LK(div, "", sat, "Input")

    lerp = N(m, unreal.MaterialExpressionLinearInterpolate, -600, 100)
    LK(shallow, "", lerp, "A")
    LK(deep, "", lerp, "B")
    LK(sat, "", lerp, "Alpha")
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    finish(m, 0.08, 0.55)
    log("海面：近浅远深（提亮版）")
    return m


try:
    for a in all_actors():
        if a.get_actor_label() == "WetSand":
            a.destroy_actor()
    log("灰带已删除")
except Exception as e:
    log("删除失败: {}".format(e))

try:
    ms, msea = make_sand(), make_sea()
    for a in all_actors():
        lb = a.get_actor_label()
        if lb == "Ground_Sand" and ms:
            a.static_mesh_component.set_material(0, ms)
        elif lb == "Sea" and msea:
            a.static_mesh_component.set_material(0, msea)
    log("材质已替换")
except Exception as e:
    log("材质失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("beach_main", (250.0, 4720.0, 200.0), -7.0, -90.0, 75.0),
    ("beach_life", (300.0, 3000.0, 170.0), -6.0, -90.0, 85.0),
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

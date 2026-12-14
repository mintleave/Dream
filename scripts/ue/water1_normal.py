# -*- coding: utf-8 -*-
"""M6：给海面加法线贴图

之前海面是一块完全平的板子 -> 高光只有一个点，没有参考图那条「金色反光路」。
加上可平铺的波浪法线后，法线扰动让高光铺开成一条带。

法线贴图是脚本生成的（scripts/gen_water_normal.py），CC0 自制。
"""

import traceback
import unreal

log = lambda m: unreal.log("[WATER] {}".format(m))
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
SRC = r"D:\Project\Dream\SourceArt\Environment\Generated\T_WaterNormal.png"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p48_done.txt"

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


# ---------------------------------------------------------------- 1. 导入法线贴图
try:
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", SRC)
    task.set_editor_property("destination_path", TEXDIR)
    task.set_editor_property("destination_name", "T_WaterNormal")
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)
    tools.import_asset_tasks([task])
    log("导入: {}".format(list(task.get_editor_property("imported_object_paths") or [])))

    tex = unreal.load_asset(TEXDIR + "/T_WaterNormal")
    if tex:
        try:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        except Exception as e:
            log("compression: {}".format(e))
        try:
            tex.set_editor_property("srgb", False)
        except Exception as e:
            log("srgb: {}".format(e))
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
        log("法线贴图设置完成: {}".format(tex.get_class().get_name()))
    else:
        log("!! 贴图没找到")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 2. 重建海面材质
try:
    m = unreal.load_asset("{}/M_Sea_Gradient".format(MAT))
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", False)

    # --- 离岸距离 -> 颜色渐变 ---
    wp = expr(m, unreal.MaterialExpressionWorldPosition, -2200, 0)
    axis = vec3(m, 0.0, -1.0, 0.0, -2200, 160)
    dot = expr(m, unreal.MaterialExpressionDotProduct, -1950, 0)
    link(wp, "", dot, "A")
    link(axis, "", dot, "B")
    div = expr(m, unreal.MaterialExpressionDivide, -1750, 0)
    link(dot, "", div, "A")
    link(const(m, 60000.0, -1950, 240), "", div, "B")
    add = expr(m, unreal.MaterialExpressionAdd, -1550, 0)
    link(div, "", add, "A")
    link(const(m, 1.0, -1750, 240), "", add, "B")
    inv = expr(m, unreal.MaterialExpressionDivide, -1350, 0)
    link(const(m, 1.0, -1550, 240), "", inv, "A")
    link(add, "", inv, "B")
    om = expr(m, unreal.MaterialExpressionSubtract, -1150, 0)
    link(const(m, 1.0, -1350, 240), "", om, "A")
    link(inv, "", om, "B")

    near = vec3(m, 0.13, 0.29, 0.40, -1150, 380)
    far = vec3(m, 0.04, 0.10, 0.22, -1150, 540)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -700, 200)
    link(near, "", lerp, "A")
    link(far, "", lerp, "B")
    link(om, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # --- 世界坐标 XY -> 法线贴图 UV（每 6m 平铺一次）---
    xaxis = vec3(m, 1.0, 0.0, 0.0, -2200, 700)
    yaxis = vec3(m, 0.0, 1.0, 0.0, -2200, 820)
    ux = expr(m, unreal.MaterialExpressionDotProduct, -1950, 700)
    link(wp, "", ux, "A")
    link(xaxis, "", ux, "B")
    uy = expr(m, unreal.MaterialExpressionDotProduct, -1950, 820)
    link(wp, "", uy, "A")
    link(yaxis, "", uy, "B")
    uxs = expr(m, unreal.MaterialExpressionDivide, -1750, 700)
    link(ux, "", uxs, "A")
    link(const(m, 600.0, -1950, 940), "", uxs, "B")
    uys = expr(m, unreal.MaterialExpressionDivide, -1750, 820)
    link(uy, "", uys, "A")
    link(const(m, 600.0, -1950, 1040), "", uys, "B")
    uv = expr(m, unreal.MaterialExpressionAppendVector, -1550, 760)
    link(uxs, "", uv, "A")
    link(uys, "", uv, "B")

    ts = expr(m, unreal.MaterialExpressionTextureSample, -1300, 760)
    ts.set_editor_property("texture", unreal.load_asset(TEXDIR + "/T_WaterNormal"))
    link(uv, "", ts, "UVs")
    mel.connect_material_property(ts, "RGB", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.10, -700, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.9, -700, 520), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("M_Sea_Gradient 重建：世界坐标 UV 法线，6m 平铺")
except Exception:
    log(traceback.format_exc())

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

for name, loc, pitch, yaw, fov in [
    ("w2_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("w2_shore", (250.0, 700.0, 150.0), -8.0, -90.0, 80.0),
    ("w2_wide", (0.0, 7000.0, 600.0), -6.0, -90.0, 75.0),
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

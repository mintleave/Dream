# -*- coding: utf-8 -*-
"""M4 第四轮：修正沙纹频率、海面渐变方向、加宽海沫、微调雾"""

import unreal

log = lambda m: unreal.log("[P6] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p6_done.txt"

MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())


def N(mat, cls, x, y): return MEL.create_material_expression(mat, cls, x, y)
def C3(mat, rgb, x, y):
    e = N(mat, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return e
def CF(mat, v, x, y):
    e = N(mat, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v)
    return e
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
def finish(mat, rough, spec):
    MEL.connect_material_property(CF(mat, rough, -300, 300), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(CF(mat, spec, -300, 400), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)


# ---------------- 沙地：高频细纹 ----------------
def make_sand():
    m = new_mat("M_Sand_Final")
    if not m:
        return None
    a = C3(m, (0.84, 0.75, 0.57), -900, -100)
    b = C3(m, (0.91, 0.83, 0.66), -900, 100)
    noise = N(m, unreal.MaterialExpressionNoise, -900, 300)
    try:
        noise.set_editor_property("scale", 0.06)      # 关键：频率提高 15 倍
        noise.set_editor_property("quality", 0)
        noise.set_editor_property("levels", 2)
    except Exception as e:
        log("噪波参数: {}".format(e))
    lerp = N(m, unreal.MaterialExpressionLinearInterpolate, -500, 0)
    LK(a, "", lerp, "A"); LK(b, "", lerp, "B"); LK(noise, "", lerp, "Alpha")
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    finish(m, 0.95, 0.1)
    log("沙地：高频细纹")
    return m


# ---------------- 海面：近浅远深（方向修正）----------------
def make_sea():
    m = new_mat("M_Sea_Final")
    if not m:
        return None
    shallow = C3(m, (0.13, 0.64, 0.72), -1200, -150)   # A = 近岸浅青
    deep = C3(m, (0.03, 0.26, 0.50), -1200, 60)       # B = 远处深蓝

    wp = N(m, unreal.MaterialExpressionWorldPosition, -1600, 300)
    mask = N(m, unreal.MaterialExpressionComponentMask, -1400, 300)
    try:
        mask.set_editor_property("r", False)
        mask.set_editor_property("g", True)
        mask.set_editor_property("b", False)
        mask.set_editor_property("a", False)
    except Exception:
        pass
    LK(wp, "", mask, "Input")

    mul = N(m, unreal.MaterialExpressionMultiply, -1200, 300)
    LK(mask, "", mul, "A")
    LK(CF(m, -1.0, -1400, 430), "", mul, "B")

    div = N(m, unreal.MaterialExpressionDivide, -1000, 300)
    LK(mul, "", div, "A")
    LK(CF(m, 9000.0, -1200, 470), "", div, "B")        # 90 米内完成由浅到深

    sat = N(m, unreal.MaterialExpressionSaturate, -820, 300)
    LK(div, "", sat, "Input")

    lerp = N(m, unreal.MaterialExpressionLinearInterpolate, -600, 100)
    LK(shallow, "", lerp, "A"); LK(deep, "", lerp, "B"); LK(sat, "", lerp, "Alpha")
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    finish(m, 0.05, 0.6)
    log("海面：近浅远深（已修正方向）")
    return m


try:
    ms, msea = make_sand(), make_sea()
    for a in all_actors():
        lb = a.get_actor_label()
        if lb == "Ground_Sand" and ms:
            a.static_mesh_component.set_material(0, ms)
        elif lb == "Sea" and msea:
            a.static_mesh_component.set_material(0, msea)
    log("材质替换完成")
except Exception as e:
    log("材质替换失败: {}".format(e))

# 海沫加宽
try:
    for a in all_actors():
        if a.get_actor_label() == "Foam_Line":
            a.set_actor_scale3d(unreal.Vector(300, 4, 0.02))
            a.set_actor_location(unreal.Vector(0, -60, -6), False, False)
    log("海沫加宽")
except Exception as e:
    log("海沫失败: {}".format(e))

# 雾稍微加浓，弱化远处硬边
try:
    for a in all_actors():
        if a.get_class().get_name() == "ExponentialHeightFog":
            c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
            c.set_editor_property("fog_density", 0.018)
            try:
                c.set_editor_property("fog_inscattering_color", unreal.LinearColor(0.62, 0.78, 0.95, 1.0))
            except Exception:
                pass
    log("雾加浓")
except Exception as e:
    log("雾失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("beach_main", (250.0, 4700.0, 205.0), -7.0, -90.0, 75.0),
    ("beach_sea", (0.0, 900.0, 190.0), -4.0, -90.0, 80.0),
]:
    try:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actors_sub.spawn_actor_from_class(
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

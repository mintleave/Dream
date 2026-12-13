# -*- coding: utf-8 -*-
"""M4.5 看海修复：
1) 海面放大到 60km（彻底看不到边缘）
2) 海面换成「近浅远深」的渐变材质 M_Sea_Gradient（替代纯色塑料感）
3) 加雾让海天过渡柔和（去掉地平线深蓝硬带）
4) 重做海沫线：波浪形、贴水线，替掉那块发白的 300x5m 大板子
"""

import math
import unreal

log = lambda m: unreal.log("[SEA] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p12_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())
mel = unreal.MaterialEditingLibrary


# ---------------------------------------------------------------- 材质工具
def get_or_make_material(name):
    path = "{}/{}".format(MAT, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        m = unreal.load_asset(path)
        for e in list(m.get_editor_property("expressions")):
            try:
                mel.delete_material_expression(m, e)
            except Exception as ex:
                log("删节点失败: {}".format(ex))
        return m
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, MAT, unreal.Material, unreal.MaterialFactoryNew())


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


def build_sea_material():
    m = get_or_make_material("M_Sea_Gradient")
    m.set_editor_property("two_sided", False)

    wp = expr(m, unreal.MaterialExpressionWorldPosition, -1600, 0)
    axis = expr(m, unreal.MaterialExpressionConstant3Vector, -1600, 160)
    axis.set_editor_property("constant", unreal.LinearColor(0.0, -1.0, 0.0, 1.0))
    dot = expr(m, unreal.MaterialExpressionDotProduct, -1350, 0)
    link(wp, "", dot, "A")
    link(axis, "", dot, "B")

    # alpha = clamp((depth - 400) / 100000)   4m..1km 完成过渡
    sub = expr(m, unreal.MaterialExpressionSubtract, -1150, 0)
    link(dot, "", sub, "A")
    link(const(m, 400.0, -1350, 220), "", sub, "B")

    div = expr(m, unreal.MaterialExpressionDivide, -950, 0)
    link(sub, "", div, "A")
    link(const(m, 100000.0, -1150, 220), "", div, "B")

    cl = expr(m, unreal.MaterialExpressionClamp, -750, 0)
    try:
        cl.set_editor_property("min_default", 0.0)
        cl.set_editor_property("max_default", 1.0)
    except Exception as e:
        log("clamp 参数: {}".format(e))
    link(div, "", cl, "Input")

    near = vec3(m, 0.42, 0.88, 0.86, -950, 320)   # 近岸浅水
    far = vec3(m, 0.03, 0.26, 0.42, -950, 480)    # 远海深青
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 200)
    link(near, "", lerp, "A")
    link(far, "", lerp, "B")
    link(cl, "", lerp, "Alpha")

    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.12, -450, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.55, -450, 520), "", unreal.MaterialProperty.MP_SPECULAR)

    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("M_Sea_Gradient 节点数 = {}".format(len(m.get_editor_property("expressions"))))
    return m


def build_foam_material():
    m = get_or_make_material("M_Foam")
    e = vec3(m, 0.95, 0.98, 1.0, -400, 0)
    mel.connect_material_property(e, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.35, -400, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.25, -400, 300), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("M_Foam 就绪")
    return m


# ---------------------------------------------------------------- 1. 海面
try:
    sea = None
    for a in actors():
        if a.get_actor_label() == "Sea":
            sea = a
    if sea is None:
        raise RuntimeError("没找到 Sea")
    sea.set_actor_scale3d(unreal.Vector(60000, 60000, 1))
    sea.set_actor_location(unreal.Vector(0, -300000, -25), False, False)
    m_sea = build_sea_material()
    sea.static_mesh_component.set_material(0, m_sea)
    log("海面: 60km 见方 / 渐变材质")
except Exception as e:
    log("海面失败: {}".format(e))


# ---------------------------------------------------------------- 2. 雾
try:
    fog = None
    for a in actors():
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if c:
            fog = c
            log("找到雾: {}".format(a.get_actor_label()))
    if fog:
        for k in ("fog_density", "fog_height_falloff", "fog_inscattering_luminance",
                  "fog_inscattering_color", "start_distance", "fog_max_opacity",
                  "enable_volumetric_fog"):
            try:
                log("  雾原值 {} = {}".format(k, fog.get_editor_property(k)))
            except Exception:
                pass
        for k, v in [("fog_density", 0.010),
                     ("fog_height_falloff", 0.15),
                     ("fog_max_opacity", 1.0),
                     ("start_distance", 0.0),
                     ("fog_inscattering_luminance", 1.0),
                     ("fog_inscattering_color", unreal.LinearColor(0.62, 0.78, 0.95, 1.0)),
                     ("enable_volumetric_fog", False)]:
            try:
                fog.set_editor_property(k, v)
            except Exception as e:
                log("  雾设置失败 {}: {}".format(k, e))
        log("雾已调整")
except Exception as e:
    log("雾失败: {}".format(e))


# ---------------------------------------------------------------- 3. 海沫线
try:
    for a in actors():
        lb = a.get_actor_label()
        if lb == "FoamLine" or lb.startswith("Foam_"):
            a.destroy_actor()

    m_foam = build_foam_material()
    mesh = unreal.load_asset("/Engine/BasicShapes/Cube")
    n = 0
    x = -30000.0
    while x <= 30000.0:
        y = -900.0 + 500.0 * math.sin(x * 0.0009) + 220.0 * math.sin(x * 0.0031)
        a = actor_sub.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(x, y, -22.0),
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0 + 8.0 * math.sin(x * 0.0006)))
        a.set_actor_label("Foam_{}".format(n))
        smc = a.static_mesh_component
        smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        smc.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(0.9, 22.0, 0.04))
        smc.set_material(0, m_foam)
        n += 1
        x += 2000.0
    log("海沫线 {} 段（波浪形，贴水线）".format(n))
except Exception as e:
    log("海沫失败: {}".format(e))


try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))


# ---------------------------------------------------------------- 4. 截图
VIEWS = [
    ("sea_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
    ("sea_level", (250.0, -200.0, 25.0), -1.0, -90.0, 90.0),
    ("sea_far", (250.0, 6000.0, 400.0), -6.0, -90.0, 75.0),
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

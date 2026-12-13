# -*- coding: utf-8 -*-
"""M4.5 第二轮：
- 修 Clamp 连线失败 -> 改用 1/(1+x) 有界曲线（只用 A/B 二目节点）
- 雾的 inscattering 是 LinearColor 结构体（之前当 float 设置失败，导致雾是黑的 -> 地平线深蓝硬带）
- 海沫改成 unlit 半透明扁片，贴水面，去掉难看的黑色侧壁
"""

import math
import unreal

log = lambda m: unreal.log("[SEA2] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p13_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())
mel = unreal.MaterialEditingLibrary


def get_or_make_material(name):
    path = "{}/{}".format(MAT, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        m = unreal.load_asset(path)
        try:
            mel.delete_all_material_expressions(m)
        except Exception as ex:
            log("清节点失败: {}".format(ex))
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

    # depth = -Y（往海里为正）
    wp = expr(m, unreal.MaterialExpressionWorldPosition, -1800, 0)
    axis = vec3(m, 0.0, -1.0, 0.0, -1800, 160)
    dot = expr(m, unreal.MaterialExpressionDotProduct, -1550, 0)
    link(wp, "", dot, "A")
    link(axis, "", dot, "B")

    # alpha = 1 - 1/(1 + depth/D)   —— 有界、无需 Clamp
    div = expr(m, unreal.MaterialExpressionDivide, -1350, 0)
    link(dot, "", div, "A")
    link(const(m, 60000.0, -1550, 240), "", div, "B")

    add = expr(m, unreal.MaterialExpressionAdd, -1150, 0)
    link(div, "", add, "A")
    link(const(m, 1.0, -1350, 240), "", add, "B")

    inv = expr(m, unreal.MaterialExpressionDivide, -950, 0)
    link(const(m, 1.0, -1150, 240), "", inv, "A")
    link(add, "", inv, "B")

    one_minus = expr(m, unreal.MaterialExpressionSubtract, -750, 0)
    link(const(m, 1.0, -950, 240), "", one_minus, "A")
    link(inv, "", one_minus, "B")

    near = vec3(m, 0.42, 0.90, 0.88, -950, 380)   # 近岸浅水
    far = vec3(m, 0.02, 0.22, 0.40, -950, 540)    # 远海深青
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 200)
    link(near, "", lerp, "A")
    link(far, "", lerp, "B")
    link(one_minus, "", lerp, "Alpha")

    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.12, -450, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.55, -450, 520), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("M_Sea_Gradient OK")
    return m


def build_foam_material():
    m = get_or_make_material("M_Foam")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    mel.connect_material_property(vec3(m, 0.90, 0.97, 1.0, -400, 0), "",
                                  unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(const(m, 0.80, -400, 200), "",
                                  unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("M_Foam（unlit 半透明）OK")
    return m


# ------------------------------------------------------------ 1. 海面材质
try:
    sea = None
    for a in actors():
        if a.get_actor_label() == "Sea":
            sea = a
    m_sea = build_sea_material()
    sea.static_mesh_component.set_material(0, m_sea)
    log("海面已换渐变材质，scale={}".format(sea.get_actor_scale3d()))
except Exception as e:
    log("海面失败: {}".format(e))

# ------------------------------------------------------------ 2. 雾
try:
    fog = None
    for a in actors():
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if c:
            fog = c
    if fog:
        for k, v in [("fog_density", 0.014),
                     ("fog_height_falloff", 0.12),
                     ("fog_max_opacity", 1.0),
                     ("start_distance", 0.0),
                     ("fog_inscattering_luminance",
                      unreal.LinearColor(0.60, 0.76, 0.94, 1.0)),
                     ("enable_volumetric_fog", False)]:
            try:
                fog.set_editor_property(k, v)
                log("  雾 {} <- {}".format(k, v))
            except Exception as e:
                log("  雾设置失败 {}: {}".format(k, e))
except Exception as e:
    log("雾失败: {}".format(e))

# ------------------------------------------------------------ 3. 海沫
try:
    gone = 0
    for a in actors():
        lb = a.get_actor_label()
        if lb == "FoamLine" or lb.startswith("Foam_"):
            a.destroy_actor()
            gone += 1
    log("清掉旧海沫 {}".format(gone))

    m_foam = build_foam_material()
    mesh = unreal.load_asset("/Engine/BasicShapes/Cube")
    n = 0
    x = -30000.0
    while x <= 30000.0:
        y = -500.0 + 300.0 * math.sin(x * 0.0009) + 150.0 * math.sin(x * 0.0031)
        w = 21.0 + 5.0 * math.sin(x * 0.0017 + 1.1)      # 宽度 16~26m
        d = 3.0 + 1.2 * math.sin(x * 0.0023)             # 深度 1.8~4.2m
        a = actor_sub.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(x, y, -24.6),
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        a.set_actor_label("Foam_{}".format(n))
        smc = a.static_mesh_component
        smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        smc.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(w, d, 0.02))
        smc.set_material(0, m_foam)
        n += 1
        x += 2000.0
    log("海沫 {} 段".format(n))
except Exception as e:
    log("海沫失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("s2_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
    ("s2_shore", (250.0, 900.0, 150.0), -10.0, -90.0, 80.0),
    ("s2_wide", (0.0, 7000.0, 600.0), -8.0, -90.0, 70.0),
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

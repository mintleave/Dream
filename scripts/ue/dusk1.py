# -*- coding: utf-8 -*-
"""M6 黄昏化第一轮：把「正午晴天」改成「日落前 30 分钟」

思路：好看的部分 70% 来自光，不是模型。
1) 太阳压到 8°，改暖橙
2) 雾改成粉紫（这一条几乎决定了整幅画的色温）
3) 天空/后处理往粉紫橙走，Bloom 加强
4) 海改成深蓝 + 低粗糙度，让太阳在水面上拉出一条金光
5) 远处加礁石剪影，被雾吃掉
"""

import math
import unreal

log = lambda m: unreal.log("[DUSK] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p26_done.txt"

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


# ---------------------------------------------------------------- 1. 太阳
for a in actors():
    if a.get_class().get_name() != "DirectionalLight":
        continue
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    if not c:
        continue
    lb = a.get_actor_label()
    if lb.startswith("Sun"):
        r = a.get_actor_rotation()
        a.set_actor_rotation(unreal.Rotator(roll=r.roll, pitch=-8.0, yaw=8.0), False)
        c.set_editor_property("intensity", 3.2)
        c.set_editor_property("light_color", unreal.Color(r=255, g=170, b=110, a=255))
        c.set_editor_property("atmosphere_sun_light", True)
        log("太阳 -> 高度 8°，暖橙 (255,170,110)")
    else:
        c.set_editor_property("intensity", 0.4)
        c.set_editor_property("light_color", unreal.Color(r=150, g=160, b=230, a=255))
        log("补光 -> 0.4，冷紫")

# ---------------------------------------------------------------- 2. 天光
for a in actors():
    if a.get_class().get_name() != "SkyLight":
        continue
    c = a.get_component_by_class(unreal.SkyLightComponent)
    if c:
        c.set_editor_property("intensity", 1.6)
        c.set_editor_property("real_time_capture", True)
        log("天光 -> 1.6")

# ---------------------------------------------------------------- 3. 雾 = 整幅画的色温
for a in actors():
    c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
    if c:
        c.set_editor_property("fog_density", 0.016)
        c.set_editor_property("fog_height_falloff", 0.08)
        c.set_editor_property("fog_inscattering_luminance",
                              unreal.LinearColor(0.85, 0.60, 0.68, 1.0))
        c.set_editor_property("enable_volumetric_fog", False)
        log("雾 -> 密度 0.016，粉紫 (0.85,0.60,0.68)")

# ---------------------------------------------------------------- 4. 海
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

    near = vec3(m, 0.05, 0.16, 0.26, -950, 380)   # 近岸：深青蓝
    far = vec3(m, 0.02, 0.05, 0.14, -950, 540)    # 远处：深靛蓝
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 200)
    link(near, "", lerp, "A")
    link(far, "", lerp, "B")
    link(om, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    # 低粗糙度 = 太阳在水面拉出一条金光
    mel.connect_material_property(const(m, 0.12, -450, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.65, -450, 520), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("海 -> 深靛蓝，粗糙度 0.12（要反光）")
except Exception as e:
    log("海失败: {}".format(e))

# ---------------------------------------------------------------- 5. 沙地压暗
try:
    for a in actors():
        lb = a.get_actor_label()
        if lb == "Ground_Sand":
            m_sand = unreal.load_asset("{}/M_Sand_Final".format(MAT))
            if m_sand:
                pass
    log("沙地沿用原材质（日落本身会压暗它）")
except Exception as e:
    log("沙地: {}".format(e))

# ---------------------------------------------------------------- 6. 远景礁石剪影
try:
    for a in actors():
        if a.get_actor_label().startswith("Cliff_"):
            a.destroy_actor()

    cliff_path = "{}/M_Cliff".format(MAT)
    if unreal.EditorAssetLibrary.does_asset_exist(cliff_path):
        m_cliff = unreal.load_asset(cliff_path)
        mel.delete_all_material_expressions(m_cliff)
    else:
        m_cliff = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "M_Cliff", MAT, unreal.Material, unreal.MaterialFactoryNew())
    e = vec3(m_cliff, 0.045, 0.055, 0.09, -400, 0)
    mel.connect_material_property(e, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m_cliff)
    unreal.EditorAssetLibrary.save_loaded_asset(m_cliff, only_if_is_dirty=False)

    mesh = unreal.load_asset("/Engine/BasicShapes/Cone")
    n = 0
    for (cx, cy, w, h, yaw) in [
        (9000, -9000, 5200, 5000, 20),
        (6200, -12000, 7000, 7000, 120),
        (-8000, -11000, 6000, 6000, 250),
        (-12000, -15000, 9000, 9000, 300),
        (14000, -16000, 8000, 8000, 75),
    ]:
        a = actor_sub.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(cx, cy, -250.0),
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(yaw)))
        a.set_actor_label("Cliff_{}".format(n))
        smc = a.static_mesh_component
        smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        smc.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(w / 100.0, w / 100.0, h / 100.0))
        smc.set_material(0, m_cliff)
        n += 1
    log("远景礁石 {} 块".format(n))
except Exception as e:
    log("礁石失败: {}".format(e))

# ---------------------------------------------------------------- 7. 后处理
for a in actors():
    if a.get_class().get_name() != "PostProcessVolume":
        continue
    s = a.get_editor_property("settings")

    def put(key, val):
        try:
            s.set_editor_property("override_" + key, True)
        except Exception:
            pass
        try:
            s.set_editor_property(key, val)
            log("  {} = {}".format(key, val))
        except Exception as e:
            log("  {} 失败: {}".format(key, e))

    put("bloom_intensity", 1.6)
    put("bloom_threshold", -0.2)
    put("color_saturation", unreal.Vector4(1.06, 1.02, 1.10, 1.0))
    put("color_contrast", unreal.Vector4(0.98, 0.98, 0.98, 1.0))
    put("color_gain", unreal.Vector4(1.06, 0.99, 1.02, 1.0))
    put("auto_exposure_bias", 1.15)
    a.set_editor_property("settings", s)
    break

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("d_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
    ("d_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("d_wide", (0.0, 7000.0, 600.0), -6.0, -90.0, 75.0),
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

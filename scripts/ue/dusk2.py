# -*- coding: utf-8 -*-
"""M6 黄昏化第二轮：上一版按物理算的低角度太阳把地面压成暗红

教训：真实的「太阳高度 8°」= 地面几乎收不到光 = 一片暗红褐。
动漫黄昏是**骗出来的**：太阳仍然够高（地面亮），靠天空/雾/后处理给粉色。
这一轮：
1) 太阳抬到 22°，暖白偏橙，并把方向转到正前方（逆光，符合参考图构图）
2) 沙地提亮
3) 海提亮（上一版深到看不见）
4) 礁石剪影上一版是圆锥=金字塔，先删掉
"""

import unreal

log = lambda m: unreal.log("[DUSK2] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p27_done.txt"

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


# ---------------------------------------------------------------- 太阳
for a in actors():
    if a.get_class().get_name() != "DirectionalLight":
        continue
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    if not c:
        continue
    lb = a.get_actor_label()
    if lb.startswith("Sun"):
        # yaw 95 -> 太阳在 -Y 方向，朝着海看就是逆光
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-22.0, yaw=95.0), False)
        c.set_editor_property("intensity", 3.4)
        c.set_editor_property("light_color", unreal.Color(r=255, g=196, b=150, a=255))
        c.set_editor_property("atmosphere_sun_light", True)
        log("太阳 -> 22° / yaw 95（正前方逆光）/ 暖橙白")
    else:
        c.set_editor_property("intensity", 0.5)
        c.set_editor_property("light_color", unreal.Color(r=160, g=170, b=235, a=255))
        log("补光 -> 0.5")

# ---------------------------------------------------------------- 天光 / 雾
for a in actors():
    cn = a.get_class().get_name()
    if cn == "SkyLight":
        c = a.get_component_by_class(unreal.SkyLightComponent)
        if c:
            c.set_editor_property("intensity", 1.9)
            c.set_editor_property("real_time_capture", True)
            log("天光 -> 1.9")
    else:
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if c:
            c.set_editor_property("fog_density", 0.009)
            c.set_editor_property("fog_height_falloff", 0.06)
            c.set_editor_property("fog_inscattering_luminance",
                                  unreal.LinearColor(0.92, 0.70, 0.74, 1.0))
            log("雾 -> 0.009，粉 (0.92,0.70,0.74)")

# ---------------------------------------------------------------- 海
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

    near = vec3(m, 0.16, 0.34, 0.44, -950, 380)
    far = vec3(m, 0.07, 0.16, 0.30, -950, 540)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 200)
    link(near, "", lerp, "A")
    link(far, "", lerp, "B")
    link(om, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.14, -450, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.70, -450, 520), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("海 -> 提亮到蓝绿，粗糙度 0.14")
except Exception as e:
    log("海失败: {}".format(e))

# ---------------------------------------------------------------- 沙地提亮
try:
    t_color = t_norm = None
    for a in unreal.EditorAssetLibrary.list_assets(TEXDIR, recursive=False):
        p = a.split(".")[0]
        if "Color" in p:
            t_color = p
        if "Normal" in p:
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

    pale = vec3(m, 0.97, 0.92, 0.84, -800, 340)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -520, 60)
    link(tex, "RGB", lerp, "A")
    link(pale, "", lerp, "B")
    link(const(m, 0.74, -520, 260), "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)

    if t_norm:
        nm = expr(m, unreal.MaterialExpressionTextureSample, -800, 620)
        nm.set_editor_property("texture", unreal.load_asset(t_norm))
        tc2 = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 740)
        tc2.set_editor_property("u_tiling", 110.0)
        tc2.set_editor_property("v_tiling", 110.0)
        link(tc2, "", nm, "UVs")
        mel.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.94, -260, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.20, -260, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("沙地 -> 提亮到浅米白")
except Exception as e:
    log("沙地失败: {}".format(e))

# ---------------------------------------------------------------- 删掉金字塔
try:
    n = 0
    for a in actors():
        if a.get_actor_label().startswith("Cliff_"):
            a.destroy_actor()
            n += 1
    log("删掉圆锥礁石 {} 块（上一版像金字塔）".format(n))
except Exception as e:
    log("删礁石失败: {}".format(e))

# ---------------------------------------------------------------- 后处理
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
        except Exception as e:
            log("  {} 失败: {}".format(key, e))

    put("bloom_intensity", 1.2)
    put("bloom_threshold", 0.1)
    put("color_saturation", unreal.Vector4(1.08, 1.02, 1.12, 1.0))
    put("color_contrast", unreal.Vector4(0.96, 0.96, 0.96, 1.0))
    put("color_gain", unreal.Vector4(1.05, 1.0, 1.04, 1.0))
    put("auto_exposure_bias", 1.0)
    a.set_editor_property("settings", s)
    log("后处理 -> bloom 1.2 / 粉紫偏色 / EV 1.0")
    break

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("e_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
    ("e_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("e_wide", (0.0, 7000.0, 600.0), -6.0, -90.0, 75.0),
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

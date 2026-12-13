# -*- coding: utf-8 -*-
"""M4.5 第五轮：调色收尾
- 雾太浓把整个海滩洗白了 -> 0.014 -> 0.008
- 沙地偏灰绿 -> 白沙目标色改暖、占比降到 0.5，并乘暖色补偿
- 海面偏薄荷绿 -> 近岸/远海都往蓝调一点
- 补一张「有道具的构图」截图
"""

import unreal

log = lambda m: unreal.log("[TONE] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p16_done.txt"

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


def sample(m, tex_path, tiling, x, y):
    t = expr(m, unreal.MaterialExpressionTextureSample, x, y)
    t.set_editor_property("texture", unreal.load_asset(tex_path))
    tc = expr(m, unreal.MaterialExpressionTextureCoordinate, x - 350, y + 120)
    tc.set_editor_property("u_tiling", float(tiling))
    tc.set_editor_property("v_tiling", float(tiling))
    link(tc, "", t, "UVs")
    return t


def find_tex(keyword):
    for a in unreal.EditorAssetLibrary.list_assets(TEXDIR, recursive=False):
        p = a.split(".")[0]
        if keyword.lower() in p.lower():
            return p
    return None


# ------------------------------------------------------------ 海面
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

    near = vec3(m, 0.30, 0.80, 0.92, -950, 380)
    far = vec3(m, 0.02, 0.18, 0.42, -950, 540)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 200)
    link(near, "", lerp, "A")
    link(far, "", lerp, "B")
    link(om, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.10, -450, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.60, -450, 520), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("海面调色完成（偏蓝）")
except Exception as e:
    log("海面失败: {}".format(e))

# ------------------------------------------------------------ 沙地
try:
    t_color = find_tex("Color")
    t_norm = find_tex("Normal")
    m = unreal.load_asset("{}/M_Sand_Final".format(MAT))
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", False)

    tex = sample(m, t_color, 110, -800, 0)
    pale = vec3(m, 0.92, 0.80, 0.58, -800, 340)      # 暖白沙
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -520, 60)
    link(tex, "RGB", lerp, "A")
    link(pale, "", lerp, "B")
    link(const(m, 0.50, -520, 260), "", lerp, "Alpha")

    tint = vec3(m, 1.10, 1.02, 0.92, -520, 400)      # 暖色补偿，压掉天光的蓝绿
    mul = expr(m, unreal.MaterialExpressionMultiply, -260, 80)
    link(lerp, "", mul, "A")
    link(tint, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)

    nm = sample(m, t_norm, 110, -800, 620)
    mel.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(const(m, 0.92, -260, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.30, -260, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("沙地调暖完成")
except Exception as e:
    log("沙地失败: {}".format(e))

# ------------------------------------------------------------ 雾
try:
    for a in actors():
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if c:
            c.set_editor_property("fog_density", 0.008)
            c.set_editor_property("fog_height_falloff", 0.10)
            c.set_editor_property("fog_inscattering_luminance",
                                  unreal.LinearColor(0.62, 0.78, 0.95, 1.0))
            log("雾密度 0.008")
except Exception as e:
    log("雾失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("t_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
    ("t_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
    ("t_wide", (0.0, 7000.0, 600.0), -8.0, -90.0, 70.0),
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

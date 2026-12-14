# -*- coding: utf-8 -*-
"""M6：
1) 清掉 Fab 那个「Beach chair」（其实是遮阳伞）的 Actor 与导入资产
2) 压暗雾（画面发白的根源）
3) 海面提高反光、压深底色，让太阳在水面上拉出高光
4) 沙地少白一点
"""

import traceback
import unreal

log = lambda m: unreal.log("[TUNE] {}".format(m))
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p47_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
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


# ---------------------------------------------------------------- 1. 清 Fab 资产
try:
    n = 0
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() in ("Parasol", "BeachFBXPreview", "BeachChair",
                                   "ChairPreview", "ChairPreview2"):
            log("删除场景里的 {}".format(a.get_actor_label()))
            a.destroy_actor()
            n += 1
    log("场景里删了 {} 个 Fab 道具".format(n))

    if unreal.EditorAssetLibrary.does_directory_exist("/Game/Environment/Props"):
        for p in list(unreal.EditorAssetLibrary.list_assets("/Game/Environment/Props", recursive=True)):
            unreal.EditorAssetLibrary.delete_asset(p.split(".")[0])
        unreal.EditorAssetLibrary.delete_directory("/Game/Environment/Props")
        log("已删除 /Game/Environment/Props")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 2. 雾（压暗）
try:
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if c:
            c.set_editor_property("fog_density", 0.005)
            c.set_editor_property("fog_inscattering_luminance",
                                  unreal.LinearColor(0.70, 0.50, 0.64, 1.0))
            log("雾 -> 密度 0.005 / 散射色 (0.70,0.50,0.64)")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 3. 后处理
try:
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() == "PostProcessVolume":
            s = a.get_editor_property("settings")
            s.set_editor_property("bloom_intensity", 0.8)
            a.set_editor_property("settings", s)
            log("bloom -> 0.8")
            break
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 4. 海面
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

    near = vec3(m, 0.12, 0.26, 0.38, -950, 380)
    far = vec3(m, 0.04, 0.10, 0.22, -950, 540)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 200)
    link(near, "", lerp, "A")
    link(far, "", lerp, "B")
    link(om, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(m, 0.08, -450, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 1.0, -450, 520), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("海 -> 底色压深，粗糙度 0.08，高光 1.0")
except Exception:
    log(traceback.format_exc())

# ---------------------------------------------------------------- 5. 沙地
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

    pale = vec3(m, 0.90, 0.82, 0.76, -800, 340)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -520, 60)
    link(tex, "RGB", lerp, "A")
    link(pale, "", lerp, "B")
    link(const(m, 0.80, -520, 260), "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)

    if t_norm:
        nm = expr(m, unreal.MaterialExpressionTextureSample, -800, 620)
        nm.set_editor_property("texture", unreal.load_asset(t_norm))
        tc2 = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 740)
        tc2.set_editor_property("u_tiling", 110.0)
        tc2.set_editor_property("v_tiling", 110.0)
        link(tc2, "", nm, "UVs")
        mel.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.92, -260, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.12, -260, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("沙 -> 米色压深 (0.90,0.82,0.76) 权重 80%")
except Exception:
    log(traceback.format_exc())

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

for name, loc, pitch, yaw, fov in [
    ("t2_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("t2_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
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

# -*- coding: utf-8 -*-
"""M6 第二轮：修正赛璐璐化的过头之处
- 上一轮把 FillLight 也当成太阳改成 2.6 了，两盏灯打架 -> 补光回到 0.5
- 沙地被饱和度推到橙黄（像沙漠），往「浅米白」拉回来
- 整体饱和度 1.18 -> 1.10
"""

import unreal

log = lambda m: unreal.log("[ANIME2] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p24_done.txt"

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


# ---------------------------------------------------------------- 1. 灯
for a in actors():
    cn = a.get_class().get_name()
    if cn != "DirectionalLight":
        continue
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    if not c:
        continue
    lb = a.get_actor_label()
    if "ill" in lb or c.get_editor_property("intensity") == 2.6 and "Sun" not in lb:
        pass
    if lb.startswith("Sun"):
        c.set_editor_property("intensity", 2.6)
        log("{} -> 2.6（主光）".format(lb))
    else:
        c.set_editor_property("intensity", 0.5)
        log("{} -> 0.5（补光）".format(lb))

# ---------------------------------------------------------------- 2. 沙地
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

    # 往浅米白拉：贴图只留 32% 的对比
    pale = vec3(m, 0.90, 0.85, 0.74, -800, 340)
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -520, 60)
    link(tex, "RGB", lerp, "A")
    link(pale, "", lerp, "B")
    link(const(m, 0.68, -520, 260), "", lerp, "Alpha")

    tint = vec3(m, 1.02, 1.0, 0.96, -520, 400)
    mul = expr(m, unreal.MaterialExpressionMultiply, -260, 80)
    link(lerp, "", mul, "A")
    link(tint, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)

    if t_norm:
        nm = expr(m, unreal.MaterialExpressionTextureSample, -800, 620)
        nm.set_editor_property("texture", unreal.load_asset(t_norm))
        tc2 = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 740)
        tc2.set_editor_property("u_tiling", 110.0)
        tc2.set_editor_property("v_tiling", 110.0)
        link(tc2, "", nm, "UVs")
        mel.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)

    mel.connect_material_property(const(m, 0.92, -260, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.25, -260, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("沙地 -> 浅米白（贴图权重 32%）")
except Exception as e:
    log("沙地失败: {}".format(e))

# ---------------------------------------------------------------- 3. 饱和度
for a in actors():
    if a.get_class().get_name() != "PostProcessVolume":
        continue
    s = a.get_editor_property("settings")
    s.set_editor_property("color_saturation", unreal.Vector4(1.10, 1.10, 1.10, 1.0))
    a.set_editor_property("settings", s)
    log("饱和度 -> 1.10")
    break

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("b_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
    ("b_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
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
        log("截图失败 {}: {}".format(name, e))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

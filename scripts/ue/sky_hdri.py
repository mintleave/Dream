# -*- coding: utf-8 -*-
"""M6：用 Poly Haven 的日落 HDRI 替换程序化天空

belfast_sunset_puresky（CC0）—— 太阳贴地平线 + 橙金光晕 + 紫灰云层，
正是参考图里我们缺的那一层。

做法：巨大的球 + 无光照材质 + IsSky（IsSky 让球不受雾影响，直接当背景）
"""

import os
import shutil
import unreal

log = lambda m: unreal.log("[SKY] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
TEX = "/Game/Environment/Sky"
SRC = "D:\\Project\\Dream\\_downloads\\hdri\\belfast_sunset_puresky_2k.hdr"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p30_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())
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


def link(a, a_out, b, b_in):
    if not mel.connect_material_expressions(a, a_out, b, b_in):
        raise RuntimeError("连线失败 {} -> {}".format(a.get_name(), b_in))


# ---------------------------------------------------------------- 1. 导入贴图
try:
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", SRC)
    task.set_editor_property("destination_path", TEX)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    paths = list(task.get_editor_property("imported_object_paths"))
    log("导入 -> {}".format(paths))
    tex_path = paths[0].split(".")[0] if paths else None
    tex = unreal.load_asset(tex_path)
    if tex:
        try:
            tex.set_editor_property("srgb", False)
            unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
            log("贴图 srgb = False")
        except Exception as e:
            log("srgb 设置失败: {}".format(e))
except Exception as e:
    log("导入失败: {}".format(e))
    tex_path = TEX + "/belfast_sunset_puresky_2k"

# ---------------------------------------------------------------- 2. 天空材质
try:
    path = "{}/M_Sky_HDRI".format(MAT)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        m = unreal.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = tools.create_asset("M_Sky_HDRI", MAT, unreal.Material, unreal.MaterialFactoryNew())

    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    for prop, val in (("is_sky", True), ("b_is_sky", True)):
        try:
            m.set_editor_property(prop, val)
            log("材质 {} = True".format(prop))
            break
        except Exception:
            pass

    ts = expr(m, unreal.MaterialExpressionTextureSample, -600, 0)
    ts.set_editor_property("texture", unreal.load_asset(tex_path))
    tc = expr(m, unreal.MaterialExpressionTextureCoordinate, -900, 120)
    tc.set_editor_property("u_tiling", 1.0)
    tc.set_editor_property("v_tiling", 1.0)
    link(tc, "", ts, "UVs")

    # 亮度可调（HDR 的绝对亮度和我们的曝光不一定对得上）
    mul = expr(m, unreal.MaterialExpressionMultiply, -300, 0)
    link(ts, "RGB", mul, "A")
    link(const(m, 1.0, -500, 260), "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("M_Sky_HDRI 就绪")
    m_sky = m
except Exception as e:
    log("天空材质失败: {}".format(e))
    m_sky = None

# ---------------------------------------------------------------- 3. 天空球
try:
    for a in actors():
        if a.get_actor_label().startswith("SkyDome"):
            a.destroy_actor()

    mesh = unreal.load_asset("/Engine/BasicShapes/Sphere")
    dome = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    dome.set_actor_label("SkyDome")
    smc = dome.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    smc.set_static_mesh(mesh)
    smc.set_material(0, m_sky)
    smc.set_editor_property("cast_shadow", False)
    dome.set_actor_scale3d(unreal.Vector(200000.0, 200000.0, 200000.0))
    log("天空球：半径 100km")
except Exception as e:
    log("天空球失败: {}".format(e))

# ---------------------------------------------------------------- 4. 关掉程序化大气
try:
    n = 0
    for a in actors():
        if a.get_class().get_name() == "SkyAtmosphere":
            a.set_actor_hidden_in_game(True)
            a.destroy_actor()
            n += 1
    log("移除 SkyAtmosphere {} 个（由 HDRI 接管）".format(n))
except Exception as e:
    log("移除大气失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("h_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("h_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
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

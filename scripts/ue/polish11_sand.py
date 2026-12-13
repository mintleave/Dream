# -*- coding: utf-8 -*-
"""M4.5 第四轮：沙地用真实贴图（ambientCG Ground054, CC0）
- 导入 Color / Normal / Roughness 到 /Game/Environment/Textures
- 重建 M_Sand_Final：贴图 * 提亮偏白（热带白沙）+ 法线
"""

import unreal

log = lambda m: unreal.log("[SAND] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
TEXDIR = "/Game/Environment/Textures"
SRC = "D:\\Project\\Dream\\_downloads\\tex\\Ground054_1K-JPG\\"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p15_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def import_tex(fname):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", SRC + fname)
    task.set_editor_property("destination_path", TEXDIR)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    paths = list(task.get_editor_property("imported_object_paths"))
    log("导入 {} -> {}".format(fname, paths))
    return paths


try:
    import_tex("Ground054_1K-JPG_Color.jpg")
    import_tex("Ground054_1K-JPG_NormalGL.jpg")
except Exception as e:
    log("导入失败: {}".format(e))


def find_tex(keyword):
    for a in unreal.EditorAssetLibrary.list_assets(TEXDIR, recursive=False):
        p = a.split(".")[0]
        if keyword.lower() in p.lower():
            return p
    return None


t_color = find_tex("Color")
t_norm = find_tex("Normal")
log("贴图: color={} normal={}".format(t_color, t_norm))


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


def sample(m, tex_path, tiling, x, y, try_uv=True):
    t = expr(m, unreal.MaterialExpressionTextureSample, x, y)
    t.set_editor_property("texture", unreal.load_asset(tex_path))
    if try_uv:
        tc = expr(m, unreal.MaterialExpressionTextureCoordinate, x - 350, y + 120)
        tc.set_editor_property("u_tiling", float(tiling))
        tc.set_editor_property("v_tiling", float(tiling))
        ok = False
        for pin in ("UVs", "Coordinates", "UV", ""):
            try:
                if mel.connect_material_expressions(tc, "", t, pin):
                    log("  UV 接到 '{}'".format(pin))
                    ok = True
                    break
            except Exception:
                pass
        if not ok:
            log("  !! UV 接不上，用默认 UV0")
    return t


try:
    m = unreal.load_asset("{}/M_Sand_Final".format(MAT))
    if m is None:
        m = tools.create_asset("M_Sand_Final", MAT, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", False)

    if t_color:
        tex = sample(m, t_color, 130, -700, 0)
        # 贴图偏黄，往「白沙」拉
        pale = vec3(m, 0.86, 0.82, 0.72, -700, 320)
        lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -400, 60)
        link(tex, "RGB", lerp, "A")
        link(pale, "", lerp, "B")
        link(const(m, 0.52, -400, 260), "", lerp, "Alpha")
        mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
        log("沙地基色 = 贴图 + 白沙提亮")
    else:
        e = vec3(m, 0.82, 0.76, 0.64, -400, 0)
        mel.connect_material_property(e, "", unreal.MaterialProperty.MP_BASE_COLOR)
        log("!! 没贴图，退回纯色")

    if t_norm:
        try:
            nm = sample(m, t_norm, 130, -700, 620)
            mel.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)
            log("沙地法线贴图已接")
        except Exception as e:
            log("法线失败: {}".format(e))

    mel.connect_material_property(const(m, 0.90, -400, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.35, -400, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("M_Sand_Final 重建完成")
except Exception as e:
    log("沙地材质失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("d_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
    ("d_ground", (250.0, 3000.0, 150.0), -35.0, -90.0, 80.0),
    ("d_wide", (0.0, 7000.0, 600.0), -8.0, -90.0, 70.0),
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

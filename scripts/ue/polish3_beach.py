# -*- coding: utf-8 -*-
"""M4 第五轮：湿沙带 / 伞形改善 / 远景沙丘 / 远处人群 / 景深"""

import unreal

log = lambda m: unreal.log("[P7] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p7_done.txt"

MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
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


def flat_mat(name, rgb, rough=0.85, spec=0.2):
    path = "{}/{}".format(MAT, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    m = AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.connect_material_property(C3(m, rgb, -400, 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(CF(m, rough, -400, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(CF(m, spec, -400, 300), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    return m


def spawn(name, shape, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None):
    mesh = unreal.load_asset("/Engine/BasicShapes/{}".format(shape))
    if not mesh:
        log("缺形状 {}".format(shape)); return None
    a = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(*loc),
        unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label(name)
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(*scale))
    if mat:
        smc.set_material(0, mat)
    return a


# ---------------- 清理上一版的临时物件 ----------------
try:
    for a in all_actors():
        lb = a.get_actor_label()
        if lb.startswith("Extra_") or lb.startswith("Dune") or lb.startswith("Person") \
           or lb.startswith("WetSand") or lb in ("Foam_Line",):
            a.destroy_actor()
    log("旧临时物件已清理")
except Exception as e:
    log("清理失败: {}".format(e))

m_wood = unreal.load_asset("{}/M_Wood".format(MAT))
m_fabric = unreal.load_asset("{}/M_Fabric".format(MAT))
m_sand = unreal.load_asset("{}/M_Sand_Final".format(MAT))
m_wet = flat_mat("M_Sand_Wet", (0.62, 0.55, 0.42), 0.6, 0.35)

# ---------------- 1. 湿沙带（水面附近更深） ----------------
try:
    spawn("WetSand", "Cube", (0, 260, -2), (0, 0, 0), (300, 9, 0.01), m_wet)
    log("湿沙带就绪")
except Exception as e:
    log("湿沙失败: {}".format(e))

# ---------------- 2. 伞：更扁更宽 + 顶球 ----------------
try:
    for tag, cx, cy in [("A", 700, 3200), ("B", -1100, 3100)]:
        spawn("Extra_{}_Pole".format(tag), "Cylinder", (cx, cy, 120), (0, 0, 0), (0.055, 0.055, 2.4), m_wood)
        spawn("Extra_{}_Canopy".format(tag), "Cone", (cx, cy, 268), (0, 0, 0), (4.2, 4.2, 0.9), m_fabric)
        spawn("Extra_{}_Finial".format(tag), "Sphere", (cx, cy, 312), (0, 0, 0), (0.12, 0.12, 0.12), m_wood)
    log("两把伞已改善")
except Exception as e:
    log("伞失败: {}".format(e))

# ---------------- 3. 远景沙丘 ----------------
try:
    dunes = [(-3500, 9500, 2600, 1200, 260), (-800, 10500, 3200, 1500, 320),
             (2600, 9800, 2800, 1300, 240), (5000, 11200, 3000, 1600, 300),
             (-6000, 10800, 2600, 1400, 280)]
    for i, (x, y, sx, sy, sz) in enumerate(dunes):
        spawn("Dune{}".format(i), "Sphere", (x, y, -sz * 0.55), (0, 0, 0),
              (sx / 100.0, sy / 100.0, sz / 50.0), m_sand)
    log("远景沙丘 5 座")
except Exception as e:
    log("沙丘失败: {}".format(e))

# ---------------- 4. 远处人群（低模剪影） ----------------
try:
    colors = [("M_P1", (0.85, 0.35, 0.35)), ("M_P2", (0.30, 0.45, 0.75)),
              ("M_P3", (0.90, 0.85, 0.60)), ("M_P4", (0.45, 0.70, 0.50))]
    people = [(1900, 1500), (2300, 1300), (-1800, 1700), (-2300, 1450), (900, 900)]
    for i, (px, py) in enumerate(people):
        m_body = flat_mat(colors[i % len(colors)][0], colors[i % len(colors)][1])
        h = 1.0 + (i % 3) * 0.08
        spawn("Person{}_Body".format(i), "Cylinder", (px, py, 55 * h), (0, 0, i * 25),
              (0.28, 0.28, 1.1 * h), m_body)
        spawn("Person{}_Head".format(i), "Sphere", (px, py, 120 * h), (0, 0, 0),
              (0.19, 0.19, 0.21), flat_mat("M_SkinP", (0.88, 0.74, 0.62)))
    log("远处人群 5 人")
except Exception as e:
    log("人群失败: {}".format(e))

# ---------------- 5. 景深（远处虚化） ----------------
try:
    for a in all_actors():
        if a.get_class().get_name() == "PostProcessVolume":
            s = a.get_editor_property("settings")
            for k, v in [("override_depth_of_field_focal_distance", True),
                         ("depth_of_field_focal_distance", 550.0),
                         ("override_depth_of_field_fstop", True),
                         ("depth_of_field_fstop", 5.6),
                         ("override_depth_of_field_sensor_width", True),
                         ("depth_of_field_sensor_width", 40.0)]:
                try:
                    s.set_editor_property(k, v)
                except Exception:
                    pass
            a.set_editor_property("settings", s)
            log("景深：f/5.6 对焦 5.5 米")
except Exception as e:
    log("景深失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("beach_main", (250.0, 4720.0, 200.0), -7.0, -90.0, 75.0),
    ("beach_life", (300.0, 3000.0, 170.0), -6.0, -90.0, 85.0),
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
        log("截图失败: {}".format(e))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

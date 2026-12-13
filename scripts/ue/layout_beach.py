# -*- coding: utf-8 -*-
"""M4 第十轮：清空所有道具，按统一比例尺重新布局"""

import unreal

log = lambda m: unreal.log("[GOOD] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
MESH = "/Game/Environment/Meshes"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\good_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())

m_wood = unreal.load_asset("{}/M_Wood".format(MAT))
m_fabric = unreal.load_asset("{}/M_Fabric".format(MAT))
m_ball = unreal.load_asset("{}/M_Ball".format(MAT))
m_coco = unreal.load_asset("{}/M_Coconut".format(MAT))
m_leaf = unreal.load_asset("{}/M_Leaf".format(MAT))


def basic(name, shape, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None):
    mesh = unreal.load_asset("/Engine/BasicShapes/{}".format(shape))
    if not mesh:
        return None
    a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc),
                                         unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label(name)
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(*scale))
    if mat:
        smc.set_material(0, mat)
    return a


def kenney(name, mesh_name, loc, yaw=0.0, scale=1.0):
    mesh = unreal.load_asset("{}/{}".format(MESH, mesh_name))
    if not mesh:
        log("缺模型 {}".format(mesh_name)); return None
    a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc),
                                         unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    a.set_actor_label(name)
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    return a


# ---------------- 1. 清空旧道具（保留地面/海/灯/后处理/出生点）----------------
keep = {"Ground_Sand", "Sea", "Sun", "SkyAtmosphere", "SkyLight", "HeightFog",
        "GlobalPPL", "Clouds", "PlayerStart"}
try:
    removed = 0
    for a in all_actors():
        if a.get_actor_label() not in keep and a.get_class().get_name() in ("StaticMeshActor",):
            a.destroy_actor(); removed += 1
    log("清掉 {} 个旧道具".format(removed))
except Exception as e:
    log("清理失败: {}".format(e))

# ---------------- 2. 遮阳伞（两把）----------------
def umbrella(tag, cx, cy):
    basic("{}_Pole".format(tag), "Cylinder", (cx, cy, 110), (0, 0, 0), (0.055, 0.055, 2.2), m_wood)
    basic("{}_Canopy".format(tag), "Cone", (cx, cy, 258), (0, 0, 0), (4.6, 4.6, 0.85), m_fabric)
    basic("{}_Finial".format(tag), "Sphere", (cx, cy, 300), (0, 0, 0), (0.10, 0.10, 0.10), m_wood)


try:
    umbrella("UmbA", 700, 3050)
    umbrella("UmbB", -950, 3150)
    log("两把伞放置完成（伞面直径 4.6m，高 3m）")
except Exception as e:
    log("伞失败: {}".format(e))

# ---------------- 3. 躺椅（A 伞下，朝向大海）----------------
try:
    for i, (dx, dy) in enumerate([(-28, -78), (-28, 78), (28, -78), (28, 78)]):
        basic("DeckA_Leg{}".format(i), "Cube", (700 + dx, 3300 + dy, 22), (0, 0, 0), (0.055, 0.055, 0.44), m_wood)
    basic("DeckA_Frame", "Cube", (700, 3300, 46), (0, 0, 0), (0.70, 1.92, 0.05), m_wood)
    basic("DeckA_Cushion", "Cube", (700, 3300, 54), (0, 0, 0), (0.64, 1.84, 0.06), m_fabric)
    # 靠背：绕 Y 轴后仰 30°，厚度在 Y 轴
    basic("DeckA_Back", "Cube", (700, 3202, 78), (0, -30, 0), (0.64, 0.06, 0.72), m_fabric)
    log("躺椅（带靠背）完成")
except Exception as e:
    log("躺椅失败: {}".format(e))

# ---------------- 4. Kenney：长椅 + 椰子树 + 岩石 ----------------
try:
    kenney("BenchB", "benchCushionLow", (-950, 3400, 0), -90, 3.6)
    log("长椅放在 B 伞下")
except Exception as e:
    log("长椅失败: {}".format(e))

try:
    kenney("KenneyPalm0", "tree_palmDetailedTall", (2000, 4300, 0), 15, 4.0)
    kenney("KenneyPalm1", "tree_palmBend", (-2100, 3900, 0), 40, 4.2)
    kenney("KenneyPalm2", "tree_palm", (1300, 5800, 0), -25, 3.8)
    log("三棵椰子树（高约 5m）")
except Exception as e:
    log("椰子树失败: {}".format(e))

try:
    kenney("Rock0", "rock_largeA", (2600, 500, 0), 20, 4.0)
    kenney("Rock1", "rock_largeA", (-2400, 700, 0), 110, 3.2)
    kenney("Rock2", "rock_largeA", (3400, 1600, 0), 65, 2.6)
    log("三块岩石")
except Exception as e:
    log("岩石失败: {}".format(e))

# ---------------- 5. 小道具 ----------------
try:
    basic("Ball", "Sphere", (430, 3420, 16), (0, 0, 0), (0.32, 0.32, 0.32), m_ball)
    basic("Coconut0", "Sphere", (2000 + 60, 4300 + 40, 10), (0, 0, 0), (0.15, 0.15, 0.15), m_coco)
    basic("Coconut1", "Sphere", (2000 - 40, 4300 + 90, 10), (0, 0, 0), (0.13, 0.13, 0.13), m_coco)
    basic("FoamLine", "Cube", (0, 60, -6), (0, 0, 0), (300, 5, 0.02), m_fabric)
    log("沙滩球 / 椰子 / 海沫")
except Exception as e:
    log("小道具失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

# ---------------- 6. 三个视角截图 ----------------
VIEWS = [
    ("view_play", (250.0, 4900.0, 215.0), -8.0, -90.0, 70.0),
    ("view_wide", (0.0, 6500.0, 420.0), -14.0, -90.0, 65.0),
    ("view_umb", (1500.0, 4200.0, 180.0), -8.0, -125.0, 65.0),
]
for name, loc, pitch, yaw, fov in VIEWS:
    try:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc),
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

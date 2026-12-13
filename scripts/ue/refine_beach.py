# -*- coding: utf-8 -*-
"""M4 第二轮（重写版）：躺椅/椰子树/软阴影/海面/云 + 自动截图"""

import unreal

log = lambda m: unreal.log("[R3] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT_DIR = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
SENTINEL = OUT + "\\r3_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()


def all_actors():
    return list(unreal.EditorLevelLibrary.get_all_level_actors())


def spawn(name, shape, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None):
    mesh = unreal.load_asset("/Engine/BasicShapes/{}".format(shape))
    if mesh is None:
        log("缺形状 {}".format(shape))
        return None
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


def make_material(name, color, roughness=0.9, specular=0.2):
    path = "{}/{}".format(MAT_DIR, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if not mat:
        return None
    mel = unreal.MaterialEditingLibrary
    b = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    b.set_editor_property("constant", unreal.LinearColor(color[0], color[1], color[2], 1.0))
    mel.connect_material_property(b, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 150)
    r.set_editor_property("r", roughness)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    s = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 250)
    s.set_editor_property("r", specular)
    mel.connect_material_property(s, "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    log("新材质: {}".format(name))
    return mat


# ---------------- 1. 清理旧道具 ----------------
try:
    for a in all_actors():
        lb = a.get_actor_label()
        if lb.startswith("Chair_") or lb.startswith("Palm") or lb.startswith("Lounger") or lb == "Foam_Line":
            a.destroy_actor()
    log("旧道具已清理")
except Exception as e:
    log("清理失败: {}".format(e))

m_wood = unreal.load_asset("{}/M_Wood".format(MAT_DIR))
m_leaf = unreal.load_asset("{}/M_Leaf".format(MAT_DIR))
m_trunk = unreal.load_asset("{}/M_Trunk".format(MAT_DIR))
m_fabric = unreal.load_asset("{}/M_Fabric".format(MAT_DIR))

# ---------------- 2. 躺椅 ----------------
try:
    spawn("Lounger_Seat", "Cube", (300, 3200, 50), (0, -6, 0), (0.68, 1.9, 0.07), m_wood)
    spawn("Lounger_Back", "Cube", (300, 3112, 92), (0, -52, 0), (0.68, 0.80, 0.07), m_wood)
    for i, (dx, dy) in enumerate([(-30, -80), (-30, 80), (30, -80), (30, 80)]):
        spawn("Lounger_Leg{}".format(i), "Cube", (300 + dx, 3200 + dy, 24), (0, 0, 0), (0.06, 0.06, 0.48), m_wood)
    log("躺椅重建完成")
except Exception as e:
    log("躺椅失败: {}".format(e))

# ---------------- 3. 椰子树 ----------------
try:
    for idx, (px, py) in enumerate([(900, 3900), (-900, 4100), (1600, 5600)]):
        h = 5.0 + idx * 0.6
        spawn("Palm{}_Trunk".format(idx), "Cylinder", (px, py, h * 50), (0, 0, idx * 7), (0.26, 0.26, h), m_trunk)
        for k in range(7):
            spawn("Palm{}_Leaf{}".format(idx, k), "Cone",
                  (px, py, h * 100 + 30), (0, 35, k * 51.4), (1.0, 1.0, 2.4), m_leaf)
    log("椰子树完成")
except Exception as e:
    log("椰子树失败: {}".format(e))

# ---------------- 4. 海沫 ----------------
try:
    spawn("Foam_Line", "Cube", (0, 30, -10), (0, 0, 0), (300, 6, 0.02), m_fabric)
    log("海沫完成")
except Exception as e:
    log("海沫失败: {}".format(e))

# ---------------- 5. 光照 ----------------
try:
    for a in all_actors():
        cn = a.get_class().get_name()
        if cn == "DirectionalLight":
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            c.set_editor_property("intensity", 8.0)
            try:
                c.set_editor_property("light_source_angle", 2.5)
            except Exception:
                pass
        elif cn == "SkyLight":
            c = a.get_component_by_class(unreal.SkyLightComponent)
            c.set_editor_property("intensity", 1.6)
    log("光照调整完成")
except Exception as e:
    log("光照失败: {}".format(e))

# ---------------- 6. 云 ----------------
try:
    if not any(a.get_class().get_name() == "VolumetricCloud" for a in all_actors()):
        c = actor_sub.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 3000))
        c.set_actor_label("Clouds")
        log("体积云已添加")
    else:
        log("体积云已存在")
except Exception as e:
    log("云失败: {}".format(e))

# ---------------- 7. 海面换成更深的蓝 ----------------
try:
    m_sea_new = make_material("M_Sea2", (0.010, 0.16, 0.30), roughness=0.06, specular=0.55)
    for a in all_actors():
        if a.get_actor_label() == "Sea" and m_sea_new:
            a.static_mesh_component.set_material(0, m_sea_new)
    log("海面调色完成")
except Exception as e:
    log("海面调色失败: {}".format(e))

# ---------------- 8. 保存 ----------------
try:
    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("保存: {}".format(saved))
except Exception as e:
    log("保存失败: {}".format(e))

# ---------------- 9. 截图 ----------------
for name, loc, pitch, yaw, fov in [
    ("beach_main", (0.0, 5200.0, 210.0), -6.0, -90.0, 78.0),
    ("beach_props", (900.0, 4200.0, 180.0), -10.0, -125.0, 70.0),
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
        log("截图: {}".format(name))
    except Exception as e:
        log("截图 {} 失败: {}".format(name, e))

try:
    open(SENTINEL, "w").write("ok")
except Exception as e:
    log("哨兵写入失败: {}".format(e))

log("全部完成")

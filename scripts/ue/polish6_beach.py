# -*- coding: utf-8 -*-
"""M4 第八轮：降曝光 / 修躺椅靠背 / 重做远景人 / 海面扩展到 2km / 带角色的截图"""

import unreal

log = lambda m: unreal.log("[P10] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p10_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())


def spawn(name, shape, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None):
    mesh = unreal.load_asset("/Engine/BasicShapes/{}".format(shape))
    if not mesh:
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


m_wood = unreal.load_asset("{}/M_Wood".format(MAT))
m_sand = unreal.load_asset("{}/M_Sand_Final".format(MAT))

# ---------------- 1. 躺椅靠背重做（厚度在 Y 轴） ----------------
try:
    for a in all_actors():
        if a.get_actor_label() == "Lounger_Back":
            a.destroy_actor()
    spawn("Lounger_Back", "Cube", (300, 3105, 92), (0, -20, 0), (0.68, 0.07, 0.85), m_wood)
    log("躺椅靠背已重做（厚 7cm，后仰 20°）")
except Exception as e:
    log("靠背失败: {}".format(e))

# ---------------- 2. 远景人：更合理的比例 ----------------
try:
    for a in all_actors():
        lb = a.get_actor_label()
        if lb.startswith("Person"):
            a.destroy_actor()
    body_colors = [(0.86, 0.36, 0.36), (0.32, 0.46, 0.76), (0.92, 0.86, 0.60), (0.46, 0.72, 0.52)]
    m_skin = unreal.load_asset("{}/M_SkinP".format(MAT))
    for i, (px, py) in enumerate([(1400, 1300), (1900, 1100), (-1500, 1500), (-2100, 1250)]):
        c = body_colors[i]
        path = "{}/M_Person{}".format(MAT, i)
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            m_body = unreal.load_asset(path)
        else:
            m_body = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                "M_Person{}".format(i), MAT, unreal.Material, unreal.MaterialFactoryNew())
            e = unreal.MaterialEditingLibrary.create_material_expression(
                m_body, unreal.MaterialExpressionConstant3Vector, -400, 0)
            e.set_editor_property("constant", unreal.LinearColor(c[0], c[1], c[2], 1.0))
            unreal.MaterialEditingLibrary.connect_material_property(
                e, "", unreal.MaterialProperty.MP_BASE_COLOR)
            unreal.MaterialEditingLibrary.recompile_material(m_body)
            unreal.EditorAssetLibrary.save_loaded_asset(m_body, only_if_is_dirty=False)
        # 躯干：粗一点的圆柱，高 160cm
        spawn("Person{}_Body".format(i), "Cylinder", (px, py, 80), (0, 0, i * 30), (0.34, 0.34, 1.6), m_body)
        # 头：接在躯干顶端
        spawn("Person{}_Head".format(i), "Sphere", (px, py, 172), (0, 0, 0), (0.20, 0.20, 0.22), m_skin)
        # 腿：两根细圆柱（下半身）
        spawn("Person{}_LegL".format(i), "Cylinder", (px - 12, py, 30), (0, 0, 0), (0.12, 0.12, 0.62), m_skin)
        spawn("Person{}_LegR".format(i), "Cylinder", (px + 12, py, 30), (0, 0, 0), (0.12, 0.12, 0.62), m_skin)
    log("远景人重做（4 人，带腿和头）")
except Exception as e:
    log("人失败: {}".format(e))

# ---------------- 3. 海面扩展到 2km ----------------
try:
    for a in all_actors():
        if a.get_actor_label() == "Sea":
            a.set_actor_scale3d(unreal.Vector(2000, 2000, 1))
            a.set_actor_location(unreal.Vector(0, -100000, -25), False, False)
    log("海面扩展到 2km")
except Exception as e:
    log("海面失败: {}".format(e))

# ---------------- 4. 曝光回调 ----------------
try:
    for a in all_actors():
        if a.get_class().get_name() == "PostProcessVolume":
            s = a.get_editor_property("settings")
            for k, v in [("override_exposure_compensation", True), ("exposure_compensation", 0.2),
                         ("override_bloom_intensity", True), ("bloom_intensity", 0.35),
                         ("override_auto_exposure_min_brightness", True), ("auto_exposure_min_brightness", 0.0),
                         ("override_auto_exposure_max_brightness", True), ("auto_exposure_max_brightness", 0.0)]:
                try:
                    s.set_editor_property(k, v)
                except Exception:
                    pass
            a.set_editor_property("settings", s)
            log("曝光回调到 +0.2，EV 锁定 0")
except Exception as e:
    log("曝光失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

# ---------------- 5. 临时放一个角色再截图 ----------------
temp_char = None
try:
    bp = unreal.load_asset("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter")
    if bp:
        cls = bp.generated_class()
        temp_char = actor_sub.spawn_actor_from_class(
            cls, unreal.Vector(250, 4200, 110), unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0))
        log("临时角色已放置: {}".format(temp_char.get_name() if temp_char else None))
except Exception as e:
    log("临时角色失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("gameplay_back", (250.0, 4900.0, 210.0), -8.0, -90.0, 70.0),
    ("portrait_front", (250.0, 3300.0, 165.0), -4.0, 90.0, 60.0),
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

if temp_char:
    try:
        temp_char.destroy_actor()
        log("临时角色已清理")
    except Exception as e:
        log("清理失败: {}".format(e))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

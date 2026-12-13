# -*- coding: utf-8 -*-
"""
M4：用脚本搭建海滩场景（程序化，不依赖任何外部资产）

生成：
  /Game/Materials/M_Sand, M_Sea, M_Wood, M_Fabric, M_Leaf, M_Trunk
  /Game/Maps/L_Beach

用法：
    UnrealEditor-Cmd.exe DreamBeach.uproject -run=pythonscript -script="build_beach.py" -unattended -nosplash
"""

import unreal

MAP_PATH = "/Game/Maps/L_Beach"
MAT_DIR = "/Game/Materials"

BASIC = "/Engine/BasicShapes/{}"

log = lambda m: unreal.log("[BEACH] {}".format(m))


# ----------------------------------------------------------------- helpers
def make_material(name, color, roughness=0.9, specular=0.2, emissive=0.0):
    path = "{}/{}".format(MAT_DIR, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if not mat:
        log("创建材质失败: {}".format(name))
        return None

    mel = unreal.MaterialEditingLibrary
    base = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", unreal.LinearColor(color[0], color[1], color[2], 1.0))
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 150)
    r.set_editor_property("r", roughness)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)

    s = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 250)
    s.set_editor_property("r", specular)
    mel.connect_material_property(s, "", unreal.MaterialProperty.MP_SPECULAR)

    if emissive > 0.0:
        e = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 350)
        e.set_editor_property("constant", unreal.LinearColor(color[0] * emissive, color[1] * emissive,
                                                            color[2] * emissive, 1.0))
        mel.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    log("材质就绪: {}".format(name))
    return mat


def spawn_mesh(actor_sub, name, shape, location, rotation=(0, 0, 0), scale=(1, 1, 1), material=None):
    mesh = unreal.load_asset(BASIC.format(shape))
    if mesh is None:
        log("  找不到基础形状: {}".format(shape))
        return None
    sma = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*location),
                                           unreal.Rotator(*rotation))
    if sma is None:
        return None
    sma.set_actor_label(name)
    smc = sma.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    sma.set_actor_scale3d(unreal.Vector(*scale))
    if material is not None:
        smc.set_material(0, material)
    return sma


# ----------------------------------------------------------------- 主流程
def main():
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

    # ---------- 材质 ----------
    if not unreal.EditorAssetLibrary.does_directory_exist(MAT_DIR):
        unreal.EditorAssetLibrary.make_directory(MAT_DIR)

    m_sand = make_material("M_Sand", (0.86, 0.77, 0.58), roughness=0.95, specular=0.15)
    m_sea = make_material("M_Sea", (0.02, 0.30, 0.46), roughness=0.08, specular=0.6)
    m_wood = make_material("M_Wood", (0.36, 0.23, 0.13), roughness=0.8, specular=0.25)
    m_fabric = make_material("M_Fabric", (0.96, 0.95, 0.92), roughness=0.9, specular=0.2)
    m_leaf = make_material("M_Leaf", (0.12, 0.42, 0.18), roughness=0.7, specular=0.2)
    m_trunk = make_material("M_Trunk", (0.42, 0.32, 0.20), roughness=0.85, specular=0.2)

    # ---------- 新关卡 ----------
    log("创建关卡 {}".format(MAP_PATH))
    les.new_level(MAP_PATH)

    # ---------- 天空与光 ----------
    sun = actor_sub.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 1000),
                                           unreal.Rotator(-35, 40, 0))
    sun.set_actor_label("Sun")
    sun_comp = sun.get_component_by_class(unreal.DirectionalLightComponent)
    if sun_comp:
        sun_comp.set_editor_property("intensity", 6.0)
        sun_comp.set_editor_property("light_color", unreal.Color(255, 244, 226, 255))
        sun_comp.set_editor_property("atmosphere_sun_light", True)
        sun_comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    log("太阳灯就绪")

    sky_atmo = actor_sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    sky_atmo.set_actor_label("SkyAtmosphere")
    log("大气就绪")

    sky_light = actor_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
    sky_light.set_actor_label("SkyLight")
    sl_comp = sky_light.get_component_by_class(unreal.SkyLightComponent)
    if sl_comp:
        sl_comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        sl_comp.set_editor_property("real_time_capture", True)
        sl_comp.set_editor_property("intensity", 1.0)
    log("天空光就绪")

    fog = actor_sub.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    fog.set_actor_label("HeightFog")
    fog_comp = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    if fog_comp:
        try:
            fog_comp.set_editor_property("fog_density", 0.008)
            fog_comp.set_editor_property("fog_height_falloff", 0.15)
        except Exception as e:
            log("雾参数设置跳过: {}".format(e))
    log("高度雾就绪")

    # ---------- 后处理 ----------
    ppv = actor_sub.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_actor_label("GlobalPPL")
    ppv.set_editor_property("unbound", True)
    settings = ppv.get_editor_property("settings")
    try:
        settings.set_editor_property("override_bloom_intensity", True)
        settings.set_editor_property("bloom_intensity", 0.35)
        settings.set_editor_property("override_vignette_intensity", True)
        settings.set_editor_property("vignette_intensity", 0.25)
        settings.set_editor_property("override_auto_exposure_min_brightness", True)
        settings.set_editor_property("auto_exposure_min_brightness", -1.0)
        settings.set_editor_property("override_auto_exposure_max_brightness", True)
        settings.set_editor_property("auto_exposure_max_brightness", -1.0)
        ppv.set_editor_property("settings", settings)
        log("后处理就绪")
    except Exception as e:
        log("后处理参数部分失败: {}".format(e))

    # ---------- 沙地 ----------
    # 基础 Plane 是 100x100cm，缩放 120 -> 120m
    spawn_mesh(actor_sub, "Ground_Sand", "Plane", (0, 6000, 0), (0, 0, 0), (120, 120, 1), m_sand)
    log("沙地就绪")

    # ---------- 海面 ----------
    spawn_mesh(actor_sub, "Sea", "Plane", (0, -15000, -25), (0, 0, 0), (300, 300, 1), m_sea)
    log("海面就绪")

    # ---------- 遮阳伞（伞杆 + 伞面）----------
    spawn_mesh(actor_sub, "Umbrella_Pole", "Cylinder", (700, 3200, 130), (0, 0, 0), (0.06, 0.06, 2.6), m_wood)
    spawn_mesh(actor_sub, "Umbrella_Top", "Cone", (700, 3200, 300), (0, 0, 0), (3.2, 3.2, 1.2), m_fabric)
    log("遮阳伞就绪")

    # ---------- 躺椅（座面 + 靠背 + 椅腿）----------
    spawn_mesh(actor_sub, "Chair_Seat", "Cube", (300, 3200, 55), (0, 0, 0), (0.7, 1.9, 0.08), m_wood)
    spawn_mesh(actor_sub, "Chair_Back", "Cube", (300, 2350, 95), (-35, 0, 0), (0.7, 0.1, 1.1), m_wood)
    for i, (dx, dy) in enumerate([(-30, -80), (-30, 80), (30, -80), (30, 80)]):
        spawn_mesh(actor_sub, "Chair_Leg{}".format(i), "Cube",
                   (300 + dx, 3200 + dy, 27), (0, 0, 0), (0.07, 0.07, 0.55), m_wood)
    log("躺椅就绪")

    # ---------- 椰子树 ----------
    palms = [(2200, 4200), (-1800, 5200)]
    for idx, (px, py) in enumerate(palms):
        spawn_mesh(actor_sub, "Palm{}_Trunk".format(idx), "Cylinder",
                   (px, py, 260), (0, 0, 0), (0.28, 0.28, 5.2), m_trunk)
        for k in range(6):
            angle = k * 60
            spawn_mesh(actor_sub, "Palm{}_Leaf{}".format(idx, k), "Cone",
                       (px, py, 540), (25, angle, 0), (1.1, 1.1, 2.6), m_leaf)
    log("椰子树就绪")

    # ---------- 出生点 ----------
    ps = actor_sub.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, 4600, 100),
                                          unreal.Rotator(0, -90, 0))
    ps.set_actor_label("PlayerStart")
    log("出生点就绪")

    # ---------- 保存 ----------
    saved = les.save_current_level()
    log("保存关卡: {}".format(saved))
    unreal.EditorAssetLibrary.save_directory("/Game/Materials", only_if_is_dirty=False, recursive=True)
    log("完成")


main()

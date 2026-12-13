# -*- coding: utf-8 -*-
"""
M4 第三轮：沙纹 / 海面渐层 / 道具丰富 / 构图 / 调色
每段独立 try，最后自动截图
"""

import unreal

log = lambda m: unreal.log("[P5] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p5_done.txt"

MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())


def N(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def C3(mat, rgb, x, y):
    e = N(mat, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return e


def CF(mat, v, x, y):
    e = N(mat, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v)
    return e


def LK(src, out, dst, pin):
    try:
        MEL.connect_material_expressions(src, out, dst, pin)
        return True
    except Exception as e:
        log("  连线失败 {}->{}: {}".format(out, pin, e))
        return False


def LP(mat, x, y):
    return N(mat, unreal.MaterialExpressionLinearInterpolate, x, y)


def new_mat(name):
    path = "{}/{}".format(MAT, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    return AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())


def finish(mat, rough, spec):
    r = CF(mat, rough, -300, 300)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    s = CF(mat, spec, -300, 400)
    MEL.connect_material_property(s, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)


# ------------------------------------------------------------ 1. 沙地：噪波沙纹
def make_sand():
    m = new_mat("M_Sand_Polished")
    if not m:
        return None
    dark = C3(m, (0.78, 0.68, 0.48), -900, -100)
    light = C3(m, (0.93, 0.85, 0.67), -900, 100)
    noise = N(m, unreal.MaterialExpressionNoise, -900, 300)
    try:
        noise.set_editor_property("scale", 0.004)
        noise.set_editor_property("quality", 1)
    except Exception as e:
        log("  噪波参数: {}".format(e))
    lerp = LP(m, -500, 0)
    LK(dark, "", lerp, "A")
    LK(light, "", lerp, "B")
    LK(noise, "", lerp, "Alpha")
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    finish(m, 0.95, 0.12)
    log("沙地材质：噪波沙纹")
    return m


# ------------------------------------------------------------ 2. 海面：近浅远深
def make_sea():
    m = new_mat("M_Sea_Polished")
    if not m:
        return None
    deep = C3(m, (0.008, 0.12, 0.26), -1100, -150)
    shallow = C3(m, (0.05, 0.42, 0.55), -1100, 50)

    wp = N(m, unreal.MaterialExpressionWorldPosition, -1500, 300)
    mask = N(m, unreal.MaterialExpressionComponentMask, -1250, 300)
    try:
        mask.set_editor_property("r", False)
        mask.set_editor_property("g", True)
        mask.set_editor_property("b", False)
        mask.set_editor_property("a", False)
    except Exception as e:
        log("  掩码参数: {}".format(e))
    LK(wp, "", mask, "Input")

    # 负 Y 越远越深：先取负，再除以距离做 0..1 渐变
    neg = N(m, unreal.MaterialExpressionMultiply, -1050, 300)
    LK(mask, "", neg, "A")
    LK(CF(m, -1.0, -1250, 420), "", neg, "B")

    div = N(m, unreal.MaterialExpressionDivide, -880, 300)
    LK(neg, "", div, "A")
    LK(CF(m, 20000.0, -1050, 480), "", div, "B")

    sat = N(m, unreal.MaterialExpressionSaturate, -700, 300)
    LK(div, "", sat, "Input")

    lerp = LP(m, -500, 100)
    LK(deep, "", lerp, "A")
    LK(shallow, "", lerp, "B")
    LK(sat, "", lerp, "Alpha")
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    finish(m, 0.05, 0.6)
    log("海面材质：近浅远深")
    return m


# ------------------------------------------------------------ 道具
def spawn(name, shape, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None):
    mesh = unreal.load_asset("/Engine/BasicShapes/{}".format(shape))
    if not mesh:
        return None
    a = actors_sub.spawn_actor_from_class(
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


def flat_mat(name, rgb, rough=0.8, spec=0.2):
    path = "{}/{}".format(MAT, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    m = AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.connect_material_property(C3(m, rgb, -400, 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    return m


# ------------------------------------------------------------ 主流程
try:
    m_sand = make_sand()
    m_sea = make_sea()
    for a in all_actors():
        lb = a.get_actor_label()
        if lb == "Ground_Sand" and m_sand:
            a.static_mesh_component.set_material(0, m_sand)
        elif lb == "Sea" and m_sea:
            a.static_mesh_component.set_material(0, m_sea)
    log("地面与海面材质已替换")
except Exception as e:
    log("材质替换失败: {}".format(e))

# 道具
try:
    for a in all_actors():
        lb = a.get_actor_label()
        if lb.startswith("Extra_") or lb.startswith("Ball") or lb.startswith("Coconut") or lb.startswith("Towel"):
            a.destroy_actor()

    m_wood = unreal.load_asset("{}/M_Wood".format(MAT))
    m_fabric = unreal.load_asset("{}/M_Fabric".format(MAT))
    m_ball = flat_mat("M_Ball", (0.85, 0.16, 0.14), 0.6, 0.3)
    m_towel = flat_mat("M_Towel", (0.20, 0.55, 0.72), 0.9, 0.2)
    m_coco = flat_mat("M_Coconut", (0.30, 0.20, 0.10), 0.85, 0.15)

    # 第二把伞（左侧）
    spawn("Extra_UmbrellaPole", "Cylinder", (-1100, 3100, 130), (0, 0, 0), (0.06, 0.06, 2.6), m_wood)
    spawn("Extra_UmbrellaTop", "Cone", (-1100, 3100, 300), (0, 0, 0), (3.6, 3.6, 1.3), m_fabric)

    # 沙滩浴巾
    spawn("Towel", "Cube", (-1100, 3100, 5), (0, 0, 15), (0.9, 2.0, 0.02), m_towel)

    # 沙滩球
    spawn("Ball", "Sphere", (620, 3620, 18), (0, 0, 0), (0.34, 0.34, 0.34), m_ball)

    # 椰子两个
    spawn("Coconut0", "Sphere", (900 + 40, 3900 + 60, 12), (0, 0, 0), (0.16, 0.16, 0.16), m_coco)
    spawn("Coconut1", "Sphere", (900 - 50, 3900 + 30, 12), (0, 0, 0), (0.14, 0.14, 0.14), m_coco)
    log("道具：第二把伞 / 浴巾 / 沙滩球 / 椰子")
except Exception as e:
    log("道具失败: {}".format(e))

# 出生点：站到伞旁边，面朝大海
try:
    for a in all_actors():
        if a.get_class().get_name() == "PlayerStart":
            a.set_actor_location(unreal.Vector(250, 3800, 100), False, False)
            a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0), False)
    log("出生点已移到伞旁")
except Exception as e:
    log("出生点失败: {}".format(e))

# 后处理：提亮 + 暖色
try:
    for a in all_actors():
        if a.get_class().get_name() == "PostProcessVolume":
            s = a.get_editor_property("settings")
            for k, v in [("override_exposure_compensation", True), ("exposure_compensation", 0.8),
                         ("override_bloom_intensity", True), ("bloom_intensity", 0.55),
                         ("override_white_temp", True), ("white_temp", 5800.0),
                         ("override_color_saturation", True), ("color_saturation", 1.15),
                         ("override_vignette_intensity", True), ("vignette_intensity", 0.3)]:
                try:
                    s.set_editor_property(k, v)
                except Exception:
                    pass
            a.set_editor_property("settings", s)
            log("后处理：曝光 +0.8 / 色温 5800K / 饱和 1.15")
except Exception as e:
    log("后处理失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

# 截图
for name, loc, pitch, yaw, fov in [
    ("beach_main", (250.0, 4700.0, 205.0), -7.0, -90.0, 75.0),
    ("beach_side", (1400.0, 4300.0, 190.0), -8.0, -125.0, 70.0),
]:
    try:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actors_sub.spawn_actor_from_class(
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
except Exception as e:
    log("哨兵失败: {}".format(e))

log("全部完成")

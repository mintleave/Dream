# -*- coding: utf-8 -*-
"""M4 收尾：修过曝、修方向光冲突警告、换回可靠的椰子树"""

import unreal

log = lambda m: unreal.log("[FIX] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\fix_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
all_actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())

m_trunk = unreal.load_asset("{}/M_Trunk".format(MAT))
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


# ---------------- 1. 光照：降亮 + 方向光优先级 ----------------
try:
    for a in all_actors():
        cn = a.get_class().get_name()
        lb = a.get_actor_label()
        if cn == "DirectionalLight":
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            if lb == "FillLight":
                c.set_editor_property("intensity", 0.5)
                c.set_editor_property("atmosphere_sun_light", False)
                try:
                    c.set_editor_property("forward_shading_priority", 0)
                except Exception as e:
                    log("补光优先级失败: {}".format(e))
                log("补光降到 0.5，优先级 0")
            else:
                c.set_editor_property("intensity", 4.0)
                try:
                    c.set_editor_property("forward_shading_priority", 1)
                except Exception as e:
                    log("太阳优先级失败: {}".format(e))
                log("太阳降到 4.0，优先级 1")
        elif cn == "SkyLight":
            c = a.get_component_by_class(unreal.SkyLightComponent)
            c.set_editor_property("intensity", 0.9)
            log("天空光降到 0.9")
except Exception as e:
    log("光照失败: {}".format(e))

# ---------------- 2. 曝光回调 ----------------
try:
    for a in all_actors():
        if a.get_class().get_name() == "PostProcessVolume":
            s = a.get_editor_property("settings")
            for k, v in [("override_exposure_compensation", True), ("exposure_compensation", -0.4),
                         ("override_bloom_intensity", True), ("bloom_intensity", 0.3)]:
                try:
                    s.set_editor_property(k, v)
                except Exception:
                    pass
            a.set_editor_property("settings", s)
            log("曝光补偿 -0.4，Bloom 0.3")
except Exception as e:
    log("曝光失败: {}".format(e))

# ---------------- 3. 椰子树：换回程序化（圆柱树干 + 锥形叶）----------------
try:
    for a in all_actors():
        if a.get_actor_label().startswith("KenneyPalm"):
            a.destroy_actor()
    palms = [(1150, 4100, 5.2), (-1250, 3950, 4.6), (700, 5100, 4.2)]
    for idx, (px, py, h) in enumerate(palms):
        basic("Palm{}_Trunk".format(idx), "Cylinder", (px, py, h * 50), (0, 0, idx * 9),
              (0.26, 0.26, h), m_trunk)
        for k in range(8):
            basic("Palm{}_Leaf{}".format(idx, k), "Cone", (px, py, h * 100 + 25),
                  (0, 38, k * 45), (1.0, 1.0, 2.5), m_leaf)
    log("程序化椰子树 ×3（高 4.2~5.2m，每棵 8 片叶子）")
except Exception as e:
    log("椰子树失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("final_game", (250.0, 4900.0, 200.0), -6.0, -90.0, 75.0),
    ("final_umb", (1500.0, 4200.0, 175.0), -6.0, -125.0, 65.0),
]:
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
        log("截图失败: {}".format(e))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

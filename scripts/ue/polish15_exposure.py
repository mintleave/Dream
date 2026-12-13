# -*- coding: utf-8 -*-
"""M4.5 第八轮：按「运行时」画面校准曝光（SceneCapture 比实际 Play 暗约 0.6 档）
- PPV 曝光补偿 -0.4 -> -0.9
- 伞面加一点自发光，压掉锥体内表面的死黑
"""

import unreal

log = lambda m: unreal.log("[EXP] {}".format(m))
MAP = "/Game/Maps/L_Beach"
MAT = "/Game/Materials"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p19_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())
mel = unreal.MaterialEditingLibrary

# ---------------------------------------------------------------- 曝光
try:
    for a in actors():
        if a.get_class().get_name() == "PostProcessVolume":
            s = a.get_editor_property("settings")
            for k, v in [("override_exposure_compensation", True),
                         ("exposure_compensation", -0.9),
                         ("override_auto_exposure_min_brightness", True),
                         ("auto_exposure_min_brightness", 0.0),
                         ("override_auto_exposure_max_brightness", True),
                         ("auto_exposure_max_brightness", 0.0)]:
                try:
                    s.set_editor_property(k, v)
                except Exception as e:
                    log("  {} 失败: {}".format(k, e))
            a.set_editor_property("settings", s)
            log("曝光补偿 -> -0.9，EV 锁 0")
except Exception as e:
    log("曝光失败: {}".format(e))

# ---------------------------------------------------------------- 伞面自发光
try:
    m = unreal.load_asset("{}/M_Umbrella".format(MAT))
    mel.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", True)

    base = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 0)
    base.set_editor_property("constant", unreal.LinearColor(0.90, 0.88, 0.82, 1.0))
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    emis = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 200)
    emis.set_editor_property("constant", unreal.LinearColor(0.16, 0.16, 0.15, 1.0))
    mel.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    for v, prop, y in [(0.75, unreal.MaterialProperty.MP_ROUGHNESS, 380),
                       (0.25, unreal.MaterialProperty.MP_SPECULAR, 480)]:
        c = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, y)
        c.set_editor_property("r", float(v))
        mel.connect_material_property(c, "", prop)
    mel.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("伞面加了 0.16 自发光，双面")
except Exception as e:
    log("伞面失败: {}".format(e))

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("w_play", (250.0, 4900.0, 200.0), -8.0, -90.0, 78.0),
    ("w_umb", (900.0, 4200.0, 190.0), -10.0, -135.0, 80.0),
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

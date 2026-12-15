# -*- coding: utf-8 -*-
"""M6：试一下引擎自带的 Water 插件（WaterBodyOcean + WaterZone）

教程 https://openworld.gampe.com/post/109 用的是 Water 插件（外加 FluidSim 角色交互）。
先只做「看得见的水」：放一个 WaterBodyOcean 看看默认材质/波浪是什么样。
"""

import traceback
import unreal

log = lambda m: unreal.log("[OCEAN] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p60_done.txt"

try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()

    for n in ("WaterBodyOcean", "WaterBodyLake", "WaterZone", "WaterBodyComponent"):
        log("类 {}: {}".format(n, getattr(unreal, n, None)))

    cls = getattr(unreal, "WaterBodyOcean", None)
    if cls is None:
        raise RuntimeError("Water 插件没启用，找不到 WaterBodyOcean")

    # 先看看默认资产在不在
    for p in ("/Water/Materials/WaterSurface/Water_Material_Ocean",
              "/Water/Waves/GerstnerWaves_Ocean",
              "/Water/Meshes/WaterGrid"):
        a = unreal.load_asset(p)
        log("资产 {} -> {}".format(p, a.get_class().get_name() if a else None))

    ocean = actor_sub.spawn_actor_from_class(
        cls, unreal.Vector(0.0, -100000.0, -25.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    ocean.set_actor_label("Ocean")
    log("WaterBodyOcean 已放置: {}".format(ocean.get_name()))

    comp = ocean.get_component_by_class(unreal.WaterBodyComponent)
    if comp:
        names = [n for n in dir(comp) if "water" in n.lower() or "wave" in n.lower() or "ocean" in n.lower()]
        log("组件属性候选: {}".format(names[:60]))
        for k in ("water_material", "water_waves_asset", "water_mesh", "ocean_height", "water_height"):
            try:
                log("  {} = {}".format(k, comp.get_editor_property(k)))
            except Exception as e:
                pass
    else:
        log("!! 没有 WaterBodyComponent")

    # WaterZone（5.3+ 需要它来驱动波谱 / 渲染）
    zone_cls = getattr(unreal, "WaterZone", None)
    if zone_cls:
        z = actor_sub.spawn_actor_from_class(
            zone_cls, unreal.Vector(0.0, -100000.0, 0.0),
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        z.set_actor_label("WaterZone")
        log("WaterZone 已放置")
    else:
        log("没有 WaterZone 类")

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("保存完成")

    for name, loc, pitch, yaw, fov in [
        ("o_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
        ("o_wide", (0.0, 7000.0, 600.0), -6.0, -90.0, 75.0),
    ]:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actor_sub.spawn_actor_from_class(
            unreal.SceneCapture2D, unreal.Vector(*loc),
            unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
        c = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
        c.set_editor_property("texture_target", rt)
        c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property("fov_angle", fov)
        c.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, OUT, name + ".png")
        cap.destroy_actor()
        log("截图 {}".format(name))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

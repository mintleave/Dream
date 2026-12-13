# -*- coding: utf-8 -*-
"""
诊断 + 修复：把模板地图 ThirdPersonMap 的光照/曝参数抄到 L_Beach
（模板地图是被验证过亮度正常的那一个）
"""

import unreal

def log(m): unreal.log("[LIGHT] {}".format(m))

SRC = "/Game/ThirdPerson/Maps/ThirdPersonMap"
DST = "/Game/Maps/L_Beach"


def dump_world(world, title):
    log("=" * 50)
    log(title)
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    for a in actors:
        cn = a.get_class().get_name()
        if cn == "DirectionalLight":
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            log("  [太阳] {} intensity={} color={} rot={} atmosphereSun={} mobility={}".format(
                a.get_actor_label(), c.get_editor_property("intensity"),
                c.get_editor_property("light_color"), a.get_actor_rotation(),
                c.get_editor_property("atmosphere_sun_light"), c.get_editor_property("mobility")))
        elif cn == "SkyLight":
            c = a.get_component_by_class(unreal.SkyLightComponent)
            log("  [天空光] {} intensity={} realtime={} mobility={}".format(
                a.get_actor_label(), c.get_editor_property("intensity"),
                c.get_editor_property("real_time_capture"), c.get_editor_property("mobility")))
        elif cn == "PostProcessVolume":
            s = a.get_editor_property("settings")
            log("  [后处理] {} unbound={}".format(a.get_actor_label(), a.get_editor_property("unbound")))
            for k in ["auto_exposure_min_brightness", "auto_exposure_max_brightness",
                      "override_auto_exposure_min_brightness", "override_auto_exposure_max_brightness",
                      "exposure_compensation", "override_exposure_compensation",
                      "bloom_intensity", "override_bloom_intensity",
                      "auto_exposure_bias", "override_auto_exposure_bias",
                      "auto_exposure_method"]:
                try:
                    log("      {} = {}".format(k, s.get_editor_property(k)))
                except Exception:
                    pass
        elif cn == "SkyAtmosphere":
            log("  [大气] {}".format(a.get_actor_label()))
        elif cn == "ExponentialHeightFog":
            c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
            try:
                log("  [雾] density={}".format(c.get_editor_property("fog_density")))
            except Exception:
                pass


log("###### 1. 读取模板地图 ######")
unreal.EditorLoadingAndSavingUtils.load_map(SRC)
dump_world(None, "ThirdPersonMap")

log("###### 2. 读取我们的海滩 ######")
unreal.EditorLoadingAndSavingUtils.load_map(DST)
dump_world(None, "L_Beach")

log("###### 3. 应用修复 ######")
actors = unreal.EditorLevelLibrary.get_all_level_actors()
for a in actors:
    cn = a.get_class().get_name()
    if cn == "DirectionalLight":
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        c.set_editor_property("intensity", 10.0)
        log("太阳强度 -> 10.0")
    elif cn == "SkyLight":
        c = a.get_component_by_class(unreal.SkyLightComponent)
        c.set_editor_property("intensity", 1.0)
        c.set_editor_property("real_time_capture", True)
        log("天空光强度 -> 1.0")
    elif cn == "PostProcessVolume":
        s = a.get_editor_property("settings")
        try:
            s.set_editor_property("override_exposure_compensation", True)
            s.set_editor_property("exposure_compensation", 1.0)
            s.set_editor_property("override_auto_exposure_min_brightness", False)
            s.set_editor_property("override_auto_exposure_max_brightness", False)
            a.set_editor_property("settings", s)
            log("后处理：去掉强制曝光覆盖，曝光补偿 -> 1.0")
        except Exception as e:
            log("后处理修复失败: {}".format(e))

saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
log("保存: {}".format(saved))
log("完成")

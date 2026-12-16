# -*- coding: utf-8 -*-
"""Water 插件水面调参（在 water44_landscape.py 建好的场景上调，不重建地形）。

环境变量（都可选，不传就不动）：
  DREAM_MIC2="sw:Enable Ocean Foam=1;sc:Water Roughness=0.03;vec:Absorption=8,80,160,6"
      —— 改 /Game/Environment/Water/MI_Ocean_Beach_Landscape 并落盘
  DREAM_MASK_DEPTH="500"
      —— Ocean 的 target_wave_mask_depth（浪在浅水里的衰减范围，越小浪越靠近岸边）
  DREAM_WAVES="num_waves=5;min_wavelength=300;max_wavelength=1400;min_amplitude=4;max_amplitude=22"
      —— 改 GerstnerWaterWaveGeneratorSimple
日志前缀 [W46]。
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[W46] {}".format(m))
MEL = unreal.MaterialEditingLibrary
MAP = "/Game/Maps/L_Beach"
MIC = "/Game/Environment/Water/MI_Ocean_Beach_Landscape"
DONE = r"D:\Project\Dream\_downloads\p95_done.txt"

INT_KEYS = {"num_waves", "seed"}


def set_mic(spec):
    mic = unreal.load_asset(MIC)
    if mic is None:
        raise RuntimeError("找不到 " + MIC)
    try:
        mic.modify()
    except Exception:
        pass
    for item in [x.strip() for x in spec.split(";") if x.strip()]:
        kind, rest = item.split(":", 1)
        name, val = rest.split("=", 1)
        if kind == "sw":
            MEL.set_material_instance_static_switch_parameter_value(mic, name, val not in ("0", "false", "False"))
        elif kind == "sc":
            MEL.set_material_instance_scalar_parameter_value(mic, name, float(val))
        elif kind == "vec":
            r, g, b, a = [float(x) for x in val.split(",")]
            MEL.set_material_instance_vector_parameter_value(mic, name, unreal.LinearColor(r, g, b, a))
    unreal.EditorAssetLibrary.save_asset(MIC, False)
    mic = unreal.load_asset(MIC)
    for item in [x.strip() for x in spec.split(";") if x.strip()]:
        kind, rest = item.split(":", 1)
        name, val = rest.split("=", 1)
        try:
            if kind == "sw":
                log("  MIC sw {} = {}".format(name, MEL.get_material_instance_static_switch_parameter_value(mic, name)))
            elif kind == "sc":
                log("  MIC sc {} = {:.4f}".format(name, MEL.get_material_instance_scalar_parameter_value(mic, name)))
            elif kind == "vec":
                v = MEL.get_material_instance_vector_parameter_value(mic, name)
                log("  MIC vec {} = ({:.3f},{:.3f},{:.3f},{:.3f})".format(name, v.r, v.g, v.b, v.a))
        except Exception as ex:
            log("  verify {} fail: {}".format(name, ex))


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    ocean = None
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            ocean = a
            break
    if ocean is None:
        raise RuntimeError("地图里没有 Ocean")
    comp = ocean.get_component_by_class(unreal.WaterBodyComponent)

    # ---- 浪衰减范围
    md = os.environ.get("DREAM_MASK_DEPTH", "")
    if md:
        comp.set_editor_property("target_wave_mask_depth", float(md))
        log("target_wave_mask_depth -> {}".format(comp.get_editor_property("target_wave_mask_depth")))

    # ---- Gerstner 参数
    ws = os.environ.get("DREAM_WAVES", "")
    if ws:
        waves = ocean.get_editor_property("water_waves")
        if waves is None:
            raise RuntimeError("Ocean 没有 water_waves")
        gen = waves.get_editor_property("gerstner_wave_generator")
        if gen is None:
            raise RuntimeError("waves 没有 gerstner_wave_generator")
        keys = []
        for item in [x.strip() for x in ws.split(";") if x.strip()]:
            k, v = item.split("=", 1)
            gen.set_editor_property(k, int(v) if k in INT_KEYS else float(v))
            keys.append(k)
        log("waves -> " + "; ".join("{}={}".format(k, gen.get_editor_property(k)) for k in keys))

    # ---- 材质参数
    mic_spec = os.environ.get("DREAM_MIC2", "")
    if mic_spec:
        set_mic(mic_spec)

    # ---- 诊断/调参用：远海裙边（WaterZone 的 WaterMeshComponent.FarDistanceMaterial/Extent）
    # DREAM_FAR_EXTENT="0" 关掉远海裙边；DREAM_FAR_MAT="none" 把远海材质置空；DREAM_FAR_MAT="/Water/..." 换材质
    fe = os.environ.get("DREAM_FAR_EXTENT", "")
    fm = os.environ.get("DREAM_FAR_MAT", "")
    if fe or fm:
        zone = None
        for a in unreal.EditorLevelLibrary.get_all_level_actors():
            if a.get_actor_label() == "WaterZone":
                zone = a
                break
        if zone is None:
            raise RuntimeError("地图里没有 WaterZone")
        wmc = zone.get_component_by_class(unreal.WaterMeshComponent)
        if wmc is None:
            raise RuntimeError("WaterZone 上没有 WaterMeshComponent")
        try:
            log("far mat before = {}".format(wmc.get_editor_property("far_distance_material")))
            log("far extent before = {}".format(wmc.get_editor_property("far_distance_mesh_extent")))
        except Exception as ex:
            log("far props query fail: {}".format(ex))
        if fm:
            target = None if fm.lower() in ("none", "null", "") else unreal.load_asset(fm)
            try:
                wmc.set_editor_property("far_distance_material", target)
                log("far mat -> {}".format(target))
            except Exception as ex:
                log("set far mat fail: {}".format(ex))
        if fe:
            try:
                wmc.set_editor_property("far_distance_mesh_extent", float(fe))
                log("far extent -> {}".format(wmc.get_editor_property("far_distance_mesh_extent")))
            except Exception as ex:
                log("set far extent fail: {}".format(ex))

    sky_props = os.environ.get("DREAM_SKY_PROPS", "")
    skylog = os.environ.get("DREAM_SKYLOG", "")
    if sky_props or skylog:
        for a in unreal.EditorLevelLibrary.get_all_level_actors():
            if a.get_class().get_name() == "SkyLight":
                c = a.get_component_by_class(unreal.SkyLightComponent)
                if skylog:
                    log("--- skylight {} at {} ---".format(a.get_actor_label(), a.get_actor_location()))
                    for p in ("source_type", "real_time_capture", "intensity", "light_color", "cubemap",
                              "lower_hemisphere_is_black", "sky_distance_threshold", "cast_shadows", "mobility",
                              "volumetric_scattering_intensity"):
                        try:
                            log("  {} = {}".format(p, c.get_editor_property(p)))
                        except Exception as ex:
                            log("  {} fail: {}".format(p, ex))
                for item in [x.strip() for x in sky_props.split(";") if x.strip()]:
                    k, v = item.split("=", 1)
                    vl = v.strip().lower()
                    val = True if vl in ("1", "true") else (False if vl in ("0", "false") else float(v))
                    try:
                        c.set_editor_property(k, val)
                        log("skylight {} -> {}".format(k, c.get_editor_property(k)))
                    except Exception as ex:
                        log("skylight {} set fail: {}".format(k, ex))

    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())
open(DONE, "w").write("ok")
log("完成")

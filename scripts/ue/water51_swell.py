# -*- coding: utf-8 -*-
"""第八轮「朝岸涌浪」调参（在 water44 建好的场景上调，不重建地形）。

把 Ocean 的浪换成自定义生成器 UDreamShoreWaveGenerator（C++，DreamShoreWaves.h/.cpp），
并按环境变量调 target_wave_mask_depth / 水质参数。调好后把最终值写回 water44_landscape.py。

环境变量（都可选，不传就不动）：
  DREAM_SWELL="swell_wavelength=2600;swell_amplitude=40;swell_steepness=0.32;direction_spread_scale=1;ripple_count=3;ripple_amplitude=5;ripple_steepness=0.12;ripple_direction_spread_deg=30;seed=17"
        —— 新建 DreamShoreWaveGenerator、设参数、挂到 Ocean（触发 RecomputeWaves）
  DREAM_MASK_DEPTH="600"        —— Ocean.target_wave_mask_depth
  DREAM_MIC2="sw:Enable Ocean Foam=1;sc:Height Bias=0.85;sc:Water Roughness=0.06"（语法同 water46_tune.py）
  DREAM_SHOOT="1"               —— 不改浪，只做「同一套参数再保存一次」（用于 A/B 前后切换）
  DREAM_TAG="..."               —— 日志标签
日志前缀 [W51]；done 文件 _downloads/p101_done.txt。
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[W51] {}".format(m))
MEL = unreal.MaterialEditingLibrary
MAP = "/Game/Maps/L_Beach"
MIC = "/Game/Environment/Water/MI_Ocean_Beach_Landscape"
DONE = r"D:\Project\Dream\_downloads\p101_done.txt"
INT_KEYS = {"ripple_count", "seed"}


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


def describe_waves(waves):
    """把 UGerstnerWaterWaves 里缓存（真正送去 GPU 的）波列打出来。"""
    try:
        gws = waves.get_editor_property("gerstner_waves")
        log("cached gerstner_waves ({}):".format(len(gws)))
        for w in gws:
            log("    L={:.0f} A={:.1f} S={:.2f} dir=({:.3f},{:.3f})".format(
                w.wavelength, w.amplitude, w.steepness, w.direction.x, w.direction.y))
    except Exception as ex:
        log("read cached gerstner_waves fail: {}".format(ex))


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

    md = os.environ.get("DREAM_MASK_DEPTH", "")
    if md:
        comp.set_editor_property("target_wave_mask_depth", float(md))
    log("target_wave_mask_depth = {}".format(comp.get_editor_property("target_wave_mask_depth")))

    spec = os.environ.get("DREAM_SWELL", "")
    waves = ocean.get_editor_property("water_waves")
    log("waves before = {}".format(waves))
    if waves is not None:
        describe_waves(waves)
    if spec:
        if waves is None:
            waves = unreal.new_object(unreal.GerstnerWaterWaves, outer=ocean)
        gen = unreal.new_object(unreal.DreamShoreWaveGenerator, outer=waves)
        for item in [x.strip() for x in spec.split(";") if x.strip()]:
            k, v = item.split("=", 1)
            gen.set_editor_property(k, int(v) if k in INT_KEYS else float(v))
        waves.set_editor_property("gerstner_wave_generator", gen)
        ocean.set_water_waves(waves)
        log("generator -> {}".format(gen.get_class().get_name()))
        describe_waves(waves)
    elif waves is not None:
        # 只重设 mask 时，也把当前生成器参数回读一遍，确认落盘内容
        try:
            gen = waves.get_editor_property("gerstner_wave_generator")
            log("generator = {}".format(gen.get_class().get_name()))
            for k in ("swell_wavelength", "swell_amplitude", "swell_steepness", "wind_angle_deg",
                      "direction_spread_scale", "ripple_count", "ripple_amplitude", "ripple_steepness",
                      "ripple_direction_spread_deg", "ripple_min_wavelength", "ripple_max_wavelength", "seed"):
                try:
                    log("  gen {} = {}".format(k, gen.get_editor_property(k)))
                except Exception:
                    pass
        except Exception as ex:
            log("gen readback fail: {}".format(ex))

    mic_spec = os.environ.get("DREAM_MIC2", "")
    if mic_spec:
        set_mic(mic_spec)

    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

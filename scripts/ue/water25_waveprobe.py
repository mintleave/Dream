import unreal, traceback
log = lambda m: unreal.log("[W25] {}".format(m))
try:
    log("unreal Wave/Water classes: {}".format([n for n in dir(unreal) if ("Wave" in n or "Water" in n) and not n.startswith("_")]))
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            ww = a.get_editor_property("water_waves")
            log("water_waves class={} name={}".format(ww.get_class().get_name(), ww.get_name()))
            log("  max_wave_height = {}".format(ww.get_editor_property("max_wave_height")))
            try:
                gw = ww.get_editor_property("gerstner_waves")
                log("  gerstner_waves len={} first={}".format(len(gw), gw[0] if len(gw) else None))
            except Exception as e:
                log("  gerstner_waves fail {}".format(str(e)[:150]))
            gen = ww.get_editor_property("gerstner_wave_generator")
            log("  gen={} props={}".format(gen, gen.get_class().get_name() if gen else None))
            if gen:
                try:
                    out = gen.generate_gerstner_waves()
                    log("  generate_gerstner_waves -> type={} len={}".format(type(out), len(out) if out else None))
                except Exception as e:
                    log("  generate fail {}".format(str(e)[:150]))
                try:
                    log("  gen methods: {}".format([n for n in dir(gen) if not n.startswith("_")]))
                except Exception:
                    pass
            try:
                log("  ww methods: {}".format([n for n in dir(ww) if not n.startswith("_")]))
            except Exception:
                pass
    # 看看子系统的接口
    try:
        ss = unreal.get_engine_subsystem(unreal.GerstnerWaterWaveSubsystem)
        log("GerstnerWaterWaveSubsystem = {}".format(ss))
    except Exception as e:
        log("subsystem fail {}".format(str(e)[:120]))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p81_done.txt", "w").write("ok")

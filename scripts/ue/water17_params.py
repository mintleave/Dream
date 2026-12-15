import unreal, traceback
log = lambda m: unreal.log("[W17] {}".format(m))
try:
    # MPC
    for path in ["/Water/Materials/MPC/MPC_Water"]:
        m = unreal.EditorAssetLibrary.load_asset(path)
        log("MPC {} -> {}".format(path, m))
        if m:
            for p in ("scalar_parameters", "vector_parameters"):
                try:
                    arr = m.get_editor_property(p)
                    for it in arr:
                        nm = it.get_editor_property("parameter_name") if hasattr(it, "get_editor_property") else it
                        try:
                            dv = it.get_editor_property("default_value")
                        except Exception:
                            dv = "?"
                        log("  {} {} = {}".format(p, nm, dv))
                except Exception as e:
                    log("  {} fail: {}".format(p, e))

    # MaterialEditingLibrary API
    mel = [n for n in dir(unreal.MaterialEditingLibrary) if not n.startswith("_")]
    log("MEL: {}".format([n for n in mel if any(k in n.lower() for k in ("param", "scalar", "vector", "texture", "list", "expression"))]))
    # try listing parameters of base material
    for path in ["/Water/Materials/WaterSurface/Water_Material", "/Water/Materials/WaterSurface/Water_Material_Ocean"]:
        m = unreal.EditorAssetLibrary.load_asset(path)
        for fn in ("get_scalar_parameter_names", "get_vector_parameter_names", "get_texture_parameter_names", "get_static_switch_parameter_names"):
            try:
                v = getattr(unreal.MaterialEditingLibrary, fn)(m)
                log("{} {} -> {}".format(path, fn, v))
            except Exception as e:
                log("{} {} fail: {}".format(path, fn, str(e)[:100]))

    # wave generators
    for path in ["/Water/Waves/GerstnerWaves_Ocean", "/Water/Waves/GerstnerWaves_Lake"]:
        w = unreal.EditorAssetLibrary.load_asset(path)
        log("WAVE {}".format(path))
        if w:
            for p in ("water_waves", "wave_generator", "waves_source"):
                try:
                    v = w.get_editor_property(p)
                    log("  w.{} = {}".format(p, v))
                except Exception as e:
                    log("  w.{} fail {}".format(p, str(e)[:80]))
            for p in ("water_waves", "wave_generator"):
                try:
                    g = w.get_editor_property(p)
                    if g and hasattr(g, "get_editor_property"):
                        log("  gen class = {}".format(g.get_class().get_name()))
                        log("  gen attrs: {}".format([n for n in dir(g) if not n.startswith("_") and any(k in n.lower() for k in ("wave", "amp", "length", "seed", "rand", "steep", "dir", "offset", "num", "min", "max"))]))
                        for k in ("num_waves", "seed", "randomness", "min_wavelength", "max_wavelength",
                                  "min_amplitude", "max_amplitude", "amplitude", "wavelength", "steepness",
                                  "wave_scale", "small_wave_scale", "small_wave_fade", "direction", "wave_angle"):
                            try:
                                log("    gen.{} = {}".format(k, g.get_editor_property(k)))
                            except Exception:
                                pass
                except Exception:
                    pass
    # cvars
    for cv in ("r.Water.FallbackDepth", "r.Water.WaterMesh.FarDistanceMeshExtent", "r.Water.WaterMesh.FarDistanceMaterial"):
        for fn in ("get_console_variable_float_value", "get_console_variable_int_value"):
            try:
                log("cvar {} = {}".format(cv, getattr(unreal.SystemLibrary, fn)(cv)))
                break
            except Exception:
                pass
    # ocean actor attrs
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            names = [n for n in dir(a) if not n.startswith("_")]
            log("ocean actor attrs: {}".format([n for n in names if any(k in n.lower() for k in ("wave", "spline", "water", "extent"))]))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p73_done.txt", "w").write("ok")

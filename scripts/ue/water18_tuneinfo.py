import unreal, traceback
log = lambda m: unreal.log("[W18] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            ww = a.get_editor_property("water_waves")
            log("ocean.water_waves = {} ({})".format(ww, ww.get_class().get_name() if ww else None))
            if ww:
                log("  ww attrs: {}".format([n for n in dir(ww) if not n.startswith("_") and any(k in n.lower() for k in ("wave", "gen", "max"))]))
                for p in ("gerstner_wave_generator", "gerstner_waves", "max_wave_height"):
                    try:
                        v = ww.get_editor_property(p)
                        log("  ww.{} = {}".format(p, str(v)[:400]))
                    except Exception as e:
                        log("  ww.{} fail {}".format(p, str(e)[:80]))
                try:
                    gen = ww.get_editor_property("gerstner_wave_generator")
                    log("  gen = {} ({})".format(gen, gen.get_class().get_name() if gen else None))
                    if gen:
                        for k in ("num_waves", "seed", "randomness", "min_wavelength", "max_wavelength",
                                  "wavelength_falloff", "min_amplitude", "max_amplitude", "amplitude_falloff",
                                  "wind_angle_deg", "direction_angular_spread_deg", "small_wave_steepness",
                                  "large_wave_steepness", "steepness_falloff"):
                            try:
                                log("    gen.{} = {}".format(k, gen.get_editor_property(k)))
                            except Exception as e:
                                log("    gen.{} fail".format(k))
                except Exception as e:
                    log("  gen fail: {}".format(e))

    # material defaults + overrides
    mat = unreal.EditorAssetLibrary.load_asset("/Water/Materials/WaterSurface/Water_Material")
    mic = unreal.EditorAssetLibrary.load_asset("/Water/Materials/WaterSurface/Water_Material_Ocean")
    for p in ["Absorption", "Scattering", "Water Albedo", "Foam Emissive", "Foam Scattering", "foramnormal"]:
        try:
            d = MEL.get_material_default_vector_parameter_value(mat, p)
            v = MEL.get_material_instance_vector_parameter_value(mic, p)
            log("VEC {} default=({:.3f},{:.3f},{:.3f},{:.3f}) mic=({:.3f},{:.3f},{:.3f},{:.3f})".format(
                p, d.r, d.g, d.b, d.a, v.r, v.g, v.b, v.a))
        except Exception as e:
            log("VEC {} fail {}".format(p, str(e)[:80]))
    for p in ["Water Roughness", "Water Specular", "Refraction", "Depth for Min Refraction", "Refraction Far",
              "Foam Opacity", "Water Opacity Mask Offset", "Critical Angle Dot", "Critical Angle Width",
              "Water Depth to Mask Waves", "Height Bias", "Default Near Water Scale", "Default Near Normal Strength",
              "Default Distant Water Scale", "Default Distant Normal Strength", "Caustics", "FoamContrast",
              "Foam Dpeth Min", "Foam Boost", "Foam Distance", "Refraction Bottom Amount", "RefractionDownsampleFactor",
              "Multiply Refraction", "Water Fresnel Specular", "Water Fresnel Roughness"]:
        try:
            d = MEL.get_material_default_scalar_parameter_value(mat, p)
            v = MEL.get_material_instance_scalar_parameter_value(mic, p)
            log("SC {} default={} mic={}".format(p, d, v))
        except Exception as e:
            log("SC {} fail {}".format(p, str(e)[:60]))
    for p in ["Enable Ocean Foam", "Enable Waves", "UseWaterInfoTexture", "UseFixedWaterDepth", "UseFixedZ", "UseScalarWaterBodyIndex", "Enable Water VS Mapping", "Caustics"]:
        try:
            d = MEL.get_material_default_static_switch_parameter_value(mat, p)
            v = MEL.get_material_instance_static_switch_parameter_value(mic, p)
            log("SW {} default={} mic={}".format(p, d, v))
        except Exception as e:
            log("SW {} fail {}".format(p, str(e)[:60]))
    # sand material params
    for mp in ["/Game/Environment/Materials/M_Sand_Final"]:
        m = unreal.EditorAssetLibrary.load_asset(mp)
        log("MAT {} -> {} ({})".format(mp, m, m.get_class().get_name() if m else None))
        if m:
            try:
                log("  scalar params: {}".format(MEL.get_scalar_parameter_names(m)))
                log("  vector params: {}".format(MEL.get_vector_parameter_names(m)))
                log("  texture params: {}".format(MEL.get_texture_parameter_names(m)))
            except Exception as e:
                log("  params fail {}".format(e))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p74_done.txt", "w").write("ok")

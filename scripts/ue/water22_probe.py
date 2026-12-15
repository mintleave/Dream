import unreal, traceback
log = lambda m: unreal.log("[W22] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            comp = a.get_component_by_class(unreal.WaterBodyComponent)
            log("ocean.water_material = {}".format(comp.get_editor_property("water_material")))
            try:
                log("  get_water_material_instance = {}".format(comp.get_water_material_instance()))
            except Exception as e:
                log("  get_water_material_instance fail {}".format(e))
            ww = a.get_editor_property("water_waves")
            log("  water_waves = {} ({})".format(ww, ww.get_class().get_name() if ww else None))
            try:
                gen = ww.get_editor_property("gerstner_wave_generator")
                log("  gen = {} num_waves={} min_amp={} max_amp={} wind={}".format(
                    gen, gen.get_editor_property("num_waves"), gen.get_editor_property("min_amplitude"),
                    gen.get_editor_property("max_amplitude"), gen.get_editor_property("wind_angle_deg")))
            except Exception as e:
                log("  gen fail {}".format(e))
        if a.get_actor_label() == "Seabed":
            log("Seabed loc={} scale={}".format(a.get_actor_location(), a.get_actor_scale3d()))
    mic = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("MIC {} parent={}".format(mic, mic.get_editor_property("parent") if mic else None))
    if mic:
        for sw in ("Enable Ocean Foam", "Enable Waves", "UseWaterInfoTexture"):
            try:
                log("  SW {} = {}".format(sw, MEL.get_material_instance_static_switch_parameter_value(mic, sw)))
            except Exception as e:
                log("  SW {} fail {}".format(sw, e))
        for sc in ("Water Roughness", "Water Specular", "Absorption"):
            try:
                if sc == "Absorption":
                    v = MEL.get_material_instance_vector_parameter_value(mic, sc)
                    log("  VEC {} = ({:.2f},{:.2f},{:.2f},{:.2f})".format(sc, v.r, v.g, v.b, v.a))
                else:
                    log("  SC {} = {}".format(sc, MEL.get_material_instance_scalar_parameter_value(mic, sc)))
            except Exception as e:
                log("  {} fail {}".format(sc, e))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p78_done.txt", "w").write("ok")

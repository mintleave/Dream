import unreal, traceback
log = lambda m: unreal.log("[W21] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    # 先看沙地材质参数（后面做海床湿沙/染色用）
    sand = unreal.load_asset("/Game/Materials/M_Sand_Final")
    log("M_Sand_Final = {}".format(sand))
    if sand:
        try:
            log("  scalar: {}".format(MEL.get_scalar_parameter_names(sand)))
            log("  vector: {}".format(MEL.get_vector_parameter_names(sand)))
        except Exception as e:
            log("  params fail {}".format(e))

    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    unreal.EditorAssetLibrary.make_directory("/Game/Environment/Water")

    # ---- 水面材质实例（父：插件 Ocean 材质）----
    mic_path = "/Game/Environment/Water/MI_Ocean_Beach"
    mic = unreal.load_asset(mic_path)
    if mic:
        MEL.set_material_instance_parent(mic, unreal.load_asset("/Water/Materials/WaterSurface/Water_Material_Ocean"))
    else:
        at = unreal.AssetToolsHelpers.get_asset_tools()
        mic = at.create_asset("MI_Ocean_Beach", "/Game/Environment/Water", unreal.MaterialInstanceConstant,
                              unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mic, unreal.load_asset("/Water/Materials/WaterSurface/Water_Material_Ocean"))
    log("MIC = {}".format(mic))
    MEL.set_material_instance_static_switch_parameter_value(mic, "Enable Ocean Foam", False)
    MEL.set_material_instance_scalar_parameter_value(mic, "Water Roughness", 0.05)
    MEL.set_material_instance_scalar_parameter_value(mic, "Water Specular", 0.35)
    unreal.EditorAssetLibrary.save_asset(mic_path)

    # ---- 场景里的 Ocean / 海浪 ----
    ocean = None
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            ocean = a
    if ocean is None:
        raise RuntimeError("场景里没有 Ocean")
    ocean.set_water_material(mic)

    waves = unreal.new_object(unreal.GerstnerWaterWaves, outer=ocean, name="BeachWaves")
    gen = unreal.new_object(unreal.GerstnerWaterWaveGeneratorSimple, outer=waves, name="BeachWaveGen")
    vals = dict(num_waves=6, seed=5, randomness=0.7, min_wavelength=180.0, max_wavelength=900.0,
                wavelength_falloff=1.4, min_amplitude=1.5, max_amplitude=12.0, amplitude_falloff=1.2,
                wind_angle_deg=90.0, direction_angular_spread_deg=28.0, small_wave_steepness=0.25,
                large_wave_steepness=0.15, steepness_falloff=1.0)
    for k, v in vals.items():
        try:
            gen.set_editor_property(k, v)
        except Exception as e:
            log("gen.{} fail {}".format(k, str(e)[:80]))
    waves.set_editor_property("gerstner_wave_generator", gen)
    ocean.set_water_waves(waves)
    log("waves assigned: {}".format(ocean.get_editor_property("water_waves")))

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p77_done.txt", "w").write("ok")

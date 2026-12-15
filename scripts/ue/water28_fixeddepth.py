import unreal, traceback
log = lambda m: unreal.log("[W28] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    mic = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
    MEL.set_material_instance_static_switch_parameter_value(mic, "UseWaterInfoTexture", False)
    MEL.set_material_instance_static_switch_parameter_value(mic, "Enable Ocean Foam", False)
    MEL.set_material_instance_static_switch_parameter_value(mic, "UseFixedWaterDepth", True)
    MEL.set_material_instance_scalar_parameter_value(mic, "FixedWaterDepth", 1024.0)
    MEL.set_material_instance_static_switch_parameter_value(mic, "UseFixedZ", False)
    # 恢复我们之前的染色
    MEL.set_material_instance_vector_parameter_value(mic, "Absorption", unreal.LinearColor(16.0, 90.0, 120.0, 8.0))
    MEL.set_material_instance_vector_parameter_value(mic, "Scattering", unreal.LinearColor(0.55, 1.15, 1.35, 0.6))
    unreal.EditorAssetLibrary.save_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("MIC updated: UseFixedWaterDepth=True, FixedWaterDepth=1024")

    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            a.set_water_material(mic)
            log("ocean material -> MI_Ocean_Beach")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p84_done.txt", "w").write("ok")

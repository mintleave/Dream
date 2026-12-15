import unreal, traceback
log = lambda m: unreal.log("[W29] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    mic = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
    MEL.set_material_instance_static_switch_parameter_value(mic, "Enable Waves", False)
    MEL.set_material_instance_static_switch_parameter_value(mic, "UseFixedWaterDepth", False)
    unreal.EditorAssetLibrary.save_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("Enable Waves=False saved")
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            a.set_water_material(mic)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved level")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p85_done.txt", "w").write("ok")

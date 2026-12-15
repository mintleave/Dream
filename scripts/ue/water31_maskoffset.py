import unreal, traceback
log = lambda m: unreal.log("[W31] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    mic = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
    # 先恢复波浪
    MEL.set_material_instance_static_switch_parameter_value(mic, "Enable Waves", True)
    MEL.set_material_instance_static_switch_parameter_value(mic, "UseFixedWaterDepth", False)
    # 论坛：Water Opacity Mask Offset 改 -5000 可治水面破碎伪影
    MEL.set_material_instance_scalar_parameter_value(mic, "Water Opacity Mask Offset", -5000.0)
    # 同时把近岸浅水折射阈值调低，避免深水/浅水过渡处破碎
    MEL.set_material_instance_scalar_parameter_value(mic, "Depth for Min Refraction", 200.0)
    unreal.EditorAssetLibrary.save_asset("/Game/Environment/Water/MI_Ocean_Beach")
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            a.set_water_material(mic)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("opacity mask offset -5000 saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p87_done.txt", "w").write("ok")

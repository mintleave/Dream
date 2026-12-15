import os, unreal, traceback
log = lambda m: unreal.log("[W32] {}".format(m))
try:
    mode = os.environ.get("DREAM_MODE", "invisible")
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            if mode == "invisible":
                m = unreal.load_asset("/Water/Materials/Debug/InvisibleWater")
            elif mode == "restore":
                m = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
            else:
                m = unreal.load_asset("/Water/Materials/WaterSurface/Water_Material_Lake")
            log("mode={} mat={}".format(mode, m))
            a.set_water_material(m)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p88_done.txt", "w").write("ok")

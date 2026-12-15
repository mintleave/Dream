import os, unreal, traceback
log = lambda m: unreal.log("[W24] {}".format(m))
try:
    mode = os.environ.get("DREAM_TOGGLE", "")
    log("toggle mode = {}".format(mode))
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        lb = a.get_actor_label()
        if lb in ("Seabed", "WaterZone", "Ocean", "Sea"):
            hide = False
            if mode == "seabed" and lb == "Seabed":
                hide = True
            elif mode == "zone" and lb in ("WaterZone", "Ocean"):
                hide = True
            elif mode == "all" and lb in ("Seabed", "WaterZone", "Ocean"):
                hide = True
            elif mode == "none":
                hide = False
            a.set_actor_hidden_in_game(hide)
            log("{} hidden_in_game={}".format(lb, hide))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p80_done.txt", "w").write("ok")

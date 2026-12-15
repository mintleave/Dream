import os, unreal, traceback
log = lambda m: unreal.log("[W41] {}".format(m))
try:
    variant = os.environ.get("DREAM_SEABED", "long")
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Seabed":
            if variant == "long":
                # 海床延长到 2km 外，末端深 15m
                a.set_actor_location_and_rotation(unreal.Vector(0.0, -100000.0, -770.0),
                                                   unreal.Rotator(roll=0.418, pitch=0.0, yaw=0.0), False, False)
                a.set_actor_scale3d(unreal.Vector(1200.0, 2000.0, 1.0))
            elif variant == "nomore":
                a.set_actor_hidden_in_game(True)
            log("seabed -> {}: loc={} scale={}".format(
                variant, a.get_actor_location(), a.get_actor_scale3d()))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p93_done.txt", "w").write("ok")

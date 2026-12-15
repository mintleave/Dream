import unreal, traceback
log = lambda m: unreal.log("[RESTORE] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        lb = a.get_actor_label()
        if lb == "Sea":
            a.set_actor_hidden_in_game(False); log("恢复 Sea 显示")
        elif lb in ("Ocean", "WaterZone"):
            a.destroy_actor(); log("删除 " + lb)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("保存完成")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p65_done.txt","w").write("ok")

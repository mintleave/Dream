# -*- coding: utf-8 -*-
"""A/B 用：删掉 Landscape（保留已修好的 Ocean spline + WaterInfo 开），验证伪影到底是不是 Landscape 缺失导致。
用完重新跑 water44_landscape.py 恢复。"""
import traceback
import unreal

log = lambda m: unreal.log("[W45] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    n = 0
    for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        if a.get_class().get_name() in ("Landscape", "LandscapeStreamingProxy"):
            log("destroy {} ({})".format(a.get_actor_label(), a.get_class().get_name()))
            a.destroy_actor()
            n += 1
    log("destroyed landscapes: {}".format(n))
    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("save_current_level -> {}".format(saved))
    log("landscape actors left: {}".format([a.get_actor_label() for a in unreal.EditorLevelLibrary.get_all_level_actors()
                                            if a.get_class().get_name().startswith("Landscape")]))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p94_done.txt", "w").write("ok")
log("完成")

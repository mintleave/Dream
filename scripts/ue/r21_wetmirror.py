# -*- coding: utf-8 -*-
"""R21 · 湿沙带也做镜面反射（参考 04 的湿地面倒影）：
   把岸线水膜条带的那张地形贴条 `SM_ShoreFilmStrip` 复制一份当 actor（WetMirrorStrip），材质用 M_ShallowMirror
   → 贴地的水面/湿沙带也能「反天空/云」（M_ShallowMirror 的 alpha 里加了 wet 遮罩：d∈[5..110] 渐隐）。
   说明：MirrorSheet 是一张 z=-9.7 的大平面，湿沙比它高 → 被沙挡住，所以湿沙这层要用贴地条带。
   env: R21_WET=0 删 actor。
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R21] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r21_done.txt"
ACTOR = "WetMirrorStrip"


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    acts = list(unreal.EditorLevelLibrary.get_all_level_actors())
    a = next((x for x in acts if x.get_actor_label() == ACTOR), None)
    if os.environ.get("R21_WET", "1") == "0":
        if a is not None:
            a.destroy_actor(); log("WetMirrorStrip destroyed")
        log("save -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
    else:
        if a is None:
            a = sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator(0.0, 0.0, 0.0))
            a.set_actor_label(ACTOR)
            log("spawned WetMirrorStrip")
        smc = a.static_mesh_component
        smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        smc.set_static_mesh(unreal.load_asset("/Game/Environment/Meshes/SM_ShoreFilmStrip"))
        smc.set_material(0, unreal.load_asset("/Game/Materials/M_ShallowMirror"))
        smc.set_editor_property("cast_shadow", False)
        try:
            smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        except Exception as ex:
            log("collision fail {}".format(ex))
        try:
            smc.set_editor_property("translucency_sort_priority", 11)
        except Exception as ex:
            log("sort fail {}".format(ex))
        log("WetMirrorStrip mesh={} mat={} sort=11".format(smc.static_mesh.get_name() if smc.static_mesh else None,
                                                          smc.get_material(0).get_name() if smc.get_material(0) else None))
        log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

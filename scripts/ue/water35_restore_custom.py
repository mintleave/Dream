import unreal, traceback
log = lambda m: unreal.log("[W35] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() in ("Ocean", "WaterZone", "Seabed", "Sea"):
            a.destroy_actor()
    # 恢复自建海面（之前用户接受的版本）
    plane = unreal.load_asset("/Engine/BasicShapes/Plane")
    mat = unreal.load_asset("/Game/Materials/M_Sea_Gradient")
    sea = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, -300000.0, -25.0),
                                           unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    sea.set_actor_label("Sea")
    smc = sea.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(plane)
    sea.set_actor_scale3d(unreal.Vector(60000.0, 60000.0, 1.0))
    smc.set_material(0, mat)
    sea.set_actor_hidden_in_game(False)
    log("Sea 已恢复: mat={} loc={} scale={}".format(mat, sea.get_actor_location(), sea.get_actor_scale3d()))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p91_done.txt", "w").write("ok")

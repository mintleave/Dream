import unreal, traceback
log = lambda m: unreal.log("[W15] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() in ("Ocean", "WaterZone"):
            a.destroy_actor()
    z = -20.0
    zone = actor_sub.spawn_actor_from_class(unreal.WaterZone, unreal.Vector(0.0, 0.0, z),
                                            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    zone.set_actor_label("WaterZone")
    zone.set_editor_property("zone_extent", unreal.Vector2D(200000.0, 200000.0))
    ocean = actor_sub.spawn_actor_from_class(unreal.WaterBodyOcean, unreal.Vector(0.0, 0.0, z),
                                             unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    ocean.set_actor_label("Ocean")
    oc = ocean.get_component_by_class(unreal.WaterBodyComponent)
    oc.set_editor_property("ocean_extents", unreal.Vector2D(200000.0, 200000.0))
    try:
        oc.set_editor_property("target_wave_mask_depth", 2000.0)
    except Exception:
        pass
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Sea":
            a.set_actor_hidden_in_game(True)
            log("隐藏自建 Sea（测试插件水体）")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("WaterZone/Ocean 放到 (0,0,-20)，范围 2km（覆盖岸边）；已保存")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p71_done.txt", "w").write("ok")

import unreal, traceback
log = lambda m: unreal.log("[OCEAN7] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() in ("Ocean", "WaterZone"):
            a.destroy_actor()
    # 海面比自建 Sea(-25) 高 5cm：能画出来就盖住，画不出来还能看到自建海
    z = -20.0
    zone = actor_sub.spawn_actor_from_class(unreal.WaterZone, unreal.Vector(0.0, -80000.0, z),
                                            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    zone.set_actor_label("WaterZone")
    try:
        zone.set_editor_property("zone_extent", unreal.Vector2D(100000.0, 100000.0))
    except Exception as e:
        log("zone_extent: {}".format(e))
    ocean = actor_sub.spawn_actor_from_class(unreal.WaterBodyOcean, unreal.Vector(0.0, -80000.0, z),
                                             unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    ocean.set_actor_label("Ocean")
    oc = ocean.get_component_by_class(unreal.WaterBodyComponent)
    try:
        oc.set_editor_property("ocean_extents", unreal.Vector2D(100000.0, 100000.0))
        log("ocean_extents -> 1km")
    except Exception as e:
        log("ocean_extents: {}".format(e))
    try:
        oc.set_editor_property("target_wave_mask_depth", 2000.0)
    except Exception: pass
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Sea":
            a.set_actor_hidden_in_game(False)
            log("Sea 保持可见（做对照）")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("已放置 WaterZone + Ocean，z=-20，范围 1km")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p66_done.txt","w").write("ok")

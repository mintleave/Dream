import os, unreal, traceback
log = lambda m: unreal.log("[W26] {}".format(m))
try:
    mode = os.environ.get("DREAM_MODE", "")
    log("mode = {}".format(mode))
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ocean = None
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            ocean = a
    if mode == "mat":
        # 只把材质换回默认，保留自定义浪
        ocean.set_water_material(unreal.load_asset("/Water/Materials/WaterSurface/Water_Material_Ocean"))
        log("material -> default Water_Material_Ocean (keep custom waves)")
    elif mode == "waves":
        # 重建 Ocean（拿回默认 Ocean 浪）并换回默认材质
        for a in unreal.EditorLevelLibrary.get_all_level_actors():
            if a.get_actor_label() in ("Ocean", "WaterZone"):
                a.destroy_actor()
        z = -10.0
        zone = actor_sub.spawn_actor_from_class(unreal.WaterZone, unreal.Vector(0.0, 0.0, z),
                                                unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        zone.set_actor_label("WaterZone")
        zone.set_editor_property("zone_extent", unreal.Vector2D(200000.0, 200000.0))
        ocean = actor_sub.spawn_actor_from_class(unreal.WaterBodyOcean, unreal.Vector(0.0, 0.0, z),
                                                 unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        ocean.set_actor_label("Ocean")
        comp = ocean.get_component_by_class(unreal.WaterBodyComponent)
        comp.set_editor_property("ocean_extents", unreal.Vector2D(200000.0, 200000.0))
        log("respawned Ocean at (0,0,-10): waves={} material={}".format(
            ocean.get_editor_property("water_waves").get_class().get_name(),
            comp.get_editor_property("water_material").get_name()))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p82_done.txt", "w").write("ok")

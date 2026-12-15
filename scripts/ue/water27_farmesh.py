import os, unreal, traceback
log = lambda m: unreal.log("[W27] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "WaterZone":
            for c in a.get_components_by_class(unreal.ActorComponent):
                if c.get_class().get_name() == "WaterMeshComponent":
                    log("before: far_mat={} far_extent={}".format(
                        c.get_editor_property("far_distance_material"), c.get_editor_property("far_distance_mesh_extent")))
                    c.set_editor_property("far_distance_material", None)
                    c.set_editor_property("far_distance_mesh_extent", 0.0)
                    log("after: far_mat={} far_extent={}".format(
                        c.get_editor_property("far_distance_material"), c.get_editor_property("far_distance_mesh_extent")))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p83_done.txt", "w").write("ok")

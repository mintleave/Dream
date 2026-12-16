# -*- coding: utf-8 -*-
"""回退到第三轮之前「自建海」基线（L_Beach 的旧状态）：
删掉 BeachLandscape / Ocean / WaterZone，重建 Ground_Sand（400m 平面@z=0）和 Sea（6km 平面@z=-25）。
M_Sand_Final 现在已经改成世界坐标 UV，对平面同样适用；M_Sea_Gradient 未改动。
注意：MI_Ocean_Beach 一直是干净基线，没被这轮改过；MI_Ocean_Beach_Landscape 会留在磁盘里（不被引用）。
"""
import traceback
import unreal

log = lambda m: unreal.log("[W47] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        cname = a.get_class().get_name()
        lbl = a.get_actor_label()
        if lbl in ("Ocean", "WaterZone", "Seabed", "Sea", "Ground_Sand", "BeachLandscape") or cname in ("Landscape", "LandscapeStreamingProxy"):
            log("destroy {} ({})".format(lbl, cname))
            a.destroy_actor()

    plane = unreal.load_asset("/Engine/BasicShapes/Plane")

    def spawn_plane(label, loc, scale, mat_path, cast_shadow=True):
        mat = unreal.load_asset(mat_path)
        a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc),
                                             unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        a.set_actor_label(label)
        smc = a.static_mesh_component
        smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        smc.set_static_mesh(plane)
        smc.set_material(0, mat)
        a.set_actor_scale3d(unreal.Vector(*scale))
        smc.set_editor_property("cast_shadow", cast_shadow)
        return a

    spawn_plane("Sea", (0.0, -300000.0, -25.0), (60000.0, 60000.0, 1.0), "/Game/Materials/M_Sea_Gradient", cast_shadow=False)
    spawn_plane("Ground_Sand", (0.0, 20000.0, 0.0), (400.0, 400.0, 1.0), "/Game/Materials/M_Sand_Final")
    log("Sea + Ground_Sand 已重建")
    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
    log("actors: " + ", ".join(a.get_actor_label() for a in unreal.EditorLevelLibrary.get_all_level_actors()
                               if a.get_class().get_name() in ("Landscape", "WaterZone", "WaterBodyOcean", "StaticMeshActor")))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p96_done.txt", "w").write("ok")
log("完成")

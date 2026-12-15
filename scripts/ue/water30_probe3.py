import unreal, traceback
log = lambda m: unreal.log("[W30] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    ocean = None
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "WaterZone":
            for c in a.get_components_by_class(unreal.ActorComponent):
                if c.get_class().get_name() == "WaterMeshComponent":
                    try:
                        mats = c.get_materials()
                        log("WMC.get_materials() = {}".format([m.get_name() if m else None for m in mats]))
                    except Exception as e:
                        log("WMC.get_materials fail {}".format(e))
                    try:
                        log("WMC.get_num_materials = {}".format(c.get_num_materials()))
                        for i in range(c.get_num_materials()):
                            log("  mat[{}] = {}".format(i, c.get_material(i)))
                    except Exception as e:
                        log("WMC mat slots fail {}".format(e))
                    log("WMC far_mat={} extent={}".format(
                        c.get_editor_property("far_distance_material"), c.get_editor_property("far_distance_mesh_extent")))
        if a.get_actor_label() == "Ocean":
            ocean = a
    if ocean:
        comp = ocean.get_component_by_class(unreal.WaterBodyComponent)
        log("water_material prop = {}".format(comp.get_editor_property("water_material")))
        mid = comp.get_water_material_instance()
        log("MID = {} parent={}".format(mid, mid.get_editor_property("parent") if mid else None))
        if mid:
            for sp in ("Water Roughness", "Water Specular"):
                try:
                    log("  MID scalar {} = {}".format(sp, MEL.get_material_instance_scalar_parameter_value(mid, sp)))
                except Exception as e:
                    log("  MID scalar {} fail {}".format(sp, e))
            try:
                v = MEL.get_material_instance_vector_parameter_value(mid, "Scattering")
                log("  MID Scattering = ({:.2f},{:.2f},{:.2f},{:.2f})".format(v.r, v.g, v.b, v.a))
            except Exception as e:
                log("  MID Scattering fail {}".format(e))
        try:
            comps = comp.get_standard_renderable_components()
            log("standard renderable comps: {}".format([(x.get_class().get_name(), x.get_name()) for x in comps]))
        except Exception as e:
            log("renderable comps fail {}".format(e))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p86_done.txt", "w").write("ok")

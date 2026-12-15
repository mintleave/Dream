import unreal, traceback
log = lambda m: unreal.log("[W12] {}".format(m))
try:
    for cls, keys in [
        (unreal.LevelEditorSubsystem, ("play", "pie", "simulate", "screenshot")),
        (unreal.EditorLevelLibrary, ("play", "pie", "simulate", "screenshot")),
        (unreal.AutomationLibrary, ("screen", "shot", "play", "pie", "wait")),
    ]:
        names = [n for n in dir(cls) if not n.startswith("_")]
        log("{}: {}".format(cls.__name__, [n for n in names if any(k in n.lower() for k in keys)]))

    # materials
    for path in ["/Water/Materials/WaterSurface/Water_Material",
                 "/Water/Materials/WaterSurface/Water_Material_Ocean",
                 "/Water/Materials/WaterSurface/Water_FarMesh"]:
        try:
            m = unreal.EditorAssetLibrary.load_asset(path)
            log("MAT {} -> {}".format(path, m))
            for p in ("blend_mode", "shading_model", "material_domain", "two_sided", "used_with_water",
                      "parent", "is_water_material", "translucency_lighting_mode", "refraction_method"):
                try:
                    log("  {}.{} = {}".format(path.split("/")[-1], p, m.get_editor_property(p)))
                except Exception:
                    pass
            if isinstance(m, unreal.MaterialInstanceConstant):
                try:
                    for sp in m.get_editor_property("scalar_parameter_values"):
                        log("    scalar {} = {}".format(sp.parameter_info.name, sp.parameter_value))
                except Exception as e:
                    log("    scalar params fail: {}".format(e))
        except Exception:
            log("MAT load fail {}:\n{}".format(path, traceback.format_exc()))

    # example map water zone / info details
    unreal.EditorLoadingAndSavingUtils.load_map("/Water/FluidSimulation/Fluidsim_Terrain")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() == "WaterZone":
            for p in ("render_target_resolution", "b_half_precision_texture", "water_info_texture",
                      "local_tessellation_extent", "b_local_only_tessellation", "bounds_component",
                      "far_distance_material"):
                try:
                    log("EX zone.{} = {}".format(p, a.get_editor_property(p)))
                except Exception:
                    pass
    # project settings related to water
    log("has WaterRuntimeSettings: {}".format(hasattr(unreal, "WaterRuntimeSettings")))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p68_done.txt", "w").write("ok")

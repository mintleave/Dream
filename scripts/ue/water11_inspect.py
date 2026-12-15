import unreal, traceback
log = lambda m: unreal.log("[W11] {}".format(m))
try:
    # 1) cvars
    for cv in ["r.Water.Enabled", "r.Water.WaterMesh.Enabled", "r.Water.WaterMesh.EnableRendering",
               "r.Water.WaterMesh.LocalOnlyTessellation", "r.Water.WaterMesh.GPUQuadTree",
               "r.Water.WaterMesh.TileSize", "r.Water.WaterMesh.FarDistanceMeshExtent",
               "r.Water.WaterMesh.LODCountBias", "r.Water.WaterMesh.ForceRebuildMeshPerFrame"]:
        got = False
        for fn in ("get_console_variable_int_value", "get_console_variable_float_value", "get_console_variable_string_value"):
            try:
                v = getattr(unreal.SystemLibrary, fn)(cv)
                log("cvar {} = {} ({})".format(cv, v, fn))
                got = True
                break
            except Exception:
                pass
        if not got:
            log("cvar {} 读取失败".format(cv))

    def dump_actor(a, tag):
        cls = a.get_class().get_name()
        loc = a.get_actor_location()
        log("{} {} '{}' loc=({:.0f},{:.0f},{:.0f})".format(tag, cls, a.get_actor_label(), loc.x, loc.y, loc.z))

    def dump_zone(z, tag):
        for p in ("zone_extent", "water_mesh_component", "is_main_zone"):
            try:
                log("  {} zone.{} = {}".format(tag, p, z.get_editor_property(p)))
            except Exception:
                pass
        for c in z.get_components_by_class(unreal.ActorComponent):
            cn = c.get_class().get_name()
            if cn == "WaterMeshComponent":
                log("  {} WaterMeshComponent:".format(tag))
                for p in ("tile_size", "used_materials", "material_to_mid", "far_distance_material",
                          "far_distance_mesh_extent", "b_is_enabled", "is_enabled", "tessellation_factor",
                          "water_quad_tree", "dynamic_water_mesh_center", "lod_count_bias", "usable_bounds"):
                    try:
                        v = c.get_editor_property(p)
                        s = str(v)
                        if len(s) > 300:
                            s = s[:300] + "..."
                        log("    wmc.{} = {}".format(p, s))
                    except Exception:
                        pass
                names = [n for n in dir(c) if not n.startswith("_")]
                log("    wmc attrs: {}".format([n for n in names if any(k in n.lower() for k in (
                    "extent", "material", "enable", "tile", "center", "zone", "rebuild", "used", "bounds", "quad", "far"))]))

    # 2) example map
    try:
        ok = unreal.EditorLoadingAndSavingUtils.load_map("/Water/FluidSimulation/Fluidsim_Terrain")
        log("==== 示例关卡加载: {} ====".format(ok))
        for a in unreal.EditorLevelLibrary.get_all_level_actors():
            cls = a.get_class().get_name()
            if "Water" in cls or cls == "Landscape":
                dump_actor(a, "EX")
                if cls == "WaterZone":
                    dump_zone(a, "EX")
                if cls.startswith("WaterBody"):
                    comp = a.get_component_by_class(unreal.WaterBodyComponent)
                    if comp:
                        for p in ("ocean_extents", "water_material", "water_mesh_override", "water_waves_asset_reference",
                                  "water_heightmap_settings", "underwater_post_process_material"):
                            try:
                                v = comp.get_editor_property(p)
                                s = str(v)
                                if len(s) > 200:
                                    s = s[:200] + "..."
                                log("  EX body.{} = {}".format(p, s))
                            except Exception:
                                pass
    except Exception:
        log("示例关卡加载失败:\n" + traceback.format_exc())

    # 3) our map
    log("==== L_Beach ====")
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        cls = a.get_class().get_name()
        if "Water" in cls or a.get_actor_label() in ("Sea", "Ocean", "WaterZone"):
            dump_actor(a, "LV")
            if cls == "WaterZone":
                dump_zone(a, "LV")
            if cls.startswith("WaterBody"):
                comp = a.get_component_by_class(unreal.WaterBodyComponent)
                if comp:
                    for p in ("ocean_extents", "water_material", "water_mesh_override",
                              "water_waves_asset_reference", "water_heightmap_settings", "target_wave_mask_depth",
                              "underwater_post_process_material", "water_body_type", "zone", "water_zone"):
                        try:
                            v = comp.get_editor_property(p)
                            s = str(v)
                            if len(s) > 200:
                                s = s[:200] + "..."
                            log("  LV body.{} = {}".format(p, s))
                        except Exception:
                            pass
    # world water subsystem / zone lookup
    try:
        ws = unreal.SystemLibrary.get_game_instance() if False else None
    except Exception:
        pass
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p67_done.txt", "w").write("ok")

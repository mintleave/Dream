import unreal, traceback
log = lambda m: unreal.log("[W16] {}".format(m))
try:
    # actors & camera reference
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        cls = a.get_class().get_name()
        if cls in ("PlayerStart", "StaticMeshActor") and a.get_actor_label() in ("PlayerStart", "Ground_Sand", "Sea", "WaterZone", "Ocean"):
            loc = a.get_actor_location()
            log("{} '{}' loc=({:.0f},{:.0f},{:.0f})".format(cls, a.get_actor_label(), loc.x, loc.y, loc.z))

    # wave asset
    for path in ["/Water/Waves/GerstnerWaves_Ocean", "/Water/Waves/GerstnerWaves_Lake"]:
        w = unreal.EditorAssetLibrary.load_asset(path)
        log("WAVE {} -> {}".format(path, w))
        if w:
            for p in ("waves", "max_wave_height", "water_waves", "wave_data", "asset_name"):
                try:
                    v = w.get_editor_property(p)
                    log("  w.{} = {}".format(p, str(v)[:1500]))
                except Exception as e:
                    log("  w.{} fail {}".format(p, str(e)[:80]))
            log("  wave attrs: {}".format([n for n in dir(w) if not n.startswith("_")][:60]))

    # material params
    def dump_mic(path):
        m = unreal.EditorAssetLibrary.load_asset(path)
        log("MIC {} -> {}".format(path, m))
        if not m:
            return
        try:
            log("  parent = {}".format(m.get_editor_property("parent")))
        except Exception:
            pass
        try:
            for sp in m.get_editor_property("scalar_parameter_values"):
                log("  scalar {} = {}".format(sp.parameter_info.name, sp.parameter_value))
        except Exception as e:
            log("  scalar fail {}".format(e))
        try:
            for vp in m.get_editor_property("vector_parameter_values"):
                c = vp.parameter_value
                log("  vector {} = ({:.3f},{:.3f},{:.3f},{:.3f})".format(vp.parameter_info.name, c.r, c.g, c.b, c.a))
        except Exception as e:
            log("  vector fail {}".format(e))
        try:
            for tp in m.get_editor_property("texture_parameter_values"):
                log("  texture {} = {}".format(tp.parameter_info.name, tp.parameter_value))
        except Exception as e:
            log("  texture fail {}".format(e))
    for p in ["/Water/Materials/WaterSurface/Water_Material_Ocean",
              "/Water/Materials/WaterSurface/Water_Material_Inst",
              "/Water/Materials/WaterSurface/Water_Material_Lake",
              "/Water/Materials/WaterSurface/Water_FarMesh"]:
        dump_mic(p)

    # ocean component props
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            comp = a.get_component_by_class(unreal.WaterBodyComponent)
            names = [n for n in dir(comp) if not n.startswith("_")]
            log("ocean comp attrs: {}".format([n for n in names if any(k in n.lower() for k in ("wave", "material", "extent", "info", "depth", "height", "render"))]))
            for p in ("water_waves_asset_reference", "water_material", "ocean_extents", "b_center_on_water_zone",
                      "water_heightmap_settings", "target_wave_mask_depth", "water_info_material",
                      "underwater_post_process_material", "wave_height", "max_wave_height"):
                try:
                    v = comp.get_editor_property(p)
                    log("  ocean.{} = {}".format(p, str(v)[:300]))
                except Exception:
                    pass
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p72_done.txt", "w").write("ok")

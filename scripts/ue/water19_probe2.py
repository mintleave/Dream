import unreal, traceback
log = lambda m: unreal.log("[W19] {}".format(m))
try:
    log("GerstnerWaterWaves: {}".format(getattr(unreal, "GerstnerWaterWaves", None)))
    log("GeneratorSimple: {}".format(getattr(unreal, "GerstnerWaterWaveGeneratorSimple", None)))
    log("WaterWavesAsset: {}".format(getattr(unreal, "WaterWavesAsset", None)))
    log("WaterWavesAssetReference: {}".format(getattr(unreal, "WaterWavesAssetReference", None)))
    for p in ["/Game/Environment/Materials", "/Game/Environment", "/Game/Environment/Water", "/Game/Environment/Textures"]:
        try:
            assets = unreal.EditorAssetLibrary.list_assets(p, recursive=True)
            log("ASSETS {}: {}".format(p, [a.split(".")[-1] for a in assets][:40]))
        except Exception as e:
            log("ASSETS {} fail {}".format(p, str(e)[:80]))

    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            ww = a.get_editor_property("water_waves")
            try:
                asset = ww.get_editor_property("water_waves_asset")
                log("ww.water_waves_asset = {}".format(asset))
                if asset:
                    try:
                        inner = asset.get_editor_property("water_waves")
                        log("  asset.water_waves = {} ({})".format(inner, inner.get_class().get_name() if inner else None))
                    except Exception as e:
                        log("  asset.water_waves fail: {}".format(str(e)[:120]))
                    try:
                        inner2 = asset.get_editor_property("waves_source")
                        log("  asset.waves_source = {}".format(inner2))
                    except Exception as e:
                        log("  asset.waves_source fail: {}".format(str(e)[:120]))
            except Exception as e:
                log("ww.water_waves_asset fail: {}".format(str(e)[:120]))
            try:
                log("max wave height = {}".format(ww.get_max_wave_height()))
            except Exception as e:
                log("max wave height fail {}".format(e))
            try:
                log("ww props list: {}".format([n for n in dir(unreal.WaterWavesAssetReference) if not n.startswith("_")]))
            except Exception:
                pass

    # sand actor material
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ground_Sand":
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            log("sand mesh = {} mat0 = {}".format(comp.get_editor_property("static_mesh"), comp.get_material(0)))
            sm = comp.get_editor_property("static_mesh")
            try:
                b = sm.get_bounds()
                log("sand bounds origin={} extent={}".format(b.origin, b.box_extent))
            except Exception as e:
                log("bounds fail {}".format(e))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p75_done.txt", "w").write("ok")

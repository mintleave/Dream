import unreal, traceback
log = lambda m: unreal.log("[W20] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() in ("Ocean", "WaterZone", "Seabed"):
            a.destroy_actor()

    # 海床：从岸边 z=-40 斜着下到 400m 外 z=-450
    sand_mat = unreal.load_asset("/Game/Materials/M_Sand_Final")
    mesh = unreal.load_asset("/Engine/BasicShapes/Plane")
    sb = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, -20000.0, -245.0),
                                          unreal.Rotator(roll=0.587, pitch=0.0, yaw=0.0))
    sb.set_actor_label("Seabed")
    smc = sb.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    sb.set_actor_scale3d(unreal.Vector(600.0, 400.0, 1.0))
    smc.set_material(0, sand_mat)
    tr = sb.get_actor_transform()
    log("seabed z@shore={} z@far={}".format(
        tr.transform_location(unreal.Vector(0.0, 20000.0, 0.0)),
        tr.transform_location(unreal.Vector(0.0, -20000.0, 0.0))))

    # WaterZone + Ocean 放到岸边，水面 z=-10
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
    try:
        comp.set_editor_property("target_wave_mask_depth", 2000.0)
    except Exception:
        pass

    # 自定义轻浪（浪朝岸 +Y 方向）
    waves = unreal.new_object(unreal.GerstnerWaterWaves, outer=ocean, name="BeachWaves")
    gen = unreal.new_object(unreal.GerstnerWaterWaveGeneratorSimple, outer=waves, name="BeachWaveGen")
    vals = dict(num_waves=5, seed=3, randomness=0.8, min_wavelength=260.0, max_wavelength=1600.0,
                wavelength_falloff=1.5, min_amplitude=0.6, max_amplitude=7.0, amplitude_falloff=1.6,
                wind_angle_deg=90.0, direction_angular_spread_deg=35.0, small_wave_steepness=0.15,
                large_wave_steepness=0.08, steepness_falloff=1.0)
    for k, v in vals.items():
        try:
            gen.set_editor_property(k, v)
        except Exception as e:
            log("gen.{} fail {}".format(k, str(e)[:100]))
    waves.set_editor_property("gerstner_wave_generator", gen)
    ocean.set_water_waves(waves)
    log("ocean.water_waves -> {}".format(ocean.get_editor_property("water_waves")))

    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Sea":
            a.destroy_actor()
            log("删除自建 Sea")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p76_done.txt", "w").write("ok")

import os, unreal, traceback
log = lambda m: unreal.log("[W40] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    mode = os.environ.get("DREAM_TEST", "waves_off")
    log("mode = {}".format(mode))

    # ---------- 1) 材质实例参数（改完立即保存 + 重新加载校验）----------
    mic_path = "/Game/Environment/Water/MI_Ocean_Beach"
    mic = unreal.load_asset(mic_path)
    def set_sw(k, v):
        MEL.set_material_instance_static_switch_parameter_value(mic, k, v)
    def set_sc(k, v):
        MEL.set_material_instance_scalar_parameter_value(mic, k, v)
    def set_vec(k, r, g, b, a):
        MEL.set_material_instance_vector_parameter_value(mic, k, unreal.LinearColor(r, g, b, a))

    set_sw("Enable Ocean Foam", False)
    set_sw("UseWaterInfoTexture", False)
    set_sw("UseFixedWaterDepth", False)
    set_sw("Enable Waves", mode != "waves_off")   # 关键对照：关掉 Gerstner 波浪位移
    set_sc("Water Roughness", 0.05)
    set_sc("Water Specular", 0.35)
    set_sc("Water Opacity Mask Offset", -24.0)
    set_sc("Depth for Min Refraction", 5000.0)
    set_vec("Absorption", 16.0, 90.0, 120.0, 8.0)
    set_vec("Scattering", 0.55, 1.15, 1.35, 0.6)
    unreal.EditorAssetLibrary.save_asset(mic_path)
    mic = unreal.load_asset(mic_path)
    log("MIC verify after reload: Waves={} WaterInfo={} Foam={} Rough={} Spec={} Absor={} Scat={}".format(
        MEL.get_material_instance_static_switch_parameter_value(mic, "Enable Waves"),
        MEL.get_material_instance_static_switch_parameter_value(mic, "UseWaterInfoTexture"),
        MEL.get_material_instance_static_switch_parameter_value(mic, "Enable Ocean Foam"),
        MEL.get_material_instance_scalar_parameter_value(mic, "Water Roughness"),
        MEL.get_material_instance_scalar_parameter_value(mic, "Water Specular"),
        MEL.get_material_instance_vector_parameter_value(mic, "Absorption"),
        MEL.get_material_instance_vector_parameter_value(mic, "Scattering")))

    # ---------- 2) 场景：Ocean / Zone / Seabed / 轻浪 ----------
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() in ("Ocean", "WaterZone", "Seabed", "Sea"):
            a.destroy_actor()

    sand_mat = unreal.load_asset("/Game/Materials/M_Sand_Final")
    plane = unreal.load_asset("/Engine/BasicShapes/Plane")
    sb = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, -20000.0, -245.0),
                                          unreal.Rotator(roll=0.587, pitch=0.0, yaw=0.0))
    sb.set_actor_label("Seabed")
    smc = sb.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(plane)
    sb.set_actor_scale3d(unreal.Vector(600.0, 400.0, 1.0))
    smc.set_material(0, sand_mat)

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
    comp.set_editor_property("target_wave_mask_depth", 2000.0)
    ocean.set_water_material(mic)

    if mode != "waves_off_flat":
        waves = unreal.new_object(unreal.GerstnerWaterWaves, outer=ocean, name="BeachWaves")
        gen = unreal.new_object(unreal.GerstnerWaterWaveGeneratorSimple, outer=waves, name="BeachWaveGen")
        vals = dict(num_waves=6, seed=5, randomness=0.7, min_wavelength=180.0, max_wavelength=900.0,
                    wavelength_falloff=1.4, min_amplitude=1.5, max_amplitude=12.0, amplitude_falloff=1.2,
                    wind_angle_deg=90.0, direction_angular_spread_deg=28.0, small_wave_steepness=0.25,
                    large_wave_steepness=0.15, steepness_falloff=1.0)
        for k, v in vals.items():
            gen.set_editor_property(k, v)
        waves.set_editor_property("gerstner_wave_generator", gen)
        ocean.set_water_waves(waves)

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("scene saved; ocean waves={} material={}".format(
        ocean.get_editor_property("water_waves").get_class().get_name(),
        comp.get_editor_property("water_material").get_name()))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p92_done.txt", "w").write("ok")

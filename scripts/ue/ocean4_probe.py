import unreal, traceback
log = lambda m: unreal.log("[WP] {}".format(m))
OUT = "D:\\Project\\Dream\\_downloads"
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()

    log("/Water/Meshes 资产: " + ", ".join(
        p.split("/")[-1].split(".")[0]
        for p in unreal.EditorAssetLibrary.list_assets("/Water/Meshes", recursive=True)))

    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() in ("Ocean", "WaterZone"):
            a.destroy_actor()

    # WaterZone 的属性
    zone = actor_sub.spawn_actor_from_class(
        unreal.WaterZone, unreal.Vector(0.0, -20000.0, -25.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    zone.set_actor_label("WaterZone")
    zprops = [n for n in dir(zone) if not n.startswith("_")]
    log("WaterZone 属性(部分): {}".format([n for n in zprops if any(k in n.lower() for k in ("extent","mesh","level","zone","material","water"))]))
    for k in ("zone_extent", "water_mesh_component", "water_level", "is_main_zone"):
        try:
            log("  zone.{} = {}".format(k, zone.get_editor_property(k)))
        except Exception as e:
            log("  zone.{} 失败".format(k))

    zc = zone.get_component_by_class(unreal.WaterMeshComponent)
    log("WaterMeshComponent: {}".format(zc))
    if zc:
        for k in ("zone_extent", "water_mesh_material", "tessellated_water_mesh"):
            try:
                log("    mesh.{} = {}".format(k, zc.get_editor_property(k)))
            except Exception:
                pass

    ocean = actor_sub.spawn_actor_from_class(
        unreal.WaterBodyOcean, unreal.Vector(0.0, -20000.0, -25.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    ocean.set_actor_label("Ocean")
    oc = ocean.get_component_by_class(unreal.WaterBodyComponent)
    for k in ("ocean_extents", "water_material", "water_mesh_override", "water_heightmap_settings",
              "target_wave_mask_depth", "underwater_post_process_material"):
        try:
            log("  ocean.{} = {}".format(k, oc.get_editor_property(k)))
        except Exception:
            pass
    try:
        log("  waves = {}".format(oc.get_water_waves()))
    except Exception:
        pass

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    for name, loc, pitch, yaw, fov in [
        ("o3_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ]:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
        comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        comp.set_editor_property("fov_angle", fov)
        comp.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, OUT, name + ".png")
        cap.destroy_actor(); log("截图 " + name)
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p63_done.txt","w").write("ok")

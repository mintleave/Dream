import unreal
log = lambda m: unreal.log("[SKY5] {}".format(m))
MAP="/Game/Maps/L_Beach"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
acts = list(unreal.EditorLevelLibrary.get_all_level_actors())

# 天空球这条路走不通：IsSky 材质在这里根本画不出来，反复报覆盖警告。
# 先移除，回到 SkyAtmosphere + 紫色雾，保证画面可用。
for a in acts:
    if a.get_actor_label() == "SkyDome":
        a.destroy_actor(); log("移除 SkyDome（IsSky 天空球画不出来，先放弃这条路）")

for a in acts:
    cn = a.get_class().get_name()
    if cn == "PostProcessVolume":
        s = a.get_editor_property("settings")
        s.set_editor_property("color_gain", unreal.Vector4(1.03, 0.95, 1.13, 1.0))
        s.set_editor_property("color_saturation", unreal.Vector4(1.04, 0.98, 1.10, 1.0))
        a.set_editor_property("settings", s)
        log("后处理增益 -> (1.03, 0.95, 1.13)，整体偏紫")
    elif cn == "SkyLight":
        c = a.get_component_by_class(unreal.SkyLightComponent)
        if c:
            c.set_editor_property("intensity", 1.5)
            log("天光 -> 1.5")

for a in acts:
    c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
    if c:
        c.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.95, 0.72, 0.86, 1.0))
        c.set_editor_property("fog_density", 0.007)
        log("雾 -> 紫粉 (0.95,0.72,0.86)")

log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("m_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("m_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
]:
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
    rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
    cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    comp.set_editor_property("texture_target", rt)
    comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    comp.set_editor_property("fov_angle", fov)
    comp.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, "D:\\Project\\Dream\\_downloads", name + ".png")
    cap.destroy_actor(); log("截图 " + name)
open("D:\\Project\\Dream\\_downloads\\p34_done.txt", "w").write("ok")

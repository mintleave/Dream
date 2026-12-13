import unreal
log = lambda m: unreal.log("[LIGHT2] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

# 删除旧补光
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if a.get_actor_label() == "FillLight":
        a.destroy_actor()

# 补光：从太阳的反方向打，冷色，不投影
fill = actor_sub.spawn_actor_from_class(unreal.DirectionalLight,
    unreal.Vector(0, 0, 800), unreal.Rotator(roll=0.0, pitch=-25.0, yaw=-150.0))
fill.set_actor_label("FillLight")
fc = fill.get_component_by_class(unreal.DirectionalLightComponent)
fc.set_editor_property("intensity", 1.6)
fc.set_editor_property("light_color", unreal.Color(200, 220, 255, 255))
fc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
fc.set_editor_property("cast_shadows", False)
fc.set_editor_property("atmosphere_sun_light", False)
log("补光已添加（冷色 1.6，无阴影）")

for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if a.get_class().get_name() == "SkyLight":
        c = a.get_component_by_class(unreal.SkyLightComponent)
        c.set_editor_property("intensity", 2.4)
        log("天空光提到 2.4")

# 伞面材质改成双面（解决伞下全黑）
try:
    m = unreal.load_asset("/Game/Materials/M_Fabric")
    if m:
        m.set_editor_property("two_sided", True)
        unreal.MaterialEditingLibrary.recompile_material(m)
        unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
        log("M_Fabric 改为双面材质")
except Exception as e:
    log("双面设置失败: {}".format(e))

log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("lit_umb", (1500.0, 4200.0, 180.0), -8.0, -125.0, 65.0),
    ("lit_play", (250.0, 5000.0, 210.0), -7.0, -90.0, 72.0),
]:
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
    rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
    cap = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc),
        unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    comp.set_editor_property("texture_target", rt)
    comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    comp.set_editor_property("fov_angle", fov)
    comp.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, OUT, name + ".png")
    cap.destroy_actor()
    log("截图 {}".format(name))
open(OUT + "\\lit_done.txt", "w").write("ok")
log("完成")
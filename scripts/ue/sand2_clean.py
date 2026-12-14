import unreal, traceback
log = lambda m: unreal.log("[SAND2] {}".format(m))
MAT="/Game/Materials"; TEXDIR="/Game/Environment/Textures"; OUT="D:\\Project\\Dream\\_downloads"
mel = unreal.MaterialEditingLibrary
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()
    def expr(m, cls, x, y):
        e = mel.create_material_expression(m, cls, x, y);  return e
    def const(m, v, x, y):
        e = expr(m, unreal.MaterialExpressionConstant, x, y); e.set_editor_property("r", float(v)); return e
    def vec3(m, r, g, b, x, y):
        e = expr(m, unreal.MaterialExpressionConstant3Vector, x, y)
        e.set_editor_property("constant", unreal.LinearColor(r, g, b, 1.0)); return e
    def link(a, o, b, i):
        if not mel.connect_material_expressions(a, o, b, i): raise RuntimeError("link " + i)
    t_color = t_norm = None
    for a in unreal.EditorAssetLibrary.list_assets(TEXDIR, recursive=False):
        p = a.split(".")[0]
        if "Color" in p and "Water" not in p: t_color = p
        if "Normal" in p and "Water" not in p: t_norm = p
    m = unreal.load_asset(MAT + "/M_Sand_Final")
    mel.delete_all_material_expressions(m); m.set_editor_property("two_sided", False)
    tex = expr(m, unreal.MaterialExpressionTextureSample, -800, 0)
    tex.set_editor_property("texture", unreal.load_asset(t_color))
    tc = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 120)
    tc.set_editor_property("u_tiling", 110.0); tc.set_editor_property("v_tiling", 110.0)
    link(tc, "", tex, "UVs")
    pale = vec3(m, 0.97, 0.92, 0.88, -800, 340)   # 更白、更素的沙
    lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -520, 60)
    link(tex, "RGB", lerp, "A"); link(pale, "", lerp, "B"); link(const(m, 0.88, -520, 260), "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    if t_norm:
        nm = expr(m, unreal.MaterialExpressionTextureSample, -800, 620)
        nm.set_editor_property("texture", unreal.load_asset(t_norm))
        tc2 = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 740)
        tc2.set_editor_property("u_tiling", 110.0); tc2.set_editor_property("v_tiling", 110.0)
        link(tc2, "", nm, "UVs")
        flat = vec3(m, 0.0, 0.0, 1.0, -800, 900)
        fb = expr(m, unreal.MaterialExpressionLinearInterpolate, -500, 700)
        link(nm, "RGB", fb, "A"); link(flat, "", fb, "B"); link(const(m, 0.80, -700, 1000), "", fb, "Alpha")
        mel.connect_material_property(fb, "", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(const(m, 0.93, -520, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(m, 0.10, -520, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("沙地 -> 贴图权重 12%，法线 20%，基色 (0.97,0.92,0.88)")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() == "DirectionalLight" and a.get_actor_label().startswith("Sun"):
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            c.set_editor_property("light_color", unreal.Color(r=255, g=235, b=215, a=255))
            log("太阳 -> 更白 (255,235,215)")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("保存完成")
    for name, loc, pitch, yaw, fov in [("s5_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0)]:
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
open(r"D:\Project\Dream\_downloads\p52_done.txt","w").write("ok")

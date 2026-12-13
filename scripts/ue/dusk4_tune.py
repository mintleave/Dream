import unreal
log = lambda m: unreal.log("[FIX4] {}".format(m))
MAP="/Game/Maps/L_Beach"; MAT="/Game/Materials"; TEXDIR="/Game/Environment/Textures"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
mel = unreal.MaterialEditingLibrary

def expr(m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None: raise RuntimeError("node")
    return e
def const(m, v, x, y):
    e = expr(m, unreal.MaterialExpressionConstant, x, y); e.set_editor_property("r", float(v)); return e
def vec3(m, r, g, b, x, y):
    e = expr(m, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(r, g, b, 1.0)); return e
def link(a, o, b, i):
    if not mel.connect_material_expressions(a, o, b, i): raise RuntimeError("link " + i)

# 海：亮一点 + 更锐的反光
m = unreal.load_asset(MAT + "/M_Sea_Gradient")
mel.delete_all_material_expressions(m); m.set_editor_property("two_sided", False)
wp = expr(m, unreal.MaterialExpressionWorldPosition, -1800, 0)
axis = vec3(m, 0, -1, 0, -1800, 160)
dot = expr(m, unreal.MaterialExpressionDotProduct, -1550, 0)
link(wp, "", dot, "A"); link(axis, "", dot, "B")
div = expr(m, unreal.MaterialExpressionDivide, -1350, 0)
link(dot, "", div, "A"); link(const(m, 60000.0, -1550, 240), "", div, "B")
add = expr(m, unreal.MaterialExpressionAdd, -1150, 0)
link(div, "", add, "A"); link(const(m, 1.0, -1350, 240), "", add, "B")
inv = expr(m, unreal.MaterialExpressionDivide, -950, 0)
link(const(m, 1.0, -1150, 240), "", inv, "A"); link(add, "", inv, "B")
om = expr(m, unreal.MaterialExpressionSubtract, -750, 0)
link(const(m, 1.0, -950, 240), "", om, "A"); link(inv, "", om, "B")
near = vec3(m, 0.22, 0.44, 0.56, -950, 380)
far = vec3(m, 0.10, 0.22, 0.38, -950, 540)
lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -450, 200)
link(near, "", lerp, "A"); link(far, "", lerp, "B"); link(om, "", lerp, "Alpha")
mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(const(m, 0.04, -450, 420), "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.connect_material_property(const(m, 0.85, -450, 520), "", unreal.MaterialProperty.MP_SPECULAR)
mel.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
log("海 -> 亮蓝绿 / 粗糙度 0.04 / 高光 0.85")

# 沙：去掉脏棕，往粉米色
t_color = t_norm = None
for a in unreal.EditorAssetLibrary.list_assets(TEXDIR, recursive=False):
    p = a.split(".")[0]
    if "Color" in p: t_color = p
    if "Normal" in p: t_norm = p
m = unreal.load_asset(MAT + "/M_Sand_Final")
mel.delete_all_material_expressions(m); m.set_editor_property("two_sided", False)
tex = expr(m, unreal.MaterialExpressionTextureSample, -800, 0)
tex.set_editor_property("texture", unreal.load_asset(t_color))
tc = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 120)
tc.set_editor_property("u_tiling", 110.0); tc.set_editor_property("v_tiling", 110.0)
link(tc, "", tex, "UVs")
pale = vec3(m, 1.0, 0.93, 0.90, -800, 340)
lerp = expr(m, unreal.MaterialExpressionLinearInterpolate, -520, 60)
link(tex, "RGB", lerp, "A"); link(pale, "", lerp, "B"); link(const(m, 0.85, -520, 260), "", lerp, "Alpha")
mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
if t_norm:
    nm = expr(m, unreal.MaterialExpressionTextureSample, -800, 620)
    nm.set_editor_property("texture", unreal.load_asset(t_norm))
    tc2 = expr(m, unreal.MaterialExpressionTextureCoordinate, -1150, 740)
    tc2.set_editor_property("u_tiling", 110.0); tc2.set_editor_property("v_tiling", 110.0)
    link(tc2, "", nm, "UVs")
    mel.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)
mel.connect_material_property(const(m, 0.9, -260, 460), "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.connect_material_property(const(m, 0.15, -260, 560), "", unreal.MaterialProperty.MP_SPECULAR)
mel.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
log("沙 -> 粉米白（贴图权重 15%）")

# 雾稀一点，让太阳附近更亮
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
    if c:
        c.set_editor_property("fog_density", 0.006)
        c.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(1.0, 0.78, 0.80, 1.0))
        log("雾 -> 0.006")

log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("g_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("g_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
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
open("D:\\Project\\Dream\\_downloads\\p29_done.txt", "w").write("ok")

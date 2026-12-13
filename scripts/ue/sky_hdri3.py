import unreal
log = lambda m: unreal.log("[SKY3] {}".format(m))
MAP="/Game/Maps/L_Beach"; MAT="/Game/Materials"
unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
acts = list(unreal.EditorLevelLibrary.get_all_level_actors())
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

# 1. 天空材质：给 HDRI 叠一层紫（压低绿、抬一点蓝）
m = unreal.load_asset(MAT + "/M_Sky_HDRI")
mel.delete_all_material_expressions(m)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("two_sided", True)
try:
    m.set_editor_property("is_sky", True)
except Exception as e:
    log("is_sky: {}".format(e))
ts = expr(m, unreal.MaterialExpressionTextureSample, -900, 0)
ts.set_editor_property("texture", unreal.load_asset("/Game/Environment/Sky/belfast_sunset_puresky_2k"))
tc = expr(m, unreal.MaterialExpressionTextureCoordinate, -1200, 120)
tc.set_editor_property("u_tiling", 1.0); tc.set_editor_property("v_tiling", 1.0)
link(tc, "", ts, "UVs")
# 紫化：R 1.0 / G 0.82 / B 1.12
tint = vec3(m, 1.0, 0.82, 1.12, -900, 320)
mul = expr(m, unreal.MaterialExpressionMultiply, -500, 0)
link(ts, "RGB", mul, "A"); link(tint, "", mul, "B")
mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
log("天空材质：HDRI * (1.0, 0.82, 1.12) 偏紫")

# 2. 兜底：把 SkyAtmosphere 加回来。天空球能盖住就看不到它，盖不住至少有天
has_atmo = any(a.get_class().get_name() == "SkyAtmosphere" for a in acts)
if not has_atmo:
    a = actor_sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0,0,0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label("SkyAtmosphere")
    log("SkyAtmosphere 已恢复（兜底）")
else:
    log("SkyAtmosphere 已存在")

log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
for name, loc, pitch, yaw, fov in [
    ("j_eye", (250.0, 1500.0, 165.0), -3.0, -90.0, 85.0),
    ("j_up", (250.0, 1500.0, 165.0), 8.0, -90.0, 85.0),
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
open("D:\\Project\\Dream\\_downloads\\p32_done.txt", "w").write("ok")

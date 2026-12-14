# -*- coding: utf-8 -*-
"""M6：导入 Fab 的 Beach chair（glb），看一眼尺寸和朝向"""

import unreal

log = lambda m: unreal.log("[CHAIR] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DST = "/Game/Environment/Props"
SRC = r"D:\Project\Dream\DreamBeach\Plugins\Beach chair-e26e7f1e\beach_chair.glb"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p40_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()

if not unreal.EditorAssetLibrary.does_directory_exist(DST):
    unreal.EditorAssetLibrary.make_directory(DST)

task = unreal.AssetImportTask()
task.set_editor_property("filename", SRC)
task.set_editor_property("destination_path", DST)
task.set_editor_property("destination_name", "beach_chair")
task.set_editor_property("automated", True)
task.set_editor_property("save", True)
task.set_editor_property("replace_existing", True)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
imported = list(task.get_editor_property("imported_object_paths") or [])
log("导入 {} 个资产".format(len(imported)))
for p in imported:
    log("  {}".format(p))

mesh = None
for p in imported:
    a = unreal.load_asset(p)
    if a and isinstance(a, unreal.StaticMesh):
        mesh = a
        log("StaticMesh: {} 材质数 {}".format(p, len(a.static_materials)))
        break

if mesh is None:
    # 兜底：扫目录
    for p in unreal.EditorAssetLibrary.list_assets(DST, recursive=True):
        a = unreal.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            mesh = a
            log("兜底找到 StaticMesh: {}".format(p))
            break

if mesh:
    box = mesh.get_bounding_box()
    log("包围盒 min={} max={} 尺寸={}".format(box.min, box.max, box.max - box.min))
    size = box.max - box.min
    # 放到一个空地看看
    a = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(1600.0, 1800.0, 0.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label("ChairPreview")
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    smc.set_static_mesh(mesh)
    # 目标长度 ~1.9m（190cm）
    longest = max(size.x, size.y)
    if longest > 0:
        s = 190.0 / longest
        a.set_actor_scale3d(unreal.Vector(s, s, s))
        log("缩放 {}（最长边 {:.1f}cm -> 190cm）".format(round(s, 4), longest))
else:
    log("!! 没有 StaticMesh")

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

for name, loc, pitch, yaw, fov in [
    ("c_chair", (1600.0, 900.0, 160.0), -18.0, 90.0, 60.0),
]:
    rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
    rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
    cap = actor_sub.spawn_actor_from_class(
        unreal.SceneCapture2D, unreal.Vector(*loc),
        unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    comp.set_editor_property("texture_target", rt)
    comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    comp.set_editor_property("fov_angle", fov)
    comp.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, OUT, name + ".png")
    cap.destroy_actor()
    log("截图 {}".format(name))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

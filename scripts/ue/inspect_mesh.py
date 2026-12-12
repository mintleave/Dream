# -*- coding: utf-8 -*-
"""
检查已导入 UE 的角色资产（只读，不会崩溃）

用法：
    UnrealEditor-Cmd.exe DreamBeach.uproject -run=pythonscript -script="inspect_mesh.py" -unattended -nosplash

输出标记：
    [DREAM-RESULT] KEY=VALUE
"""

import unreal

MESH_PATHS = [
    "/Game/Characters/Dream/SK_Dream",
    "/Game/Characters/Dream/dream_v1",
    "/Game/Characters/Dream/dream_v1_SkeletalMesh",
]


def result(key, value):
    unreal.log("[DREAM-RESULT] {}={}".format(key, value))


def log(msg):
    unreal.log("[DREAM] {}".format(msg))


def find_mesh():
    # 先试固定路径
    for p in MESH_PATHS:
        if unreal.EditorAssetLibrary.does_asset_exist(p):
            return unreal.load_asset(p)

    # 再扫描目录，找第一个 SkeletalMesh
    folder = "/Game/Characters/Dream"
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        for path in unreal.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False):
            obj = unreal.load_asset(path)
            if isinstance(obj, unreal.SkeletalMesh):
                return obj
    return None


def main():
    assets = []
    folder = "/Game/Characters/Dream"
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        assets = list(unreal.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False))

    log("目录 {} 下共 {} 个资产".format(folder, len(assets)))
    for a in assets:
        log("  " + str(a))
    result("asset_count", len(assets))

    mesh = find_mesh()
    if mesh is None:
        unreal.log_error("[DREAM-ERR] 没找到 SkeletalMesh")
        return

    result("mesh_path", mesh.get_path_name())

    bounds = mesh.get_bounds()
    height = bounds.box_extent.z * 2.0
    result("height_units", round(height, 2))
    result("height_meters", round(height / 100.0, 3))
    result("origin_z", round(bounds.origin.z, 2))
    result("extent_x", round(bounds.box_extent.x, 2))
    result("extent_y", round(bounds.box_extent.y, 2))

    # 骨骼数量
    try:
        skeleton = mesh.skeleton
        ref_skeleton = skeleton.get_editor_property("reference_skeleton") if skeleton else None
        if ref_skeleton:
            bones = ref_skeleton.get_editor_property("bone_tree")
            result("bone_count", len(bones))
            names = [str(b.get_editor_property("name")) for b in bones]
            log("前 20 根骨骼: {}".format(", ".join(names[:20])))
    except Exception as e:
        log("读取骨骼失败: {}".format(e))

    # 材质槽
    try:
        mats = mesh.get_editor_property("materials")
        result("material_slots", len(mats))
        for i, m in enumerate(mats):
            mi = m.get_editor_property("material_interface")
            log("  槽 {}: {}".format(i, mi.get_name() if mi else "(空)"))
    except Exception as e:
        log("读取材质失败: {}".format(e))

    # 表情
    try:
        morphs = list(mesh.get_all_morph_target_names()) if hasattr(mesh, "get_all_morph_target_names") else []
        result("morph_targets", len(morphs))
        if morphs:
            log("表情: {}".format(", ".join(morphs[:40])))
    except Exception as e:
        log("读取 Morph 失败: {}".format(e))

    log("检查结束")


main()

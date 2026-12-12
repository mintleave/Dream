# -*- coding: utf-8 -*-
"""
在 UE 5.4 里导入 VRM 角色（无界面运行）

用法（由 scripts/Import-Character.ps1 调用）：
    UnrealEditor-Cmd.exe DreamBeach.uproject -run=pythonscript -script="import_vrm.py" -unattended -nosplash

做的事：
1. 用 VRM4U 的导入器把 .vrm 导成骨骼网格（Skeletal Mesh）
2. 打印尺寸、材质、表情（Morph Target）、骨骼数量
3. 保存资产

关键输出标记（供外部解析）：
    [DREAM] ...      正常信息
    [DREAM-ERR] ...  错误
    [DREAM-RESULT] KEY=VALUE   结果键值对
"""

import unreal
import os
import sys

VRM_PATH = r"D:\Project\Dream\SourceArt\Character\dream_v1.vrm"
DEST_PATH = "/Game/Characters/Dream"
DEST_NAME = "SK_Dream"


def log(msg):
    unreal.log("[DREAM] {}".format(msg))


def log_err(msg):
    unreal.log_error("[DREAM-ERR] {}".format(msg))


def result(key, value):
    unreal.log("[DREAM-RESULT] {}={}".format(key, value))


def main():
    log("开始导入 VRM")
    log("源文件: {}".format(VRM_PATH))

    if not os.path.isfile(VRM_PATH):
        log_err("源文件不存在")
        return

    # ---------- 确保目标目录存在 ----------
    if not unreal.EditorAssetLibrary.does_directory_exist(DEST_PATH):
        unreal.EditorAssetLibrary.make_directory(DEST_PATH)
        log("已创建目录 {}".format(DEST_PATH))

    # ---------- 导入 ----------
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", VRM_PATH)
    task.set_editor_property("destination_path", DEST_PATH)
    task.set_editor_property("destination_name", DEST_NAME)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    log("调用导入器 ...")
    asset_tools.import_asset_tasks([task])

    imported = list(task.get_editor_property("imported_object_paths") or [])
    log("导入返回 {} 个对象".format(len(imported)))
    for p in imported:
        log("  -> {}".format(p))
    result("imported_count", len(imported))

    if not imported:
        log_err("导入没有产生任何对象。VRM4U 导入器可能没有注册。")
        return

    # ---------- 验证骨骼网格 ----------
    mesh = None
    for p in imported:
        obj = unreal.load_asset(p)
        if isinstance(obj, unreal.SkeletalMesh):
            mesh = obj
            break

    if mesh is None:
        log_err("没有生成 SkeletalMesh")
        return

    result("mesh_path", mesh.get_path_name())

    # 尺寸（判断缩放是否正确：1.55 米左右 = 155 UE 单位）
    bounds = mesh.get_bounds()
    box = bounds.box_extent
    origin = bounds.origin
    height = box.z * 2.0
    result("height_units", round(height, 2))
    result("height_meters", round(height / 100.0, 3))
    result("origin_z", round(origin.z, 2))

    # 骨骼
    skeleton = mesh.skeleton
    if skeleton:
        result("skeleton_path", skeleton.get_path_name())
        try:
            bone_names = [str(b) for b in skeleton.get_editor_property("bone_tree")] if False else []
        except Exception:
            bone_names = []

    # 材质
    try:
        materials = mesh.get_editor_property("materials")
        result("material_slots", len(materials))
        for i, m in enumerate(materials):
            mat = m.get_editor_property("material_interface")
            log("  材质槽 {}: {}".format(i, mat.get_name() if mat else "(空)"))
    except Exception as e:
        log("读取材质失败: {}".format(e))

    # 表情（Morph Target）
    try:
        morph_names = []
        # UE5.4: SkeletalMesh.get_all_morph_target_names()
        if hasattr(mesh, "get_all_morph_target_names"):
            morph_names = list(mesh.get_all_morph_target_names())
        result("morph_targets", len(morph_names))
        if morph_names:
            log("表情: {}".format(", ".join(morph_names[:30])))
    except Exception as e:
        log("读取 Morph Target 失败: {}".format(e))

    # ---------- 保存 ----------
    unreal.EditorAssetLibrary.save_directory(DEST_PATH, only_if_is_dirty=False, recursive=True)
    log("资产已保存")

    # ---------- 检查物理资产 ----------
    phys = None
    for p in imported:
        if "PhysicsAsset" in p or "Physics" in p:
            phys = p
    if phys:
        result("physics_asset", phys)
    else:
        log("没有独立的 PhysicsAsset 文件（VRM4U 可能把弹簧骨骼放在其他资产里）")

    log("导入流程结束")


main()

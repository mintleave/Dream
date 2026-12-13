# -*- coding: utf-8 -*-
"""
用 RTG_dream_v1 把 Mannequin 的基础动作批量重定向到 SKEL_dream_v1

输出到 /Game/Characters/Dream/Anims/，命名加前缀 Dream_

用法：
    UnrealEditor-Cmd.exe DreamBeach.uproject -run=pythonscript -script="retarget_anims.py" -unattended -nosplash
"""

import unreal

SOURCE_MESH = "/Game/Characters/Mannequins/Meshes/SKM_Manny"
TARGET_MESH = "/Game/Characters/Dream/SK_dream_v1"
RETARGETER = "/Game/Characters/Dream/RTG_dream_v1"
DEST_DIR = "/Game/Characters/Dream/Anims"
PREFIX = "Dream_"

ANIMS = [
    "/Game/Characters/Mannequins/Animations/Manny/MM_Idle",
    "/Game/Characters/Mannequins/Animations/Manny/MM_Walk_Fwd",
    "/Game/Characters/Mannequins/Animations/Manny/MM_Run_Fwd",
    "/Game/Characters/Mannequins/Animations/Manny/MM_Jump",
    "/Game/Characters/Mannequins/Animations/Manny/MM_Land",
    "/Game/Characters/Mannequins/Animations/Manny/MM_Fall_Loop",
    "/Game/Characters/Mannequins/Animations/Manny/MM_T_Pose",
]


def log(msg):
    unreal.log("[RETARGET] {}".format(msg))


def main():
    src = unreal.load_asset(SOURCE_MESH)
    dst = unreal.load_asset(TARGET_MESH)
    rtg = unreal.load_asset(RETARGETER)

    if src is None or dst is None or rtg is None:
        unreal.log_error("[RETARGET] 资产加载失败 src={} dst={} rtg={}".format(src, dst, rtg))
        return

    if not unreal.EditorAssetLibrary.does_directory_exist(DEST_DIR):
        unreal.EditorAssetLibrary.make_directory(DEST_DIR)

    assets = []
    for p in ANIMS:
        a = unreal.load_asset(p)
        if a is None:
            log("跳过（不存在）: {}".format(p))
            continue
        ad = unreal.EditorAssetLibrary.find_asset_data(p)
        if ad is None or not ad.is_valid():
            log("跳过（无 AssetData）: {}".format(p))
            continue
        assets.append(ad)

    log("准备重定向 {} 个动画".format(len(assets)))

    try:
        results = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
            assets_to_retarget=assets,
            source_mesh=src,
            target_mesh=dst,
            ik_retarget_asset=rtg,
            search="",
            replace="",
            prefix=PREFIX,
            suffix="",
            include_referenced_assets=False,
        )
    except Exception as e:
        unreal.log_error("[RETARGET] 批量重定向失败: {}".format(e))
        return

    log("生成 {} 个资产".format(len(results)))

    # 把生成物搬到 DEST_DIR
    moved = 0
    for ad in results:
        try:
            pkg = ad.package_name
            path = unreal.StringLibrary.conv_name_to_string(pkg)
            name = path.split("/")[-1]
            new_path = "{}/{}".format(DEST_DIR, name)
            if path != new_path and unreal.EditorAssetLibrary.does_asset_exist(path):
                r = unreal.EditorAssetLibrary.rename_asset(path, new_path)
                log("  移动 {} -> {} : {}".format(path, new_path, r))
                moved += 1
            else:
                log("  已在目标位置: {}".format(path))
        except Exception as e:
            unreal.log_error("[RETARGET] 移动失败: {}".format(e))

    log("移动完成 {} 个".format(moved))

    # 列出最终目录
    if unreal.EditorAssetLibrary.does_directory_exist(DEST_DIR):
        for p in unreal.EditorAssetLibrary.list_assets(DEST_DIR, recursive=False, include_folder=False):
            log("  最终资产: {}".format(p))

    unreal.EditorAssetLibrary.save_directory(DEST_DIR, only_if_is_dirty=False, recursive=True)
    log("完成")


main()

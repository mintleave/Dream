# -*- coding: utf-8 -*-
"""列出 VRM4U 插件自带的可用资产（动画蓝图 / 角色蓝图 / 示例）"""

import unreal

def log(msg):
    unreal.log("[PLUG] {}".format(msg))

ROOTS = ["/VRM4U", "/VRM4UContent"]

for root in ROOTS:
    if not unreal.EditorAssetLibrary.does_directory_exist(root):
        log("{} 不存在".format(root))
        continue
    log("===== {} =====".format(root))
    items = list(unreal.EditorAssetLibrary.list_assets(root, recursive=True, include_folder=False))
    log("共 {} 个资产".format(len(items)))
    keys = ["AnimBlueprint", "Blueprint", "BlendSpace", "AnimSequence", "IKRetargeter", "Skeleton", "SkeletalMesh", "Curve"]
    for i in items:
        name = i.split("/")[-1].split(".")[0]
        a = unreal.load_asset(i)
        if a is None:
            continue
        cls = a.get_class().get_name()
        if cls in keys:
            log("  [{}] {}".format(cls, i))

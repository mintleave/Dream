# -*- coding: utf-8 -*-
"""探查 UE 5.4 的重定向相关 Python API 与现有资产（只读）"""

import unreal

def log(msg):
    unreal.log("[PROBE] {}".format(msg))

log("---- 含 Retarget 的 Python 类 ----")
names = [n for n in dir(unreal) if "Retarget" in n]
for n in sorted(names):
    log("  " + n)

log("---- RTG_dream_v1 资产详情 ----")
path = "/Game/Characters/Dream/RTG_dream_v1"
if unreal.EditorAssetLibrary.does_asset_exist(path):
    a = unreal.load_asset(path)
    log("类: {}".format(a.get_class().get_name()))
    for prop in ["source_ik_rig", "target_ik_rig"]:
        try:
            v = a.get_editor_property(prop)
            log("  {} = {}".format(prop, v.get_path_name() if v else "(空)"))
        except Exception as e:
            log("  {} 读取失败: {}".format(prop, e))
else:
    log("  不存在")

log("---- 其他 RTG / IK 资产 ----")
for p in ["RTG_UE4_dream_v1", "IK_dream_v1_Mannequin", "IK_dream_v1_VrmHumanoid",
          "IK_dream_v1_MannequinBone", "IK_UEFN_dream_v1_Mannequin"]:
    fp = "/Game/Characters/Dream/" + p
    if unreal.EditorAssetLibrary.does_asset_exist(fp):
        a = unreal.load_asset(fp)
        log("  {} -> {}".format(p, a.get_class().get_name()))

log("---- IKRetargeterController 可用性 ----")
if hasattr(unreal, "IKRetargeterController"):
    ctl = unreal.IKRetargeterController
    methods = [m for m in dir(ctl) if not m.startswith("_")]
    log("  可以，方法: {}".format(", ".join(methods[:40])))
else:
    log("  不可用")

log("---- IKRetargetBatchOperation 可用性 ----")
if hasattr(unreal, "IKRetargetBatchOperation"):
    log("  可用")
    log("  方法: {}".format(", ".join([m for m in dir(unreal.IKRetargetBatchOperation) if not m.startswith("_")][:30])))
else:
    log("  不可用")

log("---- 源动画资产 ----")
for folder in ["/Game/Characters/Mannequins/Animations/Manny",
               "/Game/Characters/Mannequin_UE4/Animations"]:
    if unreal.EditorAssetLibrary.does_directory_exist(folder):
        items = list(unreal.EditorAssetLibrary.list_assets(folder, recursive=False, include_folder=False))
        log("  {}".format(folder))
        for i in items:
            a = unreal.load_asset(i)
            cls = a.get_class().get_name() if a else "?"
            log("    {}  [{}]".format(i.split("/")[-1].split(".")[0], cls))

log("探查结束")

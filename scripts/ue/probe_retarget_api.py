# -*- coding: utf-8 -*-
"""1) 打印批量重定向 API 签名  2) 把 VRM4U 示例骨架设为我们的兼容骨架"""

import unreal

def log(msg):
    unreal.log("[RT] {}".format(msg))

log("===== duplicate_and_retarget 文档 =====")
try:
    doc = unreal.IKRetargetBatchOperation.duplicate_and_retarget.__doc__
    log(doc if doc else "(无文档)")
except Exception as e:
    log("读取失败: {}".format(e))

log("===== BatchRetargetSettings 结构 =====")
try:
    log(str(unreal.BatchRetargetSettings.static_struct()))
except Exception as e:
    log("失败: {}".format(e))

log("===== 设置兼容骨架 =====")
our = unreal.load_asset("/Game/Characters/Dream/SKEL_dream_v1")
sample = unreal.load_asset("/VRM4U/Util/BaseCharacter/Mesh/SKEL_VRoidSimple")
if our and sample:
    cur = list(our.get_editor_property("compatible_skeletons") or [])
    log("当前兼容骨架数: {}".format(len(cur)))
    if sample not in cur:
        cur.append(sample)
        our.set_editor_property("compatible_skeletons", cur)
        unreal.EditorAssetLibrary.save_loaded_asset(our, only_if_is_dirty=False)
        log("已添加示例骨架为兼容骨架")
    else:
        log("已存在，无需修改")
    log("现在兼容骨架数: {}".format(len(list(our.get_editor_property("compatible_skeletons") or []))))
else:
    log("骨架加载失败 our={} sample={}".format(our, sample))

log("完成")

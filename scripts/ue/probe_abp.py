# -*- coding: utf-8 -*-
"""直接按路径加载 VRM4U 的动画蓝图并检查它需要什么配置"""

import unreal

def log(msg):
    unreal.log("[ABP] {}".format(msg))

CANDS = [
    "/VRM4U/Util/BaseCharacter/Mesh/ABP_VRoidSimpleMannequinRetarget",
    "/VRM4U/Util/BaseCharacter/Mesh/ABP_VRoidSimple",
    "/VRM4U/Util/BaseCharacter/BP_VrmMannequinRetarget",
    "/VRM4U/Util/BaseCharacter/BP_VrmCharacterBase",
]

for p in CANDS:
    log("=" * 60)
    log("尝试加载: {}".format(p))
    try:
        a = unreal.load_asset(p)
    except Exception as e:
        log("  异常: {}".format(e))
        continue
    if a is None:
        log("  不存在 / 加载失败")
        continue
    log("  类: {}".format(a.get_class().get_name()))
    if isinstance(a, unreal.AnimBlueprint):
        try:
            sk = a.get_editor_property("target_skeleton")
            log("  目标骨架: {}".format(sk.get_path_name() if sk else "(空)"))
        except Exception as e:
            log("  骨架读取失败: {}".format(e))
    # 默认对象上的属性（找需要指定的源）
    try:
        gen = a.generated_class()
        cdo = unreal.get_default_object(gen)
        log("  ---- 相关属性 ----")
        for n in dir(cdo):
            if n.startswith("_"):
                continue
            low = n.lower()
            if any(k in low for k in ["anim", "mannequin", "source", "retarget", "vrmanim"]):
                try:
                    v = cdo.get_editor_property(n)
                    log("    {} = {}".format(n, v))
                except Exception:
                    log("    {} = (无法读取)".format(n))
    except Exception as e:
        log("  默认对象读取失败: {}".format(e))

log("完成")

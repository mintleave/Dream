# -*- coding: utf-8 -*-
"""确认 VRM4U 的重定向动画蓝图能否直接用于我们的角色（只读）"""

import unreal

def log(msg):
    unreal.log("[CHK] {}".format(msg))


def safe_get(obj, prop):
    try:
        return obj.get_editor_property(prop)
    except Exception as e:
        return "(读取失败: {})".format(e)


log("===== ABP_VRoidSimpleMannequinRetarget =====")
p = "/VRM4U/Util/BaseCharacter/Mesh/ABP_VRoidSimpleMannequinRetarget"
if unreal.EditorAssetLibrary.does_asset_exist(p):
    abp = unreal.load_asset(p)
    log("类: {}".format(abp.get_class().get_name()))
    gen = safe_get(abp, "generated_class")
    log("生成类: {}".format(gen.get_name() if gen else "(空)"))
    sk = safe_get(abp, "target_skeleton")
    log("目标骨架: {}".format(sk.get_path_name() if sk else "(空)"))
    # 变量名列表（看它靠什么驱动）
    try:
        for v in abp.get_editor_property("new_variables"):
            log("  变量: {} : {}".format(v.get_editor_property("var_name"), v.get_editor_property("var_type")))
    except Exception as e:
        log("  变量读取失败: {}".format(e))
else:
    log("不存在")

log("===== ABP_VRoidSimple =====")
p2 = "/VRM4U/Util/BaseCharacter/Mesh/ABP_VRoidSimple"
if unreal.EditorAssetLibrary.does_asset_exist(p2):
    a2 = unreal.load_asset(p2)
    sk2 = safe_get(a2, "target_skeleton")
    log("目标骨架: {}".format(sk2.get_path_name() if sk2 else "(空)"))
else:
    log("不存在")

log("===== BP_ThirdPersonCharacter 的 Mesh 设置 =====")
bp_path = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
if unreal.EditorAssetLibrary.does_asset_exist(bp_path):
    bp = unreal.load_asset(bp_path)
    gen = bp.generated_class()
    cdo = unreal.get_default_object(gen)
    log("父类: {}".format(cdo.get_class().get_super_class().get_name() if hasattr(cdo.get_class(), 'get_super_class') else "?"))
    try:
        mesh = cdo.get_editor_property("mesh")
        log("  网格资产: {}".format(mesh.get_editor_property("skeletal_mesh_asset")))
        log("  动画类  : {}".format(mesh.get_editor_property("anim_class")))
        log("  相对位置: {}".format(mesh.get_editor_property("relative_location")))
        log("  相对旋转: {}".format(mesh.get_editor_property("relative_rotation")))
    except Exception as e:
        log("  读取 Mesh 失败: {}".format(e))
else:
    log("不存在")

log("===== 我们的角色网格 =====")
sk = unreal.load_asset("/Game/Characters/Dream/SK_dream_v1")
log("骨架: {}".format(sk.skeleton.get_path_name() if sk.skeleton else "(空)"))
log("动画蓝图类是否已设置: {}".format(sk.get_editor_property("post_process_anim_blueprint") if hasattr(sk, "post_process_anim_blueprint") else "n/a"))

log("检查结束")

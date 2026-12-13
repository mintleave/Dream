# -*- coding: utf-8 -*-
"""
M4 探针：确认命令行下能否创建关卡、生成 Actor、创建材质
（全部在临时路径上试，不碰正式资产）
"""

import unreal

def log(m): unreal.log("[P4] {}".format(m))
def ok(m): unreal.log("[P4-OK] {}".format(m))
def bad(m): unreal.log("[P4-BAD] {}".format(m))

log("===== 可用 API =====")
for name in ["LevelEditorSubsystem", "EditorLevelLibrary", "EditorActorSubsystem",
             "EditorLoadingAndSavingUtils", "MaterialEditingLibrary", "EditorAssetLibrary",
             "StaticMeshActor", "DirectionalLight", "SkyAtmosphere", "SkyLight",
             "ExponentialHeightFog", "PostProcessVolume", "PlayerStart"]:
    log("  {} : {}".format(name, hasattr(unreal, name)))

# ---------- 1. 新建空关卡 ----------
log("===== 1. 新建空关卡 =====")
test_map = "/Game/Maps/L_Probe"
try:
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    log("  拿到 LevelEditorSubsystem: {}".format(les))
    try:
        res = les.new_level(test_map)
        ok("new_level 返回: {}".format(res))
    except Exception as e:
        bad("new_level 失败: {}".format(e))
except Exception as e:
    bad("取 LevelEditorSubsystem 失败: {}".format(e))

# ---------- 2. 生成 Actor ----------
log("===== 2. 生成 Actor =====")
try:
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    log("  EditorActorSubsystem: {}".format(actor_sub))
    a = actor_sub.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 500))
    ok("生成 DirectionalLight: {}".format(a.get_name() if a else None))
except Exception as e:
    bad("EditorActorSubsystem 生成失败: {}".format(e))

# ---------- 3. 保存关卡 ----------
log("===== 3. 保存关卡 =====")
try:
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ok("save_current_level: {}".format(les.save_current_level()))
except Exception as e:
    bad("保存失败: {}".format(e))

# ---------- 4. 创建材质 ----------
log("===== 4. 创建材质 =====")
try:
    factory = unreal.MaterialFactoryNew()
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_Probe", "/Game/Materials", unreal.Material, factory)
    ok("创建材质: {}".format(mat.get_path_name() if mat else None))
    if mat:
        mel = unreal.MaterialEditingLibrary
        log("  可用方法样例: {}".format([m for m in dir(mel) if "create" in m.lower()][:8]))
        expr = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
        ok("创建表达式节点: {}".format(expr.get_name() if expr else None))
        if expr:
            expr.set_editor_property("constant", unreal.LinearColor(0.9, 0.8, 0.6, 1.0))
            mel.connect_material_property(expr, "", unreal.MaterialProperty.MP_BASE_COLOR)
            mel.recompile_material(mat)
            unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
            ok("材质节点连接并保存成功")
except Exception as e:
    bad("材质创建失败: {}".format(e))

log("探针结束")

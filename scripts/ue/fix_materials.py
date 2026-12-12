# -*- coding: utf-8 -*-
"""
修正 VRM4U 导入后 MToon 材质的两个问题（可重复运行，幂等）

1. 描边被灯光染色发橙  -> mtoon_OutlineLightingMix 设回 0（描边用固定色）
2. 服装上的灰块/花斑    -> 清空指向空纹理 T_MatcapWarp 的 MatCap

用法：
    UnrealEditor-Cmd.exe DreamBeach.uproject -run=pythonscript -script="fix_materials.py" -unattended -nosplash
"""

import unreal

FOLDER = "/Game/Characters/Dream"
BAD_TEXTURES = {"T_MatcapWarp", "T_Shader_NoneBlack", "T_Shader_NoneNormal_N"}
MATCAP_PARAMS = ["mtoon_tex_SphereAdd", "mtoon_tex_MatCap"]
CLOTH_KEYWORDS = ["Tops", "Onepiece", "Shoes"]

MEL = unreal.MaterialEditingLibrary


def log(msg):
    unreal.log("[FIX] {}".format(msg))


def is_outline(mi):
    try:
        parent = mi.get_editor_property("parent")
        return parent is not None and "Outline" in parent.get_name()
    except Exception:
        return False


def has_bad_matcap(mi):
    for p in MATCAP_PARAMS:
        try:
            tex = MEL.get_material_instance_texture_parameter_value(mi, p)
            if tex is not None:
                n = tex.get_name()
                if n.startswith("DefaultTexture") or n in BAD_TEXTURES:
                    return True
        except Exception:
            pass
    return False


def main():
    if not unreal.EditorAssetLibrary.does_directory_exist(FOLDER):
        unreal.log_error("[FIX] 目录不存在")
        return

    paths = list(unreal.EditorAssetLibrary.list_assets(FOLDER, recursive=True, include_folder=False))
    fixed_outline = 0
    cleared_matcap = 0
    failed = 0

    for p in paths:
        obj = unreal.load_asset(p)
        if not isinstance(obj, unreal.MaterialInstanceConstant):
            continue
        name = obj.get_name()
        changed = False

        # ---- 1. 描边：取消受光染色 ----
        if is_outline(obj):
            try:
                MEL.set_material_instance_scalar_parameter_value(obj, "mtoon_OutlineLightingMix", 0.0)
                fixed_outline += 1
                changed = True
            except Exception as e:
                failed += 1
                log("{} 设置描边失败: {}".format(name, e))

        # ---- 2. 服装类：清掉坏掉的 MatCap ----
        if any(k.lower() in name.lower() for k in CLOTH_KEYWORDS) and has_bad_matcap(obj):
            ok = True
            for p_name in MATCAP_PARAMS:
                try:
                    MEL.set_material_instance_texture_parameter_value(obj, p_name, None)
                except Exception as e:
                    ok = False
                    failed += 1
                    log("{} 清空 {} 失败: {}".format(name, p_name, e))
            if ok:
                cleared_matcap += 1
                changed = True

        if changed:
            try:
                MEL.update_material_instance(obj)
                unreal.EditorAssetLibrary.save_loaded_asset(obj, only_if_is_dirty=False)
            except Exception as e:
                failed += 1
                log("{} 保存失败: {}".format(name, e))

    log("描边修正 {} 个，MatCap 清理 {} 个，失败 {} 次".format(fixed_outline, cleared_matcap, failed))
    log("完成")


main()

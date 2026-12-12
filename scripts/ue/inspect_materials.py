# -*- coding: utf-8 -*-
"""
读取 VRM4U 生成的 MToon 材质实例参数（只读）

用法：
    UnrealEditor-Cmd.exe DreamBeach.uproject -run=pythonscript -script="inspect_materials.py" -unattended -nosplash

输出标记：
    [MAT] 材质名 | 父材质 | 参数...
"""

import unreal

FOLDER = "/Game/Characters/Dream"


def log(msg):
    unreal.log("[MAT] {}".format(msg))


def dump_instance(mi):
    name = mi.get_name()
    parent = None
    try:
        parent = mi.get_editor_property("parent")
    except Exception:
        pass
    pname = parent.get_path_name() if parent else "(无父材质)"
    log("=" * 70)
    log("{}  <--  {}".format(name, pname))

    # 标量参数
    try:
        scalars = mi.get_editor_property("scalar_parameter_values")
        for v in scalars:
            info = v.get_editor_property("parameter_info")
            pname2 = info.get_editor_property("name")
            val = v.get_editor_property("parameter_value")
            log("    [标量] {:<40} = {}".format(str(pname2), round(float(val), 4)))
    except Exception as e:
        log("    标量读取失败: {}".format(e))

    # 向量参数
    try:
        vectors = mi.get_editor_property("vector_parameter_values")
        for v in vectors:
            info = v.get_editor_property("parameter_info")
            pname2 = info.get_editor_property("name")
            val = v.get_editor_property("parameter_value")
            log("    [颜色] {:<40} = ({:.3f}, {:.3f}, {:.3f}, {:.3f})".format(
                str(pname2), val.r, val.g, val.b, val.a))
    except Exception as e:
        log("    颜色读取失败: {}".format(e))

    # 纹理参数（列出挂的资产名）
    try:
        textures = mi.get_editor_property("texture_parameter_values")
        for v in textures:
            info = v.get_editor_property("parameter_info")
            pname2 = info.get_editor_property("name")
            tex = v.get_editor_property("parameter_value")
            log("    [纹理] {:<40} = {}".format(str(pname2), tex.get_name() if tex else "(空)"))
    except Exception as e:
        log("    纹理读取失败: {}".format(e))


def main():
    if not unreal.EditorAssetLibrary.does_directory_exist(FOLDER):
        unreal.log_error("[MAT] 目录不存在")
        return

    paths = list(unreal.EditorAssetLibrary.list_assets(FOLDER, recursive=True, include_folder=False))
    mis = []
    for p in paths:
        obj = unreal.load_asset(p)
        if isinstance(obj, unreal.MaterialInstanceConstant):
            mis.append(obj)

    log("找到 {} 个材质实例".format(len(mis)))
    for mi in mis:
        dump_instance(mi)

    log("完成")


main()

# -*- coding: utf-8 -*-
"""测试：命令行能否导入 Kenney 的 glb 模型"""

import unreal
import os

log = lambda m: unreal.log("[GLB] {}".format(m))
SRC = r"D:\Project\Dream\SourceArt\Environment\kenney"
DST = "/Game/Environment/Meshes"

if not unreal.EditorAssetLibrary.does_directory_exist(DST):
    unreal.EditorAssetLibrary.make_directory(DST)

files = [f for f in os.listdir(SRC) if f.lower().endswith(".glb")]
log("待导入 {} 个文件".format(len(files)))

ok_count = 0
for f in files:
    path = os.path.join(SRC, f)
    name = os.path.splitext(f)[0]
    try:
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", path)
        task.set_editor_property("destination_path", DST)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("replace_existing", True)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        imported = list(task.get_editor_property("imported_object_paths") or [])
        if imported:
            ok_count += 1
            log("OK {} -> {}".format(name, imported[0]))
        else:
            log("失败（无输出）: {}".format(name))
    except Exception as e:
        log("异常 {}: {}".format(name, e))

log("成功 {}/{}".format(ok_count, len(files)))

for p in unreal.EditorAssetLibrary.list_assets(DST, recursive=True, include_folder=False):
    a = unreal.load_asset(p)
    log("  资产: {} [{}]".format(p, a.get_class().get_name() if a else "?"))

open(r"D:\Project\Dream\_downloads\glb_done.txt", "w").write(str(ok_count))
log("完成")

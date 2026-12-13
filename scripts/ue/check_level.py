# -*- coding: utf-8 -*-
"""检查 L_Beach 里到底保存了哪些 Actor"""

import unreal

MAP = "/Game/Maps/L_Beach"

def log(m): unreal.log("[CHK4] {}".format(m))

try:
    world = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    log("加载地图: {}".format(world))
except Exception as e:
    log("load_map 失败: {}".format(e))
    world = None

if world:
    try:
        actors = unreal.EditorLevelLibrary.get_all_level_actors()
        log("Actor 总数: {}".format(len(actors)))
        for a in actors:
            log("  {}  [{}]".format(a.get_actor_label(), a.get_class().get_name()))
    except Exception as e:
        log("读取 Actor 失败: {}".format(e))

    try:
        log("WorldSettings GameMode: {}".format(world.get_world_settings().get_editor_property("default_game_mode")))
    except Exception as e:
        log("WorldSettings 读取失败: {}".format(e))

# 顺带看磁盘上的外部 Actor
import os
base = r"D:\Project\Dream\DreamBeach\Content\__ExternalActors__"
if os.path.isdir(base):
    n = sum(len(f) for _, _, f in os.walk(base))
    log("外部 Actor 文件数: {}".format(n))
else:
    log("没有 __ExternalActors__ 目录")

log("完成")

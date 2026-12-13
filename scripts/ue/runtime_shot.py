# -*- coding: utf-8 -*-
"""在 -game（真实运行）模式下自动截图。
编辑器里的 SceneCapture 和实际 Play 出来的曝光差很多，必须用运行时画面做校准。

用法：
  UnrealEditor.exe <uproject> -game -windowed -ResX=1600 -ResY=900 -ExecutePythonScript=runtime_shot.py
"""

import unreal

OUT = "D:\\Project\\Dream\\_downloads"
log = lambda m: unreal.log("[RT] {}".format(m))

frames = [0]
shots = [(150, "rt_play"), (240, "rt_play2")]
done = [False]


def tick(delta):
    frames[0] += 1
    for f, name in shots:
        if frames[0] == f:
            try:
                world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            except Exception:
                world = None
            if world is None:
                try:
                    world = unreal.GameplayStatics.get_player_controller(0).get_world()
                except Exception:
                    world = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).get_editor_world() if False else None
            try:
                unreal.SystemLibrary.execute_console_command(world, "HighResShot 1600x900")
                log("第 {} 帧触发 HighResShot -> {}".format(frames[0], name))
            except Exception as e:
                log("HighResShot 失败: {}".format(e))
    if frames[0] == 300 and not done[0]:
        done[0] = True
        try:
            open(OUT + "\\rt_done.txt", "w").write("ok")
        except Exception:
            pass
        log("完成，共 {} 帧".format(frames[0]))


ok = False
for fn in ("register_slate_post_tick_callback", "register_slate_tick_callback"):
    f = getattr(unreal, fn, None)
    if f:
        try:
            f(tick)
            log("已注册 tick: {}".format(fn))
            ok = True
            break
        except Exception as e:
            log("{} 注册失败: {}".format(fn, e))

if not ok:
    log("!! 无法注册 tick，退化为一次性截图")
    try:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        unreal.SystemLibrary.execute_console_command(world, "HighResShot 1600x900")
    except Exception as e:
        log("退化截图失败: {}".format(e))
    try:
        open(OUT + "\\rt_done.txt", "w").write("ok")
    except Exception:
        pass

# -*- coding: utf-8 -*-
"""M6 第一轮：往「二次元画风」靠

写实方向的特征（真实沙贴图 / 体积云 / 强方向光）恰恰最不像动画。
这一轮先把「光」和「色」改成赛璐璐味道：
1) 光更平：太阳弱、天光强 -> 阴影不再死黑，接近动画的均匀打光
2) 色更艳：饱和度、对比度拉起来
3) 云去掉：体积云是写实资产，换成干净的天空渐变
4) 抗锯齿换 TAA：TSR 会把描边糊掉
"""

import unreal

log = lambda m: unreal.log("[ANIME] {}".format(m))
MAP = "/Game/Maps/L_Beach"
OUT = "D:\\Project\\Dream\\_downloads"
DONE = OUT + "\\p23_done.txt"

unreal.EditorLoadingAndSavingUtils.load_map(MAP)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.EditorLevelLibrary.get_editor_world()
actors = lambda: list(unreal.EditorLevelLibrary.get_all_level_actors())

# ---------------------------------------------------------------- 1. 光
for a in actors():
    cn = a.get_class().get_name()
    if cn == "DirectionalLight":
        c = a.get_component_by_class(unreal.DirectionalLightComponent)
        if c:
            log("太阳原强度 {}".format(c.get_editor_property("intensity")))
            c.set_editor_property("intensity", 2.6)
            c.set_editor_property("light_color", unreal.Color(r=255, g=250, b=240, a=255))
            log("太阳 -> 2.6，暖白")
    elif cn == "SkyLight":
        c = a.get_component_by_class(unreal.SkyLightComponent)
        if c:
            log("天光原强度 {}".format(c.get_editor_property("intensity")))
            c.set_editor_property("intensity", 2.1)
            c.set_editor_property("real_time_capture", True)
            c.set_editor_property("light_color", unreal.Color(r=205, g=225, b=255, a=255))
            log("天光 -> 2.1，偏冷")

# ---------------------------------------------------------------- 2. 云
for a in actors():
    if a.get_class().get_name() == "VolumetricCloud":
        a.set_actor_hidden_in_game(True)
        a.destroy_actor()
        log("体积云已移除（写实资产，和动画天空不搭）")

# ---------------------------------------------------------------- 3. 后处理
for a in actors():
    if a.get_class().get_name() != "PostProcessVolume":
        continue
    s = a.get_editor_property("settings")

    def put(key, val):
        try:
            s.set_editor_property("override_" + key, True)
        except Exception:
            pass
        try:
            s.set_editor_property(key, val)
            log("  {} = {}".format(key, val))
        except Exception as e:
            log("  {} 失败: {}".format(key, e))

    put("color_saturation", unreal.Vector4(1.18, 1.18, 1.18, 1.0))
    put("color_contrast", unreal.Vector4(1.06, 1.06, 1.06, 1.0))
    put("color_gain", unreal.Vector4(1.02, 1.0, 0.98, 1.0))
    put("bloom_intensity", 0.15)
    a.set_editor_property("settings", s)

    names = [n for n in dir(s) if "anti_alias" in n.lower()]
    log("抗锯齿字段: {}".format(names))
    for n in ("anti_aliasing_method",):
        try:
            s.set_editor_property(n, unreal.AntiAliasingMethod.AAM_TAA)
            log("  抗锯齿 -> TAA")
        except Exception as e:
            log("  抗锯齿失败: {}".format(e))
    a.set_editor_property("settings", s)
    break

try:
    log("保存: {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception as e:
    log("保存失败: {}".format(e))

VIEWS = [
    ("a_props", (250.0, 4600.0, 210.0), -10.0, -95.0, 90.0),
    ("a_eye", (250.0, 1500.0, 165.0), -4.0, -90.0, 85.0),
]
for name, loc, pitch, yaw, fov in VIEWS:
    try:
        rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 900)
        rt.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_RGBA8)
        cap = actor_sub.spawn_actor_from_class(
            unreal.SceneCapture2D, unreal.Vector(*loc),
            unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
        comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        comp.set_editor_property("fov_angle", fov)
        comp.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, rt, OUT, name + ".png")
        cap.destroy_actor()
        log("截图 {}".format(name))
    except Exception as e:
        log("截图失败 {}: {}".format(name, e))

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

# -*- coding: utf-8 -*-
"""R48 · 「01 关键帧」v1：在浅水镜面上立一扇白门 + 几块残垣（近似《铃芽之旅》01 的构图）。

前情：01 参考 = 蓝天积云 + 镜面水（映云/星云）+ 一扇立在水里的白色门 + 少女在右侧。
做法：全部用 /Engine/BasicShapes/Cube 拼（门框 3 块 + 门板 1 + 6 块门芯 + 把手 + 藤蔓 5 + 残垣 6），
      材质 5 个纯色（M_Ruin_Door / M_Ruin_DoorFrame / M_Ruin_Concrete / M_Ruin_Vine / M_Ruin_Handle）。
调用：Run-EditorScript.ps1 -Script scripts/ue/r48_door.py -DoneFile _downloads/r48_done.txt
env：R48_ON（默认 1；=0 → 只删掉 R48 生成的 actor，不重建）；R48_DX / R48_DY（门中心 x/y，cm）。
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R48] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r48_done.txt"
MAT_DIR = "/Game/Materials"
BASIC = "/Engine/BasicShapes/{}"
PREFIX = "Ruin"


def envf(k, d):
    v = os.environ.get("R48_" + k, "")
    try:
        return float(v) if v != "" else float(d)
    except Exception:
        return float(d)


def make_material(name, color, roughness=0.85, specular=0.25, unlit=True):
    path = "{}/{}".format(MAT_DIR, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mat = unreal.load_asset(path)
        unreal.MaterialEditingLibrary.delete_all_material_expressions(mat)
    else:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        mat = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if not mat:
        log("create material failed: {}".format(name))
        return None
    mel = unreal.MaterialEditingLibrary
    if unlit:
        # R48: 门/残垣用 Unlit 纯色 —— 太阳在背后（光从海面方向来），Lit 的正面会是黑剪影；
        # 参考 01 里门是亮白、残垣是深色块，Unlit 平涂反而更像手绘色块。
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        base = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
        base.set_editor_property("constant", unreal.LinearColor(color[0], color[1], color[2], 1.0))
        mel.connect_material_property(base, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
        log("material ready (unlit): {}".format(name))
        return mat
    base = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", unreal.LinearColor(color[0], color[1], color[2], 1.0))
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 150)
    r.set_editor_property("r", roughness)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    s = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 250)
    s.set_editor_property("r", specular)
    mel.connect_material_property(s, "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    log("material ready: {}".format(name))
    return mat


def clear(actor_sub):
    n = 0
    for a in actor_sub.get_all_level_actors():
        try:
            if a.get_actor_label().startswith(PREFIX):
                actor_sub.destroy_actor(a)
                n += 1
        except Exception:
            pass
    log("cleared {} Ruin* actors".format(n))


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    clear(actor_sub)

    if envf("ON", 1.0) >= 0.5:
        m_door = make_material("M_Ruin_Door", (0.70, 0.73, 0.72))
        m_panel = make_material("M_Ruin_DoorPanel", (0.82, 0.84, 0.82))
        m_frame = make_material("M_Ruin_DoorFrame", (0.96, 0.97, 0.94))
        m_conc = make_material("M_Ruin_Concrete", (0.055, 0.065, 0.085))
        m_vine = make_material("M_Ruin_Vine", (0.045, 0.16, 0.045))
        m_handle = make_material("M_Ruin_Handle", (0.04, 0.04, 0.045))
        cube = unreal.load_asset(BASIC.format("Cube"))

        DX = envf("DX", 10.0)
        DY = envf("DY", 30.0)
        Z0 = envf("Z0", -9.7)  # 镜面水面 z（MirrorSheet 在 -9.7）
        cnt = [0]

        def box(label, cx, cy, cz, sx, sy, sz, mat):
            sma = actor_sub.spawn_actor_from_class(
                unreal.StaticMeshActor, unreal.Vector(cx, cy, cz), unreal.Rotator(0.0, 0.0, 0.0))
            if sma is None:
                log("spawn failed: {}".format(label))
                return None
            sma.set_actor_label("{}_{}".format(PREFIX, label))
            smc = sma.static_mesh_component
            smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
            smc.set_static_mesh(cube)
            sma.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, sz / 100.0))
            if mat is not None:
                smc.set_material(0, mat)
            cnt[0] += 1
            return sma

        # ---- 门（正对 +Y 朝镜头）：门框 3 + 门板 + 6 门芯 + 把手 2 + 藤蔓 5
        box("Door_FrameL", DX - 48.0, DY, Z0 + 108.0, 8.0, 12.0, 216.0, m_frame)
        box("Door_FrameR", DX + 48.0, DY, Z0 + 108.0, 8.0, 12.0, 216.0, m_frame)
        box("Door_Lintel", DX, DY, Z0 + 212.0, 112.0, 12.0, 10.0, m_frame)
        box("Door_Slab", DX, DY, Z0 + 104.0, 86.0, 5.0, 207.0, m_door)
        for i, (px, pz, ph) in enumerate([(-20.0, 54.0, 40.0), (20.0, 54.0, 40.0),
                                          (-20.0, 108.0, 40.0), (20.0, 108.0, 40.0),
                                          (-20.0, 162.0, 46.0), (20.0, 162.0, 46.0)]):
            box("Door_Panel{}".format(i), DX + px, DY + 3.8, Z0 + pz, 26.0, 2.4, ph, m_panel)
        box("Door_Handle", DX + 31.0, DY + 4.6, Z0 + 104.0, 3.5, 3.0, 14.0, m_handle)
        box("Door_Plate", DX + 31.0, DY + 4.0, Z0 + 104.0, 7.0, 1.4, 22.0, m_handle)
        box("Vine_TopL", DX - 55.0, DY - 2.0, Z0 + 200.0, 14.0, 11.0, 16.0, m_vine)
        box("Vine_Top", DX - 22.0, DY - 2.0, Z0 + 222.0, 30.0, 9.0, 9.0, m_vine)
        box("Vine_Hang", DX - 57.0, DY - 2.0, Z0 + 156.0, 8.0, 9.0, 44.0, m_vine)
        box("Vine_Low", DX - 58.0, DY + 2.0, Z0 + 64.0, 7.0, 7.0, 18.0, m_vine)
        box("Vine_TopR", DX + 30.0, DY - 2.0, Z0 + 223.0, 18.0, 8.0, 7.0, m_vine)

        # ---- 残垣（暗灰混凝土块，立在水面/浅水里，往远处散开）
        blocks = [
            ("Blk_A", -40.0, -120.0, 120.0, 70.0, 86.0),
            ("Blk_B", 70.0, -150.0, 90.0, 60.0, 54.0),
            ("Blk_C", -120.0, -190.0, 70.0, 60.0, 120.0),
            ("Blk_D", 20.0, -230.0, 180.0, 70.0, 40.0),
            ("Blk_E", 160.0, -260.0, 110.0, 70.0, 70.0),
            ("Blk_F", -170.0, -270.0, 90.0, 60.0, 50.0),
            ("Blk_G", 260.0, -340.0, 130.0, 70.0, 115.0),
            ("Blk_H", 420.0, -420.0, 160.0, 70.0, 70.0),
            ("Blk_I", 230.0, -520.0, 200.0, 80.0, 90.0),
            ("Blk_J", -250.0, -420.0, 120.0, 70.0, 60.0),
            ("Rock", -62.0, 10.0, 44.0, 30.0, 22.0),
        ]
        for label, bx, by, sx, sy, sz in blocks:
            box(label, DX + bx, DY + by, Z0 + sz * 0.5, sx, sy, sz, m_conc)

        log("spawned {} actors (door at x={} y={} z0={})".format(cnt[0], DX, DY, Z0))
    log("save_current_level -> {}".format(les.save_current_level()))
    with open(DONE, "w") as f:
        f.write("r48_door ok\n")
except Exception:
    log("ERROR:\n" + traceback.format_exc())
    try:
        with open(DONE, "w") as f:
            f.write("r48_door error\n")
    except Exception:
        pass

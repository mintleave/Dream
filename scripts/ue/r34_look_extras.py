# -*- coding: utf-8 -*-
"""R34 · look-switch extras（配合 scripts/Look-Switch.ps1）：
   按 LOOK=day|golden|night 设置 PPV bloom/thr/flare、fog（day）、dome yaw（day/golden）。
   （其余：天空材质/太阳/SkyLight/exposure/contrast/sat 由 r17+r22 / r20 / r30 设；倒影材质由 r18_mirror 重建。）
   env: R34_LOOK = day|golden|night
"""
import os
import traceback
import unreal

log = lambda m: unreal.log("[R34] {}".format(m))
MAP = "/Game/Maps/L_Beach"
DONE = r"D:\Project\Dream\_downloads\r34_done.txt"


def setf(obj, prop, val):
    try:
        obj.set_editor_property(prop, val)
    except Exception as ex:
        log("set {} fail: {}".format(prop, ex))


try:
    look = os.environ.get("R34_LOOK", "day").lower()
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    actors = list(unreal.EditorLevelLibrary.get_all_level_actors())
    by = {a.get_actor_label(): a for a in actors}

    pp = by.get("GlobalPPL")
    st = pp.get_editor_property("settings")
    if look == "day":
        st.set_editor_property("override_bloom_intensity", True)
        st.set_editor_property("bloom_intensity", 1.5)
        st.set_editor_property("override_bloom_threshold", True)
        st.set_editor_property("bloom_threshold", 0.5)
        st.set_editor_property("override_lens_flare_intensity", True)
        st.set_editor_property("lens_flare_intensity", 1.2)
        fg = by.get("HeightFog")
        fc = fg.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.50, 0.66, 0.88, 1.0))
        fc.set_editor_property("fog_density", 0.0025)
    elif look == "golden":
        st.set_editor_property("override_bloom_intensity", True)
        st.set_editor_property("bloom_intensity", 1.0)
        st.set_editor_property("override_bloom_threshold", True)
        st.set_editor_property("bloom_threshold", 0.6)
        st.set_editor_property("override_lens_flare_intensity", True)
        st.set_editor_property("lens_flare_intensity", 0.3)
    elif look == "night":
        st.set_editor_property("override_bloom_intensity", True)
        st.set_editor_property("bloom_intensity", 1.5)
        st.set_editor_property("override_bloom_threshold", True)
        st.set_editor_property("bloom_threshold", 0.5)
    else:
        raise RuntimeError("unknown look: " + look)
    pp.set_editor_property("settings", st)

    if look in ("day", "golden"):
        dome = by.get("SkyDomeHDRI")
        if dome is not None:
            dome.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
            log("dome yaw -> 0")
    log("LOOK={} extras applied".format(look))
    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("done")

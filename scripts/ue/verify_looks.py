# -*- coding: utf-8 -*-
"""R39: read back the full look config after Look-Switch (for 4-look regression)."""
import unreal, traceback
log = lambda m: unreal.log("[V39] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    by = {a.get_actor_label(): a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    dome = by.get("SkyDomeHDRI")
    dm = dome.static_mesh_component.get_material(0)
    dr = dome.get_actor_rotation()
    sun = by.get("Sun"); sr = sun.get_actor_rotation()
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    kc = by.get("SkyLight").get_component_by_class(unreal.SkyLightComponent)
    fg = by.get("HeightFog").get_component_by_class(unreal.ExponentialHeightFogComponent)
    fog = fg.get_editor_property("fog_inscattering_luminance")
    pp = by.get("GlobalPPL"); st = pp.get_editor_property("settings")
    c = st.get_editor_property("color_contrast"); s = st.get_editor_property("color_saturation")
    MEL = unreal.MaterialEditingLibrary
    mm = unreal.load_asset("/Game/Materials/M_ShallowMirror")
    ma = MEL.get_material_default_scalar_parameter_value(mm, "MirrorAlpha")
    mg = MEL.get_material_default_scalar_parameter_value(mm, "MirrorGain")
    ml = MEL.get_material_default_scalar_parameter_value(mm, "MirrorLift")
    mic = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach_Landscape")
    sca = MEL.get_material_instance_vector_parameter_value(mic, "Scattering")
    log("dome_mat={} dome_yaw={:.0f}".format(dm.get_name() if dm else None, dr.yaw))
    log("sun pitch={:.1f} yaw={:.1f} int={:.2f} temp={:.0f}".format(sr.pitch, sr.yaw, sc.get_editor_property("intensity"), sc.get_editor_property("temperature")))
    log("skylight={:.2f} fog=({:.2f},{:.2f},{:.2f})/{:.4f}".format(kc.get_editor_property("intensity"), fog.r, fog.g, fog.b, fg.get_editor_property("fog_density")))
    _lc = kc.get_editor_property("light_color")
    log("skylight light_color=({},{},{})".format(_lc.r, _lc.g, _lc.b))  # R51: 5.9 的蓝 tint（5.4 的等效默认是 200,215,255；现在 165,180,255）
    log("ppv exp={:.2f} contrast={:.2f} sat={:.2f} bloom={:.2f} thr={:.2f} flare={:.2f}".format(
        st.get_editor_property("auto_exposure_bias"), c.x, s.x, st.get_editor_property("bloom_intensity"), st.get_editor_property("bloom_threshold"), st.get_editor_property("lens_flare_intensity")))
    log("mirror expr={} alpha={:.2f} gain={:.2f} lift={:.2f} | mic Scattering=({:.4f},{:.4f},{:.4f})".format(
        MEL.get_num_material_expressions(mm), ma, mg, ml, sca.r, sca.g, sca.b))
    log("actors: MirrorSheet={} WetMirrorStrip={} ShoreFilm={} SkyAtmosphere={}".format(
        "MirrorSheet" in by, "WetMirrorStrip" in by, "ShoreFilm" in by, "SkyAtmosphere" in by))
    log("OK")
except Exception:
    log(traceback.format_exc())
try: open(r"D:\Project\Dream\_downloads\r39_verify_done.txt", "w").write("ok")
except Exception: pass

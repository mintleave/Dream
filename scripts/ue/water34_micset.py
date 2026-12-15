import unreal, traceback
log = lambda m: unreal.log("[W34] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    mic = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("MIC before: SW UseWaterInfoTexture={} SC OpacityMaskOffset={} VEC Absorption={}".format(
        MEL.get_material_instance_static_switch_parameter_value(mic, "UseWaterInfoTexture"),
        MEL.get_material_instance_scalar_parameter_value(mic, "Water Opacity Mask Offset"),
        MEL.get_material_instance_vector_parameter_value(mic, "Absorption")))
    ret = MEL.set_material_instance_static_switch_parameter_value(mic, "UseWaterInfoTexture", False)
    log("set SW UseWaterInfoTexture False -> ret={}".format(ret))
    log("  readback now: {}".format(MEL.get_material_instance_static_switch_parameter_value(mic, "UseWaterInfoTexture")))
    ret = MEL.set_material_instance_scalar_parameter_value(mic, "Water Opacity Mask Offset", -5000.0)
    log("set SC Water Opacity Mask Offset -5000 -> ret={}".format(ret))
    log("  readback now: {}".format(MEL.get_material_instance_scalar_parameter_value(mic, "Water Opacity Mask Offset")))
    ret = MEL.set_material_instance_vector_parameter_value(mic, "Absorption", unreal.LinearColor(16.0, 90.0, 120.0, 8.0))
    log("set VEC Absorption -> ret={}".format(ret))
    v = MEL.get_material_instance_vector_parameter_value(mic, "Absorption")
    log("  readback now: ({:.2f},{:.2f},{:.2f},{:.2f})".format(v.r, v.g, v.b, v.a))
    ret = MEL.set_material_instance_scalar_parameter_value(mic, "Depth for Min Refraction", 200.0)
    log("set SC Depth for Min Refraction -> ret={}".format(ret))
    log("  readback now: {}".format(MEL.get_material_instance_scalar_parameter_value(mic, "Depth for Min Refraction")))
    ok = unreal.EditorAssetLibrary.save_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("save_asset -> {}".format(ok))
    # 重新加载验证
    mic2 = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("after reload: SW={} SC={} VEC={}".format(
        MEL.get_material_instance_static_switch_parameter_value(mic2, "UseWaterInfoTexture"),
        MEL.get_material_instance_scalar_parameter_value(mic2, "Water Opacity Mask Offset"),
        MEL.get_material_instance_vector_parameter_value(mic2, "Absorption")))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p90_done.txt", "w").write("ok")

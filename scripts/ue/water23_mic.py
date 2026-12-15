import unreal, traceback
log = lambda m: unreal.log("[W23] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    mic = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("MIC {}".format(mic))
    # 关掉 WaterInfo 采样：我们关卡没有 Landscape/FluidSim，2km zone 的 512 RT 只有 4m/像素，会出块状伪影
    MEL.set_material_instance_static_switch_parameter_value(mic, "UseWaterInfoTexture", False)
    MEL.set_material_instance_static_switch_parameter_value(mic, "Enable Ocean Foam", False)
    # 让水更“有颜色”：浅水偏青绿，深水偏蓝紫；同时保留通透
    # Absorption 的 4 个分量 (R,G,B,scale)
    MEL.set_material_instance_vector_parameter_value(mic, "Absorption", unreal.LinearColor(16.0, 90.0, 120.0, 8.0))
    MEL.set_material_instance_vector_parameter_value(mic, "Scattering", unreal.LinearColor(0.55, 1.15, 1.35, 0.6))
    MEL.set_material_instance_vector_parameter_value(mic, "Water Albedo", unreal.LinearColor(0.85, 0.85, 0.85, 0.5))
    unreal.EditorAssetLibrary.save_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("MIC updated & saved")
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p79_done.txt", "w").write("ok")

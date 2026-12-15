import unreal, traceback
log = lambda m: unreal.log("[W33] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    mic = unreal.load_asset("/Game/Environment/Water/MI_Ocean_Beach")
    log("MIC {}".format(mic))
    for sw in ("Enable Ocean Foam", "Enable Waves", "UseWaterInfoTexture", "UseFixedWaterDepth", "UseFixedZ", "Enable Water VS Mapping"):
        try:
            log("  SW {} = {}".format(sw, MEL.get_material_instance_static_switch_parameter_value(mic, sw)))
        except Exception as e:
            log("  SW {} fail {}".format(sw, e))
    for sc in ("Water Opacity Mask Offset", "Depth for Min Refraction", "Water Roughness", "Water Specular", "FixedWaterDepth", "Water Depth to Mask Waves"):
        try:
            log("  SC {} = {}".format(sc, MEL.get_material_instance_scalar_parameter_value(mic, sc)))
        except Exception as e:
            log("  SC {} fail {}".format(sc, e))
    for v in ("Absorption", "Scattering"):
        try:
            c = MEL.get_material_instance_vector_parameter_value(mic, v)
            log("  VEC {} = ({:.2f},{:.2f},{:.2f},{:.2f})".format(v, c.r, c.g, c.b, c.a))
        except Exception as e:
            log("  VEC {} fail {}".format(v, e))
    # 当前场景海洋材质
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            comp = a.get_component_by_class(unreal.WaterBodyComponent)
            log("ocean mat = {}".format(comp.get_editor_property("water_material")))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p89_done.txt", "w").write("ok")

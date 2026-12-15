import os, unreal, traceback
log = lambda m: unreal.log("[W43] {}".format(m))
MEL = unreal.MaterialEditingLibrary
try:
    spec = os.environ.get("DREAM_MIC", "")
    log("spec = {}".format(spec))
    mic_path = "/Game/Environment/Water/MI_Ocean_Beach"
    mic = unreal.load_asset(mic_path)
    try:
        mic.modify()
    except Exception:
        pass
    for item in [x.strip() for x in spec.split(";") if x.strip()]:
        kind, rest = item.split(":", 1)
        name, val = rest.split("=", 1)
        if kind == "sw":
            MEL.set_material_instance_static_switch_parameter_value(mic, name, val not in ("0", "false", "False"))
        elif kind == "sc":
            MEL.set_material_instance_scalar_parameter_value(mic, name, float(val))
        elif kind == "vec":
            r, g, b, a = [float(x) for x in val.split(",")]
            MEL.set_material_instance_vector_parameter_value(mic, name, unreal.LinearColor(r, g, b, a))
    try:
        unreal.EditorAssetLibrary.save_asset(mic_path, False)
        log("save_asset(..., False) called")
    except Exception as e:
        log("save_asset False fail: {}".format(e))
        unreal.EditorAssetLibrary.save_asset(mic_path)
    mic = unreal.load_asset(mic_path)
    for item in [x.strip() for x in spec.split(";") if x.strip()]:
        kind, rest = item.split(":", 1)
        name, val = rest.split("=", 1)
        try:
            if kind == "sw":
                log("  verify SW {} = {}".format(name, MEL.get_material_instance_static_switch_parameter_value(mic, name)))
            elif kind == "sc":
                log("  verify SC {} = {}".format(name, MEL.get_material_instance_scalar_parameter_value(mic, name)))
            elif kind == "vec":
                v = MEL.get_material_instance_vector_parameter_value(mic, name)
                log("  verify VEC {} = ({:.2f},{:.2f},{:.2f},{:.2f})".format(name, v.r, v.g, v.b, v.a))
        except Exception as e:
            log("  verify {} fail {}".format(name, e))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p95_done.txt", "w").write("ok")

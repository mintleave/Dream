# -*- coding: utf-8 -*-
"""调试用：从 Water_Material 的材质属性入口沿连线往下走，打印节点类型/参数名/自定义代码，弄清楚
Absorption / Scattering / Enable Waves / UseWaterInfoTexture 在材质里到底怎么用。"""
import traceback
import unreal

log = lambda m: unreal.log("[W48] {}".format(m))
MEL = unreal.MaterialEditingLibrary
DONE = r"D:\Project\Dream\_downloads\p97_done.txt"
MAT = "/Water/Materials/WaterSurface/Water_Material"

PROPS = ["MP_FRONT_MATERIAL", "MP_MATERIAL_ATTRIBUTES", "MP_BASE_COLOR", "MP_EMISSIVE_COLOR", "MP_OPACITY",
         "MP_NORMAL", "MP_ROUGHNESS", "MP_SPECULAR", "MP_WORLD_POSITION_OFFSET", "MP_REFRACTION"]


def describe(e):
    cls = e.get_class().get_name()
    parts = [cls]
    for p in ("parameter_name", "code", "constant", "r", "g", "b", "a", "texture", "default_value",
              "function", "material_function", "output_type"):
        try:
            v = e.get_editor_property(p)
            if v is None:
                continue
            s = str(v).replace("\n", "\\n").replace("\r", "")
            if len(s) > 700:
                s = s[:700] + "..."
            parts.append("{}={}".format(p, s))
        except Exception:
            pass
    return " | ".join(parts)


try:
    mat = unreal.load_asset(MAT)
    log("material = {} class={} shading_model={} blend={} material_domain={}".format(
        mat.get_name(), mat.get_class().get_name(),
        mat.get_editor_property("shading_model"), mat.get_editor_property("blend_mode"),
        mat.get_editor_property("material_domain")))
    log("num expressions = {}".format(MEL.get_num_material_expressions(mat)))

    seen = set()
    queue = []
    for pname in PROPS:
        prop = getattr(unreal.MaterialProperty, pname, None)
        if prop is None:
            continue
        try:
            node = MEL.get_material_property_input_node(mat, prop)
        except Exception as ex:
            log("prop {} fail: {}".format(pname, ex))
            continue
        if node:
            out = ""
            try:
                out = MEL.get_material_property_input_node_output_name(mat, prop)
            except Exception:
                pass
            log("PROP {} -> {} (out {})".format(pname, describe(node), out))
            queue.append((node, 0))
        else:
            log("PROP {} -> None".format(pname))

    count = 0
    while queue and count < 260:
        e, depth = queue.pop(0)
        key = e.get_path_name()
        if key in seen:
            continue
        seen.add(key)
        count += 1
        log("{}{} [{}]".format("  " * min(depth, 8), describe(e), key.split(".")[-1][:40]))
        if depth >= 7:
            continue
        try:
            ins = MEL.get_inputs_for_material_expression(mat, e)
        except Exception as ex:
            ins = []
        for n in ins:
            if n is not None:
                queue.append((n, depth + 1))
    log("walked {} expressions".format(count))
except Exception:
    log(traceback.format_exc())
open(DONE, "w").write("ok")
log("完成")

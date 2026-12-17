# -*- coding: utf-8 -*-
"""Material node probe: list MaterialExpression classes + input pin names for the nodes M_ShoreFoam needs."""
import unreal

log = lambda m: unreal.log("[W49] {}".format(m))
DONE = r"D:\Project\Dream\_downloads\p98_done.txt"
try:
    names = [n for n in dir(unreal) if n.startswith("MaterialExpression")]
    log("MExpr count={}".format(len(names)))
    for pat in ("Satur", "Clamp", "Sine", "Cosine", "OneMinus", "Time", "WorldPosition", "ComponentMask",
                "RotateAboutAxis", "Noise", "VectorNoise", "Panner", "TexCoord", "TextureCoordinate",
                "SceneDepth", "PixelDepth", "Max", "Min", "Power", "Abs", "Frac", "Floor", "Dot", "Append"):
        hit = [n for n in names if pat.lower() in n.lower()]
        if hit:
            log("  {} -> {}".format(pat, ", ".join(hit)))
    # create a temp material in /Game/__Probe to query pins
    path = "/Game/__Probe/M_Probe"
    at = unreal.AssetToolsHelpers.get_asset_tools()
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    mat = at.create_asset("M_Probe", "/Game/__Probe", unreal.Material, unreal.MaterialFactoryNew())
    MEL = unreal.MaterialEditingLibrary
    for clsname in ["MaterialExpressionSine", "MaterialExpressionClamp", "MaterialExpressionSubtract",
                    "MaterialExpressionMultiply", "MaterialExpressionAdd", "MaterialExpressionDivide",
                    "MaterialExpressionPower", "MaterialExpressionTime", "MaterialExpressionWorldPosition",
                    "MaterialExpressionComponentMask", "MaterialExpressionTextureSample",
                    "MaterialExpressionLinearInterpolate", "MaterialExpressionConstant",
                    "MaterialExpressionConstant2Vector", "MaterialExpressionOneMinus", "MaterialExpressionAbs",
                    "MaterialExpressionMax", "MaterialExpressionMin", "MaterialExpressionSaturate",
                    "MaterialExpressionFrac", "MaterialExpressionAppendVector",
                    "MaterialExpressionTextureCoordinate"]:
        cls = getattr(unreal, clsname, None)
        if cls is None:
            log("  {}: <not in unreal>".format(clsname))
            continue
        try:
            e = MEL.create_material_expression(mat, cls, 0, 0)
            if e is None:
                log("  {}: create failed".format(clsname))
                continue
            ins = list(MEL.get_material_expression_input_names(e))
            outs = []
            try:
                outs = [str(x) for x in e.get_editor_property("outputs")] if False else []
            except Exception:
                pass
            log("  {} input pins {}".format(clsname, ins))
            MEL.delete_material_expression(mat, e)
        except Exception as ex:
            log("  {}: ex {}".format(clsname, ex))
    # try reading outputs via reflection helper
    try:
        e = MEL.create_material_expression(mat, unreal.MaterialExpressionSine, 0, 0)
        log("  sine dir: {}".format([x for x in dir(e) if not x.startswith("_")][:80]))
    except Exception as ex:
        log("sine dir fail {}".format(ex))
    unreal.EditorAssetLibrary.delete_asset(path)
except Exception:
    import traceback
    log(traceback.format_exc())
open(DONE, "w").write("ok")
log("完成")

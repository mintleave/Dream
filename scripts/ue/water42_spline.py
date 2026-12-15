import unreal, traceback
log = lambda m: unreal.log("[W42] {}".format(m))
try:
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_Beach")
    ocean = None
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == "Ocean":
            ocean = a
    log("ocean = {}".format(ocean))
    if ocean:
        spline = ocean.get_water_spline()
        log("spline = {} ({})".format(spline, spline.get_class().get_name() if spline else None))
        if spline:
            try:
                n = spline.get_number_of_spline_points()
                log("num points = {}".format(n))
                for i in range(n):
                    loc = spline.get_location_at_spline_point(i, unreal.SplineCoordinateSpace.WORLD)
                    t = spline.get_tangent_at_spline_point(i, unreal.SplineCoordinateSpace.WORLD)
                    log("  pt{} loc=({:.0f},{:.0f},{:.0f}) tan=({:.0f},{:.0f},{:.0f})".format(i, loc.x, loc.y, loc.z, t.x, t.y, t.z))
                for p in ("closed_loop",):
                    try:
                        log("  {}".format(p) + " = {}".format(spline.get_editor_property(p)))
                    except Exception:
                        pass
                try:
                    log("  spline attrs: {}".format([n2 for n2 in dir(spline) if 'point' in n2.lower() or 'closed' in n2.lower()][:30]))
                except Exception:
                    pass
            except Exception as e:
                log("spline read fail {}".format(e))
        comp = ocean.get_component_by_class(unreal.WaterBodyComponent)
        for p in ("water_body_type", "ocean_extents", "target_wave_mask_depth", "b_center_on_water_zone", "wave_height"):
            try:
                log("  comp.{} = {}".format(p, comp.get_editor_property(p)))
            except Exception:
                pass
        # 水体渲染数据 / 碰撞尺寸
        try:
            log("  actor bounds = {}".format(ocean.get_actor_bounds(False)))
        except Exception as e:
            log("  bounds fail {}".format(e))
except Exception:
    log(traceback.format_exc())
open(r"D:\Project\Dream\_downloads\p94_done.txt", "w").write("ok")

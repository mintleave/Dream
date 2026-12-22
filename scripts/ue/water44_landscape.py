# -*- coding: utf-8 -*-
"""Water 插件整套场景重建（第三~五轮；一条命令得到当前所有水面/岸线效果）。

做的事：
1. 删掉自建海 / 旧海床 / 旧沙地平面 / 旧 Water 设置；
2. 重建 M_Sand_Final：UV 改「世界 XY / 364cm」——这样同一份材质既能铺平面也能铺 Landscape；
3. 调 C++ 工具 DreamLandscapeBuilder.CreateLandscapeFromYProfile 建一块 2016m x 2016m 的 Landscape：
   y=+808m 干沙滩(z=0) → 水线(z=-10) → y=-1208m 深海(z=-620)；
   第五轮起岸线随 X 弯曲（SHORE_BEND：水线 y = bend(x)，见下），不再是笔直一条线；
4. 在 (0,0,-10) 重建 WaterZone + Ocean（轻浪、朝岸），材质用 MI_Ocean_Beach 的副本 MI_Ocean_Beach_Landscape
   （保留 MI_Ocean_Beach 作为干净基线），打开 UseWaterInfoTexture；
   —— 注意 Ocean 的 spline 定义的是海洋网格中间的「岛洞」，必须从默认 ±100m 挪到干沙滩下面（见下面的注释）；
5. 保存地图 + 打印材质参数清单，供后续调参；
6. 调用 water53_shorefilm.py（第九轮）：贴地岸线「水膜」条带（M_ShoreFilm + T_FoamClump + SM_ShoreFilmStrip，
   取代旧 water50 的白沫平面 ShoreFoam）+ water52_crestfoam.py 浪尖白沫覆盖层。

调好的参数（第五轮末尾；详见 docs/10-Water插件.md 第 8~10 节）：
  - 浪：5 个 Gerstner 波，波长 4~18m，振幅 10~40cm，风向 90°（朝岸），方向扩散 20°
  - target_wave_mask_depth = 650（R13；WaveDepthFalloff 同时管「浪的衰减」和「深水色出现得多快」：
      250 → 30~100m 就变深蓝（旧版）；5000 → 全程淡色但浪几乎没了；第八轮 900→450 让涌浪进浅水；R13 450→650 让浅水更平静/更浅亮）
  - 岸线弯曲：SHORE_BEND（A1=180cm/L1=70m/P1=0.6 + A2=55cm/L2=19m/P2=1.1）→ 水线 ±2.35m 起伏
  - 材质：UseWaterInfoTexture=True / Enable Waves=True / Enable Ocean Foam=False
          Absorption 默认 (10,150,350,8)；Scattering=(0.011,0.019,0.030,0.5)（R13 ×0.55；R12 前是 0.02,0.035,0.055）
          （Scattering 是水体浑浊度/不透明度：默认 (1,1,1) 时 30cm 水深就完全不透明，
            降到 0.02~0.055 才有「清澈见底」；详见第 8 节）
          Water Fresnel Specular=0.55 / Water Specular=0.65 / Water Roughness=0.06
          （第五轮调「太阳高光带」：默认 0.225/0.225/0.02 时反光偏细碎，调大后水面拉出更宽更亮的金色光路）
          其余保持默认（Water Albedo=(0.85,0.85,0.85)、Water Opacity Mask Offset=-24、
          Default Distant Normal Strength=0.3/0.25）
          R12（平静海面，2026-12-21）：Default Near Normal Strength 0.25→0.60、Default Near Water Scale 512→380
          （细碎微光/小波纹，主要作用在中近景；远区仍用 Distant 默认 → 远海观感基本不变，见 docs/10 §17）
  - 岸线：第九轮自建「水膜条带」（water53_shorefilm.py：浅水膜 + 不规则进退前缘 + 泡沫团 + 湿沙镜面）；
    内置 Enable Ocean Foam 不用（A/B 见 docs/10 第 10 节）。旧 water50 白沫平面保留作回退。
"""
import traceback
import unreal

log = lambda m: unreal.log("[W44] {}".format(m))
MEL = unreal.MaterialEditingLibrary
MAP = "/Game/Maps/L_Beach"
TEXDIR = "/Game/Environment/Textures"
SAND = "/Game/Materials/M_Sand_Final"
MIC_BASE = "/Game/Environment/Water/MI_Ocean_Beach"
MIC_NEW = "/Game/Environment/Water/MI_Ocean_Beach_Landscape"
OUT = r"D:\Project\Dream\_downloads"
DONE = OUT + r"\p93_done.txt"

# ---------------------------------------------------------------- 岸线弯曲
# 第五轮：把笔直岸线弯成自然弧形。水线（z=-10 等高线）位置 = bend(x)：
#   y_s(x) = A1*sin(2πx/L1 + P1) + A2*sin(2πx/L2 + P2)      [cm]
# 传给 C++ DreamLandscapeBuilder.CreateLandscapeFromYProfile 的 ShoreBend* 参数。
# ★ 岸线材质里用的是同一组数：water53_shorefilm.py（现用，BEND）与 water50_shorefoam.py（旧，回退用）顶部；改这里必须同步改！
SHORE_BEND = dict(
    shore_bend_amplitude_cm=180.0, shore_bend_wavelength_cm=7000.0, shore_bend_phase_rad=0.6,
    shore_bend_amplitude2_cm=55.0, shore_bend_wavelength2_cm=1900.0, shore_bend_phase2_rad=1.1)

# ---------------------------------------------------------------- 地形剖面
# (世界 Y cm, 世界 Z cm)。水线在水面 z=-10 处，约 y=0（岸线弯曲后约 y=bend(x)）。
CTRL = [
    (80800.0, 0.0),      # 沙滩最内侧
    (6000.0, 0.0),       # 道具区/出生点都在 z=0 的平地上
    (2000.0, -1.5),
    (800.0, -4.5),
    (300.0, -8.0),
    (0.0, -10.0),        # 水线
    (-150.0, -13.0),     # 离岸 1.5m：水深 3cm
    (-400.0, -20.0),     # 4m：10cm
    (-800.0, -34.0),     # 8m：24cm
    (-1500.0, -62.0),    # 15m：52cm
    (-3000.0, -112.0),   # 30m：1.0m
    (-6000.0, -195.0),   # 60m：1.85m
    (-12000.0, -300.0),  # 120m：2.9m
    (-25000.0, -420.0),  # 250m：4.1m
    (-45000.0, -520.0),  # 450m：5.1m
    (-70000.0, -580.0),  # 700m：5.7m
    (-120800.0, -620.0), # 1208m：6.1m
]


def profile_z(y):
    if y >= CTRL[0][0]:
        return CTRL[0][1]
    if y <= CTRL[-1][0]:
        return CTRL[-1][1]
    for i in range(len(CTRL) - 1):
        y0, z0 = CTRL[i]
        y1, z1 = CTRL[i + 1]
        if y1 <= y <= y0:
            t = (y0 - y) / (y0 - y1)
            s = t * t * (3.0 - 2.0 * t)  # smoothstep，避免折线棱角
            return z0 + (z1 - z0) * s
    return CTRL[-1][1]


def asset_paths(prefix):
    out = []
    for a in unreal.EditorAssetLibrary.list_assets(prefix, recursive=False):
        out.append(a.split(".")[0])
    return out


def build_sand_world_uv():
    """重建 M_Sand_Final：颜色/法线贴图不变，UV 改为世界 XY / 364cm（原来平面 400m 上 tiling 110）。"""
    m = unreal.load_asset(SAND)
    if m is None:
        raise RuntimeError("找不到 " + SAND)
    t_color = t_norm = None
    for p in asset_paths(TEXDIR):
        if "Ground054" in p and "Color" in p:
            t_color = p
        if "Ground054" in p and "Normal" in p:
            t_norm = p
    log("sand textures: color={} normal={}".format(t_color, t_norm))

    mexprs = unreal.MaterialEditingLibrary
    mexprs.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", False)

    def expr(cls, x, y):
        e = mexprs.create_material_expression(m, cls, x, y)
        if e is None:
            raise RuntimeError("create_material_expression 失败: {}".format(cls))
        return e

    def const(v, x, y):
        e = expr(unreal.MaterialExpressionConstant, x, y)
        e.set_editor_property("r", float(v))
        return e

    def vec3(r, g, b, x, y):
        e = expr(unreal.MaterialExpressionConstant3Vector, x, y)
        e.set_editor_property("constant", unreal.LinearColor(r, g, b, 1.0))
        return e

    def link(a, a_out, b, b_in):
        if not mexprs.connect_material_expressions(a, a_out, b, b_in):
            raise RuntimeError("连线失败 {} -> {}".format(a.get_name(), b_in))

    def link_any(a, a_out, b, pins):
        for pin in pins:
            try:
                if mexprs.connect_material_expressions(a, a_out, b, pin):
                    return pin
            except Exception:
                pass
        return None

    # ---- 世界 XY → UV（除以 364cm，即 3.64m 一个贴图周期）
    wp = expr(unreal.MaterialExpressionWorldPosition, -1700, 160)
    mask = expr(unreal.MaterialExpressionComponentMask, -1500, 160)
    mask.set_editor_property("r", True)
    mask.set_editor_property("g", True)
    mask.set_editor_property("b", False)
    mask.set_editor_property("a", False)
    pin = link_any(wp, "", mask, ["Input", "", "Vector"])
    log("WorldPosition -> ComponentMask pin={!r}".format(pin))
    if pin is None:
        raise RuntimeError("WorldPosition 接不进 ComponentMask")
    mul = expr(unreal.MaterialExpressionMultiply, -1300, 160)
    inv = const(1.0 / 363.6, -1500, 330)  # 400m / 110 ≈ 3.636m 一个贴图周期（与原平面 tiling 110 一致）
    link(mask, "", mul, "A")
    link(inv, "", mul, "B")

    def sample(tex_path, x, y):
        t = expr(unreal.MaterialExpressionTextureSample, x, y)
        t.set_editor_property("texture", unreal.load_asset(tex_path))
        p = link_any(mul, "", t, ["UVs", "Coordinates", "UV", ""])
        if p is None:
            raise RuntimeError("世界 UV 接不进 TextureSample: {}".format(tex_path))
        log("  world UV -> {} pin={!r}".format(tex_path.split("/")[-1], p))
        return t

    # ---- 湿沙带（第八轮；第九轮 R9-3 改成「镜面湿沙」）：
    # d = y − bend(x)；wet = 潮线以上 ~10cm 起全湿 → 到最大爬高（~128cm，带 x 向不规则）渐干。
    # 第九轮：rough 0.42→0.16、spec 0.32→0.55、色 ×0.74→×0.66，目标 = 参考 2/3 里「湿沙反夕阳」的镜面感。
    # 仍是 d>0 才湿（d<−10 强制 0）——上一轮踩过的坑：水下沙变湿 → GGX 高光透过 SLW → 水面一片白亮。
    wet_code = (
        "float2 p = WP.xy;\n"
        "float bend = 180.0*sin(p.x*(6.2831853/7000.0)+0.6) + 55.0*sin(p.x*(6.2831853/1900.0)+1.1);\n"
        "float d = p.y - bend;\n"
        "float edge = 128.0 + 16.0*sin(p.x*(6.2831853/510.0)+1.0) + 7.0*sin(p.x*(6.2831853/113.0)+2.2);\n"
        "float wet = saturate((d + 10.0)/12.0) * saturate((edge - d)/75.0);\n"
        "return wet;\n")
    wet = expr(unreal.MaterialExpressionCustom, -900, 1180)
    wet.set_editor_property("code", wet_code)
    wet.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", "WP")
    wet.set_editor_property("inputs", [ci])
    if not mexprs.connect_material_expressions(wp, "", wet, "WP"):
        raise RuntimeError("wet sand: WP -> custom 失败")
    log("wet sand custom node ok")

    if t_color:
        # 与 sand2_clean.py 的「素净米白」一致：贴图权重 12%，基色 (0.97,0.92,0.88)
        tex = sample(t_color, -900, 0)
        pale = vec3(0.97, 0.92, 0.88, -900, 340)
        lerp = expr(unreal.MaterialExpressionLinearInterpolate, -560, 80)
        link(tex, "RGB", lerp, "A")
        link(pale, "", lerp, "B")
        link(const(0.88, -560, 280), "", lerp, "Alpha")
        # 湿沙 → 基色 × 0.66（第九轮：更深一点，配镜面反光）
        wetmix = expr(unreal.MaterialExpressionLinearInterpolate, -320, 140)
        link(const(1.0, -470, 280), "", wetmix, "A")
        link(const(0.66, -470, 400), "", wetmix, "B")
        link(wet, "", wetmix, "Alpha")
        basemul = expr(unreal.MaterialExpressionMultiply, -140, 100)
        link(lerp, "", basemul, "A")
        link(wetmix, "", basemul, "B")
        mexprs.connect_material_property(basemul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    if t_norm:
        # 法线贴图只保留 20% 强度（与平面版一致）
        nm = sample(t_norm, -900, 640)
        flat = vec3(0.0, 0.0, 1.0, -900, 980)
        fb = expr(unreal.MaterialExpressionLinearInterpolate, -560, 720)
        link(nm, "RGB", fb, "A")
        link(flat, "", fb, "B")
        link(const(0.80, -760, 1040), "", fb, "Alpha")
        mexprs.connect_material_property(fb, "", unreal.MaterialProperty.MP_NORMAL)
    # 粗糙度 0.93（干沙）→ 0.16（湿沙，镜面）；高光 0.10 → 0.55（第九轮 R9-3：0.42/0.32 → 0.16/0.55）
    rough = expr(unreal.MaterialExpressionLinearInterpolate, -300, 480)
    link(const(0.93, -470, 480), "", rough, "A")
    link(const(0.10, -470, 560), "", rough, "B")
    link(wet, "", rough, "Alpha")
    mexprs.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    spec = expr(unreal.MaterialExpressionLinearInterpolate, -300, 620)
    link(const(0.10, -470, 640), "", spec, "A")
    link(const(0.60, -470, 720), "", spec, "B")
    link(wet, "", spec, "Alpha")
    mexprs.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    mexprs.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False)
    log("M_Sand_Final 重建完成（世界坐标 UV，米白基色 + 20% 法线 + 湿沙镜面带）")


def dump_mi(mic):
    for kind, fn, getter in (
        ("SC", MEL.get_scalar_parameter_names, MEL.get_material_instance_scalar_parameter_value),
        ("VEC", MEL.get_vector_parameter_names, MEL.get_material_instance_vector_parameter_value),
        ("SW", MEL.get_static_switch_parameter_names, MEL.get_material_instance_static_switch_parameter_value),
    ):
        try:
            names = fn(mic)
            parts = []
            for n in names:
                n2 = str(n)
                try:
                    v = getter(mic, n2)
                    parts.append("{}={}".format(n2, v))
                except Exception:
                    parts.append("{}<?>".format(n2))
            log("{} params ({}): {}".format(kind, len(parts), "; ".join(parts)))
        except Exception as e:
            log("{} params dump failed: {}".format(kind, e))


try:
    mode = "landscape"
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()

    # ------------------------------------------------------------ 1) 清旧东西
    old_labels = {"Ocean", "WaterZone", "Seabed", "Sea", "Ground_Sand", "BeachLandscape"}
    for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        cname = a.get_class().get_name()
        lbl = a.get_actor_label()
        if lbl in old_labels or cname in ("Landscape", "LandscapeStreamingProxy"):
            log("destroy {} ({})".format(lbl, cname))
            a.destroy_actor()

    # ------------------------------------------------------------ 2) 沙地材质（世界 UV）
    build_sand_world_uv()
    sand_mat = unreal.load_asset(SAND)

    # ------------------------------------------------------------ 3) Landscape
    CX = CY = 32
    QPC = 63
    SPC = 1
    XY = 100.0
    ZS = 100.0
    CENTER = unreal.Vector(0.0, -20000.0, 0.0)
    SIZE_Y = CY * QPC + 1
    Y0 = CENTER.y - (CY * QPC * XY) / 2.0
    profile = [profile_z(Y0 + j * XY) for j in range(SIZE_Y)]
    log("profile: y0={:.0f} y1={:.0f} verts={} z=[{:.1f}, {:.1f}] waterline_at_y={:.0f} (z=-10)".format(
        Y0, Y0 + (SIZE_Y - 1) * XY, SIZE_Y, min(profile), max(profile),
        next((Y0 + j * XY for j in range(SIZE_Y - 1, -1, -1) if profile[j] <= -10.0), 0.0)))
    land = unreal.DreamLandscapeBuilder.create_landscape_from_y_profile(
        world_context_object=world,
        y_profile_z=profile,
        world_center=CENTER,
        components_x=CX, components_y=CY,
        quads_per_component=QPC, sections_per_component=SPC,
        xy_scale=XY, z_scale=ZS,
        material=sand_mat,
        **SHORE_BEND)
    log("shore bend: " + ", ".join("{}={}".format(k, v) for k, v in SHORE_BEND.items()))
    log("landscape -> {}".format(land))
    if land is None:
        raise RuntimeError("Landscape 创建失败")
    try:
        o, e = land.get_actor_bounds(only_colliding_components=False)
        log("landscape bounds origin={} extent={}".format(o, e))
        log("landscape material = {}".format(land.get_editor_property("landscape_material")))
    except Exception as ex:
        log("bounds/material query fail: {}".format(ex))

    # ------------------------------------------------------------ 4) Water 设置
    mic_path = MIC_NEW
    if unreal.EditorAssetLibrary.does_asset_exist(mic_path):
        mic = unreal.load_asset(mic_path)
    else:
        mic = unreal.EditorAssetLibrary.duplicate_asset(MIC_BASE, mic_path)
    if mic is None:
        raise RuntimeError("MIC 准备失败")
    try:
        mic.modify()
    except Exception:
        pass
    MEL.set_material_instance_static_switch_parameter_value(mic, "UseWaterInfoTexture", True)
    MEL.set_material_instance_static_switch_parameter_value(mic, "Enable Waves", True)
    MEL.set_material_instance_static_switch_parameter_value(mic, "UseFixedWaterDepth", False)
    MEL.set_material_instance_static_switch_parameter_value(mic, "Enable Ocean Foam", False)
    # 第五轮 A/B 过内置海沫：只有 Height Bias >= ~0.7 才出现「浪尖白沫」，分布在开阔水面、不是岸线白沫带，
    # 且会把青绿浅水染成奶白 → 决定不用内置海沫，岸线白沫走自建 M_ShoreFoam + 平面（water50_shorefoam.py）。
    # 这里把试过的泡沫参数显式恢复默认，保证重建后状态干净。
    for k, v in (("Height Bias", -1.0), ("Depth for DF Foam", 64.0), ("Foam Distance", 256.0),
                 ("Foam Boost", 1.0), ("FoamContrast", 1.0), ("Foam Dpeth Min", 64.0)):
        MEL.set_material_instance_scalar_parameter_value(mic, k, v)
    # 清澈见底的关键：Scattering 控制水体浑浊度（默认 (1,1,1) 时 30cm 水深就完全不透明）
    MEL.set_material_instance_vector_parameter_value(mic, "Absorption", unreal.LinearColor(10.0, 150.0, 350.0, 8.0))
    # R13：浅水更清澈 → Scattering ×0.55（(0.02,0.035,0.055,0.5)→(0.011,0.019,0.030,0.5)）；实测画面贡献很小，主要清澈靠 M_ShoreFilm 的 FILM_SEA_OP
    MEL.set_material_instance_vector_parameter_value(mic, "Scattering", unreal.LinearColor(0.011, 0.019, 0.030, 0.5))
    # 第五轮「太阳高光带」：默认 0.225 / 0.225 / 0.02 → 0.55 / 0.65 / 0.06（A/B 见 docs/10 第 10 节）
    MEL.set_material_instance_scalar_parameter_value(mic, "Water Fresnel Specular", 0.55)
    MEL.set_material_instance_scalar_parameter_value(mic, "Water Specular", 0.65)
    MEL.set_material_instance_scalar_parameter_value(mic, "Water Roughness", 0.06)
    # 其余曾被 water46_tune.py 试过的参数显式恢复默认，保证从任何状态跑本脚本都得到同一套结果
    MEL.set_material_instance_vector_parameter_value(mic, "Water Albedo", unreal.LinearColor(0.85, 0.85, 0.85, 0.5))
    MEL.set_material_instance_scalar_parameter_value(mic, "Water Opacity Mask Offset", -24.0)
    # R12 平静海面：把「近景法线」调强/调细 → 中近景多出细碎小波纹 + 微光；远区仍用 Distant 默认（0.3/0.25）
    # （A/B 见 docs/10 §17：s3→n2 远带平均差 ~5、中景差 ~17 → 改的主要是近处；远海观感基本不变）
    MEL.set_material_instance_scalar_parameter_value(mic, "Default Near Normal Strength", 0.60)
    MEL.set_material_instance_scalar_parameter_value(mic, "Default Near Water Scale", 380.0)
    MEL.set_material_instance_scalar_parameter_value(mic, "Default Distant Normal Strength", 0.3)
    MEL.set_material_instance_scalar_parameter_value(mic, "Default Distant Normal StrengthB", 0.25)
    unreal.EditorAssetLibrary.save_asset(mic_path, False)
    log("MIC saved: {}".format(mic_path))
    dump_mi(mic)

    z = -10.0
    zone = actor_sub.spawn_actor_from_class(unreal.WaterZone, unreal.Vector(0.0, 0.0, z),
                                            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    zone.set_actor_label("WaterZone")
    zone.set_editor_property("zone_extent", unreal.Vector2D(200000.0, 200000.0))
    zone.set_editor_property("render_target_resolution", unreal.IntPoint(2048, 2048))

    ocean = actor_sub.spawn_actor_from_class(unreal.WaterBodyOcean, unreal.Vector(0.0, 0.0, z),
                                             unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    ocean.set_actor_label("Ocean")
    comp = ocean.get_component_by_class(unreal.WaterBodyComponent)
    comp.set_editor_property("ocean_extents", unreal.Vector2D(200000.0, 200000.0))
    comp.set_editor_property("target_wave_mask_depth", 650.0)  # R13：450→650（浅水更早衰减 → 浅水更平静/更浅亮；远海基本保持；A/B 见 docs/10 §18）
    ocean.set_water_material(mic)

    # 第八轮：自定义「朝岸涌浪」生成器（C++ UDreamShoreWaveGenerator，DreamShoreWaves.h/.cpp）
    # 6 个涌浪/短浪 + 6 个细碎波纹（R12：3→6 条、5cm→3cm、λ 420–950→150–520、steep .12→.08）
    # 参数含义见 DreamShoreWaves.h。改这里也要同步 water52_crestfoam.py
    # R12 主涌浪仍 2600cm/60cm/.32（远海原样保留，用户 Q1=A）；涟漪只做「细纹」——8cm 会把浪冠白线弄得满屏（A/B：s2 太吵）
    # （不过 water52 会直接从 Ocean 读真实波列 → 通常不用手改）。
    waves = unreal.new_object(unreal.GerstnerWaterWaves, outer=ocean, name="BeachWaves")
    gen = unreal.new_object(unreal.DreamShoreWaveGenerator, outer=waves, name="BeachWaveGen")
    vals = dict(swell_wavelength=2600.0, swell_amplitude=60.0, swell_steepness=0.32,
                wind_angle_deg=90.0, direction_spread_scale=1.0,
                ripple_count=6, ripple_min_wavelength=150.0, ripple_max_wavelength=520.0,
                ripple_amplitude=3.0, ripple_steepness=0.08, ripple_direction_spread_deg=40.0, seed=17)
    for k, v in vals.items():
        gen.set_editor_property(k, v)
    waves.set_editor_property("gerstner_wave_generator", gen)
    ocean.set_water_waves(waves)

    # 关键：Ocean 的 spline 定义的是「海洋网格中间的岛（洞）」！默认 4 点 ±100m 正好把岸边浅水挖空了，
    # 导致 WaterInfo 里近岸没有水面数据（B=0），材质拿不到有效的 waterZ → 冰凌伪影。
    # 把「岛」挪到 y=+100..120m 的干沙滩下面（那里本来就不会有可见水面）。
    spline = ocean.get_water_spline()
    new_pts = [(10000.0, 10000.0, z), (10000.0, 12000.0, z), (-10000.0, 12000.0, z), (-10000.0, 10000.0, z)]
    for i, (px, py, pz) in enumerate(new_pts):
        spline.set_location_at_spline_point(i, unreal.Vector(px, py, pz), unreal.SplineCoordinateSpace.WORLD, True)
    try:
        comp.on_water_body_changed(True, False, True)
    except Exception as ex:
        log("on_water_body_changed 调用失败: {}".format(ex))
    for i in range(spline.get_number_of_spline_points()):
        p = spline.get_location_at_spline_point(i, unreal.SplineCoordinateSpace.WORLD)
        log("ocean spline[{}] = ({:.0f}, {:.0f}, {:.0f})".format(i, p.x, p.y, p.z))

    # ------------------------------------------------------------ 5) 保存
    saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log("save_current_level -> {}".format(saved))
    log("actors: " + ", ".join(sorted(a.get_actor_label() for a in unreal.EditorLevelLibrary.get_all_level_actors()
                                       if a.get_class().get_name() in ("Landscape", "WaterZone", "WaterBodyOcean",
                                                                        "StaticMeshActor", "DirectionalLight",
                                                                        "SkyLight", "ExponentialHeightFog"))))

    # ------------------------------------------------------------ 6) 岸线水膜条带（第九轮：water53 取代旧 water50 白沫平面）
    # 旧 water50_shorefoam.py 仍保留（回退用：跑它 → 重新生成 ShoreFoam 平面）；
    # water53 会删除旧 ShoreFoam 并建 ShoreFilm（贴地水膜条带 M_ShoreFilm）。
    try:
        foam_script = r"D:\Project\Dream\scripts\ue\water53_shorefilm.py"
        log("calling water53_shorefilm.py ...")
        exec(compile(open(foam_script, encoding="utf-8").read(), foam_script, "exec"), {"__name__": "__main__"})
    except Exception:
        log("water53 调用失败:\n" + traceback.format_exc())

    # ------------------------------------------------------------ 7) 浪尖白沫覆盖层（water52：M_CrestFoam + SM_CrestFoamGrid + CrestFoamOverlay）
    try:
        crest_script = r"D:\Project\Dream\scripts\ue\water52_crestfoam.py"
        log("calling water52_crestfoam.py ...")
        exec(compile(open(crest_script, encoding="utf-8").read(), crest_script, "exec"), {"__name__": "__main__"})
    except Exception:
        log("water52 调用失败:\n" + traceback.format_exc())

    # ------------------------------------------------------------ 8) 近岸浪壁（第十轮：water54：M_BreakerWall + SM_BreakerRibbon + BreakerWall）
    # 网格先跑 scripts/gen_breaker_ribbon_obj.py 生成 SourceArt/.../SM_BreakerRibbon.obj；
    # 材质用 T_FoamClump / T_ShoreNoise（第九轮已导入）。
    try:
        breaker_script = r"D:\Project\Dream\scripts\ue\water54_breaker.py"
        log("calling water54_breaker.py ...")
        exec(compile(open(breaker_script, encoding="utf-8").read(), breaker_script, "exec"), {"__name__": "__main__"})
    except Exception:
        log("water54 调用失败:\n" + traceback.format_exc())
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

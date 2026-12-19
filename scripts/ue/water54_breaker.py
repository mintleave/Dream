# -*- coding: utf-8 -*-
"""第十轮（R10）：近岸「浪壁」—— 会卷的破浪（M_BreakerWall + SM_BreakerRibbon + BreakerWall）。

为什么：第九轮把水线做真了，但近岸 0–26m 的海面仍是平的——Ocean 的浪在浅水被
`att = 1 - exp(-depth/225)` 衰减掉（y=-4m 处只剩 4% 振幅），所以看不到「一排排涌来」的浪。
R10 在近岸叠一层**自己的破浪**：一道从海上朝岸推进（+Y）的浪墙，带
  * 暗青的浪面（面向岸/相机）、
  * 向前探出并向下卷的**浪唇（overhang/curl）**（高度场做不出来 → ribbon 截面）、
  * 浪唇上厚的团块白沫 + 沿浪面垂下的白水/气泡、
  * 到近岸（d≈-6m → -2m，约 4.1s 周期）**碎掉**：唇塌下、高度掉到 ~20%、整面变成白水，
    再以低矮白水脊继续冲到岸边（d≈0），由第九轮的水膜前缘/泡沫带接上。

几何：`SM_BreakerRibbon.obj`（scripts/gen_breaker_ribbon_obj.py）：x∈±250m、u∈[0,1] 截面参数
写进 UV.y。顶点世界位置全由本材质 WPO 的 Custom HLSL 从 (x=WP.x, u=UV.y, T) 算：
  * 进度 sw = frac((T + T0)/4.1 + peel(x))；峰线（相对水线）dC = -2612 + 2612*sw
    → 6.37 m/s、4.1s 周期（与主涌浪同速同周期，节奏和远处浪冠一致）；峰线还跟随岸线
    y=bend(x) 并加横向弯曲 waviness(x)；
  * 截面四段：后坡(u<0.26) → 峰顶→唇顶(0.26..0.40) → 卷唇(0.40..0.58，y 前探 E、z 下卷 Drop)
    → 浪面(0.58..1，从唇尖回到脚，Wf < Lf+E → overhang)；底部 32cm 裙边没入水里；
  * H(s)：30% 起长到 Hmax≈112cm；brk=smoothstep(BRK0,BRK1,sw) 之后 H 掉 80%、E 收掉。
  * 相位：sw=0.77（d≈-6m）开始碎，sw=0.86（d≈-3.7m）碎完，sw=1 到水线；sw≈0 时上一道
    浪刚好淡出、下一道在 d=-26m 淡入 → 4.1s 循环。与 water53 的 swash 前缘（T≈-1.05 起涨、
    T≈0.35 最高）衔接：浪在 T≈-0.9..-0.6 碎，白水冲到岸时前缘正好上涨。

着色：Unlit / Translucent / TwoSided（与 M_ShoreFilm 同一套「假光照」：T_FoamClump 三采样
 + T_ShoreNoise 疏密），Custom(float4)=rgb+alpha；WPO 另用一个 Custom(float3)。
泡沫：浪唇 (u≈0.24..0.66) 覆盖率随 crestFoam 渐强；brk 后整面白水；T_FoamClump 阈值/孔洞/碎泡
（同 water53 的菜花团配方），假光照 CS.v 偏移。

可调（环境变量 DREAM_BRK_*，测完必须**不带 env 重跑**还原）：
  DEBUG=1 u灰度 / 2 sw灰度 / 3 高度灰度 / 4 只要水体 / 5 完全隐藏（基线）/ 6 只要泡沫 / 7 H灰度 / 8 灰模
  FREEZE=<秒> 冻结时间（看固定相位）；HMAX, EMAX, DROP, LIPTOP, BRK0, BRK1, T0, WF, WB,
  OPACITY, FOAM_OP, FADE0, FADE1, BODY, BODY_DEEP, LIP, FOAM（颜色 r,g,b）。
运行：scripts\\ue\\Run-EditorScript.ps1 -Script scripts\\ue\\water54_breaker.py -DoneFile _downloads\\p111_done.txt
"""
import math
import os
import traceback
import unreal

log = lambda m: unreal.log("[W54] {}".format(m))
MEL = unreal.MaterialEditingLibrary
MAP = "/Game/Maps/L_Beach"
MATDIR = "/Game/Materials"
MAT = MATDIR + "/M_BreakerWall"
MESHDIR = "/Game/Environment/Meshes"
MESHNAME = "SM_BreakerRibbon"
MESH = MESHDIR + "/" + MESHNAME
OBJ = r"D:\Project\Dream\SourceArt\Environment\Generated\SM_BreakerRibbon.obj"
TEXDIR = "/Game/Environment/Textures"
CLUMP_TEX = TEXDIR + "/T_FoamClump"
NOISE_TEX = TEXDIR + "/T_ShoreNoise"
DONE = r"D:\Project\Dream\_downloads\p111_done.txt"
ACTOR = "BreakerWall"

BEND = dict(A1=180.0, L1=7000.0, P1=0.6, A2=55.0, L2=1900.0, P2=1.1)


def envf(key, default):
    v = os.environ.get("DREAM_BRK_" + key, "")
    try:
        return float(v) if v != "" else float(default)
    except Exception:
        return float(default)


def envc(key, default):
    v = os.environ.get("DREAM_BRK_" + key, "")
    try:
        return tuple(float(x) for x in v.split(",")) if v else tuple(default)
    except Exception:
        return tuple(default)


# ============================== 几何参数 ==============================
PERIOD = 4.1
T0 = envf("T0", 0.02)              # sw = frac((T+T0)/4.1 + peel)
HMAX = envf("HMAX", 112.0)         # 峰高（z=0 起算，cm）
H_START = 0.32                     # s=0 时的高度比例（远处小、渐长）
SHOAL1 = 0.30                      # s∈[0,0.30] 长到满
# ---- v3（子代理 breaker-shape 的候选 2：唇先甩出去、自己砸进水里；H 掉得晚 → 白水不「缩水」） ----
BRK0 = envf("BRK0", 0.795)         # brk 开始（白水铺开）
BRK1 = envf("BRK1", 0.905)         # brk 完
HFALL0, HFALL1 = envf("HFALL0", 0.845), envf("HFALL1", 0.965)   # H 晚掉（与 brk 解耦）
BREAK_DROP = envf("BREAK_DROP", 0.66)  # 碎后 H 只剩 34%
EMAX = envf("EMAX", 170.0)         # 卷唇前探量（v3: 135→170；唇真正「甩」出去）
E0, E1 = 0.06, 0.76
E_COLLAPSE = envf("E_COLLAPSE", 0.50)   # 碎时 E 收 50%（v3：0.92 收太狠，唇还没甩就没了）
E_THROW = envf("E_THROW", 18.0)    # brk 中段唇再前抛 18cm
EC2_0, EC2_1 = 0.90, 0.975
E_COLLAPSE2 = envf("E_COLLAPSE2", 0.55)  # 尾段再收唇
LF0, LF1 = envf("LF0", 34.0), envf("LF1", 16.0)   # 峰顶→唇顶前探（碎时更前探）
WB = envf("WB", 430.0)             # 后坡宽度
WB_BREAK = envf("WB_BREAK", 90.0)  # 碎后后坡收窄
WF = envf("WF", 86.0)              # 浪脚前探（< LF+E → overhang）v3: 112→86
WF_BREAK = envf("WF_BREAK", 46.0)  # 碎后浪脚向岸摊开（WF→132）
LIPTOP = envf("LIPTOP", 14.0)      # 唇顶比峰高再多一点
DROP_BASE = envf("DROP_BASE", 0.08)
DROP_AMP = envf("DROP", 0.19)      # 唇尖下卷（v3：0.55→0.19；DROP 太大会让唇尖沉到水下 → 卷唇看不见）
DROP_BRK = envf("DROP_BRK", 0.38)  # 碎裂时唇尖额外下砸
DROP0, DROP1 = 0.40, 0.82
UBACK, UTOP, ULIP = 0.26, 0.40, 0.58
SKIRT = envf("SKIRT", 32.0)        # 裙边：整条截面 -32cm → 脚没入水里
SKIRT_RELIEF = envf("SKIRT_RELIEF", 10.0)   # 碎后裙边回抬 10cm

DC0, DCSPAN = -2612.0, 2612.0      # sw=0 → d=-26.12m；sw=1 → d=0
WAV1, WAVL1 = 42.0, 760.0          # 峰线弯曲
WAV2, WAVL2 = 18.0, 250.0
PEEL1, PEEL_L1 = 0.035, 880.0      # 沿 x 的相位差（±0.2s，碎的时间不同步）
PEEL2, PEEL_L2 = 0.018, 290.0
ENV_BASE, ENV_A1, ENV_L1, ENV_A2, ENV_L2 = 0.70, 0.26, 2300.0, 0.10, 640.0   # envx：一组组 set
XHALF, XFADE = 25000.0, 3500.0

# ============================== 外观参数 ==============================
BODY_DEEP = envc("BODY_DEEP", (0.030, 0.115, 0.165))    # 浪脚深青（线性）
BODY_TOP = envc("BODY", (0.085, 0.300, 0.360))          # 浪面上部青
LIP_COL = envc("LIP", (0.36, 0.62, 0.60))               # 薄唇透光
FOAM_COLOR = envc("FOAM", (0.95, 0.93, 0.99))
OPACITY = envf("OPACITY", 0.86)                         # 浪面 alpha
FOAM_OP = envf("FOAM_OP", 0.96)
FADE0 = envf("FADE0", 0.975)                            # sw>FADE0 开始淡出（v3：白水脊冲到水线，正好接水膜 foam trail）
FADE1 = envf("FADE1", 1.0)
TILE1, TILE2 = 300.0, 120.0                             # T_FoamClump 平铺（cm，沿 x）
USPAN1, USPAN2 = 2.4, 5.2                               # 沿截面 u 的纹理跨度（tile）
DRIFT_U1, DRIFT_V1 = 0.010, 0.022
DRIFT_U2, DRIFT_V2 = 0.020, 0.038
SHIFT_V = 0.045                                         # 假光照 v 偏移（×tile）
VOFF1, VOFF2 = 0.11, 0.53
NOISE_SPAN, NOISE_DRIFT = 1400.0, 0.006
CREST_S0, CREST_S1 = 0.42, 0.70                         # crestFoam 随 sw 增强
DBG = os.environ.get("DREAM_BRK_DEBUG", "")
FREEZE = os.environ.get("DREAM_BRK_FREEZE", "")


def pdict():
    d = dict(BEND)
    d.update(dict(
        PERIOD=PERIOD, T0=T0, HMAX=HMAX, H_START=H_START, SHOAL1=SHOAL1,
        BRK0=BRK0, BRK1=BRK1, HFALL0=HFALL0, HFALL1=HFALL1, BREAK_DROP=BREAK_DROP, EMAX=EMAX, E0=E0, E1=E1,
        E_COLLAPSE=E_COLLAPSE, E_THROW=E_THROW, EC2_0=EC2_0, EC2_1=EC2_1, E_COLLAPSE2=E_COLLAPSE2,
        LF0=LF0, LF1=LF1, WB=WB, WB_BREAK=WB_BREAK, WF=WF, WF_BREAK=WF_BREAK, LIPTOP=LIPTOP,
        DROP_BASE=DROP_BASE, DROP_AMP=DROP_AMP, DROP_BRK=DROP_BRK, DROP0=DROP0, DROP1=DROP1,
        UBACK=UBACK, UTOP=UTOP, ULIP=ULIP,
        SKIRT=SKIRT, SKIRT_RELIEF=SKIRT_RELIEF, DC0=DC0, DCSPAN=DCSPAN,
        WAV1=WAV1, WAVL1=WAVL1, WAV2=WAV2, WAVL2=WAVL2,
        PEEL1=PEEL1, PEEL_L1=PEEL_L1, PEEL2=PEEL2, PEEL_L2=PEEL_L2,
        ENV_BASE=ENV_BASE, ENV_A1=ENV_A1, ENV_L1=ENV_L1, ENV_A2=ENV_A2, ENV_L2=ENV_L2,
        CREST_S0=CREST_S0, CREST_S1=CREST_S1,
        BD0=BODY_DEEP[0], BD1=BODY_DEEP[1], BD2=BODY_DEEP[2],
        BT0=BODY_TOP[0], BT1=BODY_TOP[1], BT2=BODY_TOP[2],
        LC0=LIP_COL[0], LC1=LIP_COL[1], LC2=LIP_COL[2],
        FC0=FOAM_COLOR[0], FC1=FOAM_COLOR[1], FC2=FOAM_COLOR[2],
        OPACITY=OPACITY, FOAM_OP=FOAM_OP,
        UTOP_UBACK=UTOP - UBACK, ULIP_UTOP=ULIP - UTOP, ONE_ULIP=1.0 - ULIP,
        XHALF=XHALF, XFADE=XFADE, FADE0=FADE0, FADE1=FADE1,
    ))
    d["1-H_START"] = 1.0 - H_START
    return d


def shape_code(extra_cm="", extra_uv=""):
    """公共几何/场：输入 x(=WP.x), u(=U), t(=T)；输出 sw, bend, yc, H, brk, E, LF, DROP, lipZ,
    ylocal, zrel 等。WPO 与像素两个 Custom 各内联一份（同参数 → 完全一致）。"""
    d = pdict()
    return ("""
float x = WP.x;
float u = U;
float t = T;
float bend = %(A1).3f*sin(x*(6.2831853/%(L1).1f)+%(P1).3f) + %(A2).3f*sin(x*(6.2831853/%(L2).1f)+%(P2).3f);
float sw = frac((t + %(T0).3f)/%(PERIOD).3f + %(PEEL1).4f*sin(x/%(PEEL_L1).1f + 0.4) + %(PEEL2).4f*sin(x/%(PEEL_L2).1f + 1.7));
float yc = bend + (%(DC0).1f + %(DCSPAN).1f*sw);
yc += %(WAV1).1f*sin(x/%(WAVL1).1f + 1.2) + %(WAV2).1f*sin(x/%(WAVL2).1f + 0.3);
float envx = %(ENV_BASE).3f + %(ENV_A1).3f*sin(x/%(ENV_L1).1f + 1.0) + %(ENV_A2).3f*sin(x/%(ENV_L2).1f + 0.3);
envx = clamp(envx, 0.30, 1.08);
float Hmax = %(HMAX).2f*envx;
float shoal = smoothstep(0.0, %(SHOAL1).3f, sw);
float hfall = smoothstep(%(HFALL0).3f, %(HFALL1).3f, sw);
float brk = smoothstep(%(BRK0).3f, %(BRK1).3f, sw);
float brkFoam = smoothstep(%(BRK0).3f-0.05, %(BRK0).3f+0.06, sw);
float H = Hmax*(%(H_START).3f + %(1-H_START).3f*shoal)*(1.0 - %(BREAK_DROP).3f*hfall);
float E = %(EMAX).1f*smoothstep(%(E0).3f, %(E1).3f, sw)*(1.0 - %(E_COLLAPSE).3f*brk);
E += %(E_THROW).1f*envx*pow(max(sin(3.14159265*brk),0.0), 1.2);
E *= 1.0 - %(E_COLLAPSE2).3f*smoothstep(%(EC2_0).3f, %(EC2_1).3f, sw);
float LF = %(LF0).1f + %(LF1).1f*smoothstep(0.45, 0.86, sw);
float dropfac = %(DROP_BASE).3f + %(DROP_AMP).3f*smoothstep(%(DROP0).3f, %(DROP1).3f, sw) + %(DROP_BRK).3f*brk;
float DROP = min(dropfac*(H + %(LIPTOP).1f), H + %(LIPTOP).1f - 4.0);
float lipZ = H + %(LIPTOP).1f - DROP;
float WFv = %(WF).1f + %(WF_BREAK).1f*pow(brk, 1.5);
float WBv = %(WB).1f - %(WB_BREAK).1f*brk;
float skirt = %(SKIRT).1f - %(SKIRT_RELIEF).1f*brk;
float ylocal; float z;
if (u < %(UBACK).3f) { float q = u/%(UBACK).3f; ylocal = -WBv*(1.0-q); z = H*pow(max(q,0.0), 1.5); }
else if (u < %(UTOP).3f) { float q = (u-%(UBACK).3f)/%(UTOP_UBACK).3f; ylocal = LF*q; z = H + %(LIPTOP).1f*q*q; }
else if (u < %(ULIP).3f) { float q = (u-%(UTOP).3f)/%(ULIP_UTOP).3f; ylocal = LF + E*pow(max(q,0.0), 1.25); z = H + %(LIPTOP).1f - DROP*pow(max(q,0.0), 3.0); }
else { float q = (u-%(ULIP).3f)/%(ONE_ULIP).3f; ylocal = (LF+E)*(1.0-q) + WFv*q; z = lipZ*pow(max(1.0-q,0.0), 1.12); }
float zrel = z - skirt;
""" % d) + extra_cm + extra_uv


def wpo_code():
    return shape_code() + """
float3 wpo;
wpo.x = 0.0;
wpo.y = (yc + ylocal) - WP.y;
wpo.z = (-10.0 + zrel) - WP.z;
return wpo;
"""


def main_code():
    """像素 Custom(float4)：rgb + alpha。输入 WP,T,U,C,CS,C2,N,NA。"""
    d = pdict()
    d.update(dict(UTOP_UBACK=UTOP - UBACK, ULIP_UTOP=ULIP - UTOP, ONE_ULIP=1.0 - ULIP,
                  FADE0=FADE0, FADE1=FADE1))
    code = shape_code()
    code += """
float xfade = saturate((%(XHALF).1f - abs(x))/%(XFADE).1f);
float topn = saturate(zrel / max(H + %(LIPTOP).1f, 1.0));
float3 body = lerp(float3(%(BD0).3f, %(BD1).3f, %(BD2).3f), float3(%(BT0).3f, %(BT1).3f, %(BT2).3f), saturate(topn*1.15));
// v4：卷唇的「钩」——亮青只留唇顶；唇尖/浪面上部压暗成「唇下的暗腔」，才读得出卷
float lipGlow = smoothstep(%(UTOP).3f-0.03, %(UTOP).3f+0.02, u)*(1.0 - smoothstep(%(ULIP).3f-0.11, %(ULIP).3f-0.04, u));
body = lerp(body, float3(%(LC0).3f, %(LC1).3f, %(LC2).3f), lipGlow*0.80);
float under = smoothstep(%(ULIP).3f-0.08, %(ULIP).3f-0.01, u)*(1.0 - smoothstep(%(ULIP).3f+0.10, %(ULIP).3f+0.26, u));
body *= 1.0 - 0.46*under;
float gloss = smoothstep(%(ULIP).3f+0.10, %(ULIP).3f+0.18, u)*(1.0 - smoothstep(%(ULIP).3f+0.28, %(ULIP).3f+0.44, u));
body += float3(0.10, 0.15, 0.15)*gloss*(0.45 + 0.55*CS.r);
body *= 0.86 + 0.28*C.b;
body *= saturate(0.60 + 0.55*topn);
body *= 0.80 + 0.38*N.g;

float na = saturate(NA);
float crestFoam = smoothstep(%(CREST_S0).3f, %(CREST_S1).3f, sw);
float lipM = smoothstep(%(UBACK).3f-0.02, %(UBACK).3f+0.06, u)*(1.0 - smoothstep(%(ULIP).3f+0.02, %(ULIP).3f+0.18, u));
float faceM = smoothstep(%(ULIP).3f-0.03, %(ULIP).3f+0.08, u)*(1.0 - smoothstep(0.90, 1.0, u));
float covLip = lipM*(0.38 + 0.62*crestFoam)*(0.52 + 0.72*na);
float covFace = brkFoam*faceM*(0.62 + 0.55*na);
float cov = max(covLip, covFace);
cov = max(cov, brkFoam*lipM*(0.75 + 0.35*na));
// v4：唇下「洒下的白水」——细长白舌沿浪面挂下来（N.g 沿 x 的 100cm 噪声 → 竖向条纹）
float spill = smoothstep(%(ULIP).3f+0.01, %(ULIP).3f+0.07, u)*(1.0 - smoothstep(%(ULIP).3f+0.20, %(ULIP).3f+0.38, u));
float covSpill = crestFoam*spill*(0.20 + 0.55*N.g)*(0.55 + 0.45*na);
cov = max(cov, covSpill);
cov = saturate(cov);
float thr = 1.0 - cov*0.97;
float clump = saturate((C.r - thr)/0.16);
clump = clump*clump*(3.0-2.0*clump);
float holes = saturate(0.25 + 1.5*C2.g);
float foam = clump*(0.50 + 0.50*holes);
float bub = saturate(C.b + 0.55*C2.b);
foam = saturate(foam + bub*(0.20 + 0.80*cov)*0.85*saturate(cov*4.0));
foam *= %(FOAM_OP).3f;

float dh = CS.r - C.r;
float sh = saturate(0.5 + dh*2.6);
float glint = saturate(dh*3.4);
float shade = 0.82 + 0.36*sh + 0.20*glint;
shade *= 0.88 + 0.16*holes;
float3 foamCol = float3(%(FC0).3f, %(FC1).3f, %(FC2).3f)*shade;

float fadeEnd = 1.0 - smoothstep(%(FADE0).3f, %(FADE1).3f, sw);
float wrapFade = smoothstep(0.0, 0.03, sw);
float bodyA = %(OPACITY).3f;
bodyA *= saturate((zrel + skirt - 5.0)/24.0);
bodyA *= smoothstep(0.0, 0.07, u);
bodyA *= fadeEnd * wrapFade;
float foamA = foam*fadeEnd*wrapFade;
""" % d
    # ---- 调试分支 ----
    if DBG == "1":
        code += """
return float4(saturate(u), saturate(u), saturate(u), 1.0);
"""
    elif DBG == "2":
        code += """
return float4(saturate(sw), saturate(sw), saturate(sw), 1.0);
"""
    elif DBG == "3":
        code += """
float g = saturate((zrel + 32.0)/160.0);
return float4(g, g, g, 1.0);
"""
    elif DBG == "5":
        code += """
return float4(0.0, 0.0, 0.0, 0.0);
"""
    elif DBG == "8":
        code += """
return float4(0.45, 0.45, 0.50, 1.0);
"""
    elif DBG == "7":
        code += """
float g = saturate(H/120.0);
return float4(g, g, g, 1.0);
"""
    else:
        if DBG == "4":
            code += "foam = 0.0; foamA = 0.0;\n"
        elif DBG == "6":
            code += "bodyA = 0.0;\n"
        code += """
float a = 1.0 - (1.0 - bodyA)*(1.0 - foamA);
float3 col = (body*bodyA*(1.0-foamA) + foamCol*foamA)/max(a, 0.001);
a *= xfade;
return float4(col, saturate(a));
"""
    return code


# ============================== UE 侧 ==============================
def import_mesh():
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", OBJ)
    task.set_editor_property("destination_path", MESHDIR)
    task.set_editor_property("destination_name", MESHNAME)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    log("imported: {}".format(list(task.get_editor_property("imported_object_paths"))))
    mesh = unreal.load_asset(MESH)
    if mesh is None:
        raise RuntimeError("mesh 导入失败 " + MESH)
    try:
        bb = mesh.get_bounds()
        log("mesh {} bounds origin={} extent={}".format(mesh.get_name(), bb.origin, bb.box_extent))
    except Exception as ex:
        log("mesh bounds fail: {}".format(ex))
    return mesh


def make_material(tex_clump, tex_noise):
    if unreal.EditorAssetLibrary.does_asset_exist(MAT):
        mat = unreal.load_asset(MAT)
    else:
        at = unreal.AssetToolsHelpers.get_asset_tools()
        mat = at.create_asset("M_BreakerWall", MATDIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError("M_BreakerWall 创建失败")
    try:
        mat.modify()
    except Exception:
        pass
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)

    counter = [0]

    def new(cls, **props):
        e = MEL.create_material_expression(mat, cls, -3600 + (counter[0] % 14) * 270, (counter[0] // 14) * 190)
        counter[0] += 1
        if e is None:
            raise RuntimeError("create_material_expression 失败: {}".format(cls))
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def C(v):
        return new(unreal.MaterialExpressionConstant, r=float(v))

    def parts(v):
        return v if isinstance(v, tuple) else (v, "")

    def link(src, dst, out="", pin=None):
        names = [pin] if pin is not None else None
        if names is None:
            names = []
            for n in MEL.get_material_expression_input_names(dst):
                s = str(n)
                names += ["", "None"] if s == "None" else [s]
        for p in names:
            try:
                if MEL.connect_material_expressions(src, out, dst, p):
                    return p
            except Exception:
                pass
        raise RuntimeError("连线失败 {} -> {} ({})".format(src.get_name(), dst.get_class().get_name(), pin))

    def BIN(cls, a, b, pin_a="A", pin_b="B"):
        if isinstance(a, (int, float)):
            a = C(a)
        if isinstance(b, (int, float)):
            b = C(b)
        e = new(cls)
        na, oa = parts(a)
        nb, ob = parts(b)
        link(na, e, oa, pin_a)
        link(nb, e, ob, pin_b)
        return e

    def MUL(a, b):
        return BIN(unreal.MaterialExpressionMultiply, a, b)

    def ADD(a, b):
        return BIN(unreal.MaterialExpressionAdd, a, b)

    def sample(tex, uv):
        ts = new(unreal.MaterialExpressionTextureSample, texture=tex)
        link(uv, ts, "", "UVs")
        return ts

    def append2(a, b):
        return BIN(unreal.MaterialExpressionAppendVector, a, b)

    wp = new(unreal.MaterialExpressionWorldPosition)
    # 时间：Time + Time Offset 参数；调试可 FREEZE 成常量
    if FREEZE != "":
        tm = C(float(FREEZE))
        log("FREEZE time = {}".format(FREEZE))
    else:
        tm0 = new(unreal.MaterialExpressionTime)
        toff = new(unreal.MaterialExpressionScalarParameter, parameter_name="Time Offset", default_value=0.0)
        tm = ADD(tm0, toff)

    # ---- u = UV.y（截面参数，写在网格 UV 里）；x = WP.x ----
    tc = new(unreal.MaterialExpressionTextureCoordinate)
    um = new(unreal.MaterialExpressionComponentMask, r=False, g=True, b=False, a=False)
    link(tc, um)
    u_sc = um
    xm = new(unreal.MaterialExpressionComponentMask, r=True, g=False, b=False, a=False)
    link(wp, xm)

    # ---- T_FoamClump 三采样（u 方向 = 截面参数 × USPAN） ----
    u1 = ADD(MUL(xm, 1.0 / TILE1), MUL(tm, DRIFT_U1))
    v1 = ADD(ADD(MUL(u_sc, USPAN1), MUL(tm, DRIFT_V1)), VOFF1)
    uv1 = append2(u1, v1)
    uv1s = append2(u1, ADD(v1, SHIFT_V))
    u2 = ADD(MUL(xm, 1.0 / TILE2), MUL(tm, DRIFT_U2))
    v2 = ADD(ADD(MUL(u_sc, USPAN2), MUL(tm, DRIFT_V2)), VOFF2)
    uv2 = append2(u2, v2)

    ts = sample(tex_clump, uv1)
    tsS = sample(tex_clump, uv1s)
    ts2 = sample(tex_clump, uv2)

    # ---- T_ShoreNoise（沿 x 的疏密 A / 舌瓣 R …）→ NA 疏密 ----
    uN = ADD(MUL(xm, 1.0 / NOISE_SPAN), MUL(tm, NOISE_DRIFT))
    uvN = append2(uN, 0.31)
    tsN = sample(tex_noise, uvN)

    # ---- Custom WPO ----
    cw = new(unreal.MaterialExpressionCustom)
    cw.set_editor_property("code", wpo_code())
    cw.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cw.set_editor_property("description", "Breaker ribbon WPO")
    ins = []
    for nm in ("WP", "T", "U"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cw.set_editor_property("inputs", ins)
    if not MEL.connect_material_expressions(wp, "", cw, "WP"):
        raise RuntimeError("WP -> WPO custom 失败")
    if not MEL.connect_material_expressions(tm, "", cw, "T"):
        raise RuntimeError("T -> WPO custom 失败")
    if not MEL.connect_material_expressions(u_sc, "", cw, "U"):
        raise RuntimeError("U -> WPO custom 失败")

    # ---- Custom 主着色 ----
    cm = new(unreal.MaterialExpressionCustom)
    cm.set_editor_property("code", main_code())
    cm.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cm.set_editor_property("description", "Breaker wall body + foam")
    ins = []
    for nm in ("WP", "T", "U", "C", "CS", "C2", "N", "NA"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cm.set_editor_property("inputs", ins)
    conns = (("WP", wp, ""), ("T", tm, ""), ("U", u_sc, ""),
             ("C", ts, ""), ("CS", tsS, ""), ("C2", ts2, ""), ("N", tsN, ""), ("NA", tsN, "A"))
    for nm, src, out in conns:
        try:
            ok = MEL.connect_material_expressions(src, out, cm, nm)
        except Exception as ex:
            ok = False
            log("connect {} ex: {}".format(nm, ex))
        if not ok:
            raise RuntimeError("main custom input {} 连线失败".format(nm))

    rgb = new(unreal.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False)
    link(cm, rgb)
    alpha = new(unreal.MaterialExpressionComponentMask, r=False, g=False, b=False, a=True)
    link(cm, alpha)
    ok_w = unreal.DreamMaterialTools.connect_world_position_offset(mat, cw, 0)
    ok_e = MEL.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ok_o = MEL.connect_material_property(alpha, "", unreal.MaterialProperty.MP_OPACITY)
    log("connect wpo={} emissive={} opacity={} nodes={} debug={!r} freeze={!r}".format(
        ok_w, ok_e, ok_o, counter[0], DBG, FREEZE))
    if not (ok_w and ok_e and ok_o):
        raise RuntimeError("材质属性连接失败")
    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    log("M_BreakerWall 重建完成")
    return mat


def place_actor(mesh, mat):
    acting = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    gone = 0
    for a in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        if a.get_actor_label() == ACTOR:
            a.destroy_actor()
            gone += 1
    log("removed old {} actors: {}".format(ACTOR, gone))
    try:
        smse = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        smse.set_material(mesh, 0, mat)
        log("StaticMeshEditorSubsystem.set_material ok")
    except Exception as ex:
        log("set_material via subsystem fail: {}".format(ex))
    unreal.EditorAssetLibrary.save_loaded_asset(mesh, only_if_is_dirty=False)

    a = acting.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0),
                                      unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label(ACTOR)
    smc = a.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    smc.set_static_mesh(mesh)
    smc.set_material(0, mat)
    for k, v in (("cast_shadow", False), ("bounds_scale", 2.0)):
        try:
            smc.set_editor_property(k, v)
        except Exception as ex:
            log("set {} fail: {}".format(k, ex))
    try:
        smc.set_editor_property("translucency_sort_priority", 5)
    except Exception as ex:
        log("sort priority fail: {}".format(ex))
    loc = a.get_actor_location()
    log("{} at ({:.0f},{:.0f},{:.0f}) mesh={} mat={}".format(
        ACTOR, loc.x, loc.y, loc.z, smc.static_mesh.get_name() if smc.static_mesh else None, smc.get_material(0)))
    return a


try:
    unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    tex_clump = unreal.load_asset(CLUMP_TEX)
    tex_noise = unreal.load_asset(NOISE_TEX)
    if tex_clump is None or tex_noise is None:
        raise RuntimeError("贴图缺失: clump={} noise={}".format(tex_clump, tex_noise))
    mesh = import_mesh()
    mat = make_material(tex_clump, tex_noise)
    place_actor(mesh, mat)
    log("save_current_level -> {}".format(unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()))
except Exception:
    log(traceback.format_exc())

try:
    open(DONE, "w").write("ok")
except Exception:
    pass
log("完成")

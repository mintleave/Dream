// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "DreamLandscapeBuilder.generated.h"

class ALandscape;
class UMaterialInterface;

/**
 * 用一条一维剖面（沿世界 Y 方向）生成一块 Landscape 的工具。
 *
 * 为什么需要它：Water 插件的 WaterInfoTexture 只从 ALandscapeProxy 的 ULandscapeComponent 取地形高度，
 * 没有 Landscape 时深度/浅水过渡全是 fallback，插件水面会出「冰凌」伪影（见 docs/10-Water插件.md 第 7 节）。
 * 而 UE 编辑器里「New Landscape」是 EdMode 的纯 UI 流程，Python 没有创建 Landscape 的 API，
 * 所以把这一步做成 BlueprintCallable，由 scripts/ue/water44_landscape.py 调用。
 */
UCLASS()
class DREAMBEACH_API UDreamLandscapeBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * 创建一块 Landscape：高度由 YProfileZ 给出（每个 Y 顶点一个世界高度，单位 cm）。
	 *
	 * 默认 X 方向等高（笔直岸线）。给出 ShoreBend* 参数后，岸线会随世界 X 弯曲：
	 *   有效 Y = 世界 Y - (A1*sin(2π*X/L1 + P1) + A2*sin(2π*X/L2 + P2))
	 * 即水线（z=-10 的等高线）偏移 y = bend(x)，形成自然的弧形海岸。
	 * **材质里若要做跟随岸线的白沫带，必须用同一组 A1/L1/P1/A2/L2/P2**（见 scripts/ue/water50_shorefoam.py）。
	 *
	 * @param YProfileZ            从 Y 最小端到 Y 最大端，每个顶点的世界高度（cm，绝对世界 Z，不是相对值）。
	 *                             长度必须 = ComponentsY * QuadsPerComponent + 1。
	 * @param WorldCenter          地形在世界里的中心（cm）。X/Y 是中心；Z 是「高度 0」对应的世界 Z。
	 * @param ComponentsX/Y        组件数量（每组件 QuadsPerComponent 个 quad）。
	 * @param QuadsPerComponent    每组件 quad 数（= SectionsPerComponent * QuadsPerSection，常用 63）。
	 * @param SectionsPerComponent 每组件 section 数（常用 1；QuadsPerComponent 必须能被它整除）。
	 * @param XYScale              水平比例（cm / 顶点，常用 100 = 1m 一个顶点）。
	 * @param ZScale               垂直比例（常用 100；可表示 ±256m）。
	 * @param Material             地形材质（可为空）。
	 * @param ShoreBendAmplitudeCm       第一项岸线弯曲振幅（cm，0 = 笔直）；建议 100~250。
	 * @param ShoreBendWavelengthCm      第一项岸线弯曲波长（cm）；建议 5000~9000。
	 * @param ShoreBendPhaseRad          第一项相位（弧度）。
	 * @param ShoreBendAmplitude2Cm      第二项岸线弯曲振幅（cm，给岸线加一点不规则度）；建议 40~100。
	 * @param ShoreBendWavelength2Cm     第二项波长（cm）；建议 2000~3500。
	 * @param ShoreBendPhase2Rad         第二项相位（弧度）。
	 * @return 新建的 ALandscape；参数非法或失败返回 nullptr。
	 */
	UFUNCTION(BlueprintCallable, Category = "Dream|Landscape", meta = (WorldContext = "WorldContextObject"))
	static ALandscape* CreateLandscapeFromYProfile(
		UObject* WorldContextObject,
		const TArray<float>& YProfileZ,
		FVector WorldCenter,
		int32 ComponentsX,
		int32 ComponentsY,
		int32 QuadsPerComponent,
		int32 SectionsPerComponent,
		float XYScale,
		float ZScale,
		UMaterialInterface* Material,
		float ShoreBendAmplitudeCm = 0.f,
		float ShoreBendWavelengthCm = 7000.f,
		float ShoreBendPhaseRad = 0.f,
		float ShoreBendAmplitude2Cm = 0.f,
		float ShoreBendWavelength2Cm = 2300.f,
		float ShoreBendPhase2Rad = 0.f);
};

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
	 * 创建一块 Landscape：X 方向等高，高度由 YProfileZ 给出（每个 Y 顶点一个世界高度，单位 cm）。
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
		UMaterialInterface* Material);
};

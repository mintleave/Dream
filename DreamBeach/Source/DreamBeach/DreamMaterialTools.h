// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "DreamMaterialTools.generated.h"

class UMaterial;
class UMaterialExpression;

/**
 * 给编辑器 Python 补的小工具：把表达式接到材质的 World Position Offset。
 *
 * 为什么需要：`EMaterialProperty::MP_WorldPositionOffset` 在引擎里是 `UMETA(Hidden)`，
 * Python 的 `unreal.MaterialProperty` 枚举里没有这个成员（只有可见的那些），
 * `MaterialEditingLibrary.connect_material_property` 只能收枚举 → 从 Python 接不上 WPO。
 * C++ 里直接调 `UMaterial::GetExpressionInputForProperty(MP_WorldPositionOffset)` 即可。
 * （第八轮浪尖白沫覆盖层 M_CrestFoam 用；见 scripts/ue/water52_crestfoam.py / docs/10 §13）
 */
UCLASS()
class DREAMBEACH_API UDreamMaterialTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** 把 Expression 接到 Material 的 World Position Offset（默认输出 0）。返回是否成功。 */
	UFUNCTION(BlueprintCallable, Category = "Dream|Material")
	static bool ConnectWorldPositionOffset(UMaterial* Material, UMaterialExpression* Expression, int32 OutputIndex = 0);
};

// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "DreamBeachHUD.generated.h"

/**
 * 极简 HUD：只负责在屏幕下方画一行「[E] 躺下」。
 * 用 C++ 画而不是 UMG，是为了不引入任何 UI 资产——改字改色都在这一个函数里。
 */
UCLASS()
class ADreamBeachHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

	/** 提示文字的垂直位置（占屏高比例） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|HUD")
	float PromptYRatio = 0.74f;

	/** 提示文字缩放 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|HUD")
	float PromptScale = 1.5f;
};

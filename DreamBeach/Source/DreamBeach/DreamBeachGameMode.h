// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "DreamBeachGameMode.generated.h"

UCLASS(minimalapi)
class ADreamBeachGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ADreamBeachGameMode();

	virtual void BeginPlay() override;
	// R35：-DreamFpsLog 时按 60 帧窗口打 [DreamFps] 日志（avg fps / 最慢帧 / overall avg）
	virtual void Tick(float DeltaSeconds) override;

private:
	bool bFpsLogInit = false;
	bool bFpsLog = false;
	int32 FpsFrames = 0;
	double FpsAcc = 0.0;
	double FpsMaxDt = 0.0;
	int32 FpsTotalFrames = 0;
	double FpsTotalTime = 0.0;
};

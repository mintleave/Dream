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
	// R47：游戏内 1/2/3/4 切换四套 look（day / golden / night / dusk）；-DreamLook=golden 可在启动时直接切
	void ApplyLook(int32 LookIndex);
	int32 GetCurrentLook() const { return CurrentLookIndex; }
	double GetLookHintTime() const { return LookHintTime; }

private:
	bool bFpsLogInit = false;
	bool bFpsLog = false;
	int32 FpsFrames = 0;
	double FpsAcc = 0.0;
	double FpsMaxDt = 0.0;
	int32 FpsTotalFrames = 0;
	double FpsTotalTime = 0.0;
	int32 CurrentLookIndex = 0;
	double LookHintTime = -100.0;
};

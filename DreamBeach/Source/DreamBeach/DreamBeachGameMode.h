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
};

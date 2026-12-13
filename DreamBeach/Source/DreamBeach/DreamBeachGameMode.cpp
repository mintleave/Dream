// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachGameMode.h"
#include "DreamBeachCharacter.h"
#include "DreamBeachHUD.h"
#include "UObject/ConstructorHelpers.h"

ADreamBeachGameMode::ADreamBeachGameMode()
{
	// set default pawn class to our Blueprinted character
	static ConstructorHelpers::FClassFinder<APawn> PlayerPawnBPClass(TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"));
	if (PlayerPawnBPClass.Class != NULL)
	{
		DefaultPawnClass = PlayerPawnBPClass.Class;
	}

	// 交互提示用 C++ HUD 画，不依赖任何 UMG 资产
	HUDClass = ADreamBeachHUD::StaticClass();
}

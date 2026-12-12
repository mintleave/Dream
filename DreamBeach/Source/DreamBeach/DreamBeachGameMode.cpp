// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachGameMode.h"
#include "DreamBeachCharacter.h"
#include "UObject/ConstructorHelpers.h"

ADreamBeachGameMode::ADreamBeachGameMode()
{
	// set default pawn class to our Blueprinted character
	static ConstructorHelpers::FClassFinder<APawn> PlayerPawnBPClass(TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"));
	if (PlayerPawnBPClass.Class != NULL)
	{
		DefaultPawnClass = PlayerPawnBPClass.Class;
	}
}

// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachHUD.h"

#include "DreamBeachCharacter.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"

void ADreamBeachHUD::DrawHUD()
{
	Super::DrawHUD();

	if (!Canvas)
	{
		return;
	}

	const ADreamBeachCharacter* Char = Cast<ADreamBeachCharacter>(GetOwningPawn());
	if (!Char)
	{
		return;
	}

	const FText Prompt = Char->GetInteractPrompt();
	if (Prompt.IsEmpty())
	{
		return;
	}

	const FString Line = FString::Printf(TEXT("[ E ]  %s"), *Prompt.ToString());
	UFont* Font = GEngine ? GEngine->GetLargeFont() : nullptr;

	float XL = 0.0f;
	float YL = 0.0f;
	GetTextSize(Line, XL, YL, Font, PromptScale);

	const float X = (Canvas->SizeX - XL) * 0.5f;
	const float Y = Canvas->SizeY * PromptYRatio;

	// 一点投影，保证在亮沙滩上也看得清
	DrawText(Line, FLinearColor(0.02f, 0.05f, 0.10f, 0.55f), X + 2.0f, Y + 2.0f, Font, PromptScale, false);
	DrawText(Line, FLinearColor(1.0f, 1.0f, 1.0f, 0.98f), X, Y, Font, PromptScale, false);
}

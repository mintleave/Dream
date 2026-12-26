// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachHUD.h"

#include "DreamBeachCharacter.h"
#include "DreamBeachGameMode.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"

void ADreamBeachHUD::DrawHUD()
{
	Super::DrawHUD();

	if (!Canvas)
	{
		return;
	}

	// R47：切 look 后左上角短暂提示（3.5 秒）："风格 [1-4]: day / golden / night / dusk"
	if (UWorld* World = GetWorld())
	{
		if (const ADreamBeachGameMode* GM = World->GetAuthGameMode<ADreamBeachGameMode>())
		{
			if (World->GetTimeSeconds() - GM->GetLookHintTime() < 3.5)
			{
				static const TCHAR* LookNames[4] = { TEXT("day 蓝天"), TEXT("golden 金色黄昏"), TEXT("night 夜·彗星"), TEXT("dusk 暮色") };
				const int32 Idx = FMath::Clamp(GM->GetCurrentLook(), 0, 3);
				const FString Txt = FString::Printf(TEXT("风格 [1-4]: %s"), LookNames[Idx]);
				UFont* HintFont = GEngine ? GEngine->GetLargeFont() : nullptr;
				DrawText(Txt, FLinearColor(0.02f, 0.05f, 0.10f, 0.55f), 22.0f, 20.0f, HintFont, 1.0f, false);
				DrawText(Txt, FLinearColor(1.0f, 1.0f, 1.0f, 0.98f), 20.0f, 18.0f, HintFont, 1.0f, false);
			}
		}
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

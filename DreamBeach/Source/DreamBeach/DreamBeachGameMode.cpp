// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachGameMode.h"
#include "DreamBeachCharacter.h"
#include "DreamBeachHUD.h"
#include "UObject/ConstructorHelpers.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "UnrealClient.h"

namespace
{
	// 开发用：命令行 `-DreamView=x,y,z,pitch,yaw[,fov]` 固定机位；
	// `-DreamShot=<延迟秒:文件名>` 在延迟后截一张 Play 画面并退出。
	// 用于自动对比画面（避免鼠标转动镜头导致每次构图不同）。
	void ApplyDreamDebugView(ADreamBeachGameMode* GameMode)
	{
		if (!GameMode || !GameMode->GetWorld())
		{
			return;
		}

		// 注意：FParse::Value 默认遇到逗号会截断，这里直接手写截取到空格
		FString ViewSpec;
		{
			const TCHAR* Cmd = FCommandLine::Get();
			const FString Key = TEXT("-DreamView=");
			if (const TCHAR* Found = FCString::Strstr(Cmd, *Key))
			{
				const TCHAR* Start = Found + Key.Len();
				const TCHAR* End = Start;
				while (*End && !FChar::IsWhitespace(*End))
				{
					++End;
				}
				ViewSpec = FString(static_cast<int32>(End - Start), Start);
			}
		}
		if (!ViewSpec.IsEmpty())
		{
			TArray<FString> Parts;
			ViewSpec.ParseIntoArray(Parts, TEXT(","), false);
			APlayerController* PC = UGameplayStatics::GetPlayerController(GameMode, 0);
			if (Parts.Num() >= 5 && PC)
			{
				const FVector Loc(FCString::Atof(*Parts[0]), FCString::Atof(*Parts[1]), FCString::Atof(*Parts[2]));
				const FRotator Rot(FCString::Atof(*Parts[3]), FCString::Atof(*Parts[4]), 0.0f);
				const float Fov = Parts.Num() >= 6 ? FCString::Atof(*Parts[5]) : 90.0f;

				ACameraActor* Cam = GameMode->GetWorld()->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), Loc, Rot);
				if (Cam)
				{
					Cam->GetCameraComponent()->SetFieldOfView(Fov);
					PC->SetViewTarget(Cam);
					UE_LOG(LogTemp, Log, TEXT("[Dream] 固定机位 (%s)"), *ViewSpec);
				}
			}
		}

		FString ShotSpec;
		if (FParse::Value(FCommandLine::Get(), TEXT("DreamShot="), ShotSpec))
		{
			FString DelayStr, ShotName;
			if (ShotSpec.Split(TEXT(":"), &DelayStr, &ShotName))
			{
				const float Delay = FMath::Max(0.5f, FCString::Atof(*DelayStr));
				FTimerHandle ShotTimer;
				FTimerHandle QuitTimer;

				GameMode->GetWorldTimerManager().SetTimer(ShotTimer, FTimerDelegate::CreateWeakLambda(GameMode, [ShotName]()
				{
					const FString Dir = FPaths::ScreenShotDir();
					IFileManager::Get().MakeDirectory(*Dir, true);
					const FString File = FPaths::ConvertRelativePathToFull(Dir / (ShotName + TEXT(".png")));
					FScreenshotRequest::RequestScreenshot(File, false, false);
					UE_LOG(LogTemp, Log, TEXT("[Dream] 截图请求 -> %s"), *File);
				}), Delay, false);

				GameMode->GetWorldTimerManager().SetTimer(QuitTimer, FTimerDelegate::CreateWeakLambda(GameMode, []()
				{
					FPlatformMisc::RequestExit(false);
				}), Delay + 2.0f, false);
			}
		}
	}
}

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

void ADreamBeachGameMode::BeginPlay()
{
	Super::BeginPlay();

	// BeginPlay 时玩家控制器还没创建，等 pawn 就绪后再设置固定机位/截图
	FTimerHandle DebugViewTimer;
	GetWorldTimerManager().SetTimer(DebugViewTimer, FTimerDelegate::CreateWeakLambda(this, [this]()
	{
		ApplyDreamDebugView(this);
	}), 0.6f, false);
}

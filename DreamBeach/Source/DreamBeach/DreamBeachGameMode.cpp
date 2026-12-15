// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachGameMode.h"
#include "DreamBeachCharacter.h"
#include "DreamBeachHUD.h"
#include "UObject/ConstructorHelpers.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "ImageUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstance.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryWriter.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "WaterBodyComponent.h"
#include "WaterMeshComponent.h"
#include "WaterZoneActor.h"

namespace
{
	// 调试：把 Water 插件运行时的 WaterZone / WaterInfo 状态打日志，并把 WaterInfo RT 导成 PNG。
	// 用 `-DreamWaterDump` 打开（配合 `-DreamShot` 在截图前约 1 秒执行）。
	void DumpWaterDebug(ADreamBeachGameMode* GameMode)
	{
		UWorld* World = GameMode ? GameMode->GetWorld() : nullptr;
		if (!World)
		{
			return;
		}
		int32 ZoneCount = 0;
		for (TActorIterator<AWaterZone> It(World); It; ++It)
		{
			AWaterZone* Zone = *It;
			++ZoneCount;
			const FVector Center = Zone->GetDynamicWaterInfoCenter();
			const FVector Extent = Zone->GetDynamicWaterInfoExtent();
			const FVector2f H = Zone->GetWaterHeightExtents();
			UE_LOG(LogTemp, Log, TEXT("[DreamWater] Zone=%s idx=%d center=(%.0f,%.0f,%.0f) extent=(%.0f,%.0f,%.0f) groundZMin=%.1f height=(%.1f,%.1f) rt=%s"),
				*Zone->GetName(), Zone->GetWaterZoneIndex(), Center.X, Center.Y, Center.Z, Extent.X, Extent.Y, Extent.Z,
				Zone->GetGroundZMin(), H.X, H.Y, Zone->WaterInfoTexture ? *Zone->WaterInfoTexture->GetName() : TEXT("NULL"));

			if (UTextureRenderTarget2D* RT = Zone->WaterInfoTexture)
			{
				UE_LOG(LogTemp, Log, TEXT("[DreamWater] RT %dx%d format=%d"), RT->SizeX, RT->SizeY, static_cast<int32>(RT->RenderTargetFormat));
				const FString Dir = FPaths::ProjectSavedDir() / TEXT("WaterDump");
				IFileManager::Get().MakeDirectory(*Dir, true);
				TArray<uint8> Png;
				FMemoryWriter Writer(Png);
				if (FImageUtils::ExportRenderTarget2DAsPNG(RT, Writer))
				{
					const FString File = FPaths::ConvertRelativePathToFull(Dir / TEXT("waterinfo.png"));
					FFileHelper::SaveArrayToFile(Png, *File);
					UE_LOG(LogTemp, Log, TEXT("[DreamWater] dumped RT -> %s (%d bytes)"), *File, Png.Num());
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("[DreamWater] RT export failed"));
				}
			}

			if (const UWaterMeshComponent* WMC = Zone->GetWaterMeshComponent())
			{
				for (UMaterialInterface* Mat : WMC->GetUsedMaterialsSet())
				{
					FString ParentName = TEXT("-");
					if (const UMaterialInstance* MI = Cast<UMaterialInstance>(Mat))
					{
						if (MI->Parent)
						{
							ParentName = MI->Parent->GetName();
						}
					}
					UE_LOG(LogTemp, Log, TEXT("[DreamWater] WMC material=%s (%s) parent=%s"), *GetNameSafe(Mat),
						Mat ? *Mat->GetClass()->GetName() : TEXT("null"), *ParentName);
				}
			}

			Zone->ForEachWaterBodyComponent([](UWaterBodyComponent* Body)
			{
				UE_LOG(LogTemp, Log, TEXT("[DreamWater] Body=%s idx=%d hasWaves=%d maxWave=%.2f targetMaskDepth=%.1f zone=%s"),
					*Body->GetName(), Body->GetWaterBodyIndex(), Body->HasWaves() ? 1 : 0, Body->GetMaxWaveHeight(),
					Body->TargetWaveMaskDepth, Body->GetWaterZone() ? *Body->GetWaterZone()->GetName() : TEXT("NULL"));

				if (UMaterialInstanceDynamic* MID = Body->GetWaterMaterialInstance())
				{
					const FLinearColor Abs = MID->K2_GetVectorParameterValue(TEXT("Absorption"));
					const FLinearColor Scat = MID->K2_GetVectorParameterValue(TEXT("Scattering"));
					UE_LOG(LogTemp, Log, TEXT("[DreamWater] MID=%s parent=%s bodyIdx=%.0f zoneIdx=%.0f rough=%.3f spec=%.3f fixedDepth=%.0f abs=(%.1f,%.1f,%.1f,%.1f) scat=(%.2f,%.2f,%.2f,%.2f)"),
						*MID->GetName(), MID->Parent ? *MID->Parent->GetName() : TEXT("NULL"),
						MID->K2_GetScalarParameterValue(TEXT("WaterBodyIndex")),
						MID->K2_GetScalarParameterValue(TEXT("WaterZoneIndex")),
						MID->K2_GetScalarParameterValue(TEXT("Water Roughness")),
						MID->K2_GetScalarParameterValue(TEXT("Water Specular")),
						MID->K2_GetScalarParameterValue(TEXT("FixedWaterDepth")),
						Abs.R, Abs.G, Abs.B, Abs.A, Scat.R, Scat.G, Scat.B, Scat.A);
				}
				return true;
			});
		}
		if (ZoneCount == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[DreamWater] no AWaterZone found"));
		}
	}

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

				if (FParse::Param(FCommandLine::Get(), TEXT("DreamWaterDump")))
				{
					FTimerHandle DumpTimer;
					GameMode->GetWorldTimerManager().SetTimer(DumpTimer, FTimerDelegate::CreateWeakLambda(GameMode, [GameMode]()
					{
						DumpWaterDebug(GameMode);
					}), FMath::Max(0.5f, Delay - 1.2f), false);
				}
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

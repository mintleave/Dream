// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachGameMode.h"
#include "DreamBeachCharacter.h"
#include "DreamBeachHUD.h"
#include "UObject/ConstructorHelpers.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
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
#include "WaterBodyActor.h"
#include "WaterBodyComponent.h"
#include "WaterMeshComponent.h"
#include "WaterSplineComponent.h"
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

				// 数值采样：直接读 RT 的 RGBA（R,G=速度编码；B=归一化水面 Z；A=归一化地面 Z），
				// 反解成世界 Z，用来确认 WaterInfo 里到底写进了什么。
				TArray<FFloat16Color> Pixels;
				FTextureRenderTargetResource* RTRes = RT->GameThread_GetRenderTargetResource();
				if (RTRes && RTRes->ReadFloat16Pixels(Pixels) && Pixels.Num() == RT->SizeX * RT->SizeY)
				{
					const float GroundZMin = Zone->GetGroundZMin();
					const FVector InfoCenter = Zone->GetDynamicWaterInfoCenter();
					const FVector InfoExtent = Zone->GetDynamicWaterInfoExtent();
					auto Sample = [&](float X, float Y)
					{
						const int32 PX = FMath::Clamp(FMath::RoundToInt(((X - (InfoCenter.X - InfoExtent.X * 0.5f)) / InfoExtent.X) * RT->SizeX), 0, RT->SizeX - 1);
						const int32 PY = FMath::Clamp(FMath::RoundToInt(((Y - (InfoCenter.Y - InfoExtent.Y * 0.5f)) / InfoExtent.Y) * RT->SizeY), 0, RT->SizeY - 1);
						const FFloat16Color& P = Pixels[PY * RT->SizeX + PX];
						const float R = P.R;
						const float G = P.G;
						const float B = P.B;
						const float A = P.A;
						const float GroundZ = A * (H.Y - GroundZMin) + GroundZMin;
						const float WaterZ = (B > 0.f) ? (B * (H.Y - H.X) + H.X) : (GroundZ - 256.f);
						UE_LOG(LogTemp, Log, TEXT("[DreamWater] sample x=%.0f y=%.0f px=(%d,%d) rgba=(%.3f,%.3f,%.3f,%.3f) groundZ=%.1f waterZ=%.1f depth=%.1f"),
							X, Y, PX, PY, R, G, B, A, GroundZ, WaterZ, WaterZ - GroundZ);
					};
					for (float Y : { -90000.f, -60000.f, -30000.f, -10000.f, -5000.f, -1000.f, 0.f, 1000.f, 5000.f, 30000.f })
					{
						Sample(0.f, Y);
					}
					Sample(-50000.f, -5000.f);
					Sample(50000.f, -5000.f);
				}
				else
				{
					UE_LOG(LogTemp, Warning, TEXT("[DreamWater] ReadFloat16Pixels failed"));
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

				if (const UWaterSplineComponent* Spline = Body->GetWaterSpline())
				{
					FString SplineStr;
					const int32 NumPts = Spline->GetNumberOfSplinePoints();
					for (int32 i = 0; i < NumPts; ++i)
					{
						const FVector P = Spline->GetLocationAtSplinePoint(i, ESplineCoordinateSpace::World);
						SplineStr += FString::Printf(TEXT("(%.0f,%.0f,%.0f) "), P.X, P.Y, P.Z);
					}
					UE_LOG(LogTemp, Log, TEXT("[DreamWater] spline pts=%d: %s"), NumPts, *SplineStr);
				}
				// 信息网格组件在 Water 插件的 Private 头里，这里遍历 owner 上的 PrimitiveComponent 看名字/包围盒
				if (const AActor* Owner = Body->GetOwner())
				{
					for (UActorComponent* Comp : Owner->GetComponents())
					{
						if (const UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(Comp))
						{
							const FBox B = Prim->Bounds.GetBox();
							UE_LOG(LogTemp, Log, TEXT("[DreamWater] comp %s (%s) bounds=(%.0f,%.0f,%.0f)-(%.0f,%.0f,%.0f) visible=%d registered=%d"),
								*Prim->GetName(), *Prim->GetClass()->GetName(),
								B.Min.X, B.Min.Y, B.Min.Z, B.Max.X, B.Max.Y, B.Max.Z,
								Prim->IsVisible() ? 1 : 0, Prim->IsRegistered() ? 1 : 0);
						}
					}
				}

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

		// -DreamPlayerAt=x,y：把角色传送到指定坐标（用于拍和玩家视角类似的构图）
		{
			const TCHAR* Cmd = FCommandLine::Get();
			const FString Key = TEXT("-DreamPlayerAt=");
			if (const TCHAR* Found = FCString::Strstr(Cmd, *Key))
			{
				const TCHAR* Start = Found + Key.Len();
				const TCHAR* End = Start;
				while (*End && !FChar::IsWhitespace(*End))
				{
					++End;
				}
				TArray<FString> XY;
				FString(static_cast<int32>(End - Start), Start).ParseIntoArray(XY, TEXT(","), false);
				APlayerController* PC = UGameplayStatics::GetPlayerController(GameMode, 0);
				APawn* Pawn = PC ? PC->GetPawn() : nullptr;
				if (XY.Num() >= 2 && Pawn)
				{
					Pawn->SetActorLocation(FVector(FCString::Atof(*XY[0]), FCString::Atof(*XY[1]), 250.0f), false, nullptr, ETeleportType::TeleportPhysics);
					UE_LOG(LogTemp, Log, TEXT("[Dream] 角色传送到 (%s)"), *FString(static_cast<int32>(End - Start), Start));
				}
			}
		}

		// -DreamFollow=pitch,yaw：不设固定机位，改用游戏默认的第三人称跟随相机（验收用用户机位）。
		// 只设控制器朝向（SpringArm 会跟着转）；配合 -DreamPlayerAt 把角色放到指定位置。
		{
			const TCHAR* Cmd = FCommandLine::Get();
			const FString Key = TEXT("-DreamFollow=");
			if (const TCHAR* Found = FCString::Strstr(Cmd, *Key))
			{
				const TCHAR* Start = Found + Key.Len();
				const TCHAR* End = Start;
				while (*End && !FChar::IsWhitespace(*End))
				{
					++End;
				}
				TArray<FString> Parts;
				FString(static_cast<int32>(End - Start), Start).ParseIntoArray(Parts, TEXT(","), false);
				APlayerController* PC = UGameplayStatics::GetPlayerController(GameMode, 0);
				if (PC)
				{
					const float Pitch = Parts.Num() >= 1 ? FCString::Atof(*Parts[0]) : -15.0f;
					const float Yaw = Parts.Num() >= 2 ? FCString::Atof(*Parts[1]) : -90.0f;
					PC->SetControlRotation(FRotator(Pitch, Yaw, 0.0f));
					UE_LOG(LogTemp, Log, TEXT("[Dream] 默认跟随相机 pitch=%.1f yaw=%.1f"), Pitch, Yaw);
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

				GameMode->GetWorldTimerManager().SetTimer(ShotTimer, FTimerDelegate::CreateWeakLambda(GameMode, [ShotName, GameMode]()
				{
					const FString Dir = FPaths::ScreenShotDir();
					IFileManager::Get().MakeDirectory(*Dir, true);
					const FString File = FPaths::ConvertRelativePathToFull(Dir / (ShotName + TEXT(".png")));
					FScreenshotRequest::RequestScreenshot(File, false, false);
					// 第十轮：把截图时的世界时间写进日志 → 可与 M_BreakerWall 的 sw 相位/多相位拼图对齐
					UE_LOG(LogTemp, Log, TEXT("[Dream] 截图请求 -> %s (WorldTime=%.2f)"), *File, GameMode->GetWorld()->GetTimeSeconds());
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
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;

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

// R35：性能日志。加 -DreamFpsLog 才开（默认完全不变）；跳过开头 3 秒（加载/编译着色器），
// 之后每 60 帧打一行：[DreamFps] t=.. win=60 | avg=.. fps | slowest=.. fps (.. ms) | overall avg=.. fps
void ADreamBeachGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bFpsLogInit)
	{
		bFpsLogInit = true;
		bFpsLog = FParse::Param(FCommandLine::Get(), TEXT("DreamFpsLog"));
		if (bFpsLog)
		{
			UE_LOG(LogTemp, Log, TEXT("[DreamFps] enabled (warmup 3s, window 60 frames)"));
		}
	}
	if (!bFpsLog || !GetWorld())
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < 3.0)
	{
		return;
	}
	++FpsFrames;
	FpsAcc += DeltaSeconds;
	FpsMaxDt = FMath::Max(FpsMaxDt, static_cast<double>(DeltaSeconds));
	++FpsTotalFrames;
	FpsTotalTime += DeltaSeconds;
	if (FpsFrames >= 60)
	{
		UE_LOG(LogTemp, Log, TEXT("[DreamFps] t=%.1f win=60 | avg=%.1f fps | slowest=%.1f fps (%.1f ms) | overall avg=%.1f fps"),
			Now,
			static_cast<double>(FpsFrames) / FpsAcc,
			1.0 / FpsMaxDt,
			FpsMaxDt * 1000.0,
			static_cast<double>(FpsTotalFrames) / FpsTotalTime);
		FpsFrames = 0;
		FpsAcc = 0.0;
		FpsMaxDt = 0.0;
	}
}

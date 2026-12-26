// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachGameMode.h"
#include "DreamBeachCharacter.h"
#include "DreamBeachHUD.h"
#include "UObject/ConstructorHelpers.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMeshActor.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"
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

// ---------------------------------------------------------------------------
// R47：游戏内切换四套 look（不改资产，只改当前世界的材质引用 + 灯光/雾/PPV 数值）。
//   1 = day（默认，HDRI 蓝天 + 天空 grade/glow/rays/wind）  2 = golden（金色黄昏）
//   3 = night（星空 + 大彗星 + 流星群）                     4 = dusk（暮色 + 暖光晕/风线）
// 镜面层用 r18_mirror.py 的 R18_MATNAME 预生成的 4 份材质（M_ShallowMirror[_Golden/_Night/_Dusk]），
// 每个变体里烤了各自的天空 cube / GAIN / ALPHA / LIFT / MSAT / MGAM —— 运行时只换材质引用。
// 数值与 Look-Switch.ps1 的离线状态一致（R39 回归读回）；启动时可用 -DreamLook=<name> 测试。
// ---------------------------------------------------------------------------
namespace
{
	struct FLookDef
	{
		const TCHAR* Name;
		const TCHAR* SkyMat;
		const TCHAR* MirrorMat;
		float DomeYaw;
		float SunPitch;
		float SunYaw;
		float SunInt;
		float SunTemp;
		float SkyInt;
		float FogR;
		float FogG;
		float FogB;
		float FogDensity;
		float Exposure;
		float Ctr;
		float Ctg;
		float Ctb;
		float SatR;
		float SatG;
		float SatB;
		float GainR;
		float GainG;
		float GainB;
		float Bloom;
		float BloomThr;
		float Flare;
	};

	static const FLookDef GLookDefs[4] = {
		// name, sky mat, mirror mat, domeYaw, sunPitch, sunYaw, sunInt, sunTemp, skyInt, fogRGB, fogDensity, exposure,
		// contrast rgb, saturation rgb, gain rgb, bloom, bloomThr, flare
		{ TEXT("day"), TEXT("/Game/Materials/M_Sky_ShinkaiHDRI"), TEXT("/Game/Materials/M_ShallowMirror"),
			0.0f, -48.5f, 35.0f, 4.0f, 5600.0f, 1.0f, 0.50f, 0.66f, 0.88f, 0.0025f, -0.45f,
			1.24f, 1.22f, 1.20f, 1.60f, 1.46f, 1.52f, 1.03f, 1.00f, 1.03f, 1.5f, 0.5f, 1.2f },
		{ TEXT("golden"), TEXT("/Game/Materials/M_Sky_ShinkaiSunset"), TEXT("/Game/Materials/M_ShallowMirror_Golden"),
			0.0f, -14.0f, 39.0f, 10.0f, 3000.0f, 0.55f, 0.80f, 0.62f, 0.52f, 0.0030f, -0.35f,
			1.22f, 1.20f, 1.18f, 1.42f, 1.32f, 1.36f, 1.03f, 1.00f, 1.03f, 1.0f, 0.6f, 0.3f },
		{ TEXT("night"), TEXT("/Game/Materials/M_Sky_ShinkaiNight"), TEXT("/Game/Materials/M_ShallowMirror_Night"),
			-144.0f, -40.0f, 35.0f, 0.2f, 7200.0f, 0.45f, 0.03f, 0.05f, 0.11f, 0.0025f, -1.50f,
			1.10f, 1.10f, 1.10f, 1.28f, 1.28f, 1.28f, 1.00f, 1.00f, 1.00f, 1.5f, 0.5f, 0.4f },
		{ TEXT("dusk"), TEXT("/Game/Materials/M_Sky_ShinkaiDusk"), TEXT("/Game/Materials/M_ShallowMirror_Dusk"),
			-126.0f, -12.0f, -89.0f, 1.6f, 3600.0f, 0.80f, 0.46f, 0.40f, 0.56f, 0.0030f, -0.65f,
			1.18f, 1.18f, 1.18f, 1.44f, 1.44f, 1.44f, 1.00f, 1.00f, 1.00f, 1.4f, 0.5f, 0.8f },
	};

	int32 LookIndexFromName(const FString& In)
	{
		const FString Lower = In.ToLower();
		for (int32 i = 0; i < 4; ++i)
		{
			if (Lower == GLookDefs[i].Name)
			{
				return i;
			}
		}
		return -1;
	}
}

void ADreamBeachGameMode::ApplyLook(int32 LookIndex)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	LookIndex = FMath::Clamp(LookIndex, 0, 3);
	const FLookDef& Lk = GLookDefs[LookIndex];
	int32 Touched = 0;

	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		const FString Label = A->GetActorLabel();
		if (Label == TEXT("SkyDomeHDRI"))
		{
			if (UStaticMeshComponent* SMC = A->FindComponentByClass<UStaticMeshComponent>())
			{
				if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, Lk.SkyMat))
				{
					SMC->SetMaterial(0, M);
					++Touched;
				}
			}
			A->SetActorRotation(FRotator(0.0f, Lk.DomeYaw, 0.0f));
		}
		else if (Label == TEXT("MirrorSheet") || Label == TEXT("WetMirrorStrip"))
		{
			if (UStaticMeshComponent* SMC = A->FindComponentByClass<UStaticMeshComponent>())
			{
				if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, Lk.MirrorMat))
				{
					SMC->SetMaterial(0, M);
					++Touched;
				}
			}
		}
		else if (Label == TEXT("Sun"))
		{
			A->SetActorRotation(FRotator(Lk.SunPitch, Lk.SunYaw, 0.0f));
			if (UDirectionalLightComponent* C = A->FindComponentByClass<UDirectionalLightComponent>())
			{
				C->SetIntensity(Lk.SunInt);
				C->SetUseTemperature(true);
				C->SetTemperature(Lk.SunTemp);
				++Touched;
			}
		}
		else if (Label == TEXT("SkyLight"))
		{
			if (USkyLightComponent* C = A->FindComponentByClass<USkyLightComponent>())
			{
				C->SetIntensity(Lk.SkyInt);
				C->RecaptureSky();
				++Touched;
			}
		}
		else if (Label == TEXT("HeightFog"))
		{
			if (UExponentialHeightFogComponent* C = A->FindComponentByClass<UExponentialHeightFogComponent>())
			{
				C->SetFogDensity(Lk.FogDensity);
				C->SetFogInscatteringColor(FLinearColor(Lk.FogR, Lk.FogG, Lk.FogB, 1.0f));
				++Touched;
			}
		}
		else if (Label == TEXT("GlobalPPL"))
		{
			if (APostProcessVolume* P = Cast<APostProcessVolume>(A))
			{
				FPostProcessSettings& S = P->Settings;
				S.bOverride_AutoExposureBias = true;
				S.AutoExposureBias = Lk.Exposure;
				S.bOverride_ColorContrast = true;
				S.ColorContrast = FVector4(Lk.Ctr, Lk.Ctg, Lk.Ctb, 1.0);
				S.bOverride_ColorSaturation = true;
				S.ColorSaturation = FVector4(Lk.SatR, Lk.SatG, Lk.SatB, 1.0);
				S.bOverride_ColorGain = true;
				S.ColorGain = FVector4(Lk.GainR, Lk.GainG, Lk.GainB, 1.0);
				S.bOverride_BloomIntensity = true;
				S.BloomIntensity = Lk.Bloom;
				S.bOverride_BloomThreshold = true;
				S.BloomThreshold = Lk.BloomThr;
				S.bOverride_LensFlareIntensity = true;
				S.LensFlareIntensity = Lk.Flare;
				++Touched;
			}
		}
	}

	CurrentLookIndex = LookIndex;
	LookHintTime = World->GetTimeSeconds();
	UE_LOG(LogTemp, Log, TEXT("[DreamLook] applied %s (touched=%d)"), Lk.Name, Touched);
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
		// R47：启动时可直接切 look（-DreamLook=golden / night / dusk / day）；默认 day 不动
		FString LookSpec;
		if (FParse::Value(FCommandLine::Get(), TEXT("DreamLook="), LookSpec))
		{
			const int32 Idx = LookIndexFromName(LookSpec);
			if (Idx >= 0)
			{
				ApplyLook(Idx);
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[DreamLook] unknown look '%s'"), *LookSpec);
			}
		}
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
	// R47：游戏内按 1/2/3/4 切 look（day / golden / night / dusk）。不带按键时什么都不变。
	if (UWorld* W = GetWorld())
	{
		if (APlayerController* PC = W->GetFirstPlayerController())
		{
			if (PC->WasInputKeyJustPressed(EKeys::One)) { ApplyLook(0); }
			else if (PC->WasInputKeyJustPressed(EKeys::Two)) { ApplyLook(1); }
			else if (PC->WasInputKeyJustPressed(EKeys::Three)) { ApplyLook(2); }
			else if (PC->WasInputKeyJustPressed(EKeys::Four)) { ApplyLook(3); }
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

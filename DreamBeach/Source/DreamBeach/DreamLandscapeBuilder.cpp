// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamLandscapeBuilder.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Landscape.h"
#include "LandscapeComponent.h"
#include "LandscapeDataAccess.h"
#include "LandscapeInfo.h"
#include "LandscapeProxy.h"
#include "Materials/MaterialInterface.h"

DEFINE_LOG_CATEGORY_STATIC(LogDreamLandscape, Log, All);

ALandscape* UDreamLandscapeBuilder::CreateLandscapeFromYProfile(
	UObject* WorldContextObject,
	const TArray<float>& YProfileZ,
	FVector WorldCenter,
	int32 ComponentsX,
	int32 ComponentsY,
	int32 QuadsPerComponent,
	int32 SectionsPerComponent,
	float XYScale,
	float ZScale,
	UMaterialInterface* Material,
	float ShoreBendAmplitudeCm,
	float ShoreBendWavelengthCm,
	float ShoreBendPhaseRad,
	float ShoreBendAmplitude2Cm,
	float ShoreBendWavelength2Cm,
	float ShoreBendPhase2Rad)
{
	UWorld* World = (GEngine != nullptr)
		? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::LogAndReturnNull)
		: nullptr;
	if (World == nullptr)
	{
		UE_LOG(LogDreamLandscape, Error, TEXT("CreateLandscapeFromYProfile: 拿不到 World（WorldContextObject 无效）"));
		return nullptr;
	}
	if (ComponentsX <= 0 || ComponentsY <= 0 || QuadsPerComponent <= 0 || SectionsPerComponent <= 0
		|| (QuadsPerComponent % SectionsPerComponent) != 0 || XYScale <= 0.f || ZScale <= 0.f)
	{
		UE_LOG(LogDreamLandscape, Error, TEXT("CreateLandscapeFromYProfile: 参数非法 (ComponentsX=%d ComponentsY=%d QuadsPerComponent=%d SectionsPerComponent=%d XYScale=%.1f ZScale=%.1f)"),
			ComponentsX, ComponentsY, QuadsPerComponent, SectionsPerComponent, XYScale, ZScale);
		return nullptr;
	}

	const int32 QuadsPerSection = QuadsPerComponent / SectionsPerComponent;
	const int32 SizeX = ComponentsX * QuadsPerComponent + 1;
	const int32 SizeY = ComponentsY * QuadsPerComponent + 1;
	if (YProfileZ.Num() != SizeY)
	{
		UE_LOG(LogDreamLandscape, Error, TEXT("CreateLandscapeFromYProfile: YProfileZ 长度 %d != SizeY %d (= ComponentsY * QuadsPerComponent + 1)"), YProfileZ.Num(), SizeY);
		return nullptr;
	}

	const double SizeXCm = static_cast<double>(ComponentsX) * QuadsPerComponent * XYScale;
	const double SizeYCm = static_cast<double>(ComponentsY) * QuadsPerComponent * XYScale;
	const FVector ActorLocation(
		WorldCenter.X - SizeXCm * 0.5,
		WorldCenter.Y - SizeYCm * 0.5,
		WorldCenter.Z);

	// ---- 岸线弯曲：bend(worldX) = A1*sin(2πX/L1+P1) + A2*sin(2πX/L2+P2)，单位 cm。
	// 高度采样位置从 worldY 改成 worldY - bend(worldX)，于是水线（z=-10 的等高线）就是 y = bend(x)。
	// 振幅全为 0 时 bend 恒为 0 → 与旧版「X 方向等高」完全一致。
	const bool bBent = ShoreBendAmplitudeCm != 0.f || ShoreBendAmplitude2Cm != 0.f;
	const double InvL1 = (ShoreBendWavelengthCm > 0.f) ? (2.0 * UE_DOUBLE_PI / static_cast<double>(ShoreBendWavelengthCm)) : 0.0;
	const double InvL2 = (ShoreBendWavelength2Cm > 0.f) ? (2.0 * UE_DOUBLE_PI / static_cast<double>(ShoreBendWavelength2Cm)) : 0.0;
	if (bBent && (ShoreBendWavelengthCm <= 0.f || ShoreBendWavelength2Cm <= 0.f))
	{
		UE_LOG(LogDreamLandscape, Error, TEXT("CreateLandscapeFromYProfile: ShoreBend 波长必须 > 0 (L1=%.1f L2=%.1f)"), ShoreBendWavelengthCm, ShoreBendWavelength2Cm);
		return nullptr;
	}
	auto BendAt = [&](double WorldX) -> double
	{
		if (!bBent)
		{
			return 0.0;
		}
		return static_cast<double>(ShoreBendAmplitudeCm) * FMath::Sin(WorldX * InvL1 + static_cast<double>(ShoreBendPhaseRad))
			+ static_cast<double>(ShoreBendAmplitude2Cm) * FMath::Sin(WorldX * InvL2 + static_cast<double>(ShoreBendPhase2Rad));
	};
	// 在 YProfileZ 上按世界 Y 做线性插值（profile 每 XYScale cm 一个采样点）。
	auto ProfileAt = [&](double WorldY) -> double
	{
		const double F = (WorldY - ActorLocation.Y) / static_cast<double>(XYScale);
		if (F <= 0.0) { return static_cast<double>(YProfileZ[0]); }
		if (F >= static_cast<double>(SizeY - 1)) { return static_cast<double>(YProfileZ[SizeY - 1]); }
		const int32 I0 = static_cast<int32>(F);
		const double T = F - static_cast<double>(I0);
		return static_cast<double>(YProfileZ[I0]) * (1.0 - T) + static_cast<double>(YProfileZ[I0 + 1]) * T;
	};

	// 高度编码：localHeight = (H - 32768) / 128，世界高度 = WorldCenter.Z + localHeight * ZScale
	const double EncodeScale = 128.0 / static_cast<double>(ZScale);
	const double HeightLimit = 32768.0 * static_cast<double>(ZScale) / 128.0;
	TArray<uint16> HeightData;
	HeightData.SetNumUninitialized(static_cast<int32>(static_cast<int64>(SizeX) * SizeY));
	double MinZ = TNumericLimits<double>::Max();
	double MaxZ = -TNumericLimits<double>::Max();
	double MaxAbsBend = 0.0;
	for (int32 Y = 0; Y < SizeY; ++Y)
	{
		uint16* const Row = HeightData.GetData() + static_cast<int64>(Y) * SizeX;
		const double WorldY = ActorLocation.Y + static_cast<double>(Y) * XYScale;
		for (int32 X = 0; X < SizeX; ++X)
		{
			const double WorldX = ActorLocation.X + static_cast<double>(X) * XYScale;
			const double Bend = BendAt(WorldX);
			MaxAbsBend = FMath::Max(MaxAbsBend, FMath::Abs(Bend));
			const double Z = bBent ? ProfileAt(WorldY - Bend) : static_cast<double>(YProfileZ[Y]);
			MinZ = FMath::Min(MinZ, Z);
			MaxZ = FMath::Max(MaxZ, Z);
			Row[X] = static_cast<uint16>(FMath::Clamp<int32>(FMath::RoundToInt(32768.0 + Z * EncodeScale), 0, 65535));
		}
	}
	if (MinZ < -HeightLimit || MaxZ > HeightLimit)
	{
		UE_LOG(LogDreamLandscape, Warning, TEXT("CreateLandscapeFromYProfile: 高度 [%.1f, %.1f] 超出 ZScale=%.1f 可表示范围 ±%.1f，已钳制"), MinZ, MaxZ, ZScale, HeightLimit);
	}
	UE_LOG(LogDreamLandscape, Display,
		TEXT("CreateLandscapeFromYProfile: shore bend A1=%.0fcm L1=%.0fcm P1=%.2f A2=%.0fcm L2=%.0fcm P2=%.2f -> max |bend| = %.1f cm"),
		ShoreBendAmplitudeCm, ShoreBendWavelengthCm, ShoreBendPhaseRad, ShoreBendAmplitude2Cm, ShoreBendWavelength2Cm, ShoreBendPhase2Rad, MaxAbsBend);

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SpawnParams.ObjectFlags |= RF_Transactional;

	ALandscape* Landscape = World->SpawnActor<ALandscape>(ActorLocation, FRotator::ZeroRotator, SpawnParams);
	if (Landscape == nullptr)
	{
		UE_LOG(LogDreamLandscape, Error, TEXT("CreateLandscapeFromYProfile: SpawnActor<ALandscape> 失败"));
		return nullptr;
	}

	// R49 / UE5.9: bCanHaveLayersContent is deprecated (new landscapes default to no layers content)
	Landscape->LandscapeMaterial = Material;
	Landscape->SetActorRelativeScale3D(FVector(XYScale, XYScale, ZScale));
	const uint32 SizeXU = static_cast<uint32>(SizeX);
	const uint32 SizeYU = static_cast<uint32>(SizeY);
	Landscape->StaticLightingLOD = FMath::DivideAndRoundUp(FMath::CeilLogTwo((SizeXU * SizeYU) / (2048u * 2048u) + 1u), 2u);

	TMap<FGuid, TArray<uint16>> HeightDataPerLayers;
	HeightDataPerLayers.Add(FGuid(), MoveTemp(HeightData));
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> MaterialLayerDataPerLayers;
	MaterialLayerDataPerLayers.Add(FGuid(), TArray<FLandscapeImportLayerInfo>());

	// 与编辑器「New Landscape」走同一条导入路径（ALandscapeProxy::Import），它会建组件/Heightmap 纹理/LandscapeInfo。
	Landscape->Import(
		FGuid::NewGuid(),
		0, 0, SizeX - 1, SizeY - 1,
		SectionsPerComponent, QuadsPerSection,
		HeightDataPerLayers,
		TEXT(""),
		MaterialLayerDataPerLayers,
		ELandscapeImportAlphamapType::Additive,
		TArray<FLandscapeLayer>());  // R49 / UE5.9: Import() gained InImportLayers

	ULandscapeInfo* LandscapeInfo = Landscape->GetLandscapeInfo();
	if (LandscapeInfo != nullptr)
	{
		LandscapeInfo->UpdateLayerInfoMap(Landscape);
	}
	else
	{
		UE_LOG(LogDreamLandscape, Warning, TEXT("CreateLandscapeFromYProfile: Import 之后没有 LandscapeInfo"));
	}

#if WITH_EDITOR
	Landscape->SetActorLabel(TEXT("BeachLandscape"));
	Landscape->MarkPackageDirty();
#endif

	UE_LOG(LogDreamLandscape, Display,
		TEXT("Landscape created: %d x %d verts, %d x %d components, %d quads/comp (%d sections x %d quads), scale XY=%.0f Z=%.0f, loc=(%.0f, %.0f, %.0f), z=[%.0f, %.0f] cm, material=%s"),
		SizeX, SizeY, ComponentsX, ComponentsY, QuadsPerComponent, SectionsPerComponent, QuadsPerSection,
		XYScale, ZScale, ActorLocation.X, ActorLocation.Y, ActorLocation.Z, MinZ, MaxZ, *GetNameSafe(Material));

	return Landscape;
}

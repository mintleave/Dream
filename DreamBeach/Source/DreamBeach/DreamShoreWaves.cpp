// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamShoreWaves.h"
#include "Math/RandomStream.h"

UDreamShoreWaveGenerator::UDreamShoreWaveGenerator()
{
}

void UDreamShoreWaveGenerator::GenerateGerstnerWaves_Implementation(TArray<FGerstnerWave>& OutWaves) const
{
	ensure(OutWaves.Num() == 0);

	// 「比例配方」：所有波长 / 振幅 / 陡度都相对主涌浪（SwellWavelength / SwellAmplitude / SwellSteepness）派生。
	// 为什么这么配（第八轮尝试，数值可继续调）：
	//   0 主涌浪：朝岸的长波，提供「一排排」的主体节奏；
	//   3 长涌浪（1.35×）：和主涌浪拍频 → 振幅包络 100m 左右出现「一组大、一组小」的 set；
	//   1/2 次涌浪、短浪：斜 6°/9° → 波脊不是完美直线，有一点点交错；
	//   4/5 碎波：短而小，打散纯正弦的「塑料感」；
	// 陡度之和 = 0.32 * (1+0.62+0.45+0.60+0.30+0.20) ≈ 1.01，接近 1 的上限（>1 波峰会自交打结）。
	struct FSwellRecipe
	{
		float LengthRatio;
		float AmplitudeRatio;
		float SteepnessRatio;
		float AngleOffsetDeg;
	};
	static const FSwellRecipe Recipe[] = {
		{ 1.00f, 1.00f, 1.00f,  0.0f },   // 0 主涌浪
		{ 0.68f, 0.50f, 0.62f,  6.0f },   // 1 次涌浪（稍短，斜 6°）
		{ 0.42f, 0.26f, 0.45f, -9.0f },   // 2 短浪
		{ 1.35f, 0.60f, 0.60f, -3.0f },   // 3 长涌浪（拍频 → set）
		{ 0.26f, 0.12f, 0.30f, 14.0f },   // 4 碎波
		{ 0.18f, 0.06f, 0.20f, -16.0f },  // 5 碎波
	};

	const float BaseWavelength = FMath::Max(SwellWavelength, 100.f);
	const float BaseAmplitude = FMath::Max(SwellAmplitude, 0.01f);
	const float BaseSteepness = FMath::Clamp(SwellSteepness, 0.f, 1.f);

	auto AddWave = [&OutWaves](float WavelengthCm, float AmplitudeCm, float Steepness, float AngleDeg)
	{
		FGerstnerWave& Wave = OutWaves.AddDefaulted_GetRef();
		Wave.WaveLength = FMath::Max(WavelengthCm, 50.f);
		Wave.Amplitude = FMath::Max(AmplitudeCm, 0.01f);
		Wave.Steepness = FMath::Clamp(Steepness, 0.f, 1.f);
		const float Rad = FMath::DegreesToRadians(AngleDeg);
		Wave.Direction = FVector(FMath::Cos(Rad), FMath::Sin(Rad), 0.0f);
	};

	for (const FSwellRecipe& R : Recipe)
	{
		AddWave(BaseWavelength * R.LengthRatio,
			BaseAmplitude * R.AmplitudeRatio,
			BaseSteepness * R.SteepnessRatio,
			WindAngleDeg + R.AngleOffsetDeg * DirectionSpreadScale);
	}

	// 细碎波纹：振幅很小（几 cm），只负责让波面「不规整」。波长从长到短递减；方向在主方向 ±Spread 内随机。
	// 注意：FGerstnerWave::PhaseOffset 不会传给 GPU（只打包 Direction/WaveLength/Amplitude/Steepness），
	// 所以这里没有「相位」可调；不规则度只能靠波长/方向/振幅的差异来制造。
	if (RippleCount > 0)
	{
		FRandomStream Rng(Seed);
		for (int32 i = 0; i < RippleCount; ++i)
		{
			const float T = RippleCount > 1 ? (float)i / (float)(RippleCount - 1) : 0.f;
			const float Wavelength = FMath::Lerp(RippleMaxWavelength, RippleMinWavelength, T) * Rng.FRandRange(0.9f, 1.1f);
			const float Amplitude = RippleAmplitude * Rng.FRandRange(0.75f, 1.15f);
			const float Angle = WindAngleDeg + Rng.FRandRange(-RippleDirectionSpreadDeg, RippleDirectionSpreadDeg);
			AddWave(Wavelength, Amplitude, RippleSteepness, Angle);
		}
	}
}

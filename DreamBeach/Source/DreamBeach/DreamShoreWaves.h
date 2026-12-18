// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GerstnerWaterWaves.h"
#include "DreamShoreWaves.generated.h"

/**
 * 「朝岸涌浪」Gerstner 波生成器（第八轮：把海面从「平」换成有成组节奏的长涌浪）。
 *
 * 为什么自己写生成器：插件自带 UGerstnerWaterWaveGeneratorSimple 只能按「序号」线性插值振幅/陡度，
 * 没法表达「主涌浪 + 拍频长浪（一组一组的 set）+ 斜向短浪 + 细碎波纹」这种有主次的配方。
 * 这里用一份固定的「比例配方」（见 .cpp 的 Recipe），由几个宏观参数派生出一整组波。
 *
 * 两个插件事实（看源码得到，见 docs/10 §13）：
 *  1) FGerstnerWave 的 PhaseOffset 字段不会传给 GPU（WaterViewExtension.cpp 的 FGerstnerWaveData 只打包
 *     Direction / WaveLength / Amplitude / Steepness）→ 不要指望用相位来做「错峰」。
 *  2) 波浪在浅水里的衰减 = 1 - exp(-depth / (target_wave_mask_depth/2))（GerstnerWaveFunctions.ush
 *     ComputeWaveDepthAttenuationFactorNew）→ 想让浪推进浅水，就得调小 Ocean 组件的 target_wave_mask_depth。
 *
 * 这是 C++ 类，Python 里：unreal.new_object(unreal.DreamShoreWaveGenerator, outer=waves)，然后 set_editor_property。
 */
UCLASS(EditInlineNew, BlueprintType, NotBlueprintable)
class DREAMBEACH_API UDreamShoreWaveGenerator : public UGerstnerWaterWaveGeneratorBase
{
	GENERATED_BODY()

public:
	UDreamShoreWaveGenerator();

	virtual void GenerateGerstnerWaves_Implementation(TArray<FGerstnerWave>& OutWaves) const override;

	/** 主涌浪波长（cm）。其余 5 个「涌浪/短浪」按固定比例 0.68 / 0.42 / 1.35 / 0.26 / 0.18 派生 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Swell")
	float SwellWavelength = 2600.f;

	/** 主涌浪振幅（cm） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Swell")
	float SwellAmplitude = 40.f;

	/** 主涌浪陡度（0~1；越大浪峰越尖、水平位移越大）。整组陡度之和尽量 <= 1，否则波峰会自交打结 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Swell")
	float SwellSteepness = 0.32f;

	/** 主方向（度；90 = 朝 +Y = 朝岸） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Swell")
	float WindAngleDeg = 90.f;

	/** 方向扩散倍率：1 = 预设（±3°~±16°），0 = 全部平行（波脊笔直，会显假），2 = 更散 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Swell")
	float DirectionSpreadScale = 1.f;

	/** 细碎波纹数量（0 = 关；加一点不规则、打散「纯正弦」感） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Ripples")
	int32 RippleCount = 3;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Ripples")
	float RippleMinWavelength = 420.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Ripples")
	float RippleMaxWavelength = 950.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Ripples")
	float RippleAmplitude = 5.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Ripples")
	float RippleSteepness = 0.12f;

	/** 细碎波纹方向相对主方向的扩散角（度，±） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Ripples")
	float RippleDirectionSpreadDeg = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream Ripples")
	int32 Seed = 17;
};

// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DreamInteractableZone.generated.h"

class USphereComponent;

/**
 * 可交互区域：挂在场景里任何一个物体旁边，玩家走进半径就提示「按 E …」。
 *
 * 它自己不做任何行为，只提供两样东西：
 *   1) Prompt   —— 提示文案
 *   2) LieXxx   —— 交互时角色应该被摆成什么样
 *
 * 这样以后做「捡贝壳」「坐长椅」只要换文案和落点，不用改代码。
 */
UCLASS()
class ADreamInteractableZone : public AActor
{
	GENERATED_BODY()

public:
	ADreamInteractableZone();

	/** 屏幕提示文案，例如「躺下」 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Interact")
	FText Prompt;

	/** 触发半径（厘米） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Interact", meta = (ClampMin = "50.0"))
	float Radius;

	/** 交互后角色 Actor 应该被放到的世界坐标（Z 由落点决定，胶囊会悬空，无所谓） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Interact")
	FVector LieLocation;

	/** 交互后角色朝向（度）。身体会沿这个朝向的 +X 铺开 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Interact")
	float LieYaw;

	/** 交互后 Mesh 的俯仰角：90 = 平躺面朝上 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Interact")
	float LieMeshPitch;

	/**
	 * 身体中心在 Mesh 局部空间里的高度（厘米）。
	 * 用它把「身体中心」对齐到 LieLocation，而不是用包围盒——VRM 的包围盒会
	 * 被弹簧骨/头发撑大，算出来的中心根本不在人身上。
	 * 162cm 的角色取 85 左右。
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Interact")
	float LieMeshCenterHeight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dream|Interact")
	USphereComponent* RangeSphere;

	/** 某个世界坐标是否在触发范围内（水平距离） */
	UFUNCTION(BlueprintCallable, Category = "Dream|Interact")
	bool IsInRange(const FVector& WorldLocation) const;

	virtual void OnConstruction(const FTransform& Transform) override;

#if WITH_EDITOR
	virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) override;
#endif
};

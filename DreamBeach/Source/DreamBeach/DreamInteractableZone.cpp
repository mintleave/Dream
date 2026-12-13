// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamInteractableZone.h"

#include "Components/SphereComponent.h"
#include "DrawDebugHelpers.h"

ADreamInteractableZone::ADreamInteractableZone()
{
	PrimaryActorTick.bCanEverTick = false;

	Prompt = FText::FromString(TEXT("躺下"));
	Radius = 260.0f;
	LieLocation = FVector::ZeroVector;
	LieYaw = 0.0f;
	LieMeshPitch = -90.0f;
	LieMeshCenterHeight = 85.0f;

	RangeSphere = CreateDefaultSubobject<USphereComponent>(TEXT("RangeSphere"));
	RangeSphere->SetSphereRadius(Radius);
	RangeSphere->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RangeSphere->SetGenerateOverlapEvents(false);
	RangeSphere->SetHiddenInGame(true);
	SetRootComponent(RangeSphere);
}

void ADreamInteractableZone::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (RangeSphere)
	{
		RangeSphere->SetSphereRadius(Radius);
	}
}

#if WITH_EDITOR
void ADreamInteractableZone::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
	Super::PostEditChangeProperty(PropertyChangedEvent);
	if (RangeSphere)
	{
		RangeSphere->SetSphereRadius(Radius);
	}
}
#endif

bool ADreamInteractableZone::IsInRange(const FVector& WorldLocation) const
{
	// 只比水平距离：玩家在躺椅旁边就够，不用真的踩进球体里
	const FVector Delta = WorldLocation - GetActorLocation();
	return FVector2D(Delta.X, Delta.Y).SizeSquared() <= Radius * Radius;
}

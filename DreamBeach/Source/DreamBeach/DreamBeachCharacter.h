// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Logging/LogMacros.h"
#include "DreamBeachCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UInputMappingContext;
class UInputAction;
class USkeletalMeshComponent;
struct FInputActionValue;
class ADreamInteractableZone;

DECLARE_LOG_CATEGORY_EXTERN(LogTemplateCharacter, Log, All);

UCLASS(config=Game)
class ADreamBeachCharacter : public ACharacter
{
	GENERATED_BODY()

	/** Camera boom positioning the camera behind the character */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = Camera, meta = (AllowPrivateAccess = "true"))
	USpringArmComponent* CameraBoom;

	/** Follow camera */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = Camera, meta = (AllowPrivateAccess = "true"))
	UCameraComponent* FollowCamera;
	
	/** MappingContext */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = Input, meta = (AllowPrivateAccess = "true"))
	UInputMappingContext* DefaultMappingContext;

	/** Jump Input Action */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = Input, meta = (AllowPrivateAccess = "true"))
	UInputAction* JumpAction;

	/** Move Input Action */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = Input, meta = (AllowPrivateAccess = "true"))
	UInputAction* MoveAction;

	/** Look Input Action */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = Input, meta = (AllowPrivateAccess = "true"))
	UInputAction* LookAction;

	/**
	 * 隐藏的"驱动网格"：一个不可见的 Mannequin，用模板自带的 ABP_Quinn 播动画，
	 * 再由 VRM4U 的运行时重定向把姿势复制到二次元角色身上。
	 * 好处：不需要烘焙/重定向任何动画资源，Mannequin 的全部动作直接可用。
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dream|Retarget", meta = (AllowPrivateAccess = "true"))
	USkeletalMeshComponent* RetargetSourceMesh;

public:
	/** 关闭后角色会回到它自己蓝图里设置的动画蓝图（便于排查） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Retarget")
	bool bEnableMannequinRetarget = true;

	/** 从「站着」过渡到「躺下」需要的时间（秒） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Interact")
	float LieTransitionTime = 0.9f;

	/** 起身时间（秒） */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dream|Interact")
	float StandTransitionTime = 0.7f;

public:
	ADreamBeachCharacter();
	

protected:

	/** Called for movement input */
	void Move(const FInputActionValue& Value);

	/** Called for looking input */
	void Look(const FInputActionValue& Value);
			

protected:
	// APawn interface
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;
	
	// To add mapping context
	virtual void BeginPlay();

	// 交互扫描 + 躺下过渡都靠 Tick
	virtual void Tick(float DeltaSeconds) override;

public:
	/** 按 E 时调用：附近有可交互物就躺下，已经躺着就起身 */
	UFUNCTION(BlueprintCallable, Category = "Dream|Interact")
	void TryInteract();

	/** 给 HUD 用：当前应该显示的提示文字，没东西可交互就返回空 */
	UFUNCTION(BlueprintPure, Category = "Dream|Interact")
	FText GetInteractPrompt() const;

	UFUNCTION(BlueprintPure, Category = "Dream|Interact")
	bool IsLying() const { return bIsLying; }

private:
	/** 把隐藏 Mannequin 的姿势实时重定向到二次元角色身上 */
	void SetupMannequinRetarget();

	/** 每 0.15 秒扫一次附近的可交互区域 */
	void ScanForInteractables();

	/** 开始 / 结束一次躺下过渡 */
	void StartTransition(bool bToLie);

	/** 按进度把角色摆到位（Alpha 0 = 站立，1 = 躺下） */
	void ApplyTransition(float Alpha);

	/** 站/躺两个端点：Actor 变换 + Mesh 的相对变换 */
	FTransform FromActor;
	FTransform ToActor;
	FTransform FromMesh;
	FTransform ToMesh;

	/** 躺下之前的姿态，起身时原路返回 */
	FTransform SavedStandActor;
	FTransform SavedStandMesh;

	TWeakObjectPtr<ADreamInteractableZone> CurrentZone;
	TArray<TWeakObjectPtr<ADreamInteractableZone>> Zones;

	float ScanAccumulator = 0.0f;
	float TransitionElapsed = 0.0f;
	float TransitionDuration = 0.9f;
	bool bIsLying = false;
	bool bTransitioning = false;

public:
	/** Returns CameraBoom subobject **/
	FORCEINLINE class USpringArmComponent* GetCameraBoom() const { return CameraBoom; }
	/** Returns FollowCamera subobject **/
	FORCEINLINE class UCameraComponent* GetFollowCamera() const { return FollowCamera; }
};

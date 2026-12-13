// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamBeachCharacter.h"
#include "Engine/LocalPlayer.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/Controller.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputActionValue.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimInstance.h"
#include "UObject/ConstructorHelpers.h"
#include "UObject/UnrealType.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/SkeletalMeshActor.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY(LogTemplateCharacter);

//////////////////////////////////////////////////////////////////////////
// ADreamBeachCharacter

ADreamBeachCharacter::ADreamBeachCharacter()
{
	// Set size for collision capsule
	GetCapsuleComponent()->InitCapsuleSize(42.f, 96.0f);
		
	// Don't rotate when the controller rotates. Let that just affect the camera.
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	// Configure character movement
	GetCharacterMovement()->bOrientRotationToMovement = true; // Character moves in the direction of input...	
	GetCharacterMovement()->RotationRate = FRotator(0.0f, 500.0f, 0.0f); // ...at this rotation rate

	// Note: For faster iteration times these variables, and many more, can be tweaked in the Character Blueprint
	// instead of recompiling to adjust them
	GetCharacterMovement()->JumpZVelocity = 700.f;
	GetCharacterMovement()->AirControl = 0.35f;
	GetCharacterMovement()->MaxWalkSpeed = 500.f;
	GetCharacterMovement()->MinAnalogWalkSpeed = 20.f;
	GetCharacterMovement()->BrakingDecelerationWalking = 2000.f;
	GetCharacterMovement()->BrakingDecelerationFalling = 1500.0f;

	// Create a camera boom (pulls in towards the player if there is a collision)
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	// 跟拍机位：比模板更近一点、略低于肩，适合「跟拍漫步」的构图
	CameraBoom->TargetArmLength = 320.0f;
	CameraBoom->SocketOffset = FVector(0.0f, 40.0f, 40.0f); // 稍微右偏，让角色不挡画面中心	
	CameraBoom->bUsePawnControlRotation = true; // Rotate the arm based on the controller

	// Create a follow camera
	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName); // Attach the camera to the end of the boom and let the boom adjust to match the controller orientation
	FollowCamera->bUsePawnControlRotation = false; // Camera does not rotate relative to arm

	// Note: The skeletal mesh and anim blueprint references on the Mesh component (inherited from Character) 
	// are set in the derived blueprint asset named ThirdPersonCharacter (to avoid direct content references in C++)

	// ------------------------------------------------------------------
	// 隐藏的驱动网格：用模板自带的 Mannequin + ABP_Quinn 产生动作，
	// 再由 VRM4U 的运行时重定向把姿势复制到二次元角色上。
	// 这样不需要烘焙任何动画，Mannequin 的全部动作（待机/走/跑/跳/落）直接可用。
	// ------------------------------------------------------------------
	RetargetSourceMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("RetargetSourceMesh"));
	RetargetSourceMesh->SetupAttachment(GetRootComponent());
	RetargetSourceMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RetargetSourceMesh->SetGenerateOverlapEvents(false);
	RetargetSourceMesh->SetVisibility(false);
	RetargetSourceMesh->SetHiddenInGame(true);
	RetargetSourceMesh->bCastDynamicShadow = false;
	RetargetSourceMesh->SetCastShadow(false);
	RetargetSourceMesh->SetRelativeLocation(FVector(0.f, 0.f, -90.f));

	{
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> MannequinMesh(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn.SKM_Quinn"));
		if (MannequinMesh.Succeeded())
		{
			RetargetSourceMesh->SetSkeletalMeshAsset(MannequinMesh.Object);
		}

		static ConstructorHelpers::FClassFinder<UAnimInstance> MannequinAnimBP(TEXT("/Game/Characters/Mannequins/Animations/ABP_Quinn"));
		if (MannequinAnimBP.Succeeded())
		{
			RetargetSourceMesh->SetAnimInstanceClass(MannequinAnimBP.Class);
		}
	}
}

void ADreamBeachCharacter::BeginPlay()
{
	// Call the base class  
	Super::BeginPlay();

	if (bEnableMannequinRetarget)
	{
		SetupMannequinRetarget();
	}
}

void ADreamBeachCharacter::SetupMannequinRetarget()
{
	if (!GetMesh())
	{
		UE_LOG(LogTemplateCharacter, Warning, TEXT("[Dream] 没有 Mesh 组件，跳过重定向"));
		return;
	}
	if (!RetargetSourceMesh || !RetargetSourceMesh->GetSkeletalMeshAsset())
	{
		UE_LOG(LogTemplateCharacter, Warning, TEXT("[Dream] RetargetSourceMesh 没有网格，跳过重定向"));
		return;
	}

	// 1) 把角色的动画蓝图换成 VRM4U 的"从 Mannequin 重定向"蓝图
	static const TCHAR* RetargetABPPath =
		TEXT("/VRM4U/Util/BaseCharacter/Mesh/ABP_VRoidSimpleMannequinRetarget.ABP_VRoidSimpleMannequinRetarget_C");

	UClass* RetargetABPClass = LoadObject<UClass>(nullptr, RetargetABPPath);
	if (!RetargetABPClass)
	{
		UE_LOG(LogTemplateCharacter, Error, TEXT("[Dream] 找不到 VRM4U 的重定向动画蓝图: %s"), RetargetABPPath);
		return;
	}

	if (GetMesh()->GetAnimInstance() == nullptr || GetMesh()->GetAnimInstance()->GetClass() != RetargetABPClass)
	{
		GetMesh()->ClearAnimScriptInstance();
		GetMesh()->SetAnimInstanceClass(RetargetABPClass);
		GetMesh()->InitAnim(true);
	}

	UAnimInstance* AnimInst = GetMesh()->GetAnimInstance();
	if (!AnimInst)
	{
		UE_LOG(LogTemplateCharacter, Error, TEXT("[Dream] 动画实例创建失败"));
		return;
	}

	UE_LOG(LogTemplateCharacter, Log, TEXT("[Dream] 动画实例: %s"), *AnimInst->GetClass()->GetName());

	// 2) 把隐藏的 Mannequin 网格喂给重定向节点
	//    变量真名是 mannequin（旧版本叫 srcMannequinMesh），两个都试
	UClass* AnimClass = AnimInst->GetClass();
	FObjectPropertyBase* MannequinProp = FindFProperty<FObjectPropertyBase>(AnimClass, TEXT("mannequin"));
	if (!MannequinProp)
	{
		MannequinProp = FindFProperty<FObjectPropertyBase>(AnimClass, TEXT("srcMannequinMesh"));
	}
	if (!MannequinProp)
	{
		UE_LOG(LogTemplateCharacter, Error, TEXT("[Dream] 找不到 mannequin 属性"));
		return;
	}

	UClass* WantClass = MannequinProp->PropertyClass;
	UE_LOG(LogTemplateCharacter, Log, TEXT("[Dream] 属性 %s 期望类型: %s"),
		*MannequinProp->GetName(), *GetNameSafe(WantClass));

	UObject* SourceValue = nullptr;

	if (WantClass && RetargetSourceMesh->IsA(WantClass))
	{
		// 期望组件（最常见）
		SourceValue = RetargetSourceMesh;
		UE_LOG(LogTemplateCharacter, Log, TEXT("[Dream] 直接传入组件 %s"), *RetargetSourceMesh->GetName());
	}
	else if (WantClass && WantClass->IsChildOf(AActor::StaticClass()))
	{
		// 期望一个 Actor：临时生成一个隐形的骨架网格 Actor 来驱动
		FActorSpawnParameters SpawnParams;
		SpawnParams.Owner = this;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

		if (ASkeletalMeshActor* MannequinActor = GetWorld()->SpawnActor<ASkeletalMeshActor>(
			ASkeletalMeshActor::StaticClass(), GetActorTransform(), SpawnParams))
		{
			USkeletalMeshComponent* MannequinComp = MannequinActor->GetSkeletalMeshComponent();
			MannequinComp->SetSkeletalMeshAsset(RetargetSourceMesh->GetSkeletalMeshAsset());
			MannequinComp->SetAnimInstanceClass(RetargetSourceMesh->GetAnimClass());
			MannequinActor->SetActorHiddenInGame(true);
			MannequinActor->AttachToActor(this, FAttachmentTransformRules::KeepRelativeTransform);
			SourceValue = MannequinActor;
			UE_LOG(LogTemplateCharacter, Log, TEXT("[Dream] 生成了隐形 Mannequin Actor 作为驱动源"));
		}
	}

	if (SourceValue)
	{
		MannequinProp->SetObjectPropertyValue_InContainer(AnimInst, SourceValue);
		UE_LOG(LogTemplateCharacter, Log, TEXT("[Dream] 已设置 %s -> %s"),
			*MannequinProp->GetName(), *SourceValue->GetName());
	}
	else
	{
		UE_LOG(LogTemplateCharacter, Warning, TEXT("[Dream] 类型不匹配，未能设置 mannequin（期望 %s）"),
			*GetNameSafe(WantClass));
	}

	// 3) 有些版本还需要 VRM 元数据对象，一并塞进去
	if (FObjectPropertyBase* MetaProp = FindFProperty<FObjectPropertyBase>(AnimClass, TEXT("EpicSkeletonMeta")))
	{
		UE_LOG(LogTemplateCharacter, Log, TEXT("[Dream] EpicSkeletonMeta 期望类型: %s"),
			*GetNameSafe(MetaProp->PropertyClass));
	}
}

//////////////////////////////////////////////////////////////////////////
// Input

void ADreamBeachCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	// Add Input Mapping Context
	if (APlayerController* PlayerController = Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PlayerController->GetLocalPlayer()))
		{
			Subsystem->AddMappingContext(DefaultMappingContext, 0);
		}
	}
	
	// Set up action bindings
	if (UEnhancedInputComponent* EnhancedInputComponent = Cast<UEnhancedInputComponent>(PlayerInputComponent)) {
		
		// Jumping
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Started, this, &ACharacter::Jump);
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);

		// Moving
		EnhancedInputComponent->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ADreamBeachCharacter::Move);

		// Looking
		EnhancedInputComponent->BindAction(LookAction, ETriggerEvent::Triggered, this, &ADreamBeachCharacter::Look);
	}
	else
	{
		UE_LOG(LogTemplateCharacter, Error, TEXT("'%s' Failed to find an Enhanced Input component! This template is built to use the Enhanced Input system. If you intend to use the legacy system, then you will need to update this C++ file."), *GetNameSafe(this));
	}
}

void ADreamBeachCharacter::Move(const FInputActionValue& Value)
{
	// input is a Vector2D
	FVector2D MovementVector = Value.Get<FVector2D>();

	if (Controller != nullptr)
	{
		// find out which way is forward
		const FRotator Rotation = Controller->GetControlRotation();
		const FRotator YawRotation(0, Rotation.Yaw, 0);

		// get forward vector
		const FVector ForwardDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::X);
	
		// get right vector 
		const FVector RightDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::Y);

		// add movement 
		AddMovementInput(ForwardDirection, MovementVector.Y);
		AddMovementInput(RightDirection, MovementVector.X);
	}
}

void ADreamBeachCharacter::Look(const FInputActionValue& Value)
{
	// input is a Vector2D
	FVector2D LookAxisVector = Value.Get<FVector2D>();

	if (Controller != nullptr)
	{
		// add yaw and pitch input to controller
		AddControllerYawInput(LookAxisVector.X);
		AddControllerPitchInput(LookAxisVector.Y);
	}
}
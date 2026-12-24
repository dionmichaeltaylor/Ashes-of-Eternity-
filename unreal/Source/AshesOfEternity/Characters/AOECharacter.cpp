#include "Characters/AOECharacter.h"

#include "AbilitySystemComponent.h"
#include "Animation/AOEAnimInstance.h"
#include "Animation/AOEMotionSet.h"
#include "Audio/AOEAudioSubsystem.h"
#include "Camera/CameraComponent.h"
#include "Characters/AOEAttributeSet.h"
#include "Characters/AOEPerspectiveComponent.h"
#include "Characters/AOEVoidCoreComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AOEInputConfig.h"
#include "Core/AOEPlayerController.h"
#include "Core/AshesOfEternity.h"
#include "Engine/HitResult.h"
#include "Engine/OverlapResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "FX/AOEFxSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "Interaction/AOEInteractionComponent.h"
#include "Progression/AOEProgressionComponent.h"
#include "SaveSystem/AOESaveGame.h"
#include "TimerManager.h"
#include "UI/AOEHUD.h"
#include "UObject/ConstructorHelpers.h"
#include "Weapons/AOEStaffComponent.h"

AAOECharacter::AAOECharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(38.f, 92.f);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = RunSpeed;
	// He wears steel: it takes him a moment to get going, to stop and to come about.
	Movement->MaxAcceleration = 1700.f;
	Movement->BrakingDecelerationWalking = 1500.f;
	Movement->GroundFriction = 6.f;
	Movement->RotationRate = FRotator(0.f, 540.f, 0.f);
	Movement->JumpZVelocity = 480.f;
	Movement->GravityScale = 1.3f;
	Movement->AirControl = 0.3f;

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(GetRootComponent());
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bDoCollisionTest = true;
	CameraBoom->ProbeSize = 14.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);

	Perspective = CreateDefaultSubobject<UAOEPerspectiveComponent>(TEXT("Perspective"));
	Interaction = CreateDefaultSubobject<UAOEInteractionComponent>(TEXT("Interaction"));

	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	Attributes = CreateDefaultSubobject<UAOEAttributeSet>(TEXT("Attributes"));
	Progression = CreateDefaultSubobject<UAOEProgressionComponent>(TEXT("Progression"));
	Staff = CreateDefaultSubobject<UAOEStaffComponent>(TEXT("Staff"));
	VoidCore = CreateDefaultSubobject<UAOEVoidCoreComponent>(TEXT("VoidCore"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> BodyMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> VisorMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	PlaceholderBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PlaceholderBody"));
	PlaceholderBody->SetupAttachment(GetRootComponent());
	PlaceholderBody->SetStaticMesh(BodyMesh.Object);
	PlaceholderBody->SetRelativeScale3D(FVector(0.55f, 0.55f, 1.8f));
	PlaceholderBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	PlaceholderVisor = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PlaceholderVisor"));
	PlaceholderVisor->SetupAttachment(GetRootComponent());
	PlaceholderVisor->SetStaticMesh(VisorMesh.Object);
	PlaceholderVisor->SetRelativeLocation(FVector(26.f, 0.f, 68.f));
	PlaceholderVisor->SetRelativeScale3D(FVector(0.12f, 0.4f, 0.12f));
	PlaceholderVisor->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	GetMesh()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -92.f), FRotator(0.f, -90.f, 0.f));
	GetMesh()->SetAnimInstanceClass(UAOEAnimInstance::StaticClass());
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->SetLightingChannels(true, true, false);

	HeroLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("HeroLight"));
	HeroLight->SetupAttachment(GetRootComponent());
	HeroLight->SetUsingAbsoluteLocation(true);
	HeroLight->SetIntensityUnits(ELightUnits::Candelas);
	HeroLight->SetLightColor(FLinearColor(0.86f, 0.90f, 1.f));
	HeroLight->SetAttenuationRadius(900.f);
	HeroLight->SetSourceRadius(40.f);
	HeroLight->SetCastShadows(false);
	HeroLight->SetLightingChannels(false, true, false);
	HeroLight->SetIntensity(0.f);
}

void AAOECharacter::BeginPlay()
{
	LoadBody();

	// Components begin play inside Super, so the camera has to be wired up first.
	Perspective->Initialise(CameraBoom, Camera);
	Perspective->AddBodyPart(GetMesh());
	Perspective->AddBodyPart(PlaceholderBody);
	Perspective->AddBodyPart(PlaceholderVisor);

	const bool bHasRealMesh = GetMesh()->GetSkeletalMeshAsset() != nullptr;
	PlaceholderBody->SetVisibility(!bHasRealMesh);
	PlaceholderVisor->SetVisibility(!bHasRealMesh);

	Super::BeginPlay();

	Start = GetActorTransform();
	VoidCore->Initialise(GetMesh());
	Staff->Initialise(GetMesh(), VoidCore);
	if (Staff->GetStaffMesh())
	{
		Staff->GetStaffMesh()->SetLightingChannels(true, true, false);
	}
	Staff->OnAim.BindUObject(this, &AAOECharacter::FindAim);
	Staff->OnSpendMana.BindUObject(this, &AAOECharacter::SpendMana);
	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		static const FName Names[] = { TEXT("Idle"), TEXT("Walk"), TEXT("Run"), TEXT("Sprint"), TEXT("CastThrust"), TEXT("CastSweep"), TEXT("CastWheel"), TEXT("CastJab"), TEXT("FallBack"), TEXT("FallForward"), TEXT("GetUp") };
		Animation->SetMotions(UAOEMotionSet::LoadFolder(this, TEXT("/Game/Characters/VoidKnight/Anims"), TEXT("A_VK_"), Names));
		Animation->OnFootstep = [this](int32 Foot, const FVector& Location) { OnFootstep(Foot, Location); };
	}

	Progression->OnChanged.AddUniqueDynamic(this, &AAOECharacter::ApplyProgression);
	Progression->OnLevelUp.AddUniqueDynamic(this, &AAOECharacter::OnLevelUp);
	Progression->OnSkillUp.AddUniqueDynamic(this, &AAOECharacter::OnSkillUp);
	ApplyProgression();
}

UAbilitySystemComponent* AAOECharacter::GetAbilitySystemComponent() const
{
	return AbilitySystem;
}

void AAOECharacter::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	AbilitySystem->InitAbilityActorInfo(this, this);
}

void AAOECharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	AAOEPlayerController* PlayerController = Cast<AAOEPlayerController>(GetController());
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!PlayerController || !Input)
	{
		UE_LOG(LogAOE, Error, TEXT("Player input not bound: needs AOEPlayerController and Enhanced Input."));
		return;
	}

	const UAOEInputConfig* Config = PlayerController->GetInputConfig();
	Input->BindAction(Config->Move, ETriggerEvent::Triggered, this, &AAOECharacter::OnMove);
	Input->BindAction(Config->Look, ETriggerEvent::Triggered, this, &AAOECharacter::OnLook);
	Input->BindAction(Config->LookStick, ETriggerEvent::Triggered, this, &AAOECharacter::OnLookStick);
	Input->BindAction(Config->Jump, ETriggerEvent::Started, this, &AAOECharacter::OnJump);
	Input->BindAction(Config->Jump, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
	Input->BindAction(Config->Sprint, ETriggerEvent::Started, this, &AAOECharacter::OnSprint);
	Input->BindAction(Config->Sprint, ETriggerEvent::Completed, this, &AAOECharacter::OnSprint);
	Input->BindAction(Config->Walk, ETriggerEvent::Started, this, &AAOECharacter::OnWalk);
	Input->BindAction(Config->Walk, ETriggerEvent::Completed, this, &AAOECharacter::OnWalk);
	Input->BindAction(Config->Attack, ETriggerEvent::Started, this, &AAOECharacter::OnAttack);
	Input->BindAction(Config->Attack, ETriggerEvent::Completed, this, &AAOECharacter::OnAttack);
	Input->BindAction(Config->ChargedAttack, ETriggerEvent::Started, this, &AAOECharacter::OnCharge);
	Input->BindAction(Config->ChargedAttack, ETriggerEvent::Completed, this, &AAOECharacter::OnCharge);
	Input->BindAction(Config->Dodge, ETriggerEvent::Started, this, &AAOECharacter::OnDodge);
	Input->BindAction(Config->Interact, ETriggerEvent::Started, this, &AAOECharacter::OnInteract);
	Input->BindAction(Config->LookStick, ETriggerEvent::Completed, this, &AAOECharacter::OnLookStick);
	Input->BindAction(Config->Zoom, ETriggerEvent::Triggered, this, &AAOECharacter::OnZoom);
	Input->BindAction(Config->TogglePerspective, ETriggerEvent::Started, this, &AAOECharacter::OnTogglePerspective);
}

void AAOECharacter::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	const FRotationMatrix YawMatrix(FRotator(0.f, Perspective->GetMoveYaw(), 0.f));
	AddMovementInput(YawMatrix.GetUnitAxis(EAxis::X), static_cast<float>(Axis.Y));
	AddMovementInput(YawMatrix.GetUnitAxis(EAxis::Y), static_cast<float>(Axis.X));
}

void AAOECharacter::OnLook(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>() * MouseSensitivity;
	bPadAim = false;
	if (IsIsometric())
	{
		return; // The mouse is a cursor here.
	}
	AddControllerYawInput(static_cast<float>(Axis.X));
	AddControllerPitchInput(static_cast<float>(Axis.Y));
}

void AAOECharacter::OnLookStick(const FInputActionValue& Value)
{
	StickAim = Value.Get<FVector2D>();
	bPadAim = true;
	if (IsIsometric())
	{
		return;
	}
	const FVector2D Axis = StickAim * StickLookRate * GetWorld()->GetDeltaSeconds();
	AddControllerYawInput(static_cast<float>(Axis.X));
	AddControllerPitchInput(static_cast<float>(Axis.Y));
}

void AAOECharacter::OnSprint(const FInputActionValue& Value)
{
	bWantsSprint = Value.Get<bool>();
	UpdateMoveSpeed();
}

void AAOECharacter::OnWalk(const FInputActionValue& Value)
{
	bWantsWalk = Value.Get<bool>();
	UpdateMoveSpeed();
}

void AAOECharacter::UpdateMoveSpeed()
{
	const bool bSprint = bWantsSprint && !bWinded && !Staff->IsCasting();
	const float Speed = bSprint ? SprintSpeed * (1.f + Progression->GetStat(EAOEStat::SprintSpeed)) : (bWantsWalk ? WalkSpeed : RunSpeed);
	GetCharacterMovement()->MaxWalkSpeed = Speed * (Staff->IsCasting() ? CastingSpeed : 1.f);
}

void AAOECharacter::ApplyProgression()
{
	const auto Apply = [this](EAOEStat Stat, const FGameplayAttribute& MaxAttribute, const FGameplayAttribute& Attribute)
	{
		const float OldMax = AbilitySystem->GetNumericAttributeBase(MaxAttribute);
		const float NewMax = Progression->GetStat(Stat);
		AbilitySystem->SetNumericAttributeBase(MaxAttribute, NewMax);
		// A bigger pool arrives filled, so levelling up never looks like losing health.
		const float Current = AbilitySystem->GetNumericAttributeBase(Attribute);
		AbilitySystem->SetNumericAttributeBase(Attribute, FMath::Min(Current + FMath::Max(0.f, NewMax - OldMax), NewMax));
	};
	Apply(EAOEStat::MaxHealth, UAOEAttributeSet::GetMaxHealthAttribute(), UAOEAttributeSet::GetHealthAttribute());
	Apply(EAOEStat::MaxMana, UAOEAttributeSet::GetMaxManaAttribute(), UAOEAttributeSet::GetManaAttribute());
	Apply(EAOEStat::MaxStamina, UAOEAttributeSet::GetMaxStaminaAttribute(), UAOEAttributeSet::GetStaminaAttribute());
	Staff->Power = 1.f + Progression->GetStat(EAOEStat::SpellDamage, EAOESkill::Pyromancy);
	Staff->BurstBonus = Progression->GetStat(EAOEStat::BurstChance, EAOESkill::Pyromancy);
	UpdateMoveSpeed();
}

void AAOECharacter::OnLevelUp(int32 NewLevel)
{
	// Levelling up restores everything.
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Attributes->GetMaxHealth());
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetManaAttribute(), Attributes->GetMaxMana());
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetStaminaAttribute(), Attributes->GetMaxStamina());
	if (const APlayerController* PlayerController = Cast<APlayerController>(GetController()))
	{
		if (AAOEHUD* HUD = PlayerController->GetHUD<AAOEHUD>())
		{
			HUD->ShowMessage(FString::Printf(TEXT("Level %d"), NewLevel), 4.f);
		}
	}
}

void AAOECharacter::OnSkillUp(EAOESkill Skill, int32 NewSkillLevel)
{
	if (const APlayerController* PlayerController = Cast<APlayerController>(GetController()))
	{
		if (AAOEHUD* HUD = PlayerController->GetHUD<AAOEHUD>())
		{
			const FText SkillName = StaticEnum<EAOESkill>()->GetDisplayNameTextByValue(static_cast<int64>(Skill));
			HUD->ShowMessage(FString::Printf(TEXT("%s %d"), *SkillName.ToString(), NewSkillLevel));
		}
	}
}

void AAOECharacter::OnInteract()
{
	if (CanAct())
	{
		Interaction->TryInteract();
	}
}

void AAOECharacter::OnTogglePerspective()
{
	Perspective->TogglePerspective();
}

void AAOECharacter::OnZoom(const FInputActionValue& Value)
{
	if (IsIsometric())
	{
		Perspective->Zoom(Value.Get<float>());
	}
}

bool AAOECharacter::IsIsometric() const
{
	return Perspective->GetPerspective() == EAOEPerspective::Isometric;
}

void AAOECharacter::WriteSaveRecord(FAOEPlayerRecord& OutRecord) const
{
	OutRecord.Location = GetActorLocation();
	OutRecord.ActorYaw = static_cast<float>(GetActorRotation().Yaw);
	OutRecord.ControlRotation = GetControlRotation();
	OutRecord.Perspective = Perspective->GetPerspective();
	OutRecord.Health = Attributes->GetHealth();
	OutRecord.Mana = Attributes->GetMana();
	OutRecord.Stamina = Attributes->GetStamina();
	OutRecord.Progression = Progression->GetRecord();
}

void AAOECharacter::ApplySaveRecord(const FAOEPlayerRecord& Record)
{
	if (bDead)
	{
		Respawn();
	}
	GetCharacterMovement()->StopMovementImmediately();
	SetActorLocationAndRotation(Record.Location, FRotator(0.f, Record.ActorYaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* CurrentController = GetController())
	{
		CurrentController->SetControlRotation(Record.ControlRotation);
	}
	Perspective->SetPerspective(Record.Perspective, true);

	// Progress first: it sets the maximums that the saved values are clamped against.
	Progression->SetRecord(Record.Progression);

	// Base values, so active effects re-evaluate on top instead of being baked in.
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Record.Health);
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetManaAttribute(), Record.Mana);
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetStaminaAttribute(), Record.Stamina);
}

// ---------------------------------------------------------------- Body

void AAOECharacter::LoadBody()
{
	if (GetMesh()->GetSkeletalMeshAsset())
	{
		return; // A Blueprint has already chosen one.
	}
	if (USkeletalMesh* Body = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/VoidKnight/SK_VoidKnight.SK_VoidKnight"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		GetMesh()->SetSkeletalMeshAsset(Body);
	}
	else
	{
		UE_LOG(LogAOE, Warning, TEXT("The Void Knight has not been imported yet, so a grey stand-in is shown. Run Tools/setup_project.py in the editor."));
	}
}

void AAOECharacter::OnFootstep(int32 Foot, const FVector& Location)
{
	const float Speed = static_cast<float>(GetVelocity().Size2D());
	const float Force = FMath::Clamp(Speed / RunSpeed, 0.25f, 1.3f);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		static const FName Mud[] = { TEXT("mud0"), TEXT("mud1"), TEXT("mud2") };
		Audio->PlayAt(this, Mud[FMath::RandRange(0, 2)], Location, 0.45f * Force);
		Audio->PlayAt(this, Foot == 0 ? TEXT("armour0") : TEXT("armour1"), GetActorLocation(), 0.22f * Force, 1.f, 0.12f);
	}
	if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this); Fx && Speed > WalkSpeed * 1.3f)
	{
		FAOEFxBurst Dust;
		Dust.Kind = EAOEFxKind::Smoke;
		Dust.Count = 2;
		Dust.Direction = -GetActorForwardVector() + FVector(0.0, 0.0, 0.6);
		Dust.ConeDegrees = 50.f;
		Dust.Speed = 60.f;
		Dust.Drag = 3.f;
		Dust.SizeStart = 9.f;
		Dust.SizeEnd = 34.f;
		Dust.Life = 0.7f;
		Dust.Colour = FLinearColor(0.11f, 0.085f, 0.06f, 0.16f);
		Fx->Burst(Location, Dust);
	}
}

FVector AAOECharacter::GetAimPoint() const
{
	return GetActorLocation() + FVector(0.0, 0.0, 30.0);
}

void AAOECharacter::ChangeAttribute(const FGameplayAttribute& Attribute, float By)
{
	AbilitySystem->SetNumericAttributeBase(Attribute, AbilitySystem->GetNumericAttributeBase(Attribute) + By);
}

bool AAOECharacter::SpendMana(float Cost)
{
	const float Real = Cost > 0.f ? Cost * FMath::Max(0.2f, 1.f - Progression->GetStat(EAOEStat::SpellCost, EAOESkill::Pyromancy)) : Cost;
	if (Real > Attributes->GetMana())
	{
		return false;
	}
	ChangeAttribute(UAOEAttributeSet::GetManaAttribute(), -Real);
	return true;
}

// ---------------------------------------------------------------- Each frame

void AAOECharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Hurt = FMath::Max(0.f, Hurt - DeltaTime * 1.6f);
	SafeLeft -= DeltaTime;
	DodgeWait -= DeltaTime;
	StaminaPause -= DeltaTime;
	if (AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetController()); Player && bCursorAim != IsIsometric())
	{
		bCursorAim = IsIsometric();
		Player->SetCursorAim(bCursorAim);
	}
	HeroLight->SetIntensity(IsIsometric() ? 13.f : 0.f);
	HeroLight->SetWorldLocation(GetActorLocation() + FRotator(0.0, Perspective->GetMoveYaw(), 0.0).RotateVector(FVector(-190.0, -150.0, 270.0)));
	if (bDead)
	{
		return;
	}

	ChangeAttribute(UAOEAttributeSet::GetManaAttribute(), ManaPerSecond * DeltaTime);
	const bool bSprinting = bWantsSprint && !bWinded && !Staff->IsCasting() && GetVelocity().SizeSquared2D() > FMath::Square(RunSpeed * 0.8f);
	if (bSprinting)
	{
		ChangeAttribute(UAOEAttributeSet::GetStaminaAttribute(), -SprintStaminaPerSecond * DeltaTime);
		StaminaPause = 0.7f;
		bWinded = Attributes->GetStamina() <= 0.5f;
	}
	else if (StaminaPause <= 0.f)
	{
		ChangeAttribute(UAOEAttributeSet::GetStaminaAttribute(), StaminaPerSecond * DeltaTime);
		bWinded = bWinded && Attributes->GetStamina() < Attributes->GetMaxStamina() * 0.3f;
	}
	UpdateMoveSpeed();

	if (DodgeLeft > 0.f)
	{
		DodgeLeft -= DeltaTime;
		// Hard at first, easing off, so he leans into it and lands out of it.
		const float Share = FMath::Clamp(DodgeLeft / DodgeSeconds, 0.f, 1.f);
		const FVector Push = DodgeDirection * DodgeSpeed * (0.35f + 0.65f * Share);
		GetCharacterMovement()->Velocity = FVector(Push.X, Push.Y, GetCharacterMovement()->Velocity.Z);
	}
	else
	{
		FaceAim(DeltaTime);
	}
}

void AAOECharacter::FaceAim(float DeltaTime)
{
	const bool bSeesHimself = Perspective->GetPerspective() != EAOEPerspective::FirstPerson;
	const bool bWanted = bSeesHimself && Staff->WantsToFace();
	if (bWanted != bFacingAim)
	{
		bFacingAim = bWanted;
		GetCharacterMovement()->bOrientRotationToMovement = bSeesHimself && !bWanted;
	}
	if (bWanted)
	{
		const FRotator Goal(0.0, (FindAim() - GetActorLocation()).Rotation().Yaw, 0.0);
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), Goal, DeltaTime, IsIsometric() ? 22.f : 14.f));
	}
}

FVector AAOECharacter::FindAimFromAbove() const
{
	const FVector Here = GetActorLocation();
	const AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetController());
	FVector2D Pixels;
	FVector Eye = FVector::ZeroVector;
	FVector Look = FVector::DownVector;
	const bool bCursor = !bPadAim && Player && Player->GetCursor(Pixels) && Player->DeprojectScreenPositionToWorld(static_cast<float>(Pixels.X), static_cast<float>(Pixels.Y), Eye, Look) && Look.Z < -0.05;

	// Where he would shoot with nobody there: level, towards the cursor, the stick or the way he faces.
	FVector Towards = GetActorForwardVector();
	if (bCursor)
	{
		Towards = Eye + Look * ((Here.Z - Eye.Z) / Look.Z) - Here;
	}
	else if (bPadAim && StickAim.SizeSquared() > 0.1)
	{
		Towards = FRotator(0.0, Perspective->GetMoveYaw(), 0.0).RotateVector(FVector(StickAim.Y, StickAim.X, 0.0));
	}
	Towards = Towards.GetSafeNormal2D(UE_SMALL_NUMBER, GetActorForwardVector());

	// Whoever is under the cursor, or nearly. On a pad: whoever is closest to the line of the stick.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEAimFromAbove), true, this);
	TArray<FOverlapResult> Near;
	GetWorld()->OverlapMultiByObjectType(Near, Here, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(2600.f), Params);
	double Best = bCursor ? 110.0 : 1.0;
	const IAOEDamageable* Chosen = nullptr;
	for (const FOverlapResult& Overlap : Near)
	{
		const IAOEDamageable* Other = Cast<IAOEDamageable>(Overlap.GetActor());
		if (!Other || !Other->IsAlive())
		{
			continue;
		}
		const FVector To = Other->GetAimPoint() - Here;
		double Miss = 0.0;
		if (bCursor)
		{
			Miss = FMath::PointDistToLine(Other->GetAimPoint(), Look, Eye);
		}
		else
		{
			const double Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(To.GetSafeNormal2D(), Towards), -1.0, 1.0)));
			Miss = Off / (bPadAim && StickAim.SizeSquared() > 0.1 ? 16.0 : 40.0) * (0.6 + 0.4 * To.Size2D() / 2600.0);
		}
		FHitResult Between;
		FCollisionQueryParams Past = Params;
		Past.AddIgnoredActor(Overlap.GetActor());
		if (Miss < Best && !GetWorld()->LineTraceSingleByChannel(Between, GetAimPoint(), Other->GetAimPoint(), ECC_Visibility, Past))
		{
			Best = Miss;
			Chosen = Other;
		}
	}
	return Chosen ? Chosen->GetAimPoint() : Here + Towards * 1400.0 + FVector(0.0, 0.0, 20.0);
}

FVector AAOECharacter::FindAim() const
{
	if (IsIsometric())
	{
		return FindAimFromAbove();
	}
	const FVector Eye = Camera->GetComponentLocation();
	const FVector Look = GetControlRotation().Vector();
	// Nothing between the camera and his back counts.
	const double Behind = FMath::Max(0.0, FVector::DotProduct(GetActorLocation() - Eye, Look));
	const FVector From = Eye + Look * Behind;
	const FVector Far = Eye + Look * 6000.0;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEAim), true, this);

	// A little help: whoever is closest to the crosshair, as long as they are nearly under it.
	TArray<FOverlapResult> Near;
	GetWorld()->OverlapMultiByObjectType(Near, GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(2600.f), Params);
	double Best = FMath::Cos(FMath::DegreesToRadians(4.5));
	const IAOEDamageable* Chosen = nullptr;
	for (const FOverlapResult& Overlap : Near)
	{
		const IAOEDamageable* Other = Cast<IAOEDamageable>(Overlap.GetActor());
		if (Other && Other->IsAlive())
		{
			const double Match = FVector::DotProduct((Other->GetAimPoint() - Eye).GetSafeNormal(), Look);
			FHitResult Between;
			FCollisionQueryParams Past = Params;
			Past.AddIgnoredActor(Overlap.GetActor());
			if (Match > Best && !GetWorld()->LineTraceSingleByChannel(Between, GetAimPoint(), Other->GetAimPoint(), ECC_Visibility, Past))
			{
				Best = Match;
				Chosen = Other;
			}
		}
	}
	if (Chosen)
	{
		return Chosen->GetAimPoint();
	}
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByChannel(Hit, From, Far, ECC_Visibility, Params) ? FVector(Hit.ImpactPoint) : Far;
}

// ---------------------------------------------------------------- Fighting

bool AAOECharacter::CanAct() const
{
	const AController* Mind = GetController();
	return !bDead && Mind && !Mind->IsMoveInputIgnored();
}

void AAOECharacter::OnAttack(const FInputActionValue& Value)
{
	Staff->SetAttacking(Value.Get<bool>() && CanAct());
}

void AAOECharacter::OnCharge(const FInputActionValue& Value)
{
	if (Value.Get<bool>() && CanAct())
	{
		Staff->BeginCharge();
	}
	else
	{
		Staff->ReleaseCharge();
	}
}

void AAOECharacter::OnJump()
{
	if (CanAct())
	{
		Jump();
	}
}

void AAOECharacter::OnDodge()
{
	if (!CanAct() || DodgeWait > 0.f || !GetCharacterMovement()->IsMovingOnGround() || Attributes->GetStamina() < DodgeStamina)
	{
		return;
	}
	const FVector Wanted = GetLastMovementInputVector().GetSafeNormal2D();
	bool bStanding = Wanted.IsNearlyZero();
	DodgeDirection = bStanding ? -GetActorForwardVector() : Wanted;
	if (bStanding && IsIsometric())
	{
		// From above you point where you want to be.
		DodgeDirection = (FindAimFromAbove() - GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, GetActorForwardVector());
		bStanding = false;
	}
	DodgeLeft = DodgeSeconds;
	DodgeWait = DodgeSeconds + 0.22f;
	SafeLeft = DodgeSeconds * 0.85f;
	StaminaPause = 0.8f;
	ChangeAttribute(UAOEAttributeSet::GetStaminaAttribute(), -DodgeStamina);
	Staff->Interrupt();
	VoidCore->Surge(2.2f);

	const bool bFirstPerson = Perspective->GetPerspective() == EAOEPerspective::FirstPerson;
	if (!bStanding && !bFirstPerson)
	{
		SetActorRotation(FRotator(0.0, DodgeDirection.Rotation().Yaw, 0.0));
	}
	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		// A driving stride forwards, or the first part of a recorded backward stumble, caught in time.
		Animation->PlayAction(bStanding ? TEXT("FallBack") : TEXT("Sprint"), bStanding ? 0.9f : 1.25f, 0.05f, 0.20f, EAOEBodyMask::Full, bStanding ? 0.6f : 0.85f, 0.05f);
		Animation->Jolt(-DodgeDirection, 7.f);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("staff"), GetActorLocation(), 0.55f, 0.72f);
		Audio->PlayAt(this, TEXT("armour0"), GetActorLocation(), 0.4f);
	}
	if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this))
	{
		FAOEFxBurst Torn; // Scraps of the void left where he was.
		Torn.Count = 16;
		Torn.Direction = -DodgeDirection;
		Torn.ConeDegrees = 65.f;
		Torn.Speed = 240.f;
		Torn.Drag = 2.5f;
		Torn.Swirl = 420.f;
		Torn.SizeStart = 3.4f;
		Torn.SizeEnd = 0.6f;
		Torn.Life = 0.7f;
		Torn.Radius = 34.f;
		Torn.Colour = FLinearColor(0.42f, 0.20f, 1.f);
		Fx->Burst(GetAimPoint(), Torn);
	}
}

void AAOECharacter::ReceiveHit(const FAOEHit& Hit)
{
	if (bDead || SafeLeft > 0.f)
	{
		return;
	}
	const float Armour = FMath::Max(0.f, Progression->GetStat(EAOEStat::Armour));
	const float Damage = Hit.Damage * 100.f / (100.f + Armour);
	ChangeAttribute(UAOEAttributeSet::GetHealthAttribute(), -Damage);
	const float Share = Damage / FMath::Max(Attributes->GetMaxHealth(), 1.f);
	Hurt = FMath::Min(1.f, FMath::Max(Hurt, 0.45f + 2.f * Share));
	VoidCore->Surge(1.f + 6.f * Share);
	LaunchCharacter(Hit.Direction.GetSafeNormal2D() * Hit.Push, false, false);

	UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance());
	if (Animation)
	{
		Animation->Jolt(Hit.Direction, 4.f + 30.f * Share);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("hurt"), GetActorLocation(), 0.8f);
	}
	if (Attributes->GetHealth() <= 0.f)
	{
		Die();
		return;
	}
	if (Hit.bStagger)
	{
		Staff->Interrupt();
		SafeLeft = 0.6f; // One heavy blow never becomes three.
		if (Animation)
		{
			const bool bFromBehind = FVector::DotProduct(Hit.Direction, GetActorForwardVector()) > 0.2;
			Animation->PlayAction(bFromBehind ? TEXT("FallForward") : TEXT("FallBack"), 0.9f, 0.05f, 0.28f, EAOEBodyMask::Full, 0.75f, 0.06f);
		}
	}
}

void AAOECharacter::Die()
{
	bDead = true;
	DodgeLeft = 0.f;
	Staff->SetAttacking(false);
	Staff->Interrupt();
	GetCharacterMovement()->DisableMovement();
	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		Animation->PlayAction(TEXT("FallBack"), 0.95f, 0.10f, 0.3f, EAOEBodyMask::Full, 1.f, 0.05f, true);
	}
	GetWorldTimerManager().SetTimer(RespawnTimer, this, &AAOECharacter::Respawn, RespawnSeconds, false);
}

void AAOECharacter::Respawn()
{
	GetWorldTimerManager().ClearTimer(RespawnTimer);
	bDead = false;
	SafeLeft = 2.f;
	Hurt = 0.f;
	SetActorLocationAndRotation(Start.GetLocation(), Start.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Attributes->GetMaxHealth());
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetManaAttribute(), Attributes->GetMaxMana());
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetStaminaAttribute(), Attributes->GetMaxStamina());
	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		Animation->PlayAction(TEXT("GetUp"), 1.4f, 0.f, 0.35f, EAOEBodyMask::Full);
	}
	VoidCore->Surge(5.f);
}

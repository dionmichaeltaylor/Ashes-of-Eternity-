#include "Characters/AOECharacter.h"

#include "AbilitySystemComponent.h"
#include "Animation/AOEAnimInstance.h"
#include "Animation/AOEMotionSet.h"
#include "Audio/AOEAudioSubsystem.h"
#include "Characters/AOEAttributeSet.h"
#include "Characters/AOEIsometricCamera.h"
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
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Enemies/AOEEnemy.h"
#include "Equipment/AOEWardrobeComponent.h"
#include "EnhancedInputComponent.h"
#include "FX/AOEFxSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "Interaction/AOEInteractionComponent.h"
#include "Progression/AOEProgressionComponent.h"
#include "SaveSystem/AOESaveGame.h"
#include "TimerManager.h"
#include "UI/AOEHUD.h"
#include "UObject/ConstructorHelpers.h"
#include "FX/AOESpellVFX.h"
#include "Magic/AOESpellDefinition.h"
#include "Weapons/AOEStaffComponent.h"

AAOECharacter::AAOECharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	bUseControllerRotationYaw = false;

	GetCapsuleComponent()->InitCapsuleSize(38.f, 92.f);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = RunSpeed;
	// He wears steel. The first frame answers the hand, and a quarter of a second gets him going or stops him.
	Movement->bOrientRotationToMovement = true;
	Movement->MaxAcceleration = 2300.f;
	Movement->bUseSeparateBrakingFriction = true;
	Movement->BrakingFriction = 1.2f;
	Movement->BrakingFrictionFactor = 1.f;
	Movement->BrakingDecelerationWalking = 1750.f;
	Movement->GroundFriction = 5.f;
	Movement->RotationRate = FRotator(0.f, 620.f, 0.f);
	Movement->JumpZVelocity = 480.f;
	Movement->GravityScale = 1.3f;
	Movement->AirControl = 0.3f;

	Camera = CreateDefaultSubobject<UAOEIsometricCamera>(TEXT("Camera"));
	Camera->SetupAttachment(GetRootComponent());

	Interaction = CreateDefaultSubobject<UAOEInteractionComponent>(TEXT("Interaction"));

	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	Attributes = CreateDefaultSubobject<UAOEAttributeSet>(TEXT("Attributes"));
	Progression = CreateDefaultSubobject<UAOEProgressionComponent>(TEXT("Progression"));
	Staff = CreateDefaultSubobject<UAOEStaffComponent>(TEXT("Staff"));
	VoidCore = CreateDefaultSubobject<UAOEVoidCoreComponent>(TEXT("VoidCore"));
	Wardrobe = CreateDefaultSubobject<UAOEWardrobeComponent>(TEXT("Wardrobe"));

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
	HeroLight->SetAttenuationRadius(1100.f);
	HeroLight->SetSourceRadius(70.f);
	HeroLight->SetCastShadows(false);
	HeroLight->SetVolumetricScatteringIntensity(0.f);
	HeroLight->SetLightingChannels(false, true, false);
	HeroLight->SetIntensity(22.f);

	EdgeLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("EdgeLight"));
	EdgeLight->SetupAttachment(GetRootComponent());
	EdgeLight->SetUsingAbsoluteLocation(true);
	EdgeLight->SetIntensityUnits(ELightUnits::Candelas);
	EdgeLight->SetLightColor(FLinearColor(0.62f, 0.74f, 1.f));
	EdgeLight->SetAttenuationRadius(1200.f);
	EdgeLight->SetSourceRadius(110.f);
	EdgeLight->SetCastShadows(false);
	EdgeLight->SetVolumetricScatteringIntensity(0.f);
	EdgeLight->SetLightingChannels(false, true, false);
	EdgeLight->SetIntensity(22.f);
}

void AAOECharacter::BeginPlay()
{
	LoadBody();

	const bool bHasRealMesh = GetMesh()->GetSkeletalMeshAsset() != nullptr;
	PlaceholderBody->SetVisibility(!bHasRealMesh);
	PlaceholderVisor->SetVisibility(!bHasRealMesh);

	Super::BeginPlay();

	Start = GetActorTransform();
	VoidCore->Initialise(GetMesh());
	if (!bArmoured && bHasRealMesh)
	{
		Wardrobe->Initialise(GetMesh());
		// Set for black steel at first, and then too low: in a crowd of ash-grey creatures at dusk he could not be found (filmed on 26 December).
		HeroLight->SetIntensity(14.f);
		EdgeLight->SetIntensity(34.f);
	}
	Staff->Initialise(GetMesh(), VoidCore);
	if (Staff->GetStaffMesh())
	{
		Staff->GetStaffMesh()->SetLightingChannels(true, true, false);
	}
	Staff->OnAim.BindUObject(this, &AAOECharacter::FindAim);
	Staff->OnSpendAether.BindUObject(this, &AAOECharacter::SpendAether);
	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		static const FName Names[] = { TEXT("Idle"), TEXT("Walk"), TEXT("Run"), TEXT("Sprint"), TEXT("CastThrust"), TEXT("CastSweep"), TEXT("CastWheel"), TEXT("CastJab"), TEXT("FallBack"), TEXT("FallForward"), TEXT("GetUp") };
		Animation->SetMotions(UAOEMotionSet::LoadFolder(this, TEXT("/Game/Characters/VoidKnight/Anims"), TEXT("A_VK_"), Names));
		if (!FParse::Param(FCommandLine::Get(), TEXT("AOEOldMoves")))
		{
			const UAOEMotionSet* Moves = LoadObject<UAOEMotionSet>(nullptr, TEXT("/Game/Characters/VoidKnight/Moves/DA_Moves.DA_Moves"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (!Animation->SetMoves(Moves))
			{
				UE_LOG(LogAOE, Warning, TEXT("No recorded steps for the knight, so he moves the older way. Run the gait stage of Tools/setup_project.py on a PC with the Game Animation Sample."));
			}
		}
		else
		{
			// The movement before this work, kept so the two can be filmed side by side.
			UCharacterMovementComponent* Movement = GetCharacterMovement();
			Movement->MaxAcceleration = 3400.f;
			Movement->bUseSeparateBrakingFriction = false;
			Movement->BrakingFrictionFactor = 2.f;
			Movement->BrakingDecelerationWalking = 3000.f;
			Movement->GroundFriction = 6.f;
			Movement->RotationRate = FRotator(0.f, 1080.f, 0.f);
		}
		if (!bArmoured)
		{
			// Bare hands close round the staff. A gauntlet hid that the wrist was on it. Measured from the mesh by Tools/Creatures/vessel_shape.py.
			Animation->SetGrip(FVector(2.2, 3.0, -9.7), FVector(-0.08, 1.0, 0.01));
		}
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
	Input->BindAction(Config->Pointer, ETriggerEvent::Triggered, this, &AAOECharacter::OnPointer);
	Input->BindAction(Config->AimStick, ETriggerEvent::Triggered, this, &AAOECharacter::OnAimStick);
	Input->BindAction(Config->AimStick, ETriggerEvent::Completed, this, &AAOECharacter::OnAimStick);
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
	Input->BindAction(Config->Zoom, ETriggerEvent::Triggered, this, &AAOECharacter::OnZoom);
	Input->BindAction(Config->NextSpell, ETriggerEvent::Started, this, &AAOECharacter::OnNextSpell);
	Input->BindAction(Config->ZoomStep, ETriggerEvent::Started, this, &AAOECharacter::OnZoomStep);
}

void AAOECharacter::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	const FRotationMatrix YawMatrix(FRotator(0.f, Camera->GetGroundYaw(), 0.f));
	AddMovementInput(YawMatrix.GetUnitAxis(EAxis::X), static_cast<float>(Axis.Y));
	AddMovementInput(YawMatrix.GetUnitAxis(EAxis::Y), static_cast<float>(Axis.X));
}

void AAOECharacter::OnPointer()
{
	bPadAim = false; // The mouse is a cursor. Nothing turns the camera.
}

void AAOECharacter::OnAimStick(const FInputActionValue& Value)
{
	StickAim = Value.Get<FVector2D>();
	bPadAim = true;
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
	Apply(EAOEStat::MaxAether, UAOEAttributeSet::GetMaxAetherAttribute(), UAOEAttributeSet::GetAetherAttribute());
	Apply(EAOEStat::MaxStamina, UAOEAttributeSet::GetMaxStaminaAttribute(), UAOEAttributeSet::GetStaminaAttribute());
	const EAOEWeaponKind Held = Staff->GetWeapon();
	const EAOESkill Skill = Held == EAOEWeaponKind::Sword ? EAOESkill::Swords : (Held == EAOEWeaponKind::Bow ? EAOESkill::Bows : (Staff->GetSpell() ? Staff->GetSpell()->School : EAOESkill::Pyromancy));
	const bool bSteel = Skill == EAOESkill::Swords || Skill == EAOESkill::Bows;
	Staff->Power = 1.f + Progression->GetStat(bSteel ? EAOEStat::WeaponDamage : EAOEStat::SpellDamage, Skill);
	Staff->BurstBonus = Progression->GetStat(EAOEStat::BurstChance, Skill);
	UpdateMoveSpeed();
}

void AAOECharacter::OnLevelUp(int32 NewLevel)
{
	// Levelling up restores everything.
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Attributes->GetMaxHealth());
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetAetherAttribute(), Attributes->GetMaxAether());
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

void AAOECharacter::OnZoom(const FInputActionValue& Value)
{
	Camera->Zoom(Value.Get<float>());
}

void AAOECharacter::OnZoomStep()
{
	Camera->CycleZoom();
}

void AAOECharacter::OnNextSpell()
{
	if (CanAct() && Staff->NextSpell())
	{
		// What makes fire stronger does nothing for blood.
		ApplyProgression();
		if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
		{
			Audio->PlayAt(this, TEXT("staff"), GetActorLocation(), 0.25f, 1.5f);
		}
	}
}

void AAOECharacter::OnBlowLanded(const FAOEHit& Hit, const FVector& Where)
{
	if (Hit.Aether > 0.f)
	{
		ChangeAttribute(UAOEAttributeSet::GetAetherAttribute(), Rewards.ForAttack(Hit.Attack, GetWorld()->GetTimeSeconds(), Hit.Aether));
	}
	const float Drawn = Hit.Damage * Progression->GetStat(EAOEStat::Lifesteal, Hit.School);
	if (Drawn > 0.f && IsAlive() && Attributes->GetHealth() < Attributes->GetMaxHealth())
	{
		ChangeAttribute(UAOEAttributeSet::GetHealthAttribute(), Drawn);
		// Seen only when it has happened: what he takes comes across to him.
		FAOESpellVFX::Flow(this, Where, GetAimPoint(), FMath::Clamp(Drawn / 12.f, 0.15f, 1.f));
	}
}

void AAOECharacter::OnInterrupted()
{
	if (Rewards.IsReady(EAOEAetherDeed::Interrupt, GetWorld()->GetTimeSeconds()))
	{
		ChangeAttribute(UAOEAttributeSet::GetAetherAttribute(), InterruptAether);
	}
}

void AAOECharacter::WriteSaveRecord(FAOEPlayerRecord& OutRecord) const
{
	OutRecord.Location = GetActorLocation();
	OutRecord.ActorYaw = static_cast<float>(GetActorRotation().Yaw);
	OutRecord.CameraDistance = Camera->GetZoom();
	OutRecord.Health = Attributes->GetHealth();
	OutRecord.Aether = Attributes->GetAether();
	OutRecord.Stamina = Attributes->GetStamina();
	OutRecord.Progression = Progression->GetRecord();
	OutRecord.Worn = Wardrobe->GetRecord();
	OutRecord.Owned = Wardrobe->GetOwned();
	OutRecord.Coins = Coins;
	OutRecord.Weapon = Staff->GetWeapon();
	OutRecord.Spell = Staff->GetSpell() ? Staff->GetSpell()->Id : NAME_None;
}

void AAOECharacter::ApplySaveRecord(const FAOEPlayerRecord& Record)
{
	if (bDead)
	{
		Respawn();
	}
	GetCharacterMovement()->StopMovementImmediately();
	SetActorLocationAndRotation(Record.Location, FRotator(0.f, Record.ActorYaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	Camera->SetZoom(Record.CameraDistance);
	Camera->Snap();

	// Progress first: it sets the maximums that the saved values are clamped against.
	Progression->SetRecord(Record.Progression);
	Coins = Record.Coins;
	if (Staff->GetWeapon() != Record.Weapon)
	{
		SetWeapon(Record.Weapon);
	}
	if (Record.Weapon == EAOEWeaponKind::Staff && Staff->SelectSpell(Record.Spell.IsNone() ? FName(TEXT("EmberBolt")) : Record.Spell))
	{
		ApplyProgression();
	}
	Wardrobe->SetOwned(Record.Owned);
	if (!bArmoured)
	{
		// Saves from before clothes were kept know of none: he is given back his rags.
		Wardrobe->SetRecord(Record.Worn.IsEmpty() ? UAOEWardrobeComponent::StartingRags() : Record.Worn);
	}

	// Base values, so active effects re-evaluate on top instead of being baked in.
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Record.Health);
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetAetherAttribute(), Record.Aether);
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetStaminaAttribute(), Record.Stamina);
}

void AAOECharacter::SetWeapon(EAOEWeaponKind Kind)
{
	Staff->SetWeapon(Kind);
	ApplyProgression();
}

void AAOECharacter::AddCoins(int32 More)
{
	Coins = FMath::Max(0, Coins + More);
	if (UAOEAudioSubsystem* Audio = More != 0 ? UAOEAudioSubsystem::Get(this) : nullptr)
	{
		Audio->PlayAt(this, TEXT("coin"), GetActorLocation(), 0.45f);
	}
}

void AAOECharacter::LieDown()
{
	UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance());
	if (!bLying && Animation)
	{
		bLying = true;
		// Flat on his back, as somebody lies who fell and stayed where he was: the end of a fall, held.
		Animation->PlayAction(TEXT("FallBack"), 1.f, 0.f, 0.6f, EAOEBodyMask::Full, 1.f, 30.f, true);
		Animation->GoLimp(0, 0.f);
	}
}

void AAOECharacter::ComeTo()
{
	if (UAOEAnimInstance* Animation = bLying ? Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()) : nullptr)
	{
		// He draws his legs in first; that is what the long joining is for.
		Animation->PlayAction(TEXT("GetUp"), 0.62f, 0.85f, 0.6f, EAOEBodyMask::Full, 1.f, 0.02f);
		Animation->WakeUp(0.85f);
	}
	bLying = false;
}

// ---------------------------------------------------------------- Body

void AAOECharacter::LoadBody()
{
	if (GetMesh()->GetSkeletalMeshAsset())
	{
		return; // A Blueprint has already chosen one.
	}
	// He begins as himself, in rags. The knight's armour is only for tests now: start with -AOEKnight.
	if (USkeletalMesh* Himself = FParse::Param(FCommandLine::Get(), TEXT("AOEKnight")) ? nullptr : LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Vessel/SK_Vessel_Body.SK_Vessel_Body"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		GetMesh()->SetSkeletalMeshAsset(Himself);
		return;
	}
	bArmoured = true;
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
		if (bArmoured)
		{
			Audio->PlayAt(this, Foot == 0 ? TEXT("armour0") : TEXT("armour1"), GetActorLocation(), 0.22f * Force, 1.f, 0.12f);
		}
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

bool AAOECharacter::SpendAether(float Cost)
{
	if (Staff->GetWeapon() != EAOEWeaponKind::Staff)
	{
		// Steel and string are paid for with breath.
		if (Cost > Attributes->GetStamina())
		{
			return false;
		}
		if (Cost > 0.f)
		{
			ChangeAttribute(UAOEAttributeSet::GetStaminaAttribute(), -Cost);
			StaminaPause = 0.8f;
		}
		AAOEEnemy::MakeNoise(this, GetActorLocation(), this);
		return true;
	}
	const float Real = Cost > 0.f ? Cost * FMath::Max(0.2f, 1.f - Progression->GetStat(EAOEStat::SpellCost, Staff->GetSpell() ? Staff->GetSpell()->School : EAOESkill::Pyromancy)) : Cost;
	if (Real > Attributes->GetAether())
	{
		// Said once in a while, not at every try: he may be holding the button down.
		const APlayerController* Hands = Cast<APlayerController>(GetController());
		if (AAOEHUD* HUD = RefusedWait <= 0.f && Hands ? Hands->GetHUD<AAOEHUD>() : nullptr)
		{
			RefusedWait = 2.5f;
			HUD->ShowMessage(TEXT("Not enough Aether"), 1.4f);
		}
		return false;
	}
	ChangeAttribute(UAOEAttributeSet::GetAetherAttribute(), -Real);
	AAOEEnemy::MakeNoise(this, GetActorLocation(), this);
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
	RefusedWait -= DeltaTime;
	// Well out of reach. They hung so low that a creature's crown could stand right beside one and burn out white (seen in the film of 27 December).
	HeroLight->SetWorldLocation(GetActorLocation() + FRotator(0.0, Camera->GetGroundYaw(), 0.0).RotateVector(FVector(-300.0, -240.0, 430.0)));
	EdgeLight->SetWorldLocation(GetActorLocation() + FRotator(0.0, Camera->GetGroundYaw(), 0.0).RotateVector(FVector(430.0, 220.0, 520.0)));
	if (bDead)
	{
		return;
	}

	ChangeAttribute(UAOEAttributeSet::GetAetherAttribute(), AetherPerSecond * DeltaTime);
	const bool bSprinting = bWantsSprint && !bWinded && !Staff->IsCasting() && GetVelocity().SizeSquared2D() > FMath::Square(RunSpeed * 0.8f);
	NoiseWait -= DeltaTime;
	if (bSprinting && NoiseWait <= 0.f)
	{
		NoiseWait = 0.35f;
		AAOEEnemy::MakeNoise(this, GetActorLocation(), this);
	}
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
		if (UAOEAnimInstance* Animation = DodgeLeft <= 0.f ? Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()) : nullptr; Animation && Animation->HasWeight())
		{
			Animation->StopAction(0.16f);
		}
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
	const bool bWanted = Staff->WantsToFace();
	if (bWanted != bFacingAim)
	{
		bFacingAim = bWanted;
		GetCharacterMovement()->bOrientRotationToMovement = !bWanted;
	}
	if (bWanted)
	{
		const FRotator Goal(0.0, (FindAim() - GetActorLocation()).Rotation().Yaw, 0.0);
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), Goal, DeltaTime, 22.f));
	}
}

FVector AAOECharacter::FindAim() const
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
		Towards = FRotator(0.0, Camera->GetGroundYaw(), 0.0).RotateVector(FVector(StickAim.Y, StickAim.X, 0.0));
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
	// Standing still, he goes where you point.
	DodgeDirection = Wanted.IsNearlyZero() ? (FindAim() - GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, GetActorForwardVector()) : Wanted;
	DodgeLeft = DodgeSeconds;
	DodgeWait = DodgeSeconds + 0.22f;
	SafeLeft = DodgeSeconds * 0.85f;
	StaminaPause = 0.8f;
	ChangeAttribute(UAOEAttributeSet::GetStaminaAttribute(), -DodgeStamina);
	Staff->Interrupt();
	VoidCore->Surge(2.2f);
	AAOEEnemy::MakeNoise(this, GetActorLocation(), this);

	SetActorRotation(FRotator(0.0, DodgeDirection.Rotation().Yaw, 0.0));
	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		// A driving stride, thrown forwards.
		if (Animation->HasWeight())
		{
			// Held near the widest part of the stride, so he leaps it instead of running on the spot.
			Animation->PlayAction(TEXT("Sprint"), 0.5f, 0.06f, 0.16f, EAOEBodyMask::Full, 0.85f, 0.03f);
			Animation->Lunge(DodgeSeconds);
			Animation->Jolt(-DodgeDirection, 3.f);
		}
		else
		{
			Animation->PlayAction(TEXT("Sprint"), 1.25f, 0.05f, 0.20f, EAOEBodyMask::Full, 0.85f, 0.05f);
			Animation->Jolt(-DodgeDirection, 7.f);
		}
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
	if (!bDead && DodgeLeft > 0.f && SafeLeft > 0.f && Rewards.IsReady(EAOEAetherDeed::Dodge, GetWorld()->GetTimeSeconds()))
	{
		// It would have landed.
		ChangeAttribute(UAOEAttributeSet::GetAetherAttribute(), DodgeAether);
	}
	if (bDead || SafeLeft > 0.f)
	{
		return;
	}
	const float Armour = FMath::Max(0.f, Progression->GetStat(EAOEStat::Armour) + Wardrobe->GetArmour());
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
		Animation->GoLimp(FMath::RandRange(1, 9999), 0.4f);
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
	Camera->Snap();
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Attributes->GetMaxHealth());
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetAetherAttribute(), Attributes->GetMaxAether());
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetStaminaAttribute(), Attributes->GetMaxStamina());
	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		Animation->PlayAction(TEXT("GetUp"), 1.4f, 0.f, 0.35f, EAOEBodyMask::Full);
		Animation->WakeUp(0.f);
	}
	VoidCore->Surge(5.f);
}

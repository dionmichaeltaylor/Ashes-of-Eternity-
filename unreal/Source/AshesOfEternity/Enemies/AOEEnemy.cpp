#include "Enemies/AOEEnemy.h"

#include "AbilitySystemComponent.h"
#include "Animation/AOEAnimInstance.h"
#include "AnimationRuntime.h"
#include "Animation/AOEMotionSet.h"
#include "Audio/AOEAudioSubsystem.h"
#include "Characters/AOEAttributeSet.h"
#include "Characters/AOECharacter.h"
#include "Combat/Gore/AOEDismembermentComponent.h"
#include "Combat/Gore/AOEGoreSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/AOEFxSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Progression/AOEProgressionComponent.h"

namespace
{
	constexpr int32 MaxAttackingAtOnce = 2;
	constexpr int32 WoundsOnSkin = 4;
	constexpr float LieSeconds = 14.f;
	constexpr float SinkSeconds = 2.4f;
	const FName MotionNames[] = { TEXT("Idle"), TEXT("Walk"), TEXT("Run"), TEXT("Stagger"), TEXT("FallBack"), TEXT("FallForward"), TEXT("GetUp") };
}

AAOEEnemy::AAOEEnemy()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(36.f, 90.f);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -90.0), FRotator(0.0, -90.0, 0.0));
	GetMesh()->SetAnimInstanceClass(UAOEAnimInstance::StaticClass());
	// Spells find limbs by the bones they pass through.
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bRunPhysicsWithNoController = true;
	Movement->bOrientRotationToMovement = false;
	Movement->MaxAcceleration = 1400.f;
	Movement->BrakingDecelerationWalking = 900.f;
	Movement->bUseRVOAvoidance = true;
	Movement->AvoidanceConsiderationRadius = 160.f;
	bUseControllerRotationYaw = false;

	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	Attributes = CreateDefaultSubobject<UAOEAttributeSet>(TEXT("Attributes"));
	Dismemberment = CreateDefaultSubobject<UAOEDismembermentComponent>(TEXT("Dismemberment"));
}

UAbilitySystemComponent* AAOEEnemy::GetAbilitySystemComponent() const
{
	return AbilitySystem;
}

UAOEAnimInstance* AAOEEnemy::GetAnimation() const
{
	return Cast<UAOEAnimInstance>(GetMesh()->GetAnimInstance());
}

void AAOEEnemy::BeginPlay()
{
	if (!Definition)
	{
		Definition = UAOEEnemyDefinition::CreateHusk(this);
	}
	if (USkeletalMesh* Model = Definition->Mesh.LoadSynchronous())
	{
		GetMesh()->SetSkeletalMeshAsset(Model);
	}
	else
	{
		UE_LOG(LogAOE, Warning, TEXT("%s has no body yet. Run Tools/setup_project.py in the editor."), *Definition->DisplayName.ToString());
	}
	if (!GetMesh()->GetSkeletalMeshAsset())
	{
		StandIn = NewObject<UStaticMeshComponent>(this);
		StandIn->SetupAttachment(GetRootComponent());
		StandIn->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
		StandIn->SetRelativeScale3D(FVector(0.42, 0.42, 1.76));
		StandIn->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		StandIn->RegisterComponent();
	}
	if (Definition->Gore)
	{
		Dismemberment->SetProfile(Definition->Gore);
	}
	Super::BeginPlay();

	AbilitySystem->InitAbilityActorInfo(this, this);
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetMaxHealthAttribute(), Definition->Health);
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Definition->Health);
	for (int32 Index = 0; Index < GetMesh()->GetNumMaterials(); ++Index)
	{
		if (UMaterialInstanceDynamic* Own = GetMesh()->CreateAndSetMaterialInstanceDynamic(Index))
		{
			Skin.Add(Own);
		}
	}
	// Marks belong on the ground. On a moving body they would slide.
	GetMesh()->SetReceivesDecals(false);
	Dismemberment->OnLimbLost.AddUniqueDynamic(this, &AAOEEnemy::HandleLimbLost);

	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		TArray<FName> Names(MotionNames, UE_ARRAY_COUNT(MotionNames));
		for (const FAOEEnemyAttack& Attack : Definition->Attacks)
		{
			Names.AddUnique(Attack.Motion);
		}
		Animation->SetMotions(UAOEMotionSet::LoadFolder(this, Definition->MotionFolder, Definition->MotionPrefix, Names));
		Animation->WalkStride = Definition->WalkStrideMetres;
		Animation->RunStride = Definition->RunStrideMetres;
		Animation->RunSpeed = Definition->ChaseSpeed * 0.85f;
	}
	Home = LastLocation = WanderPoint = GetActorLocation();
	Side = FMath::RandBool() ? 1.f : -1.f;
	Boredom = FMath::FRandRange(1.f, 5.f);
}

float AAOEEnemy::GetHealthShare() const
{
	return Attributes->GetHealth() / FMath::Max(Attributes->GetMaxHealth(), 1.f);
}

FVector AAOEEnemy::GetAimPoint() const
{
	return GetActorLocation() + FVector(0.0, 0.0, 25.0);
}

void AAOEEnemy::Enter(EAOEEnemyState NewState)
{
	State = NewState;
	StateTime = 0.f;
	bLanded = false;
}

void AAOEEnemy::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (HeldUntil > 0.0 && GetWorld()->GetTimeSeconds() >= HeldUntil)
	{
		HeldUntil = 0.0;
		CustomTimeDilation = 1.f;
	}
	StateTime += DeltaTime;
	SinceHurt += DeltaTime;
	Steady -= DeltaTime;
	Cooldown -= DeltaTime;
	if (FlashLeft > 0.f)
	{
		FlashLeft = FMath::Max(0.f, FlashLeft - DeltaTime * 7.f);
		GetMesh()->SetScalarParameterValueOnMaterials(TEXT("HitFlash"), FlashLeft);
	}
	TickBurning(DeltaTime);

	switch (State)
	{
	case EAOEEnemyState::Idle: TickIdle(DeltaTime); break;
	case EAOEEnemyState::Chase: TickChase(DeltaTime); break;
	case EAOEEnemyState::WindUp: TickWindUp(DeltaTime); break;
	case EAOEEnemyState::Strike: TickStrike(DeltaTime); break;
	case EAOEEnemyState::Stagger:
		if (UAOEAnimInstance* Animation = GetAnimation())
		{
			// Thrown off balance in an instant, and slow to find it again.
			Animation->SetActionRate(StateTime < 0.16f ? 1.75f : 0.62f);
		}
		if (StateTime > 0.62f)
		{
			Enter(EAOEEnemyState::Chase);
			Cooldown = FMath::Max(Cooldown, 0.35f);
		}
		break;
	case EAOEEnemyState::Dead: TickDead(DeltaTime); break;
	}
}

bool AAOEEnemy::CanSee(const APawn* Who) const
{
	const FVector To = Who->GetActorLocation() - GetActorLocation();
	const double Distance = To.Size2D();
	if (Distance < Definition->HearingRange)
	{
		return true;
	}
	if (Distance > Definition->SightRange || FVector::DotProduct(To.GetSafeNormal2D(), GetActorForwardVector()) < FMath::Cos(FMath::DegreesToRadians(Definition->SightAngle)))
	{
		return false;
	}
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOESight), false, this);
	Params.AddIgnoredActor(Who);
	return !GetWorld()->LineTraceSingleByChannel(Hit, GetPawnViewLocation(), Who->GetPawnViewLocation(), ECC_Visibility, Params);
}

void AAOEEnemy::Alert(APawn* Who)
{
	if (State != EAOEEnemyState::Idle || !Who)
	{
		return;
	}
	Target = Who;
	Enter(EAOEEnemyState::Chase);
	Cooldown = FMath::FRandRange(0.4f, 1.0f);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this); Audio && Definition->Voices.Num() > 0)
	{
		Audio->PlayAt(this, Definition->Voices[FMath::RandRange(0, Definition->Voices.Num() - 1)], GetAimPoint(), 0.9f);
	}
	for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
	{
		if (*It != this && It->State == EAOEEnemyState::Idle && FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) < Definition->AlertRange)
		{
			It->Alert(Who);
		}
	}
}

void AAOEEnemy::TurnTowards(const FVector& Point, float DegreesPerSecond, float DeltaTime)
{
	const FVector To = Point - GetActorLocation();
	if (To.SizeSquared2D() > 1.0)
	{
		const FRotator Wanted(0.0, To.Rotation().Yaw, 0.0);
		SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), Wanted, DeltaTime, DegreesPerSecond));
	}
}

void AAOEEnemy::Walk(const FVector& Direction, float Speed)
{
	GetCharacterMovement()->MaxWalkSpeed = Speed;
	AddMovementInput(Direction.GetSafeNormal2D(), 1.f, true);
}

void AAOEEnemy::TickIdle(float DeltaTime)
{
	if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0); Player && CanSee(Player))
	{
		const IAOEDamageable* Living = Cast<IAOEDamageable>(Player);
		if (!Living || Living->IsAlive())
		{
			Alert(Player);
			return;
		}
	}
	Boredom -= DeltaTime;
	if (Boredom < 0.f)
	{
		Boredom = FMath::FRandRange(3.f, 7.f);
		const FVector2D Step = FMath::RandPointInCircle(220.f);
		WanderPoint = Home + FVector(Step.X, Step.Y, 0.0);
	}
	const FVector To = WanderPoint - GetActorLocation();
	if (To.SizeSquared2D() > FMath::Square(45.0) && Boredom > 1.f)
	{
		TurnTowards(WanderPoint, 110.f, DeltaTime);
		Walk(GetActorForwardVector(), Definition->WanderSpeed);
	}
}

bool AAOEEnemy::IsMyTurn() const
{
	int32 Attacking = 0;
	for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
	{
		if (*It != this && (It->State == EAOEEnemyState::WindUp || It->State == EAOEEnemyState::Strike))
		{
			++Attacking;
		}
	}
	return Attacking < MaxAttackingAtOnce;
}

void AAOEEnemy::ChooseAttack(float Distance)
{
	TArray<int32, TInlineAllocator<8>> Usable;
	for (int32 Index = 0; Index < Definition->Attacks.Num(); ++Index)
	{
		if (Distance < Definition->Attacks[Index].Range * 0.92f)
		{
			Usable.Add(Index);
		}
	}
	if (Usable.IsEmpty())
	{
		return;
	}
	AttackIndex = Usable[FMath::RandRange(0, Usable.Num() - 1)];
	const FAOEEnemyAttack& Attack = Definition->Attacks[AttackIndex];
	Enter(EAOEEnemyState::WindUp);
	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		// The recording is slowed or hurried so its blow lands when the warning ends.
		Animation->PlayAction(Attack.Motion, Attack.MotionHit / Attack.WindUp, 0.12f, 0.25f, EAOEBodyMask::Full);
	}
	if (FMath::FRand() < 0.4f)
	{
		if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this); Audio && Definition->Voices.Num() > 0)
		{
			Audio->PlayAt(this, Definition->Voices[FMath::RandRange(0, Definition->Voices.Num() - 1)], GetAimPoint(), 0.5f, Attack.bHeavy ? 0.8f : 1.2f);
		}
	}
}

void AAOEEnemy::TickChase(float DeltaTime)
{
	APawn* Player = Target.Get();
	const IAOEDamageable* Living = Cast<IAOEDamageable>(Player);
	const FVector To = Player ? Player->GetActorLocation() - GetActorLocation() : FVector::ZeroVector;
	const float Distance = static_cast<float>(To.Size2D());
	if (!Player || (Living && !Living->IsAlive()) || Distance > Definition->LoseRange)
	{
		Target = nullptr;
		Home = WanderPoint = GetActorLocation();
		Enter(EAOEEnemyState::Idle);
		return;
	}

	TurnTowards(Player->GetActorLocation(), 260.f, DeltaTime);
	const float Facing = static_cast<float>(FVector::DotProduct(To.GetSafeNormal2D(), GetActorForwardVector()));
	float Nearest = 160.f;
	for (const FAOEEnemyAttack& Attack : Definition->Attacks)
	{
		Nearest = FMath::Max(Nearest, Attack.Range);
	}
	const bool bTurn = IsMyTurn();
	if (bTurn && Cooldown <= 0.f && Facing > 0.82f && Distance < Nearest * 0.92f)
	{
		ChooseAttack(Distance);
		if (State == EAOEEnemyState::WindUp)
		{
			return;
		}
	}

	const FVector Ahead = To.GetSafeNormal2D();
	const FVector Across = FVector::CrossProduct(FVector::UpVector, Ahead) * Side;
	GoRound -= DeltaTime;
	if (GoRound > 0.f)
	{
		Walk(Across + Ahead * 0.35, Definition->ChaseSpeed * 0.8f);
	}
	else if (Distance > Nearest * (bTurn ? 0.62f : 1.9f))
	{
		Walk(Ahead, Definition->ChaseSpeed);
	}
	else if (!bTurn)
	{
		// Not its turn: round to the side, holding its distance.
		const float Keep = FMath::Clamp((Distance - Nearest * 1.6f) * 0.01f, -0.8f, 0.8f);
		Walk(Across + Ahead * Keep, Definition->ChaseSpeed * 0.42f);
	}

	// Walking into something and getting nowhere: try going round it, one way and then the other.
	const double Moved = FVector::Dist2D(GetActorLocation(), LastLocation);
	LastLocation = GetActorLocation();
	const bool bTrying = GetCharacterMovement()->GetCurrentAcceleration().SizeSquared2D() > 1.0;
	Stuck = bTrying && Moved < Definition->ChaseSpeed * 0.25f * DeltaTime ? Stuck + DeltaTime : FMath::Max(0.f, Stuck - DeltaTime * 2.f);
	if (Stuck > 0.4f)
	{
		Stuck = 0.f;
		if (GoRound > 0.f)
		{
			Side = -Side;
		}
		GoRound = 1.1f;
	}
}

void AAOEEnemy::TickWindUp(float DeltaTime)
{
	const FAOEEnemyAttack& Attack = Definition->Attacks[AttackIndex];
	if (const APawn* Player = Target.Get())
	{
		// It follows you at first and then commits, which is the moment to step aside.
		TurnTowards(Player->GetActorLocation(), StateTime < Attack.WindUp * 0.6f ? 200.f : 30.f, DeltaTime);
	}
	if (StateTime > Attack.WindUp - 0.14f && !bLanded)
	{
		bLanded = true;
		GetCharacterMovement()->Velocity += GetActorForwardVector() * Attack.Lunge;
	}
	if (StateTime >= Attack.WindUp)
	{
		Enter(EAOEEnemyState::Strike);
		Land();
	}
}

void AAOEEnemy::Land()
{
	const FAOEEnemyAttack& Attack = Definition->Attacks[AttackIndex];
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("staff"), GetAimPoint(), 0.45f, Attack.bHeavy ? 0.8f : 1.3f);
	}
	APawn* Player = Target.Get();
	IAOEDamageable* Living = Cast<IAOEDamageable>(Player);
	if (!Living || !Living->IsAlive())
	{
		return;
	}
	const FVector To = Player->GetActorLocation() - GetActorLocation();
	const bool bReached = To.Size2D() < Attack.Range * 1.1f && FMath::Abs(To.Z) < 150.0;
	const bool bInFront = FVector::DotProduct(To.GetSafeNormal2D(), GetActorForwardVector()) > FMath::Cos(FMath::DegreesToRadians(Attack.Arc));
	if (bReached && bInFront)
	{
		FAOEHit Blow;
		Blow.Damage = Attack.Damage;
		Blow.Direction = To.GetSafeNormal2D();
		Blow.Push = Attack.bHeavy ? 520.f : 220.f;
		Blow.bStagger = Attack.bHeavy;
		Blow.Source = this;
		Living->ReceiveHit(Blow);
	}
}

void AAOEEnemy::TickStrike(float DeltaTime)
{
	if (StateTime > Definition->Attacks[AttackIndex].Recovery)
	{
		Enter(EAOEEnemyState::Chase);
		Cooldown = FMath::FRandRange(0.3f, 1.1f);
		Side = FMath::RandBool() ? 1.f : -1.f;
	}
}

void AAOEEnemy::TickBurning(float DeltaTime)
{
	if (Burning <= 0.f)
	{
		return;
	}
	Burning -= DeltaTime;
	BurnTick -= DeltaTime;
	GetMesh()->SetScalarParameterValueOnMaterials(TEXT("Burn"), FMath::Clamp(Burning, 0.f, 1.f));
	FlameTick -= DeltaTime;
	if (UAOEFxSubsystem* Fx = FlameTick <= 0.f ? UAOEFxSubsystem::Get(this) : nullptr)
	{
		// Small and often, all over him, dying down as it runs out. Only what is seen; the harm keeps its own time below.
		const float Fierce = FMath::Clamp(Burning * 0.7f, 0.25f, 1.f);
		FlameTick = FMath::Lerp(0.22f, 0.11f, Fierce);
		static const FName Places[] = { TEXT("spine_03"), TEXT("spine_01"), TEXT("lowerarm_l"), TEXT("lowerarm_r"), TEXT("head"), TEXT("thigh_l") };
		FAOEFxBurst Lick;
		Lick.Kind = EAOEFxKind::Flame;
		Lick.Count = 1;
		Lick.ConeDegrees = 25.f;
		Lick.Speed = 40.f;
		Lick.Rise = 60.f;
		Lick.Radius = 5.f;
		Lick.SizeStart = 30.f + 26.f * Fierce;
		Lick.SizeEnd = 24.f + 20.f * Fierce;
		Lick.Life = 0.45f;
		const FVector Around = GetActorRotation().RotateVector(FVector(FMath::FRandRange(-16.f, 16.f), FMath::FRandRange(-26.f, 26.f), FMath::FRandRange(-62.f, 42.f)));
		Fx->Burst(StandIn && IsAlive() ? GetActorLocation() + Around : GetMesh()->GetBoneLocation(Places[FMath::RandRange(0, UE_ARRAY_COUNT(Places) - 1)]), Lick);
		if (FMath::FRand() < 0.12f)
		{
			FAOEFxBurst Smoke;
			Smoke.Kind = EAOEFxKind::Smoke;
			Smoke.Count = 1;
			Smoke.Speed = 25.f;
			Smoke.Rise = 60.f;
			Smoke.SizeStart = 16.f;
			Smoke.SizeEnd = 60.f;
			Smoke.Life = 1.5f;
			Smoke.Colour = FLinearColor(0.030f, 0.027f, 0.025f, 0.28f);
			Fx->Burst(GetActorLocation() + FVector(0.0, 0.0, 50.0), Smoke);
		}
	}
	if (BurnTick > 0.f)
	{
		return;
	}
	BurnTick = 0.25f;
	if (IsAlive())
	{
		FAOEHit Sting;
		Sting.Damage = 2.5f;
		Sting.Direction = FVector::UpVector;
		const float Left = Attributes->GetHealth() - Sting.Damage;
		AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Left);
		SinceHurt = 0.f;
		if (Left <= 0.f)
		{
			Die(Sting);
		}
	}
}

void AAOEEnemy::ReceiveHit(const FAOEHit& Hit)
{
	if (!IsAlive())
	{
		return;
	}
	APawn* Attacker = Cast<APawn>(Hit.Source.Get());
	Alert(Attacker);
	if (const AAOECharacter* Player = Cast<AAOECharacter>(Attacker); Player && Hit.School != EAOESkill::None)
	{
		Player->GetProgression()->AddSkillXP(Hit.School, Hit.Damage * 0.15f);
	}
	SinceHurt = 0.f;
	FlashLeft = 1.f;
	Burning = FMath::Max(Burning, Hit.BurnSeconds);

	const float Left = Attributes->GetHealth() - Hit.Damage;
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Left);
	const float Share = Hit.Damage / FMath::Max(Attributes->GetMaxHealth(), 1.f);

	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		Animation->Flinch(Hit.Bone, Hit.Direction, Hit.bStagger ? 1.f : FMath::Min(1.f, 0.15f + 2.6f * Share));
	}
	GetCharacterMovement()->AddImpulse(Hit.Direction.GetSafeNormal2D() * Hit.Push * Definition->PushTaken, true);
	if (UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>())
	{
		// Most of it goes on the way the blow was going. From the front, some comes back.
		const FVector At = Hit.Point.IsNearlyZero() ? GetAimPoint() - Hit.Direction.GetSafeNormal2D() * 14.0 : Hit.Point;
		const float Force = Hit.bStagger ? 1.f : FMath::Clamp(0.18f + 2.4f * Share, 0.f, 1.f);
		Gore->Wound(Dismemberment->GetProfile(), At + Hit.Direction.GetSafeNormal() * 12.0, Hit.Direction + FVector(0.0, 0.0, 0.22), Force);
		OpenWound(At, Hit.Bone, Force);
		Hold(0.035f + 0.065f * Force);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, Left <= 0.f ? TEXT("gore") : TEXT("hit"), GetAimPoint(), 0.7f);
	}
	Dismemberment->DamageLimb(Hit.Bone.IsNone() ? FName(TEXT("spine_03")) : Hit.Bone, Hit.Damage, Hit.Direction, Hit.BurstBonus);

	if (Left <= 0.f)
	{
		Die(Hit);
		return;
	}
	if (Steady <= 0.f && (Hit.bStagger || Hit.Damage >= Definition->Poise))
	{
		// Away from the blow, whichever way that is for the body.
		const bool bFromBehind = FVector::DotProduct(Hit.Direction, GetActorForwardVector()) > 0.2;
		Enter(EAOEEnemyState::Stagger);
		Steady = 1.35f;
		AttackIndex = INDEX_NONE;
		if (UAOEAnimInstance* Animation = GetAnimation())
		{
			// The first half second of a real fall: the step he takes to stay up.
			Animation->PlayAction(bFromBehind ? TEXT("FallForward") : TEXT("FallBack"), 0.85f, 0.05f, 0.30f, EAOEBodyMask::Full, FMath::Clamp(0.55f + Share, 0.6f, 0.95f), 0.06f);
		}
	}
}

void AAOEEnemy::Hold(float Seconds)
{
	HeldUntil = FMath::Max(HeldUntil, GetWorld()->GetTimeSeconds() + Seconds);
	CustomTimeDilation = 0.04f;
}

void AAOEEnemy::OpenWound(const FVector& Point, FName Bone, float Force)
{
	const USkeletalMesh* Model = GetMesh()->GetSkeletalMeshAsset();
	if (!Model || Skin.IsEmpty() || UAOEGoreSubsystem::GetGoreLevel() == EAOEGoreLevel::Off)
	{
		return;
	}
	const FName Nearest = Bone.IsNone() || GetMesh()->GetBoneIndex(Bone) == INDEX_NONE ? GetMesh()->FindClosestBone(Point) : Bone;
	const int32 Index = Model->GetRefSkeleton().FindBoneIndex(Nearest);
	if (Index == INDEX_NONE)
	{
		return;
	}
	// The place on the body as it was modelled, before any movement, so the wound stays where it was made.
	const FVector Local = GetMesh()->GetSocketTransform(Nearest).InverseTransformPosition(Point);
	const FVector Modelled = FAnimationRuntime::GetComponentSpaceTransformRefPose(Model->GetRefSkeleton(), Index).TransformPosition(Local.GetClampedToMaxSize(26.0));
	const FLinearColor Value(static_cast<float>(Modelled.X), static_cast<float>(Modelled.Y), static_cast<float>(Modelled.Z), 6.f + 13.f * Force);
	const FName Name(*FString::Printf(TEXT("Wound%d"), NextWound));
	NextWound = (NextWound + 1) % WoundsOnSkin;
	for (UMaterialInstanceDynamic* Own : Skin)
	{
		Own->SetVectorParameterValue(Name, Value);
	}
}

void AAOEEnemy::TickDead(float DeltaTime)
{
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.0, FallYaw, 0.0), DeltaTime, 5.f));
	if (!bPooled && StateTime > 1.25f)
	{
		bPooled = true;
		if (UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>())
		{
			Gore->Pool(StandIn ? GetActorLocation() : GetMesh()->GetBoneLocation(TEXT("spine_02")), FMath::FRandRange(62.f, 88.f));
		}
	}
	if (GetLifeSpan() < SinkSeconds)
	{
		GetMesh()->AddWorldOffset(FVector(0.0, 0.0, -26.0 * DeltaTime));
	}
}

void AAOEEnemy::HandleLimbLost(FName Limb, EAOELimbFate Fate, bool bFatal)
{
	if (bFatal && IsAlive())
	{
		FAOEHit Last;
		Last.Direction = -GetActorForwardVector();
		Last.Source = Target.Get();
		AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), 0.f);
		Die(Last);
	}
}

void AAOEEnemy::Die(const FAOEHit& Hit)
{
	Enter(EAOEEnemyState::Dead);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (StandIn)
	{
		StandIn->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -70.0), FRotator(88.0, 0.0, 0.0));
	}
	const bool bForwards = FVector::DotProduct(Hit.Direction, GetActorForwardVector()) > 0.0;
	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		Animation->PlayAction(bForwards ? TEXT("FallForward") : TEXT("FallBack"), 1.05f, 0.10f, 0.2f, EAOEBodyMask::Full, 1.f, 0.05f, true);
		Animation->SetHands(FAOEHandTarget(), FAOEHandTarget());
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("gore"), GetAimPoint(), 0.8f);
	}
	if (const AAOECharacter* Player = Cast<AAOECharacter>(Target.Get()))
	{
		Player->GetProgression()->AddXP(Definition->Experience);
	}
	// Turned by the blow as it goes down, so a crowd never falls like dominoes.
	const FVector Flat = Hit.Direction.GetSafeNormal2D();
	FallYaw = static_cast<float>(((Flat.IsNearlyZero() ? GetActorForwardVector() : Flat) * (bForwards ? 1.0 : -1.0)).Rotation().Yaw) + FMath::FRandRange(-22.f, 22.f);
	GetCharacterMovement()->BrakingDecelerationWalking = 620.f;
	Hold(0.09f);
	SetLifeSpan(LieSeconds);
	if (UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>())
	{
		Gore->LayDown(this);
	}
}

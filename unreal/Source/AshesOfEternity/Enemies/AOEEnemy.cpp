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
#include "World/AOEWays.h"

namespace
{
	constexpr int32 WoundsOnSkin = 4;
	constexpr float SinkSeconds = 2.4f;
	/** How long before the blow the body starts to go with it. */
	constexpr float LungeLead = 0.14f;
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
		GetMesh()->SetForcedLOD(Definition->bWhole ? 1 : 0);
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
	GetMesh()->SetRelativeScale3D(FVector(Definition->BodyScale));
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
	// The lamps that follow the hero find it as well when it is close to him: what he fights must be seen, however dark the corner.
	GetMesh()->SetLightingChannels(true, true, false);
	Dismemberment->OnLimbLost.AddUniqueDynamic(this, &AAOEEnemy::HandleLimbLost);

	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		TArray<FName> Names(MotionNames, UE_ARRAY_COUNT(MotionNames));
		for (const FAOEEnemyAttack& Attack : Definition->Attacks)
		{
			Names.AddUnique(Attack.Motion);
		}
		Animation->SetMotions(UAOEMotionSet::LoadFolder(this, Definition->MotionFolder, Definition->MotionPrefix, Names));
		Animation->WalkStride = Definition->WalkStrideMetres * Definition->BodyScale;
		Animation->RunStride = Definition->RunStrideMetres * Definition->BodyScale;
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
	bStruck = false;
	Arrived = 0.f;
	if (UAOEAnimInstance* Animation = NewState == EAOEEnemyState::Idle || NewState == EAOEEnemyState::Dead ? GetAnimation() : nullptr)
	{
		Animation->SetLook(0.f, 0.f);
	}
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
	TickBleeding(DeltaTime);

	switch (State)
	{
	case EAOEEnemyState::Idle: TickIdle(DeltaTime); break;
	case EAOEEnemyState::Notice: TickNotice(DeltaTime); break;
	case EAOEEnemyState::Investigate: TickInvestigate(DeltaTime); break;
	case EAOEEnemyState::Chase: TickChase(DeltaTime); break;
	case EAOEEnemyState::WindUp: TickWindUp(DeltaTime); break;
	case EAOEEnemyState::Strike: TickStrike(DeltaTime); break;
	case EAOEEnemyState::Stagger:
		if (UAOEAnimInstance* Animation = GetAnimation())
		{
			// Thrown off balance in an instant, and slow to find it again.
			Animation->SetActionRate(StateTime < 0.16f ? 1.75f : 0.62f);
			if (StateTime > Definition->StaggerSeconds - 0.32f && StateTime - DeltaTime <= Definition->StaggerSeconds - 0.32f)
			{
				Animation->StopAction(0.30f); // On his own two feet again before he takes a step.
			}
		}
		if (StateTime > Definition->StaggerSeconds)
		{
			Enter(EAOEEnemyState::Chase);
			Cooldown = FMath::Max(Cooldown, 0.35f);
		}
		break;
	case EAOEEnemyState::Dead: TickDead(DeltaTime); break;
	}
}

bool AAOEEnemy::IsLaneClear(const FVector& To) const
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOELane), false, this);
	FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
	const FVector From = GetActorLocation() + FVector(0.0, 0.0, 10.0);
	return !GetWorld()->SweepTestByObjectType(From, FVector(To.X, To.Y, From.Z), FQuat::Identity, Solid, FCollisionShape::MakeSphere(24.f), Params);
}

void AAOEEnemy::Voice(float Loud, float Pitch) const
{
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this); Audio && Definition->Voices.Num() > 0)
	{
		Audio->PlayAt(this, Definition->Voices[FMath::RandRange(0, Definition->Voices.Num() - 1)], GetAimPoint(), Loud, Pitch);
	}
}

void AAOEEnemy::Scuff(const FVector& Where, const FVector& Way, int32 Count) const
{
	if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this))
	{
		FAOEFxBurst Ash;
		Ash.Kind = EAOEFxKind::Smoke;
		Ash.Count = Count;
		Ash.Direction = Way + FVector(0.0, 0.0, 0.35);
		Ash.ConeDegrees = 35.f;
		Ash.Speed = 70.f;
		Ash.Rise = 14.f;
		Ash.Radius = 9.f;
		Ash.SizeStart = 9.f;
		Ash.SizeEnd = 46.f;
		Ash.Life = 0.9f;
		Ash.Colour = FLinearColor(0.115f, 0.102f, 0.090f, 0.34f);
		Fx->Burst(Where, Ash);
	}
}

void AAOEEnemy::Watch(const FVector& Point)
{
	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		const FVector To = GetActorTransform().InverseTransformVectorNoScale(Point - GetActorLocation());
		const float Left = -static_cast<float>(FMath::Atan2(To.Y, To.X));
		Animation->SetLook(FMath::Clamp(Left, -1.15f, 1.15f), -Definition->HeadLift);
	}
}

void AAOEEnemy::MakeNoise(const UObject* WorldContext, const FVector& Where, AActor* Maker)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	for (TActorIterator<AAOEEnemy> It(World); World && It; ++It)
	{
		if (*It != Maker)
		{
			It->Hear(Where);
		}
	}
}

void AAOEEnemy::Hear(const FVector& Where)
{
	if (!Definition || !Definition->bNeedsNoise || !IsAlive() || bLying || FVector::DistSquared2D(Where, GetActorLocation()) > FMath::Square(Definition->HearingRange))
	{
		return;
	}
	if (State != EAOEEnemyState::Idle && State != EAOEEnemyState::Investigate)
	{
		return;
	}
	// A house in the way swallows it. A fence or a barrel does not.
	FHitResult Wall;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEHearing), false, this);
	const FVector Above(0.0, 0.0, 110.0);
	if (GetWorld()->LineTraceSingleByObjectType(Wall, GetActorLocation() + Above, Where + Above, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
	{
		return;
	}
	LastKnown = Where;
	if (State == EAOEEnemyState::Idle)
	{
		Voice(0.35f, 1.1f);
		Enter(EAOEEnemyState::Investigate);
	}
	Arrived = 0.f;
}

void AAOEEnemy::TickNotice(float DeltaTime)
{
	const APawn* Player = Target.Get();
	if (!Player)
	{
		Enter(EAOEEnemyState::Idle);
		return;
	}
	Watch(Player->GetActorLocation());
	if (StateTime > Definition->NoticeSeconds * 0.5f)
	{
		TurnTowards(Player->GetActorLocation(), Definition->TurnSpeed * 0.6f, DeltaTime);
	}
	if (StateTime >= Definition->NoticeSeconds)
	{
		Enter(EAOEEnemyState::Chase);
		Unseen = 0.f;
		bSees = true;
		LastKnown = Player->GetActorLocation();
	}
}

void AAOEEnemy::TickInvestigate(float DeltaTime)
{
	if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0); Player && (!bTask || TaskNotices < 0.f || FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) < TaskNotices) && CanSee(Player))
	{
		const IAOEDamageable* Living = Cast<IAOEDamageable>(Player);
		if (!Living || Living->IsAlive())
		{
			Alert(Player);
			return;
		}
	}
	const FVector To = LastKnown - GetActorLocation();
	// Close enough, or it has been trying for too long: there may be a wall in front of the place.
	if (Arrived <= 0.f && To.SizeSquared2D() > FMath::Square(90.0) && StateTime < 9.f)
	{
		Watch(LastKnown);
		TurnTowards(LastKnown, Definition->TurnSpeed, DeltaTime);
		const double Facing = FVector::DotProduct(To.GetSafeNormal2D(), GetActorForwardVector());
		if (Facing > 0.3)
		{
			Walk(GetActorForwardVector(), Definition->ApproachSpeed > 0.f ? Definition->ApproachSpeed : Definition->WanderSpeed);
		}
		return;
	}
	Arrived += DeltaTime;
	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		// Slowly one way, then the other.
		Animation->SetLook(FMath::Sin(Arrived / FMath::Max(Definition->InvestigatePause, 0.1f) * UE_TWO_PI) * 0.85f, 0.f);
	}
	if (Arrived > Definition->InvestigatePause)
	{
		Enter(EAOEEnemyState::Idle);
		WanderPoint = Home;
		Boredom = 6.f;
	}
}

bool AAOEEnemy::CanSee(const APawn* Who) const
{
	const FVector To = Who->GetActorLocation() - GetActorLocation();
	const double Distance = To.Size2D();
	if (!Definition->bNeedsNoise && Distance < Definition->HearingRange)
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
	if ((State != EAOEEnemyState::Idle && State != EAOEEnemyState::Investigate) || !Who)
	{
		return;
	}
	if (bLying)
	{
		// It only stirs: getting up takes it a moment.
		RiseIn = RiseIn < 0.f ? 0.05f : RiseIn;
		return;
	}
	if (TaskLands > 0.f)
	{
		TaskLands = -1.f;
		if (UAOEAnimInstance* Animation = GetAnimation())
		{
			Animation->StopAction(0.2f);
		}
	}
	Target = Who;
	LastKnown = Who->GetActorLocation();
	Unseen = 0.f;
	bSees = true;
	Enter(Definition->NoticeSeconds > 0.f ? EAOEEnemyState::Notice : EAOEEnemyState::Chase);
	Cooldown = FMath::FRandRange(0.4f, 1.0f);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this); Audio && Definition->Voices.Num() > 0)
	{
		Audio->PlayAt(this, Definition->Voices[FMath::RandRange(0, Definition->Voices.Num() - 1)], GetAimPoint(), 0.9f);
	}
	for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
	{
		// Whoever was sent to break something down keeps to it, whatever is shouted.
		if (*It != this && It->State == EAOEEnemyState::Idle && !(It->bTask && It->TaskNotices >= 0.f) && FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) < Definition->AlertRange)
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

void AAOEEnemy::LeaveFor(const FVector& Stand, const FVector& At, TFunction<void()> OnBlow)
{
	Target = nullptr;
	Enter(EAOEEnemyState::Idle);
	SetTask(Stand, At, MoveTemp(OnBlow), 0.f);
}

void AAOEEnemy::SetTask(const FVector& Stand, const FVector& At, TFunction<void()> OnBlow, float Notices)
{
	bTask = true;
	TaskNotices = Notices;
	TaskStand = Stand;
	TaskAt = At;
	TaskBlow = MoveTemp(OnBlow);
	TaskWait = FMath::FRandRange(0.2f, 1.2f);
	TaskLands = -1.f;
}

void AAOEEnemy::DropTask()
{
	bTask = false;
	TaskBlow = nullptr;
	TaskLands = -1.f;
}

void AAOEEnemy::TickTask(float DeltaTime)
{
	const FVector Here = GetActorLocation();
	if (FVector::Dist2D(Here, TaskStand) > (TaskLands > 0.f ? 90.0 : 45.0))
	{
		// On its way there, round what stands between.
		DetourAge += DeltaTime;
		LaneTick -= DeltaTime;
		if (LaneTick <= 0.f)
		{
			LaneTick = 0.3f;
			if (IsLaneClear(TaskStand))
			{
				Detour.Reset();
			}
			else if (DetourAge > (Detour.IsEmpty() ? 0.6f : 4.f) && AOEWays::TakeTurn())
			{
				DetourAge = 0.f;
				Detour = AOEWays::Find(*GetWorld(), Here, TaskStand, 420);
			}
		}
		while (!Detour.IsEmpty() && FVector::Dist2D(Detour[0], Here) < 60.0)
		{
			Detour.RemoveAt(0);
		}
		const FVector Mark = Detour.IsEmpty() ? TaskStand : Detour[0];
		TurnTowards(Mark, Definition->TurnSpeed, DeltaTime);
		const float Facing = static_cast<float>(FVector::DotProduct((Mark - Here).GetSafeNormal2D(), GetActorForwardVector()));
		if (Facing > 0.2f)
		{
			Walk(GetActorForwardVector(), Definition->ChaseSpeed * 0.8f * FMath::Clamp(Facing, 0.3f, 1.f));
		}
		return;
	}
	TurnTowards(TaskAt, 200.f, DeltaTime);
	if (TaskLands > 0.f)
	{
		TaskLands -= DeltaTime;
		if (TaskLands <= 0.f)
		{
			if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
			{
				Audio->PlayAt(this, TEXT("wood"), TaskAt, 0.85f, FMath::FRandRange(0.75f, 1.05f));
			}
			if (TaskBlow)
			{
				TaskBlow();
			}
		}
		return;
	}
	TaskWait -= DeltaTime;
	if (TaskWait <= 0.f && Definition->Attacks.Num() > 0)
	{
		const FAOEEnemyAttack& Attack = Definition->Attacks[0];
		if (UAOEAnimInstance* Animation = GetAnimation())
		{
			Animation->PlayAction(Attack.Motion, Attack.MotionHit / Attack.WindUp, 0.12f, 0.25f, EAOEBodyMask::Full);
		}
		TaskLands = Attack.WindUp;
		TaskWait = FMath::FRandRange(1.1f, 2.1f);
	}
}

void AAOEEnemy::PlayDead(float Notices)
{
	bLying = true;
	bRising = false;
	RiseIn = -1.f;
	LyingNotices = Notices;
	// One steps over the dead.
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	if (UAOEAnimInstance* Animation = GetAnimation())
	{
		Animation->PlayAction(FMath::RandBool() ? TEXT("FallForward") : TEXT("FallBack"), 60.f, 0.f, 0.3f, EAOEBodyMask::Full, 1.f, 0.05f, true);
	}
	GetMesh()->SetScalarParameterValueOnMaterials(TEXT("EyeGlow"), 0.f);
}

void AAOEEnemy::TickLying(float DeltaTime)
{
	APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	const IAOEDamageable* Living = Cast<IAOEDamageable>(Player);
	UAOEAnimInstance* Animation = GetAnimation();
	if (!bRising)
	{
		const bool bNear = Player && (!Living || Living->IsAlive()) && FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) < LyingNotices;
		if (RiseIn < 0.f)
		{
			if (!bNear)
			{
				return;
			}
			RiseIn = FMath::FRandRange(0.05f, 0.55f);
		}
		RiseIn -= DeltaTime;
		if (RiseIn > 0.f)
		{
			return;
		}
		// The fall, backwards: it is pulled up rather than getting up.
		bRising = true;
		StateTime = 0.f;
		if (Animation)
		{
			Animation->SetActionRate(-1.15f);
		}
		Voice(0.8f, 0.8f);
		return;
	}
	GetMesh()->SetScalarParameterValueOnMaterials(TEXT("EyeGlow"), 9.f * FMath::Clamp(StateTime / 0.7f, 0.f, 1.f));
	if (!Animation || Animation->GetActionTime() < 0.12f || StateTime > 3.f)
	{
		bLying = bRising = false;
		if (Animation)
		{
			Animation->StopAction(0.25f);
		}
		GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		if (Player)
		{
			Alert(Player);
		}
	}
}

void AAOEEnemy::TickIdle(float DeltaTime)
{
	if (bLying)
	{
		TickLying(DeltaTime);
		return;
	}
	if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0); Player && (!bTask || TaskNotices < 0.f || FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) < TaskNotices) && CanSee(Player))
	{
		const IAOEDamageable* Living = Cast<IAOEDamageable>(Player);
		if (!Living || Living->IsAlive())
		{
			Alert(Player);
			return;
		}
	}
	if (bTask)
	{
		TickTask(DeltaTime);
		return;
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
	return Attacking < Definition->AttackersAtOnce;
}

void AAOEEnemy::ChooseAttack(float Distance)
{
	TArray<int32, TInlineAllocator<8>> Usable;
	for (int32 Index = 0; Index < Definition->Attacks.Num(); ++Index)
	{
		const FAOEEnemyAttack& Each = Definition->Attacks[Index];
		// Something that commits itself starts from its real range; the rest leave a little in hand.
		if (Distance < Each.Range * (Each.bCommits ? 0.98f : 0.92f) && Distance >= Each.MinRange && (!Each.bCommits || IsLaneClear(Target->GetActorLocation())))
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
	if (Attack.bScrapes)
	{
		// The ground is pushed up along the way it is about to come. It is ash, not a sign.
		const FVector Way = GetActorForwardVector();
		const FVector Feet = GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - 4.0);
		for (int32 Index = 0; Index < 4; ++Index)
		{
			Scuff(Feet + Way * (35.0 + 48.0 * Index), Way, 2);
		}
	}
	else if (Attack.bCommits)
	{
		Scuff(GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - 4.0) - GetActorForwardVector() * 24.0, -GetActorForwardVector(), 2);
	}
	if (Attack.WarningPitch > 0.f)
	{
		Voice(0.65f, Attack.WarningPitch);
	}
	else if (FMath::FRand() < 0.4f)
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

	if (Definition->SearchSeconds > 0.f)
	{
		SightTick -= DeltaTime;
		if (SightTick <= 0.f)
		{
			// Once it is after someone it follows them round corners by sight alone, whichever way it faces.
			SightTick = 0.12f;
			FHitResult Wall;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEKeepSight), false, this);
			Params.AddIgnoredActor(Player);
			bSees = Distance < Definition->SightRange * 1.5f && !GetWorld()->LineTraceSingleByObjectType(Wall, GetPawnViewLocation(), Player->GetPawnViewLocation(), FCollisionObjectQueryParams(ECC_WorldStatic), Params);
		}
		if (bSees)
		{
			Unseen = 0.f;
			LastKnown = Player->GetActorLocation();
		}
		else if ((Unseen += DeltaTime) > Definition->SearchSeconds)
		{
			Target = nullptr;
			Enter(EAOEEnemyState::Investigate);
			return;
		}
		Watch(LastKnown);
	}
	const FVector Goal = Definition->SearchSeconds > 0.f && !bSees ? LastKnown : Player->GetActorLocation();
	// Something solid between the two. It tries its luck for a moment, then looks for a way round, and keeps to it until it can go straight again.
	DetourAge += DeltaTime;
	LaneTick -= DeltaTime;
	if (LaneTick <= 0.f)
	{
		LaneTick = 0.25f;
		Blocked = IsLaneClear(Goal) ? 0.f : Blocked + LaneTick;
		if (Blocked <= 0.f)
		{
			Detour.Reset();
		}
	}
	if (Blocked > 0.7f && DetourAge > (Detour.IsEmpty() ? 0.8f : 3.5f) && AOEWays::TakeTurn())
	{
		DetourAge = 0.f;
		Detour = AOEWays::Find(*GetWorld(), GetActorLocation(), Goal, 240);
	}
	while (!Detour.IsEmpty() && FVector::Dist2D(Detour[0], GetActorLocation()) < 60.0)
	{
		Detour.RemoveAt(0);
	}
	const bool bLed = !Detour.IsEmpty();
	const FVector Mark = bLed ? Detour[0] : Goal;
	if (bLed)
	{
		GoRound = 0.f;
	}
	if (Definition->bCircles || GoRound <= 0.f)
	{
		TurnTowards(Mark, Definition->TurnSpeed * (bLed ? 1.4f : 1.f), DeltaTime);
	}
	const float Facing = static_cast<float>(FVector::DotProduct((bLed ? Mark - GetActorLocation() : To).GetSafeNormal2D(), GetActorForwardVector()));
	float Nearest = 160.f;
	for (const FAOEEnemyAttack& Attack : Definition->Attacks)
	{
		Nearest = FMath::Max(Nearest, Attack.Range);
	}
	const bool bTurn = IsMyTurn();
	if (!bLed && bTurn && Cooldown <= 0.f && Facing > 0.82f && Distance < Nearest * 0.92f)
	{
		ChooseAttack(Distance);
		if (State == EAOEEnemyState::WindUp)
		{
			return;
		}
	}

	const FVector Ahead = (Mark - GetActorLocation()).GetSafeNormal2D();
	// It hurries while you are far off and slows for the last few steps.
	bClosing = Definition->ApproachSpeed > 0.f && Distance < (bClosing ? 470.f : 380.f);
	const float Pace = bClosing ? Definition->ApproachSpeed : Definition->ChaseSpeed;
	const FVector Across = FVector::CrossProduct(FVector::UpVector, Ahead) * Side;
	GoRound -= DeltaTime;
	if (GoRound > 0.f)
	{
		const FVector Round = Across + Ahead * 0.35;
		if (!Definition->bCircles)
		{
			TurnTowards(GetActorLocation() + Round * 200.0, Definition->TurnSpeed * 1.4f, DeltaTime);
		}
		Walk(Round, Pace * 0.8f);
	}
	else if (bLed || Distance > Nearest * (bTurn ? 0.62f : 1.9f))
	{
		// Those that do not circle go where they face, so their feet never slide sideways.
		Walk(Definition->bCircles ? Ahead : (Facing > 0.2f ? GetActorForwardVector() : FVector::ZeroVector), Pace * (Definition->bCircles ? 1.f : FMath::Clamp(Facing, 0.25f, 1.f)));
	}
	else if (!bTurn && Definition->bCircles)
	{
		// Not its turn: round to the side, holding its distance.
		const float Keep = FMath::Clamp((Distance - Nearest * 1.6f) * 0.01f, -0.8f, 0.8f);
		Walk(Across + Ahead * Keep, Definition->ChaseSpeed * 0.42f);
	}

	// Walking into something and getting nowhere: try going round it, one way and then the other.
	const double Moved = FVector::Dist2D(GetActorLocation(), LastLocation);
	LastLocation = GetActorLocation();
	const bool bTrying = GetCharacterMovement()->GetCurrentAcceleration().SizeSquared2D() > 1.0;
	Stuck = bTrying && Moved < Pace * 0.25f * DeltaTime ? Stuck + DeltaTime : FMath::Max(0.f, Stuck - DeltaTime * 2.f);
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
	if (const APawn* Player = Attack.bCommits ? nullptr : Target.Get())
	{
		// It follows you at first and then commits, which is the moment to step aside.
		TurnTowards(Player->GetActorLocation(), StateTime < Attack.WindUp * 0.6f ? 200.f : 30.f, DeltaTime);
	}
	if (StateTime > Attack.WindUp - LungeLead && !bLanded)
	{
		bLanded = true;
		if (!Attack.bCommits)
		{
			GetCharacterMovement()->Velocity += GetActorForwardVector() * Attack.Lunge;
		}
	}
	if (bLanded && Attack.bCommits)
	{
		Throw(StateTime - Attack.WindUp + LungeLead);
	}
	if (StateTime >= Attack.WindUp)
	{
		Enter(EAOEEnemyState::Strike);
		Land();
	}
}

void AAOEEnemy::Throw(float Since)
{
	// One push would be eaten by the ground within a step. The whole of the blow carries it, out and in again, and never faster than its own legs could follow.
	const FAOEEnemyAttack& Attack = Definition->Attacks[AttackIndex];
	const float Along = FMath::Clamp(Since / FMath::Max(LungeLead + Attack.Active, 0.01f), 0.f, 1.f);
	const float Speed = Attack.Lunge * FMath::Sin(UE_PI * FMath::Lerp(0.12f, 0.92f, Along));
	Walk(GetActorForwardVector(), Speed);
	GetCharacterMovement()->Velocity = GetActorForwardVector() * Speed;
}

void AAOEEnemy::Land()
{
	const FAOEEnemyAttack& Attack = Definition->Attacks[AttackIndex];
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("staff"), GetAimPoint(), 0.45f, Attack.bHeavy ? 0.8f : 1.3f);
	}
	bStruck = TryStrike();
}

bool AAOEEnemy::TryStrike()
{
	const FAOEEnemyAttack& Attack = Definition->Attacks[AttackIndex];
	APawn* Player = Target.Get();
	IAOEDamageable* Living = Cast<IAOEDamageable>(Player);
	if (!Living || !Living->IsAlive())
	{
		return true;
	}
	const FVector To = Player->GetActorLocation() - GetActorLocation();
	const double Reach = Attack.Reach > 0.f ? Attack.Reach : Attack.Range * (Attack.bCommits ? 1.f : 1.1f);
	const bool bReached = To.Size2D() < Reach && FMath::Abs(To.Z) < 150.0;
	const bool bInFront = FVector::DotProduct(To.GetSafeNormal2D(), GetActorForwardVector()) > FMath::Cos(FMath::DegreesToRadians(Attack.Arc));
	if (!bReached || !bInFront)
	{
		return false;
	}
	FAOEHit Blow;
	Blow.Damage = Attack.Damage;
	Blow.Direction = To.GetSafeNormal2D();
	Blow.Push = Attack.bHeavy ? 520.f : 220.f;
	Blow.bStagger = Attack.bHeavy;
	Blow.Source = this;
	Living->ReceiveHit(Blow);
	return true;
}

void AAOEEnemy::TickStrike(float DeltaTime)
{
	const FAOEEnemyAttack& Attack = Definition->Attacks[AttackIndex];
	if (StateTime < Attack.Active)
	{
		if (Attack.bCommits)
		{
			Throw(LungeLead + StateTime);
		}
		if (!bStruck)
		{
			bStruck = TryStrike();
		}
		return;
	}
	if (Attack.Active > 0.f && !bLanded)
	{
		// The weight comes down.
		bLanded = true;
		GetCharacterMovement()->Velocity *= 0.35f;
		if (Attack.bHeavy)
		{
			Scuff(GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - 4.0) + GetActorForwardVector() * 40.0, FVector::UpVector, 4);
		}
	}
	if (StateTime > Attack.Active + Attack.Recovery)
	{
		Enter(EAOEEnemyState::Chase);
		Cooldown = FMath::FRandRange(Definition->Rest.X, Definition->Rest.Y);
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

void AAOEEnemy::TickBleeding(float DeltaTime)
{
	if (Bleeding <= 0.f || !IsAlive())
	{
		return;
	}
	Bleeding -= DeltaTime;
	BleedTick -= DeltaTime;
	if (BleedTick > 0.f)
	{
		return;
	}
	// Few and heavy, as a pulse is, and never more than one wound's worth: a second lance keeps it open longer and does not double it.
	BleedTick = 0.6f;
	FAOEHit Drain;
	Drain.Damage = 3.5f;
	Drain.Direction = FVector::UpVector;
	const float Left = Attributes->GetHealth() - Drain.Damage;
	AbilitySystem->SetNumericAttributeBase(UAOEAttributeSet::GetHealthAttribute(), Left);
	SinceHurt = 0.f;
	if (Left <= 0.f)
	{
		Die(Drain);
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
	AAOECharacter* Player = Cast<AAOECharacter>(Attacker);
	if (Player && Hit.School != EAOESkill::None)
	{
		Player->GetProgression()->AddSkillXP(Hit.School, Hit.Damage * 0.15f);
	}
	if (Player)
	{
		Player->OnBlowLanded(Hit, GetAimPoint());
	}
	SinceHurt = 0.f;
	FlashLeft = 1.f;
	Burning = FMath::Max(Burning, Hit.BurnSeconds);
	if (Hit.BleedSeconds > 0.f)
	{
		BleedTick = Bleeding > 0.f ? BleedTick : 0.6f;
		Bleeding = FMath::Max(Bleeding, Hit.BleedSeconds);
	}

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
		const float BloodForce = Left <= 0.f ? 1.f : Force;
		Gore->Wound(Dismemberment->GetProfile(), At + Hit.Direction.GetSafeNormal() * 12.0, Hit.Direction + FVector(0.0, 0.0, 0.22), BloodForce, Hit.School == EAOESkill::Pyromancy);
		OpenWound(At, Hit.Bone, Force);
		if (Hit.BleedSeconds > 0.f)
		{
			// It runs from where it was opened, for as long as it does harm.
			const FName From = Hit.Bone.IsNone() || GetMesh()->GetBoneIndex(Hit.Bone) == INDEX_NONE ? FName(TEXT("spine_03")) : Hit.Bone;
			Gore->StartBleeding(Dismemberment->GetProfile(), GetMesh(), From, GetMesh()->GetSocketTransform(From).InverseTransformVectorNoScale(-Hit.Direction), Hit.BleedSeconds);
		}
		Hold(0.035f + 0.065f * Force);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, Left <= 0.f ? TEXT("gore") : TEXT("hit"), GetAimPoint(), 0.7f);
	}
	Dismemberment->DamageLimb(Hit.Bone.IsNone() ? FName(TEXT("spine_03")) : Hit.Bone, Hit.Damage, Hit.Direction, Hit.BurstBonus, Hit.School == EAOESkill::Pyromancy);

	// A fatal limb callback can already have entered Dead synchronously.
	if (!IsAlive())
	{
		return;
	}
	if (Left <= 0.f)
	{
		Die(Hit, true);
		return;
	}
	// Once a committed blow is on its way, nothing short of death stops it.
	const bool bCommitted = State == EAOEEnemyState::Strike && Definition->Attacks[AttackIndex].bCommits && StateTime < Definition->Attacks[AttackIndex].Active;
	if (Steady <= 0.f && !bCommitted && !bLying && (Hit.bStagger || Hit.Damage >= Definition->Poise))
	{
		// Away from the blow, whichever way that is for the body.
		const bool bFromBehind = FVector::DotProduct(Hit.Direction, GetActorForwardVector()) > 0.2;
		if (Player && (State == EAOEEnemyState::WindUp || State == EAOEEnemyState::Strike))
		{
			Player->OnInterrupted();
		}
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
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.0, FallYaw, 0.0), DeltaTime, 3.f));
	if (!bPooled && StateTime > 1.25f)
	{
		bPooled = true;
		if (UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>())
		{
			Gore->Pool(StandIn ? GetActorLocation() : GetMesh()->GetBoneLocation(TEXT("spine_02")), FMath::FRandRange(92.f, 124.f));
		}
	}
	if (StateTime > 0.5f && StateTime < 3.f)
	{
		// The light goes out of its eyes. A glimmer stays for a moment, so that the ground does not swallow it at once.
		GetMesh()->SetScalarParameterValueOnMaterials(TEXT("EyeGlow"), 9.f * FMath::Square(FMath::Clamp((2.6f - StateTime) / 2.1f, 0.f, 1.f)));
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
		// DamageLimb is reached after the ordinary hit's wound effect.
		Die(Last, true);
	}
}

void AAOEEnemy::Die(const FAOEHit& Hit, bool bContactBloodAlreadyShown)
{
	// Death is a single state transition, including reentrant limb-loss callbacks.
	if (!IsAlive())
	{
		return;
	}
	Enter(EAOEEnemyState::Dead);
	// Damage-over-time kills skip ReceiveHit. Reuse the existing bounded wound
	// effect once, only in blood-enabled modes; do not duplicate direct impacts.
	if (!bContactBloodAlreadyShown && UAOEGoreSubsystem::GetGoreLevel() != EAOEGoreLevel::Off)
	{
		if (UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>())
		{
			const FVector At = Hit.Point.IsNearlyZero() ? GetAimPoint() : Hit.Point;
			const FVector Out = Hit.Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			Gore->Wound(Dismemberment->GetProfile(), At, Out, 0.45f);
		}
	}
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (StandIn)
	{
		StandIn->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -70.0), FRotator(88.0, 0.0, 0.0));
	}
	const bool bForwards = FVector::DotProduct(Hit.Direction, GetActorForwardVector()) > 0.0;
	if (UAOEAnimInstance* Animation = bLying ? GetAnimation() : nullptr)
	{
		// Killed where it lay: it only sinks back.
		Animation->SetActionRate(3.f);
	}
	else if ((Animation = GetAnimation()) != nullptr)
	{
		Animation->PlayAction(bForwards ? TEXT("FallForward") : TEXT("FallBack"), Definition->FallRate, 0.10f, 0.2f, EAOEBodyMask::Full, 1.f, 0.05f, true);
		Animation->SetHands(FAOEHandTarget(), FAOEHandTarget());
		Animation->GoLimp(FMath::RandRange(1, 9999), 0.35f);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("gore"), GetAimPoint(), 0.8f);
	}
	if (AAOECharacter* Player = Cast<AAOECharacter>(Target.Get()))
	{
		Player->GetProgression()->AddXP(Definition->Experience);
		Player->AddCoins(FMath::RandRange(Definition->Coins.X, Definition->Coins.Y));
	}
	// Turned by the blow as it goes down, so a crowd never falls like dominoes.
	const FVector Flat = Hit.Direction.GetSafeNormal2D();
	// Never far, or it spins like a top; and what burns or bleeds to death was pushed by nobody.
	const float Facing = static_cast<float>(GetActorRotation().Yaw);
	const float Turned = Flat.IsNearlyZero() ? 0.f : FMath::FindDeltaAngleDegrees(Facing, static_cast<float>((Flat * (bForwards ? 1.0 : -1.0)).Rotation().Yaw));
	FallYaw = Facing + FMath::Clamp(Turned, -38.f, 38.f) + FMath::FRandRange(-22.f, 22.f);
	GetCharacterMovement()->BrakingDecelerationWalking = 620.f;
	Hold(0.09f);
	SetLifeSpan(Definition->CorpseSeconds + SinkSeconds);
	if (UAOEGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAOEGoreSubsystem>())
	{
		Gore->LayDown(this);
	}
}

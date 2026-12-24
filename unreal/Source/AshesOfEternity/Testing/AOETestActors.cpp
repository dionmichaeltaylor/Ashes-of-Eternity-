#include "Testing/AOETestActors.h"

#include "Characters/AOECharacter.h"
#include "Characters/Corruption/AOECorruptionProfile.h"
#include "Combat/Gore/AOEDismembermentComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AOEEnemy.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "Progression/AOEProgressionComponent.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"
#include "World/AOEPersistentObjectComponent.h"
#include "World/AOEWorldStateSubsystem.h"

#define LOCTEXT_NAMESPACE "AOETest"

namespace
{
	const TCHAR* const TestRegion = TEXT("ForsakenValley");

	// Runtime-spawned objects need fixed IDs, or a save could not find them again.
	FGuid TestId(uint32 Index)
	{
		return FGuid(0xA0E00001u, 0x7E57u, 0u, Index);
	}

	UAOEWorldStateSubsystem* GetWorldState(const AActor* Actor)
	{
		return UGameInstance::GetSubsystem<UAOEWorldStateSubsystem>(Actor->GetGameInstance());
	}
}

// ---------------------------------------------------------------- Wall

AAOETestWall::AAOETestWall()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetStaticMesh(Cube.Object);
	Mesh->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Mesh);

	Persistence = CreateDefaultSubobject<UAOEPersistentObjectComponent>(TEXT("Persistence"));
}

void AAOETestWall::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	// Bound before BeginPlay, because that is when the saved state is delivered.
	Persistence->OnStateApplied.AddUniqueDynamic(this, &AAOETestWall::HandleStateApplied);
}

FText AAOETestWall::GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const
{
	return Persistence->GetRecord().State == EAOEStructuralState::Destroyed
		? LOCTEXT("Rebuild", "Rebuild wall")
		: LOCTEXT("Break", "Break wall");
}

void AAOETestWall::Interact_Implementation(APawn* InstigatorPawn)
{
	FAOEObjectRecord Record = Persistence->GetRecord();
	const bool bRebuild = Record.State == EAOEStructuralState::Destroyed;
	Record.State = bRebuild ? EAOEStructuralState::Rebuilt : EAOEStructuralState::Destroyed;
	Record.Integrity = bRebuild ? 1.f : 0.f;
	Persistence->CommitRecord(Record);
}

void AAOETestWall::HandleStateApplied(const FAOEObjectRecord& Record)
{
	// Broken walls become a low stub that can still be targeted. Rebuilt ones are thicker.
	const float Height = Record.State == EAOEStructuralState::Destroyed ? 0.5f : 2.5f;
	const float Thickness = Record.State == EAOEStructuralState::Rebuilt ? 0.8f : 0.4f;
	SetActorScale3D(FVector(Thickness, 3.f, Height));

	FVector Location = GetActorLocation();
	Location.Z = Height * 50.f;
	SetActorLocation(Location);
}

// ---------------------------------------------------------------- Altar

AAOETestBlightAltar::AAOETestBlightAltar()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetStaticMesh(Cylinder.Object);
	Mesh->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Mesh);
}

FText AAOETestBlightAltar::GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const
{
	const UAOEWorldStateSubsystem* WorldState = GetWorldState(this);
	const float Corruption = WorldState ? WorldState->GetRegionCorruption(TestRegion) : 0.f;
	return FText::Format(LOCTEXT("Altar", "{0} (corruption {1})"),
		Corruption >= 1.f ? LOCTEXT("Cleanse", "Cleanse the valley") : LOCTEXT("Spread", "Spread corruption"),
		FText::AsPercent(Corruption));
}

void AAOETestBlightAltar::Interact_Implementation(APawn* InstigatorPawn)
{
	if (UAOEWorldStateSubsystem* WorldState = GetWorldState(this))
	{
		const float Corruption = WorldState->GetRegionCorruption(TestRegion);
		WorldState->SetRegionCorruption(TestRegion, Corruption >= 1.f ? 0.f : Corruption + 0.25f);
	}
}

// ---------------------------------------------------------------- Corruptible

AAOETestCorruptible::AAOETestCorruptible()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));
	SpikeMesh = Cone.Object;

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetStaticMesh(Sphere.Object);
	Body->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Body);

	Corruption = CreateDefaultSubobject<UAOECorruptionComponent>(TEXT("Corruption"));
}

void AAOETestCorruptible::Setup(EAOECorruptionSource Source, int32 Seed)
{
	UAOECorruptionProfile* Profile = NewObject<UAOECorruptionProfile>(this);
	Profile->MaxGrowths = 24;

	// Four stages of spikes scattered over the body, longer at each stage.
	const FRandomStream Random(Seed);
	for (int32 StageIndex = 1; StageIndex <= 4; ++StageIndex)
	{
		const float StageNumber = static_cast<float>(StageIndex);
		FAOECorruptionStage& Stage = Profile->Stages.AddDefaulted_GetRef();
		Stage.MinCorruption = 0.25f * StageNumber;
		for (int32 Index = 0; Index < 6; ++Index)
		{
			const FVector Direction = Random.GetUnitVector();
			FAOECorruptionGrowth& Growth = Stage.Growths.AddDefaulted_GetRef();
			Growth.Mesh = SpikeMesh;
			Growth.Chance = 0.8f;
			Growth.Offset = FTransform(
				FRotationMatrix::MakeFromZ(Direction).Rotator(),
				Direction * 55.0,
				FVector(0.12f, 0.12f, 0.2f + 0.12f * StageNumber));
		}
	}

	// Thralls carry Malachar's mark regardless of the land, so they start fully mutated.
	Corruption->Configure(Profile, Source, TestRegion, Source == EAOECorruptionSource::Malachar ? 1.f : 0.f, Seed);
}

// ---------------------------------------------------------------- Gore dummy

AAOETestGoreDummy::AAOETestGoreDummy()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	// Sizes in centimetres. Each part is tagged with the bone it stands in for.
	const auto AddPart = [this, Root](const TCHAR* Bone, UStaticMesh* Mesh, const FVector& Centre, const FVector& Size, const FRotator& Rotation)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(FName(Bone));
		Part->SetupAttachment(Root);
		Part->SetStaticMesh(Mesh);
		Part->SetRelativeLocationAndRotation(Centre, Rotation);
		Part->SetRelativeScale3D(Size / 100.0);
		Part->SetMobility(EComponentMobility::Movable);
		Part->ComponentTags.Add(FName(Bone));
		return Part;
	};

	Torso = AddPart(TEXT("spine"), Cylinder.Object, FVector(0.f, 0.f, 118.f), FVector(28.f, 42.f, 62.f), FRotator::ZeroRotator);
	AddPart(TEXT("head"), Sphere.Object, FVector(0.f, 0.f, 166.f), FVector(20.f, 18.f, 26.f), FRotator::ZeroRotator);
	for (const float Side : { -1.f, 1.f })
	{
		const bool bLeft = Side < 0.f;
		AddPart(bLeft ? TEXT("upperarm_l") : TEXT("upperarm_r"), Cylinder.Object, FVector(0.f, 27.f * Side, 132.f), FVector(11.f, 11.f, 32.f), FRotator(0.f, 0.f, -10.f * Side));
		AddPart(bLeft ? TEXT("lowerarm_l") : TEXT("lowerarm_r"), Cylinder.Object, FVector(4.f, 32.f * Side, 101.f), FVector(9.f, 9.f, 32.f), FRotator(10.f, 0.f, -4.f * Side));
		AddPart(bLeft ? TEXT("thigh_l") : TEXT("thigh_r"), Cylinder.Object, FVector(0.f, 11.f * Side, 66.f), FVector(16.f, 16.f, 44.f), FRotator::ZeroRotator);
		AddPart(bLeft ? TEXT("calf_l") : TEXT("calf_r"), Cylinder.Object, FVector(0.f, 12.f * Side, 22.f), FVector(12.f, 12.f, 44.f), FRotator::ZeroRotator);
	}

	Dismemberment = CreateDefaultSubobject<UAOEDismembermentComponent>(TEXT("Dismemberment"));
}

void AAOETestGoreDummy::BeginPlay()
{
	Super::BeginPlay();
	Dismemberment->OnLimbLost.AddUniqueDynamic(this, &AAOETestGoreDummy::HandleLimbLost);
}

FText AAOETestGoreDummy::GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const
{
	return bDead ? FText::GetEmpty() : LOCTEXT("Tear", "Tear it apart");
}

void AAOETestGoreDummy::Interact_Implementation(APawn* InstigatorPawn)
{
	const AController* Attacker = InstigatorPawn ? InstigatorPawn->GetController() : nullptr;
	if (bDead || !Attacker)
	{
		return;
	}
	LastAttacker = InstigatorPawn;

	FVector ViewLocation;
	FRotator ViewRotation;
	Attacker->GetPlayerViewPoint(ViewLocation, ViewRotation);
	const FVector ViewDirection = ViewRotation.Vector();

	// The limb closest to the centre of the screen.
	const FAOELimbDefinition* Target = nullptr;
	double BestAlignment = -1.0;
	for (const FAOELimbDefinition& Limb : Dismemberment->GetProfile()->Limbs)
	{
		const double Alignment = FVector::DotProduct(ViewDirection, (Dismemberment->GetLimbLocation(Limb.Limb) - ViewLocation).GetSafeNormal());
		if (Dismemberment->IsLimbAttached(Limb.Limb) && Alignment > BestAlignment)
		{
			BestAlignment = Alignment;
			Target = &Limb;
		}
	}
	if (!Target)
	{
		return;
	}

	// Two bursts, then a clean cut, so both outcomes are easy to see.
	const EAOELimbFate Fate = ++HitCount % 3 == 0 ? EAOELimbFate::Severed : EAOELimbFate::Burst;
	Dismemberment->DestroyLimb(Target->Limb, Fate, ViewDirection);
}

void AAOETestGoreDummy::HandleLimbLost(FName Limb, EAOELimbFate Fate, bool bFatal)
{
	const AAOECharacter* Player = Cast<AAOECharacter>(LastAttacker.Get());
	if (Player)
	{
		Player->GetProgression()->AddSkillXP(EAOESkill::Blood, 30.f);
	}
	if (!bFatal || bDead)
	{
		return;
	}

	bDead = true;
	if (Player)
	{
		Player->GetProgression()->AddXP(80.f);
	}
	GetWorldTimerManager().SetTimer(RebuildTimer, this, &AAOETestGoreDummy::Rebuild, 5.f, false);
}

void AAOETestGoreDummy::Rebuild()
{
	bDead = false;
	Dismemberment->Restore();
}

// ---------------------------------------------------------------- Arena

AAOETestArena::AAOETestArena()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));

	Blocks = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Blocks"));
	Blocks->SetStaticMesh(Cube.Object);
	Blocks->SetMobility(EComponentMobility::Movable);
	Blocks->SetCollisionProfileName(TEXT("BlockAll"));
	SetRootComponent(Blocks);
}

void AAOETestArena::AddBlock(const FVector& Centre, const FVector& Size, const FRotator& Rotation)
{
	Blocks->AddInstance(FTransform(Rotation, Centre, Size / 100.0));
}

void AAOETestArena::BeginPlay()
{
	Super::BeginPlay();

	// Ground, set 1 cm low so it does not flicker against the template level's own floor.
	AddBlock(FVector(0.f, 0.f, -51.f), FVector(12000.f, 12000.f, 100.f));

	// Stairs up to a platform.
	for (int32 Step = 0; Step < 10; ++Step)
	{
		const float Height = 20.f * static_cast<float>(Step + 1);
		AddBlock(FVector(1500.f + 40.f * static_cast<float>(Step), -1200.f, Height * 0.5f), FVector(40.f, 400.f, Height));
	}
	AddBlock(FVector(2180.f, -1200.f, 100.f), FVector(600.f, 400.f, 200.f));

	// Walkable ramp.
	AddBlock(FVector(1500.f, -2200.f, 100.f), FVector(1000.f, 400.f, 30.f), FRotator(20.f, 0.f, 0.f));

	// Low corridor: the camera must pull in here instead of clipping through the walls.
	AddBlock(FVector(-1500.f, -150.f, 125.f), FVector(1200.f, 30.f, 250.f));
	AddBlock(FVector(-1500.f, 150.f, 125.f), FVector(1200.f, 30.f, 250.f));
	AddBlock(FVector(-1500.f, 0.f, 265.f), FVector(1200.f, 330.f, 30.f));

	UWorld* World = GetWorld();

	for (int32 Index = 0; Index < 3; ++Index)
	{
		const FTransform Spawn(FVector(1000.f, 600.f + 400.f * static_cast<float>(Index), 125.f));
		if (AAOETestWall* Wall = World->SpawnActorDeferred<AAOETestWall>(AAOETestWall::StaticClass(), Spawn))
		{
			Wall->Persistence->SetIdentity(TestRegion, TestId(static_cast<uint32>(Index) + 1u));
			Wall->FinishSpawning(Spawn);
		}
	}

	World->SpawnActor<AAOETestBlightAltar>(FVector(0.f, 1000.f, 50.f), FRotator::ZeroRotator);

	for (int32 Index = 0; Index < 3; ++Index)
	{
		World->SpawnActor<AAOETestGoreDummy>(FVector(500.f, -300.f - 200.f * static_cast<float>(Index), 0.f), FRotator(0.f, 180.f, 0.f));
	}

	// Real enemies, far enough off to be walked up to: one alone, then three together.
	const FVector Places[] = { FVector(1500.f, -400.f, 92.f), FVector(3200.f, 300.f, 92.f), FVector(3400.f, 0.f, 92.f), FVector(3300.f, -350.f, 92.f) };
	for (const FVector& Place : Places)
	{
		World->SpawnActor<AAOEEnemy>(Place, FRotator(0.f, 180.f, 0.f));
	}

	// Two "animals" that follow the valley, and one of Malachar's thralls that does not.
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const FTransform Spawn(FVector(-300.f + 300.f * static_cast<float>(Index), 1500.f, 100.f));
		if (AAOETestCorruptible* Creature = World->SpawnActorDeferred<AAOETestCorruptible>(AAOETestCorruptible::StaticClass(), Spawn))
		{
			Creature->Setup(Index == 2 ? EAOECorruptionSource::Malachar : EAOECorruptionSource::Region, 101 + Index);
			Creature->FinishSpawning(Spawn);
		}
	}
}

#undef LOCTEXT_NAMESPACE

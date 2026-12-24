#include "Combat/Gore/AOEGoreSubsystem.h"

#include "Combat/Gore/AOEGoreProfile.h"
#include "CollisionQueryParams.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

namespace
{
	constexpr int32 MaxDrops = 320;
	constexpr int32 MaxSplats = 220;
	constexpr int32 MaxDecals = 48;
	constexpr int32 MaxChunks = 48;
	constexpr int32 MaxBleeds = 16;
	constexpr float DropLifetime = 3.f;
	constexpr float DropDrag = 0.35f;

	TAutoConsoleVariable<int32> CVarGore(
		TEXT("AOE.Gore"),
		2,
		TEXT("0: limbs come off with no blood. 1: reduced. 2: full."),
		ECVF_Default);

	int32 ScaleCount(int32 Count, EAOEGoreLevel Level)
	{
		return Level == EAOEGoreLevel::Full ? Count : FMath::DivideAndRoundUp(Count, 3);
	}
}

EAOEGoreLevel UAOEGoreSubsystem::GetGoreLevel()
{
	return static_cast<EAOEGoreLevel>(FMath::Clamp(CVarGore.GetValueOnGameThread(), 0, 2));
}

bool UAOEGoreSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAOEGoreSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOEGoreSubsystem, STATGROUP_Tickables);
}

void UAOEGoreSubsystem::Deinitialize()
{
	Drops.Empty();
	Splats.Empty();
	Bleeds.Empty();
	Super::Deinitialize();
}

bool UAOEGoreSubsystem::EnsureStage()
{
	if (Stage)
	{
		return true;
	}

	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UStaticMesh* Cylinder = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UMaterialInterface* BaseMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	if (!Sphere || !Cylinder || !BaseMaterial)
	{
		return false;
	}

	FActorSpawnParameters Parameters;
	Parameters.ObjectFlags |= RF_Transient;
	Stage = GetWorld()->SpawnActor<AActor>(Parameters);
	if (!Stage)
	{
		return false;
	}

	USceneComponent* Root = NewObject<USceneComponent>(Stage, TEXT("Root"));
	Stage->SetRootComponent(Root);
	Root->RegisterComponent();

	BloodMaterial = UMaterialInstanceDynamic::Create(BaseMaterial, this);
	FallbackChunk = Sphere;

	const auto MakeBatch = [this, Root](UStaticMesh* Mesh)
	{
		UInstancedStaticMeshComponent* Batch = NewObject<UInstancedStaticMeshComponent>(Stage);
		Batch->SetStaticMesh(Mesh);
		Batch->SetMaterial(0, BloodMaterial);
		Batch->SetMobility(EComponentMobility::Movable);
		Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Batch->SetCastShadow(false);
		Batch->SetupAttachment(Root);
		Batch->RegisterComponent();
		return Batch;
	};
	DropMesh = MakeBatch(Sphere);
	SplatMesh = MakeBatch(Cylinder);
	return true;
}

void UAOEGoreSubsystem::SprayBlood(const UAOEGoreProfile* Profile, const FVector& Location, const FVector& Direction, int32 DropCount, float Speed, float ConeDegrees)
{
	const EAOEGoreLevel Level = GetGoreLevel();
	if (Level == EAOEGoreLevel::Off || !EnsureStage())
	{
		return;
	}

	if (Profile)
	{
		BloodMaterial->SetVectorParameterValue(TEXT("Color"), Profile->BloodColour);
		DecalMaterials = Profile->BloodDecals;
	}

	const FVector Forward = Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const float HalfAngle = FMath::DegreesToRadians(ConeDegrees);
	for (int32 Index = ScaleCount(DropCount, Level); Index > 0 && Drops.Num() < MaxDrops; --Index)
	{
		FDrop& Drop = Drops.AddDefaulted_GetRef();
		Drop.Location = Location + Random.GetUnitVector() * 2.0;
		Drop.Velocity = Random.VRandCone(Forward, HalfAngle) * Speed * Random.FRandRange(0.25f, 1.f);
		// Squaring gives many fine drops and a few heavy ones.
		Drop.Size = 0.5f + 2.6f * FMath::Square(Random.FRand());
	}
}

void UAOEGoreSubsystem::StartBleeding(const UAOEGoreProfile* Profile, USceneComponent* Source, FName Socket, const FVector& LocalDirection, float Seconds)
{
	if (!Source || GetGoreLevel() == EAOEGoreLevel::Off)
	{
		return;
	}
	if (Bleeds.Num() >= MaxBleeds)
	{
		Bleeds.RemoveAt(0);
	}

	FBleed& Bleed = Bleeds.AddDefaulted_GetRef();
	Bleed.Source = Source;
	Bleed.Profile = Profile;
	Bleed.Socket = Socket;
	Bleed.LocalDirection = LocalDirection;
	Bleed.Duration = Seconds;
}

UStaticMeshComponent* UAOEGoreSubsystem::TakeChunk()
{
	UStaticMeshComponent* Chunk = nullptr;
	if (Chunks.Num() < MaxChunks)
	{
		Chunk = NewObject<UStaticMeshComponent>(Stage);
		Chunk->SetMobility(EComponentMobility::Movable);
		Chunk->SetCanEverAffectNavigation(false);
		Chunk->RegisterComponent();
		Chunks.Add(Chunk);
	}
	else
	{
		Chunk = Chunks[NextChunk];
		NextChunk = (NextChunk + 1) % MaxChunks;
	}

	Chunk->SetSimulatePhysics(false);
	Chunk->EmptyOverrideMaterials();
	return Chunk;
}

void UAOEGoreSubsystem::ThrowChunks(const UAOEGoreProfile* Profile, const FVector& Location, const FVector& Direction, int32 Count, float Size, float Speed)
{
	const EAOEGoreLevel Level = GetGoreLevel();
	if (Level == EAOEGoreLevel::Off || !EnsureStage())
	{
		return;
	}

	const FVector Forward = (Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector) + FVector(0.0, 0.0, 0.6)).GetSafeNormal();
	const bool bHasMeshes = Profile && !Profile->ChunkMeshes.IsEmpty();
	for (int32 Index = ScaleCount(Count, Level); Index > 0; --Index)
	{
		UStaticMesh* Mesh = bHasMeshes ? Profile->ChunkMeshes[Random.RandHelper(Profile->ChunkMeshes.Num())].Get() : FallbackChunk.Get();
		if (!Mesh)
		{
			continue;
		}

		UStaticMeshComponent* Chunk = TakeChunk();
		Chunk->SetStaticMesh(Mesh);
		if (!bHasMeshes)
		{
			Chunk->SetMaterial(0, BloodMaterial);
		}
		else if (Profile->ChunkMaterial)
		{
			Chunk->SetMaterial(0, Profile->ChunkMaterial);
		}

		// Real chunks are modelled at true size. The stand-in is a 1 m sphere, squashed into a lump.
		const double Jitter = Random.FRandRange(0.7, 1.3);
		const FVector Scale = bHasMeshes
			? FVector(Jitter)
			: FVector(Random.FRandRange(0.6f, 1.3f), Random.FRandRange(0.6f, 1.3f), Random.FRandRange(0.4f, 0.9f)) * (Size * 0.011f);
		Chunk->SetWorldTransform(
			FTransform(FRotator(Random.FRandRange(0.f, 360.f), Random.FRandRange(0.f, 360.f), 0.f), Location + Random.GetUnitVector() * Size * 0.5f, Scale),
			false, nullptr, ETeleportType::ResetPhysics);

		Chunk->SetCollisionProfileName(TEXT("PhysicsActor"));
		// Pieces must never shove the player or block the camera.
		Chunk->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Chunk->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Chunk->SetSimulatePhysics(true);
		Chunk->SetPhysicsLinearVelocity(Random.VRandCone(Forward, FMath::DegreesToRadians(55.f)) * Speed * Random.FRandRange(0.5f, 1.1f));
		Chunk->SetPhysicsAngularVelocityInDegrees(Random.GetUnitVector() * 720.0);
	}
}

void UAOEGoreSubsystem::ThrowLimb(UStaticMesh* Mesh, UMaterialInterface* Material, const FTransform& Transform, const FVector& Velocity)
{
	if (!Mesh || !EnsureStage())
	{
		return;
	}

	UStaticMeshComponent* Limb = TakeChunk();
	Limb->SetStaticMesh(Mesh);
	if (Material)
	{
		Limb->SetMaterial(0, Material);
	}
	Limb->SetWorldTransform(Transform, false, nullptr, ETeleportType::ResetPhysics);
	Limb->SetCollisionProfileName(TEXT("PhysicsActor"));
	Limb->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Limb->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Limb->SetSimulatePhysics(true);
	Limb->SetPhysicsLinearVelocity(Velocity);
	Limb->SetPhysicsAngularVelocityInDegrees(Random.GetUnitVector() * 300.0);

	StartBleeding(nullptr, Limb, NAME_None, FVector::UpVector, 1.5f);
}

void UAOEGoreSubsystem::AddSplat(const FVector& Location, const FVector& Normal, float Size)
{
	if (!DecalMaterials.IsEmpty())
	{
		UDecalComponent* Decal = nullptr;
		if (Decals.Num() < MaxDecals)
		{
			Decal = NewObject<UDecalComponent>(Stage);
			Decal->RegisterComponent();
			Decals.Add(Decal);
		}
		else
		{
			Decal = Decals[NextDecal];
			NextDecal = (NextDecal + 1) % MaxDecals;
		}

		Decal->SetDecalMaterial(DecalMaterials[Random.RandHelper(DecalMaterials.Num())]);
		Decal->DecalSize = FVector(12.0, Size * 9.0, Size * 9.0);
		Decal->SetFadeScreenSize(0.003f);
		// Decals project along their X axis, so it points into the surface.
		FRotator Rotation = (-Normal).Rotation();
		Rotation.Roll = Random.FRandRange(0.f, 360.f);
		Decal->SetWorldLocationAndRotation(Location, Rotation);
		Decal->MarkRenderStateDirty();
		return;
	}

	const FQuat Surface = FRotationMatrix::MakeFromZ(Normal).ToQuat() * FQuat(FVector::UpVector, Random.FRandRange(0.f, UE_TWO_PI));
	const double Width = Size * 0.055;
	FSplat Splat;
	// A 1 m cylinder flattened to a film just above the surface.
	Splat.Transform = FTransform(Surface, Location + Normal * Random.FRandRange(0.1f, 0.3f), FVector(Width * Random.FRandRange(0.7f, 1.6f), Width, 0.002));

	FTransform Start = Splat.Transform;
	Start.SetScale3D(FVector(0.001, 0.001, 0.002));
	if (Splats.Num() < MaxSplats)
	{
		Splats.Add(Splat);
		SplatMesh->AddInstance(Start, true);
	}
	else
	{
		Splats[NextSplat] = Splat;
		SplatMesh->UpdateInstanceTransform(NextSplat, Start, true, true, true);
		NextSplat = (NextSplat + 1) % MaxSplats;
	}
}

void UAOEGoreSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Stage)
	{
		return;
	}
	TickBleeds(DeltaTime);
	TickDrops(DeltaTime);
	TickSplats(DeltaTime);
}

void UAOEGoreSubsystem::TickBleeds(float DeltaTime)
{
	for (int32 Index = Bleeds.Num() - 1; Index >= 0; --Index)
	{
		FBleed& Bleed = Bleeds[Index];
		const USceneComponent* Source = Bleed.Source.Get();
		Bleed.Age += DeltaTime;
		if (!Source || Bleed.Age >= Bleed.Duration)
		{
			Bleeds.RemoveAtSwap(Index);
			continue;
		}
		if (Bleed.Age < Bleed.NextBeat)
		{
			continue;
		}

		// A heartbeat that slows and weakens as the creature bleeds out.
		const float Strength = 1.f - Bleed.Age / Bleed.Duration;
		Bleed.NextBeat = Bleed.Age + FMath::Lerp(0.55f, 0.28f, Strength);
		const FTransform Wound = Source->GetSocketTransform(Bleed.Socket);
		SprayBlood(Bleed.Profile.Get(), Wound.GetLocation(), Wound.TransformVectorNoScale(Bleed.LocalDirection),
			FMath::CeilToInt32(16.f * Strength), 110.f + 260.f * Strength, 16.f);
	}
}

void UAOEGoreSubsystem::TickDrops(float DeltaTime)
{
	if (Drops.IsEmpty() && DropTransforms.IsEmpty())
	{
		return;
	}

	UWorld* World = GetWorld();
	const FVector Gravity(0.0, 0.0, World->GetGravityZ());
	const double Drag = FMath::Exp(-DropDrag * DeltaTime);
	FCollisionQueryParams Query(SCENE_QUERY_STAT(AOEBloodDrop), false);

	for (int32 Index = Drops.Num() - 1; Index >= 0; --Index)
	{
		FDrop& Drop = Drops[Index];
		Drop.Age += DeltaTime;
		const FVector Start = Drop.Location;
		// Exact for constant gravity, so the arc is the same at any frame rate.
		const FVector End = Start + Drop.Velocity * DeltaTime + Gravity * (0.5 * DeltaTime * DeltaTime);
		Drop.Velocity = (Drop.Velocity + Gravity * DeltaTime) * Drag;

		FHitResult Hit;
		// Scenery only, so blood never sticks to the invisible capsule around a character.
		const bool bHit = World->LineTraceSingleByObjectType(Hit, Start, End, FCollisionObjectQueryParams(ECC_WorldStatic), Query);
		if (bHit)
		{
			AddSplat(Hit.ImpactPoint, Hit.ImpactNormal, Drop.Size);
		}
		if (bHit || Drop.Age > DropLifetime)
		{
			Drops.RemoveAtSwap(Index);
			continue;
		}
		Drop.Location = End;
	}

	const int32 PreviousCount = DropTransforms.Num();
	DropTransforms.Reset();
	for (const FDrop& Drop : Drops)
	{
		// Stretched along the direction of travel, so fast blood reads as streaks.
		const double Length = 1.0 + Drop.Velocity.Size() * 0.006;
		const double Width = Drop.Size * 0.01;
		DropTransforms.Emplace(
			FRotationMatrix::MakeFromX(Drop.Velocity.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector)).ToQuat(),
			Drop.Location, FVector(Width * Length, Width, Width));
	}

	if (DropTransforms.Num() == PreviousCount)
	{
		DropMesh->BatchUpdateInstancesTransforms(0, DropTransforms, true, true, true);
	}
	else
	{
		DropMesh->ClearInstances();
		DropMesh->AddInstances(DropTransforms, false, true, false);
	}
}

void UAOEGoreSubsystem::TickSplats(float DeltaTime)
{
	bool bChanged = false;
	for (int32 Index = 0; Index < Splats.Num(); ++Index)
	{
		FSplat& Splat = Splats[Index];
		if (Splat.Growth >= 1.f)
		{
			continue;
		}
		// Hits fast, then creeps outwards.
		Splat.Growth = FMath::Min(1.f, Splat.Growth + DeltaTime / 0.6f);
		const double Spread = 1.0 - FMath::Square(1.0 - Splat.Growth);
		FTransform Current = Splat.Transform;
		FVector Scale = Current.GetScale3D();
		Scale.X *= Spread;
		Scale.Y *= Spread;
		Current.SetScale3D(Scale);
		SplatMesh->UpdateInstanceTransform(Index, Current, true, false, true);
		bChanged = true;
	}
	if (bChanged)
	{
		SplatMesh->MarkRenderStateDirty();
	}
}

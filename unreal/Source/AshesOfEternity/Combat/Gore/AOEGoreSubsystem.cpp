#include "Combat/Gore/AOEGoreSubsystem.h"

#include "Combat/Gore/AOEGoreProfile.h"
#include "CollisionQueryParams.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "FX/AOEMarksSubsystem.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "World/AOESurface.h"

namespace
{
	constexpr int32 MaxClots = 60;
	constexpr int32 MaxChunks = 36;
	constexpr int32 MaxBleeds = 12;
	constexpr int32 MaxBodies = 14;
	constexpr float ClotLifetime = 2.5f;
	/** Remains lie still for this long, then sink and are put back in the pool. */
	constexpr float ChunkSeconds = 14.f;
	constexpr float ChunkSinkSeconds = 1.5f;

	float MarkSeconds(EAOEGoreLevel Level)
	{
		return Level == EAOEGoreLevel::Full ? 50.f : 14.f;
	}

	int32 ScaleCount(int32 Count, EAOEGoreLevel Level)
	{
		return Level == EAOEGoreLevel::Full ? Count : FMath::DivideAndRoundUp(Count, 3);
	}
}

EAOEGoreLevel UAOEGoreSubsystem::GetGoreLevel()
{
	const UAOEGameSettings* Settings = UAOEGameSettings::Get();
	return Settings ? Settings->GetGoreLevel() : EAOEGoreLevel::Full;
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
	Clots.Empty();
	Bleeds.Empty();
	Bodies.Empty();
	Super::Deinitialize();
}

bool UAOEGoreSubsystem::EnsureStage()
{
	if (Stage)
	{
		return true;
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

	for (int32 Index = 0; Index < 5; ++Index)
	{
		const FString Path = FString::Printf(TEXT("/Game/FX/Gore/SM_Remains%d.SM_Remains%d"), Index, Index);
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Remains.Add(Mesh);
		}
	}
	Stump = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/FX/Gore/SM_Stump.SM_Stump"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Remains.IsEmpty())
	{
		UE_LOG(LogAOE, Warning, TEXT("No remains to throw. Run Tools/setup_project.py effects."));
	}
	return true;
}

UStaticMesh* UAOEGoreSubsystem::GetStump()
{
	return EnsureStage() ? Stump.Get() : nullptr;
}

void UAOEGoreSubsystem::Wound(const UAOEGoreProfile* Profile, const FVector& Location, const FVector& Direction, float Force, bool bSeared)
{
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this);
	if (!Fx)
	{
		return;
	}
	const FVector Out = Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const float Hard = FMath::Clamp(Force, 0.f, 1.f);
	const EAOEGoreLevel Level = GetGoreLevel();

	FAOEFxBurst Haze;
	Haze.Kind = EAOEFxKind::Smoke;
	Haze.Direction = Out;
	Haze.Speed = 130.f + 160.f * Hard;
	Haze.Drag = 4.5f;
	if (Level == EAOEGoreLevel::Off)
	{
		// Dust knocked off, and nothing else. The blow must still be seen to land.
		Haze.Count = 4 + FMath::RoundToInt32(4.f * Hard);
		Haze.ConeDegrees = 45.f;
		Haze.SizeStart = 14.f;
		Haze.SizeEnd = 58.f + 40.f * Hard;
		Haze.Life = 0.75f;
		Haze.Rise = -40.f;
		Haze.Colour = FLinearColor(0.16f, 0.145f, 0.125f, 0.42f);
		Fx->Burst(Location, Haze);
		return;
	}

	const FLinearColor Colour = Profile ? Profile->BloodColour : FLinearColor(0.105f, 0.006f, 0.005f);
	const bool bFull = Level == EAOEGoreLevel::Full;

	// The splash itself: one, and a second going another way when the blow is heavy.
	FAOEFxBurst Splash;
	Splash.Kind = EAOEFxKind::Blood;
	Splash.Count = 1;
	Splash.Direction = Out + FVector(0.0, 0.0, 0.18);
	Splash.ConeDegrees = 14.f;
	Splash.Speed = 40.f;
	Splash.Drag = 3.f;
	Splash.Rise = -90.f;
	Splash.Radius = 2.f;
	Splash.SizeStart = Splash.SizeEnd = (bFull ? 84.f : 54.f) + 76.f * Hard;
	Splash.Life = 0.40f + 0.16f * Hard;
	Splash.Colour = Colour;
	// Fire closes what it opens. A sheet of blood thrown out of a burst of flame looked like the other school's spell, and lay over the fire (internal review, 27 December).
	if (!bSeared)
	{
		Fx->Burst(Location, Splash);
	}
	if (!bSeared && bFull && Hard > 0.4f)
	{
		Splash.ConeDegrees = 55.f;
		Splash.SizeStart *= 0.72f;
		Splash.SizeEnd *= 0.72f;
		Fx->Burst(Location, Splash);
	}

	FAOEFxBurst Drops;
	Drops.Kind = EAOEFxKind::Drop;
	Drops.Count = ScaleCount(bSeared ? 3 + FMath::RoundToInt32(5.f * Hard) : 6 + FMath::RoundToInt32(20.f * Hard), Level);
	Drops.Direction = Out + FVector(0.0, 0.0, 0.45);
	Drops.ConeDegrees = 34.f;
	Drops.Speed = 330.f + 260.f * Hard;
	Drops.Drag = 0.5f;
	Drops.Rise = -980.f;
	Drops.Radius = 5.f;
	Drops.SizeStart = Drops.SizeEnd = 2.6f;
	Drops.Life = 0.85f;
	Drops.Colour = bSeared ? Colour * 0.45f : Colour;
	Fx->Burst(Location, Drops);
	if (bSeared)
	{
		return;
	}

	const int32 Clots_ = bFull ? 1 + FMath::RoundToInt32(2.4f * Hard) : (Random.FRand() < 0.35f + 0.6f * Hard ? 1 : 0);
	for (int32 Index = 0; Index < Clots_; ++Index)
	{
		const FVector Way = Random.VRandCone((Out + FVector(0.0, 0.0, 0.12)).GetSafeNormal(), FMath::DegreesToRadians(30.f));
		ThrowClot(Location, Way * Random.FRandRange(170.f, 430.f + 300.f * Hard), (bFull ? 1.f : 0.7f) * Random.FRandRange(26.f, 40.f + 34.f * Hard));
	}
}

void UAOEGoreSubsystem::ThrowClot(const FVector& Location, const FVector& Velocity, float Size)
{
	if (Clots.Num() < MaxClots)
	{
		FClot& Clot = Clots.AddDefaulted_GetRef();
		Clot.Location = Location;
		Clot.Velocity = Velocity;
		Clot.Size = Size;
	}
}

void UAOEGoreSubsystem::Land(const FClot& Clot, const FHitResult& Hit)
{
	UAOEMarksSubsystem* Marks = UAOEMarksSubsystem::Get(this);
	if (!Marks)
	{
		return;
	}
	const EAOESurface Surface = AAOESurfaceMap::At(Hit);
	const FVector Normal = Hit.ImpactNormal;
	const double Into = FMath::Abs(FVector::DotProduct(Clot.Velocity, Normal));
	const double Across = FMath::Sqrt(FMath::Max(0.0, Clot.Velocity.SizeSquared() - Into * Into));
	EAOEMark Kind = EAOEMark::Spatter;
	float Size = Clot.Size;
	float Spread = 0.16f;
	if (Normal.Z < 0.45)
	{
		Kind = EAOEMark::Run;
		Size *= 1.15f;
		Spread = 3.2f; // The drips take their time.
	}
	else if (Across > Into * 0.62)
	{
		Kind = EAOEMark::Streak;
		Size *= 1.45f;
	}
	if (Surface == EAOESurface::Water)
	{
		Kind = EAOEMark::Pool;
		Size *= 1.3f;
		Spread = 2.4f;
	}
	const float Seconds = MarkSeconds(GetGoreLevel()) * (Surface == EAOESurface::Water ? 0.14f : Random.FRandRange(0.8f, 1.15f));
	Marks->Add(Kind, Hit.ImpactPoint, Normal, Clot.Velocity, Size, Surface, Spread, Seconds);
}

void UAOEGoreSubsystem::Pool(const FVector& Location, float Size)
{
	const EAOEGoreLevel Level = GetGoreLevel();
	UAOEMarksSubsystem* Marks = UAOEMarksSubsystem::Get(this);
	FHitResult Hit;
	if (Level == EAOEGoreLevel::Off || !Marks || !GetWorld()->LineTraceSingleByObjectType(Hit, Location + FVector(0.0, 0.0, 60.0), Location - FVector(0.0, 0.0, 200.0), FCollisionObjectQueryParams(ECC_WorldStatic)))
	{
		return;
	}
	const EAOESurface Surface = AAOESurfaceMap::At(Hit);
	// Earth drinks it before it can go far. Stone lets it run.
	const float Reach = Surface == EAOESurface::Earth ? 0.8f : (Surface == EAOESurface::Stone ? 1.2f : 1.f);
	Marks->Add(EAOEMark::Pool, Hit.ImpactPoint, Hit.ImpactNormal, FVector::ForwardVector, Size * Reach * (Level == EAOEGoreLevel::Full ? 1.f : 0.55f), Surface, 7.f, MarkSeconds(Level) * 1.2f);
}

void UAOEGoreSubsystem::LayDown(AActor* Body)
{
	Bodies.RemoveAll([](const TWeakObjectPtr<AActor>& Entry) { return !Entry.IsValid(); });
	Bodies.Add(Body);
	for (int32 Index = 0; Index < Bodies.Num() - MaxBodies; ++Index)
	{
		if (AActor* Old = Bodies[Index].Get(); Old && Old->GetLifeSpan() > 2.4f)
		{
			Old->SetLifeSpan(2.4f);
		}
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
	Bleed.Duration = GetGoreLevel() == EAOEGoreLevel::Full ? Seconds : Seconds * 0.4f;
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
		ChunkAges.Add(0.f);
	}
	else
	{
		Chunk = Chunks[NextChunk];
		ChunkAges[NextChunk] = 0.f;
		NextChunk = (NextChunk + 1) % MaxChunks;
	}

	Chunk->SetSimulatePhysics(false);
	Chunk->SetVisibility(true);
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
	const bool bOwn = Profile && !Profile->ChunkMeshes.IsEmpty();
	const TArray<TObjectPtr<UStaticMesh>>& Meshes = bOwn ? Profile->ChunkMeshes : Remains;
	if (Meshes.IsEmpty())
	{
		return;
	}

	const FVector Forward = (Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector) + FVector(0.0, 0.0, 0.6)).GetSafeNormal();
	for (int32 Index = ScaleCount(Count, Level); Index > 0; --Index)
	{
		UStaticMesh* Mesh = Meshes[Random.RandHelper(Meshes.Num())];
		if (!Mesh)
		{
			continue;
		}
		UStaticMeshComponent* Chunk = TakeChunk();
		Chunk->SetStaticMesh(Mesh);
		if (bOwn && Profile->ChunkMaterial)
		{
			Chunk->SetMaterial(0, Profile->ChunkMaterial);
		}
		// Modelled at true size for an arm; a thigh gives larger pieces.
		const FVector Scale(Random.FRandRange(0.6f, 1.15f) * FMath::Clamp(Size / 8.f, 0.7f, 1.5f));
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
	if (!Mesh || GetGoreLevel() == EAOEGoreLevel::Off || !EnsureStage())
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

void UAOEGoreSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const EAOEGoreLevel Level = GetGoreLevel();
	if (Level != LastLevel)
	{
		LastLevel = Level;
		if (Level == EAOEGoreLevel::Off)
		{
			// Turned off while there is blood about: it goes at once.
			Clots.Reset();
			Bleeds.Reset();
			for (float& Age : ChunkAges)
			{
				Age = FMath::Max(Age, ChunkSeconds);
			}
			if (UAOEMarksSubsystem* Marks = UAOEMarksSubsystem::Get(this))
			{
				Marks->ClearBlood();
			}
		}
	}
	TickBleeds(DeltaTime);
	TickClots(DeltaTime);
	TickChunks(DeltaTime);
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
		Bleed.NextBeat = Bleed.Age + FMath::Lerp(0.75f, 0.36f, Strength);
		const FTransform Opening = Source->GetSocketTransform(Bleed.Socket);
		Wound(Bleed.Profile.Get(), Opening.GetLocation(), Opening.TransformVectorNoScale(Bleed.LocalDirection), 0.22f * Strength);
	}
}

void UAOEGoreSubsystem::TickClots(float DeltaTime)
{
	UWorld* World = GetWorld();
	const FVector Gravity(0.0, 0.0, World->GetGravityZ());
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(AOEBloodClot), false);
	for (int32 Index = Clots.Num() - 1; Index >= 0; --Index)
	{
		FClot& Clot = Clots[Index];
		Clot.Age += DeltaTime;
		const FVector Begin = Clot.Location;
		// Exact for constant gravity, so the arc is the same at any frame rate.
		const FVector End = Begin + Clot.Velocity * DeltaTime + Gravity * (0.5 * DeltaTime * DeltaTime);
		Clot.Velocity += Gravity * DeltaTime;

		FHitResult Hit;
		// Scenery only, so blood never sticks to the invisible capsule around a character.
		if (World->LineTraceSingleByObjectType(Hit, Begin, End, FCollisionObjectQueryParams(ECC_WorldStatic), Query))
		{
			Land(Clot, Hit);
			Clots.RemoveAtSwap(Index);
		}
		else if (Clot.Age > ClotLifetime)
		{
			Clots.RemoveAtSwap(Index);
		}
		else
		{
			Clot.Location = End;
		}
	}
}

void UAOEGoreSubsystem::ClearAway()
{
	for (const TWeakObjectPtr<AActor>& Body : Bodies)
	{
		if (Body.IsValid())
		{
			Body->Destroy();
		}
	}
	Bodies.Reset();
	Bleeds.Reset();
	for (UStaticMeshComponent* Chunk : Chunks)
	{
		if (Chunk)
		{
			Chunk->SetSimulatePhysics(false);
			Chunk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Chunk->SetVisibility(false);
		}
	}
}

void UAOEGoreSubsystem::TickChunks(float DeltaTime)
{
	for (int32 Index = 0; Index < Chunks.Num(); ++Index)
	{
		UStaticMeshComponent* Chunk = Chunks[Index];
		if (!Chunk->IsVisible())
		{
			continue;
		}
		float& Age = ChunkAges[Index];
		Age += DeltaTime;
		if (Age < ChunkSeconds)
		{
			continue;
		}
		if (Chunk->IsSimulatingPhysics())
		{
			Chunk->SetSimulatePhysics(false);
			Chunk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		Chunk->AddWorldOffset(FVector(0.0, 0.0, -9.0 * DeltaTime));
		if (Age > ChunkSeconds + ChunkSinkSeconds)
		{
			Chunk->SetVisibility(false);
		}
	}
}

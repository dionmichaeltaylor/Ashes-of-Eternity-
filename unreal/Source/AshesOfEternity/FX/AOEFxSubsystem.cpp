#include "FX/AOEFxSubsystem.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/AOEMarksSubsystem.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"

namespace
{
	constexpr int32 MaxParticles[] = { 300, 700, 200, 40, 36, 320 };
	constexpr int32 MaxLights = 4;
	/** Age, seed, red, green, blue, strength. The materials read these six numbers. */
	constexpr int32 CustomFloats = 6;
	const TCHAR* MaterialPaths[] = {
		TEXT("/Game/FX/M_FxFlame.M_FxFlame"),
		TEXT("/Game/FX/M_FxEmber.M_FxEmber"),
		TEXT("/Game/FX/M_FxSmoke.M_FxSmoke"),
		TEXT("/Game/FX/M_FxBlast.M_FxBlast"),
		TEXT("/Game/FX/M_FxBlood.M_FxBlood"),
		TEXT("/Game/FX/M_FxDrop.M_FxDrop") };
}

UAOEFxSubsystem* UAOEFxSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<UAOEFxSubsystem>() : nullptr;
}

bool UAOEFxSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAOEFxSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOEFxSubsystem, STATGROUP_Tickables);
}

void UAOEFxSubsystem::Deinitialize()
{
	Stage = nullptr;
	Sheets.Reset();
	Lights.Reset();
	Super::Deinitialize();
}

bool UAOEFxSubsystem::EnsureStage()
{
	if (Stage)
	{
		return true;
	}
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Stage = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	if (!Stage)
	{
		return false;
	}
	USceneComponent* Root = NewObject<USceneComponent>(Stage);
	Stage->SetRootComponent(Root);
	Root->RegisterComponent();

	UStaticMesh* Quad = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	for (int32 Kind = 0; Kind < static_cast<int32>(EAOEFxKind::Count); ++Kind)
	{
		UInstancedStaticMeshComponent* Sheet = NewObject<UInstancedStaticMeshComponent>(Stage);
		Sheet->SetStaticMesh(Quad);
		Sheet->SetNumCustomDataFloats(CustomFloats);
		Sheet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Sheet->SetCastShadow(false);
		Sheet->SetCanEverAffectNavigation(false);
		Sheet->SetupAttachment(Root);
		if (UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, MaterialPaths[Kind], nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Sheet->SetMaterial(0, Material);
		}
		else
		{
			// Plain grey squares would be worse than nothing.
			Sheet->SetVisibility(false);
			UE_LOG(LogAOE, Warning, TEXT("%s is missing, so that effect is hidden. Run Tools/setup_project.py in the editor."), MaterialPaths[Kind]);
		}
		Sheet->RegisterComponent();
		Sheets.Add(Sheet);
	}
	for (int32 Index = 0; Index < MaxLights; ++Index)
	{
		UPointLightComponent* Light = NewObject<UPointLightComponent>(Stage);
		Light->SetupAttachment(Root);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(0.f);
		Light->SetCastShadows(false);
		// Lit mist is averaged over many frames, so a flash in it would drag behind.
		Light->SetVolumetricScatteringIntensity(0.2f);
		Light->RegisterComponent();
		Light->SetVisibility(false);
		Lights.Add(Light);
	}
	Flashes.SetNum(MaxLights);
	return true;
}

void UAOEFxSubsystem::Burst(const FVector& Location, const FAOEFxBurst& Burst)
{
	if (!EnsureStage())
	{
		return;
	}
	const int32 Kind = static_cast<int32>(Burst.Kind);
	TArray<FParticle>& Pool = Particles[Kind];
	const FVector Direction = Burst.Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	for (int32 Index = 0; Index < Burst.Count; ++Index)
	{
		if (Pool.Num() >= MaxParticles[Kind])
		{
			Pool.RemoveAtSwap(0, EAllowShrinking::No);
		}
		FParticle& Particle = Pool.AddDefaulted_GetRef();
		Particle.Location = Location + Random.VRand() * Random.FRand() * Burst.Radius;
		const FVector Way = Burst.ConeDegrees >= 179.f ? Random.VRand() : Random.VRandCone(Direction, FMath::DegreesToRadians(Burst.ConeDegrees));
		Particle.Velocity = Way * Burst.Speed * Random.FRandRange(0.25f, 1.f);
		Particle.Way = Way;
		Particle.Colour = Burst.Colour;
		Particle.Life = Burst.Life * Random.FRandRange(0.55f, 1.f);
		const float Scale = Random.FRandRange(0.6f, 1.25f);
		Particle.SizeStart = Burst.SizeStart * Scale;
		Particle.SizeEnd = Burst.SizeEnd * Scale;
		Particle.Drag = Burst.Drag * Random.FRandRange(0.8f, 1.3f);
		Particle.Rise = Burst.Rise;
		Particle.Swirl = Burst.Swirl;
		Particle.Seed = Random.FRand();
		Particle.Roll = Random.FRandRange(0.f, UE_TWO_PI);
		Particle.bTrailing = Burst.bTrailing;
	}
}

void UAOEFxSubsystem::Flash(const FVector& Location, FLinearColor Colour, float Candelas, float Radius, float Seconds)
{
	if (!EnsureStage())
	{
		return;
	}
	int32 Best = 0;
	for (int32 Index = 1; Index < Flashes.Num(); ++Index)
	{
		if (Flashes[Index].Age / Flashes[Index].Seconds > Flashes[Best].Age / Flashes[Best].Seconds)
		{
			Best = Index;
		}
	}
	Flashes[Best].Age = 0.f;
	Flashes[Best].Seconds = FMath::Max(Seconds, 0.02f);
	Flashes[Best].Candelas = Candelas;
	Lights[Best]->SetWorldLocation(Location);
	Lights[Best]->SetLightColor(Colour);
	Lights[Best]->SetAttenuationRadius(Radius);
	Lights[Best]->SetIntensity(Candelas);
	Lights[Best]->SetVisibility(true);
}

void UAOEFxSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Warmed < static_cast<int32>(EAOEFxKind::Count) + 2)
	{
		WarmUp(DeltaTime);
	}
	if (!Stage)
	{
		return;
	}
	Clock += DeltaTime;

	for (int32 Index = 0; Index < Flashes.Num(); ++Index)
	{
		FFlash& Flash = Flashes[Index];
		if (Flash.Age >= Flash.Seconds)
		{
			continue;
		}
		Flash.Age += DeltaTime;
		const float Left = FMath::Max(0.f, 1.f - Flash.Age / Flash.Seconds);
		Lights[Index]->SetIntensity(Flash.Candelas * FMath::Pow(Left, 1.6f));
		Lights[Index]->SetVisibility(Left > 0.f);
	}

	FVector Eye = FVector::ZeroVector;
	FVector EyeUp = FVector::UpVector;
	if (const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(GetWorld(), 0))
	{
		Eye = Camera->GetCameraLocation();
		EyeUp = Camera->GetCameraRotation().Quaternion().GetUpVector();
	}

	for (int32 Kind = 0; Kind < static_cast<int32>(EAOEFxKind::Count); ++Kind)
	{
		TArray<FParticle>& Pool = Particles[Kind];
		for (int32 Index = Pool.Num() - 1; Index >= 0; --Index)
		{
			FParticle& Particle = Pool[Index];
			Particle.Age += DeltaTime;
			if (Particle.Age >= Particle.Life)
			{
				Pool.RemoveAtSwap(Index, EAllowShrinking::No);
				continue;
			}
			if (Particle.Swirl > 0.f)
			{
				// Cheap curling air: a few sines that disagree with each other.
				const FVector P = Particle.Location * 0.02;
				const double T = Clock * 1.7 + Particle.Seed * 20.0;
				Particle.Velocity += FVector(FMath::Sin(P.Y + T) + FMath::Cos(P.Z * 1.3 - T), FMath::Sin(P.Z + T * 1.1) - FMath::Cos(P.X * 1.2 + T), FMath::Cos(P.X + P.Y - T)) * Particle.Swirl * DeltaTime;
			}
			Particle.Velocity *= FMath::Exp(-Particle.Drag * DeltaTime);
			Particle.Velocity.Z += Particle.Rise * DeltaTime;
			Particle.Location += Particle.Velocity * DeltaTime;
		}
		Draw(Kind, Eye, EyeUp);
	}
}

void UAOEFxSubsystem::WarmUp(float DeltaTime)
{
	// One at a time, and not in the first frames, while the renderer is still putting the level together.
	const APawn* Player = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
	WarmWait -= DeltaTime;
	if (!Player || WarmWait > 0.f)
	{
		return;
	}
	WarmWait = 0.4f;
	const int32 Kinds = static_cast<int32>(EAOEFxKind::Count);
	UE_LOG(LogAOE, Display, TEXT("Effects: preparing %d of %d"), Warmed + 1, Kinds + 2);
	if (Warmed < Kinds)
	{
		FAOEFxBurst Speck;
		Speck.Kind = static_cast<EAOEFxKind>(Warmed);
		Speck.Count = 1;
		Speck.Speed = 0.f;
		Speck.SizeStart = Speck.SizeEnd = 0.4f;
		Speck.Life = 9.f;
		Burst(Player->GetActorLocation(), Speck);
	}
	else if (UAOEMarksSubsystem* Marks = UAOEMarksSubsystem::Get(this))
	{
		Marks->Add(Warmed == Kinds ? EAOEMark::Spatter : EAOEMark::Scorch, Player->GetActorLocation() - FVector(0.0, 0.0, 92.0), FVector::UpVector, FVector::ForwardVector, 1.5f, EAOESurface::Earth, 0.1f, 9.f);
	}
	++Warmed;
}

void UAOEFxSubsystem::Draw(int32 Kind, const FVector& Eye, const FVector& EyeUp)
{
	UInstancedStaticMeshComponent* Sheet = Sheets[Kind];
	const TArray<FParticle>& Pool = Particles[Kind];
	const EAOEFxKind What = static_cast<EAOEFxKind>(Kind);

	Transforms.Reset(Pool.Num());
	for (const FParticle& Particle : Pool)
	{
		const float Age = Particle.Age / Particle.Life;
		const float Size = FMath::Lerp(Particle.SizeStart, Particle.SizeEnd, FMath::Sqrt(Age));
		const FVector Out = (Eye - Particle.Location).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		FVector Place = Particle.Location;
		// Long is the way across the picture. The engine's plane faces up its own Z axis and is one metre wide.
		FVector Long;
		FVector Scale(Size * 0.01);
		switch (What)
		{
		case EAOEFxKind::Ember:
		case EAOEFxKind::Drop:
			Long = Particle.Velocity;
			Scale.X *= 1.0 + FMath::Min(Particle.Velocity.Length() * (What == EAOEFxKind::Ember ? 0.006 : 0.0035), 7.0);
			break;
		case EAOEFxKind::Blood:
		{
			// Thrown from the left edge of the picture. Seen end on it grows shorter, as the real thing would.
			const FVector Flat = Particle.Way - Out * FVector::DotProduct(Particle.Way, Out);
			const double Seen = FMath::Max(Flat.Length(), 0.45);
			Long = Flat;
			Scale.X *= Seen;
			Scale.Y *= Particle.Seed > 0.5f ? -1.0 : 1.0;
			Place += Flat.GetSafeNormal() * Size * 0.40 * Seen;
			break;
		}
		case EAOEFxKind::Flame:
		{
			// Its tip leans the way it is carried, or streams out behind.
			const FVector Up = Particle.bTrailing ? EyeUp * 0.15 - Particle.Way : EyeUp + Particle.Velocity * 0.006;
			Long = FVector::CrossProduct(Out, Up).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector).RotateAngleAxisRad((Particle.Seed - 0.5f) * (Particle.bTrailing ? 0.3f : 0.8f), Out);
			// The picture has its root near the bottom edge. The root is what belongs at this point.
			Place += FVector::CrossProduct(Long, Out).GetSafeNormal() * Size * 0.36;
			Scale.X *= 1.35;
			Scale.X *= FMath::Frac(Particle.Seed * 7.f) > 0.5f ? -1.0 : 1.0;
			break;
		}
		default:
			Long = EyeUp.RotateAngleAxisRad(Particle.Roll + Age * (Particle.Seed - 0.5f) * (What == EAOEFxKind::Blast ? 0.5f : 1.6f), Out);
			break;
		}
		const FMatrix Facing = FRotationMatrix::MakeFromZX(Out, Long.IsNearlyZero() ? EyeUp : Long);
		Transforms.Emplace(Facing.Rotator(), Place, Scale);
	}

	const int32 Have = Sheet->GetInstanceCount();
	if (Have < Transforms.Num())
	{
		const TArray<FTransform> More(Transforms.GetData() + Have, Transforms.Num() - Have);
		Sheet->AddInstances(More, false, true);
	}
	// Spare instances shrink to nothing instead of being removed, because removing rebuilds the buffers.
	const int32 Total = Sheet->GetInstanceCount();
	while (Transforms.Num() < Total)
	{
		Transforms.Emplace(FQuat::Identity, FVector(0.0, 0.0, -100000.0), FVector::ZeroVector);
	}
	if (Total == 0)
	{
		return;
	}
	for (int32 Index = 0; Index < Pool.Num(); ++Index)
	{
		const FParticle& Particle = Pool[Index];
		const float Custom[CustomFloats] = { Particle.Age / Particle.Life, Particle.Seed, Particle.Colour.R, Particle.Colour.G, Particle.Colour.B, Particle.Colour.A };
		Sheet->SetCustomData(Index, MakeArrayView(Custom, CustomFloats), false);
	}
	Sheet->BatchUpdateInstancesTransforms(0, Transforms, true, true, true);
}

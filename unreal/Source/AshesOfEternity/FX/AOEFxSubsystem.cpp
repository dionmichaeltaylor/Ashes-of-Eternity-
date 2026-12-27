#include "FX/AOEFxSubsystem.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Core/AOEGameSettings.h"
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
	constexpr int32 MaxParticles[] = { 260, 700, 200, 24, 72, 320, 150, 24, 40, 6, 24, 90, 16, 40, 24, 12, 48, 40 };
	static_assert(UE_ARRAY_COUNT(MaxParticles) == static_cast<int32>(EAOEFxKind::Count)); // Two kinds of fire had no limit of their own until 27 December: they read past the end.
	/**
	 * Which lies over which. Left to itself the engine sorts whole sheets by their middles, and the middles move: the same splash was thick and red in one picture
	 * and washed out behind old smoke in the next. Smoke lies under everything, then dust and air, fire, blood, and what is bright and small.
	 */
	constexpr int32 LiesOver[] = { 3, 5, 0, 2, 4, 4, 1, 3, 6, 6, 4, 5, 1, 1, 3, 3, 3, 3 };
	static_assert(UE_ARRAY_COUNT(LiesOver) == static_cast<int32>(EAOEFxKind::Count));
	constexpr int32 MaxPieces = 420;
	constexpr int32 MaxStrokes = 28;
	constexpr int32 MaxLights = 4;
	/** Age, seed, red, green, blue, strength. The materials read these six numbers. */
	constexpr int32 CustomFloats = 6;
	const TCHAR* MaterialPaths[] = {
		TEXT("/Game/FX/M_FxFlame.M_FxFlame"),
		TEXT("/Game/FX/M_FxEmber.M_FxEmber"),
		TEXT("/Game/FX/M_FxSmoke.M_FxSmoke"),
		TEXT("/Game/FX/M_FxBlast.M_FxBlast"),
		TEXT("/Game/FX/M_FxBlood.M_FxBlood"),
		TEXT("/Game/FX/M_FxDrop.M_FxDrop"),
		TEXT("/Game/FX/M_FxChip.M_FxChip"),
		TEXT("/Game/FX/M_FxComet.M_FxComet"),
		TEXT("/Game/FX/M_FxHaze.M_FxHaze"),
		TEXT("/Game/FX/M_FxShock.M_FxShock"),
		TEXT("/Game/FX/M_FxGout.M_FxGout"),
		TEXT("/Game/FX/M_FxLightning.M_FxLightning"),
		TEXT("/Game/FX/M_FxDust.M_FxDust"),
		TEXT("/Game/FX/M_FxVeil.M_FxVeil"),
		TEXT("/Game/FX/M_FxShaft.M_FxShaft"),
		TEXT("/Game/FX/M_FxSweep.M_FxSweep"),
		TEXT("/Game/FX/M_FxTongue.M_FxTongue"),
		TEXT("/Game/FX/M_FxBed.M_FxBed") };
	/** Where the ground lies in the film of a blast, as a share of the picture below its middle, along the world's up. fire4.c and gas3.c: look_z. */
	constexpr double BlastMiddle = 0.22;
	constexpr double DustMiddle = 0.10;
	/** The film of a flame is this many times as tall as the flame, and this share of it lies below the root. */
	constexpr double FlameFilm = 1.35;
	constexpr double FlameRoot = 0.08;
	const TCHAR* const CordPath = TEXT("/Game/FX/M_FxCord.M_FxCord");
	const TCHAR* const ArcPath = TEXT("/Game/FX/M_FxArc.M_FxArc");
	const TCHAR* const ShardPath = TEXT("/Game/FX/SM_FxShard.SM_FxShard");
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
	Cords = nullptr;
	Arcs = nullptr;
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
	const auto Lay = [this, Root](const TCHAR* Path, UStaticMesh* Shape)
	{
		UInstancedStaticMeshComponent* Sheet = NewObject<UInstancedStaticMeshComponent>(Stage);
		Sheet->SetStaticMesh(Shape);
		Sheet->SetNumCustomDataFloats(CustomFloats);
		Sheet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Sheet->SetCastShadow(false);
		Sheet->SetCanEverAffectNavigation(false);
		Sheet->SetupAttachment(Root);
		if (UMaterialInterface* Material = Shape ? LoadObject<UMaterialInterface>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet) : nullptr)
		{
			Sheet->SetMaterial(0, Material);
		}
		else
		{
			// Plain grey squares would be worse than nothing.
			Sheet->SetVisibility(false);
			UE_LOG(LogAOE, Warning, TEXT("%s is missing, so that effect is hidden. Run Tools/setup_project.py in the editor."), Path);
		}
		Sheet->RegisterComponent();
		return Sheet;
	};
	UStaticMesh* Shard = LoadObject<UStaticMesh>(nullptr, ShardPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
	for (const TCHAR* Path : MaterialPaths)
	{
		const int32 Kind = Sheets.Add(Lay(Path, Sheets.Num() == static_cast<int32>(EAOEFxKind::Chip) ? Shard : Quad));
		if (Kind < static_cast<int32>(EAOEFxKind::Count))
		{
			Sheets[Kind]->SetTranslucentSortPriority(LiesOver[Kind]);
		}
	}
	Cords = Lay(CordPath, Quad);
	Arcs = Lay(ArcPath, Quad);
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
		Particle.Floor = Burst.Floor;
		Particle.End = Particle.Location + FVector(Burst.SizeStart, 0.0, 0.0);
		if (Burst.bHoming)
		{
			Particle.bHoming = true;
			Particle.Start = Particle.Location;
			Particle.Home = Burst.Home;
			// Sideways, and never downwards: seen from above, a path that rises reads better than one that dips.
			FVector Aside = FVector::CrossProduct(Burst.Home - Particle.Start, Random.VRand()).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			Aside.Z = FMath::Abs(Aside.Z);
			Particle.Aside = Aside * Burst.Bend * Random.FRandRange(0.4f, 1.f);
		}
	}
}

void UAOEFxSubsystem::Ribbon(const TArray<FVector>& Points, const TArray<float>& Widths, float Power, float Seed, EAOERibbon Made)
{
	if (Points.Num() < 2 || Widths.Num() != Points.Num() || !EnsureStage())
	{
		return;
	}
	for (int32 Index = 0; Index + 1 < Points.Num() && Pieces.Num() < MaxPieces; ++Index)
	{
		FPiece& Piece = Pieces.AddDefaulted_GetRef();
		Piece.From = Points[Index];
		Piece.To = Points[Index + 1];
		Piece.Wide[0] = FMath::Max(Widths[Index], 0.05f);
		Piece.Wide[1] = FMath::Max(Widths[Index + 1], 0.05f);
		Piece.Along = static_cast<float>(Index) / static_cast<float>(Points.Num() - 1);
		Piece.Seed = Seed;
		Piece.Power = Power;
		Piece.Made = Made;
	}
}

void UAOEFxSubsystem::Show(EAOEFxKind Kind, const FVector& Location, const FVector& Way, float Size, float Seed, float Power)
{
	TArray<FParticle>& Asked = Guests[static_cast<int32>(Kind)];
	if (Size <= 0.f || Asked.Num() >= 60 || !EnsureStage())
	{
		return;
	}
	FParticle& One = Asked.AddDefaulted_GetRef();
	One.Location = Location;
	One.Velocity = FVector::ZeroVector;
	One.Way = Way.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	// Most of these bring their colour in their picture. Blood is given it, or it is white.
	One.Colour = Kind == EAOEFxKind::Gout ? FLinearColor(0.105f, 0.006f, 0.006f, Power) : FLinearColor(1.f, 1.f, 1.f, Power);
	One.Age = 0.4f;
	One.SizeStart = One.SizeEnd = Size;
	One.Seed = FMath::Frac(Seed);
	One.bShown = true;
}

void UAOEFxSubsystem::Sweep(const FVector& Root, const FVector& Blade, const FVector& Normal, float Length, float Span, float Power)
{
	TArray<FParticle>& Asked = Guests[static_cast<int32>(EAOEFxKind::Sweep)];
	if (Length <= 0.f || Asked.Num() >= 12 || !EnsureStage())
	{
		return;
	}
	FParticle& One = Asked.AddDefaulted_GetRef();
	One.Location = Root;
	One.Way = Blade;
	One.Velocity = Normal;
	One.Colour = FLinearColor(0.60f, 0.62f, 0.66f, Power);
	One.Age = 0.4f;
	One.SizeStart = One.SizeEnd = Length * 2.f;
	One.Seed = FMath::Clamp(Span / UE_TWO_PI, 0.f, 0.96f);
	One.bShown = true;
}

void UAOEFxSubsystem::Stone(const FVector& Location, const FRotator& Turn, float Size, FLinearColor Colour)
{
	if (EnsureStage() && Stones.Num() < 40)
	{
		Stones.Add({ FTransform(Turn, Location, FVector(Size * 0.01)), Colour });
	}
}

void UAOEFxSubsystem::Strike(const FVector& From, const FVector& To, float Width, float Jag, float Seconds, EAOERibbon Made, int32 Branches, float Delay)
{
	if (!EnsureStage())
	{
		return;
	}
	if (Made == EAOERibbon::Storm)
	{
		// Filmed whole, side channels and all. Jag says how far it strays, and Width how much runs in it.
		TArray<FParticle>& Pool = Particles[static_cast<int32>(EAOEFxKind::Lightning)];
		if (Pool.Num() >= MaxParticles[static_cast<int32>(EAOEFxKind::Lightning)])
		{
			Pool.RemoveAt(0, EAllowShrinking::No);
		}
		FParticle& One = Pool.AddDefaulted_GetRef();
		One.Location = From;
		One.End = To;
		One.Velocity = One.Way = FVector::ZeroVector;
		One.Age = -Delay;
		One.Life = FMath::Max(Seconds, 0.03f);
		One.Seed = Random.FRand();
		One.SizeStart = One.SizeEnd = FMath::Clamp(Jag * 9.f, 0.7f, 2.2f) * Random.FRandRange(0.8f, 1.2f);
		const UAOEGameSettings* Settings = UAOEGameSettings::Get();
		One.Colour = FLinearColor(Width, static_cast<float>(FVector::Dist(From, To)), 0.f, Settings && Settings->IsFlashReduced() ? 0.45f : 1.f);
		return;
	}
	if (Strokes.Num() >= MaxStrokes)
	{
		Strokes.RemoveAt(0, EAllowShrinking::No);
	}
	FStroke& Stroke = Strokes.AddDefaulted_GetRef();
	Stroke.From = From;
	Stroke.To = To;
	Stroke.Width = Width;
	Stroke.Jag = Jag;
	Stroke.Seconds = FMath::Max(Seconds, 0.02f);
	Stroke.Made = Made;
	Stroke.Branches = Branches;
	Stroke.Seed = Random.RandHelper(100000);
}

void UAOEFxSubsystem::Shaft(const FVector& Foot, const FVector& Way, float Height, float Width, FLinearColor Colour, float Seconds, float Delay)
{
	if (!EnsureStage())
	{
		return;
	}
	TArray<FParticle>& Pool = Particles[static_cast<int32>(EAOEFxKind::Shaft)];
	if (Pool.Num() >= MaxParticles[static_cast<int32>(EAOEFxKind::Shaft)])
	{
		Pool.RemoveAt(0, EAllowShrinking::No);
	}
	FParticle& One = Pool.AddDefaulted_GetRef();
	One.Location = Foot;
	One.Velocity = FVector::ZeroVector;
	One.Way = Way.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	One.Colour = Colour;
	One.Age = -Delay;
	One.Life = FMath::Max(Seconds, 0.05f);
	One.SizeStart = Height;
	One.SizeEnd = Width;
	One.Seed = Random.FRand();
}

void UAOEFxSubsystem::Heave(const FVector& Ground, const FVector& Normal, float Radius, int32 Count, float Size, FLinearColor Colour, float Seconds)
{
	if (!EnsureStage())
	{
		return;
	}
	const FQuat Lie = FQuat::FindBetweenNormals(FVector::UpVector, Normal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector));
	for (int32 Index = 0; Index < Count && Slabs.Num() < 40; ++Index)
	{
		const float Angle = (Index + Random.FRandRange(-0.35f, 0.35f)) * UE_TWO_PI / Count;
		const double Out = Radius * Random.FRandRange(0.55f, 1.f);
		const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0.0);
		const double Big = Size * Random.FRandRange(0.6f, 1.25f);
		// Thrown back from the middle, like the lip of a wound in the ground.
		const FQuat Lean = FQuat(FVector::CrossProduct(FVector::UpVector, Way), Random.FRandRange(0.25f, 0.75f)) * FQuat(FVector::UpVector, Random.FRandRange(0.f, UE_TWO_PI));
		FSlab& Slab = Slabs.AddDefaulted_GetRef();
		Slab.Up = FTransform(Lie * Lean, Ground + Lie.RotateVector(Way * Out + FVector(0.0, 0.0, Big * 0.16)), FVector(Big * 0.010, Big * 0.008, Big * 0.0065));
		Slab.Down = Lie.RotateVector(FVector(Way.X * -6.0, Way.Y * -6.0, Big * -0.75));
		Slab.Colour = Colour * Random.FRandRange(0.75f, 1.1f);
		Slab.Age = Random.FRandRange(-0.05f, 0.f);
		Slab.Seconds = Seconds * Random.FRandRange(0.8f, 1.15f);
	}
}

void UAOEFxSubsystem::Bolt(const FStroke& Stroke, const FVector& From, const FVector& To, float Width, float Power, FRandomStream& Dice)
{
	// Halved, and each middle pushed aside; then the halves halved again, and pushed half as far.
	const FVector Way = To - From;
	const FVector Side = FVector::CrossProduct(Way, FMath::Abs(Way.GetSafeNormal().Z) > 0.9 ? FVector::ForwardVector : FVector::UpVector).GetSafeNormal();
	const FVector Over = FVector::CrossProduct(Side, Way).GetSafeNormal();
	const int32 Halvings = Stroke.Jag <= 0.f ? 1 : FMath::Clamp(FMath::CeilToInt32(FMath::Log2(FMath::Max(Way.Length(), 1.0) / 16.0)), 2, 4);
	const int32 Count = 1 << Halvings;
	TArray<FVector> Points;
	Points.SetNumZeroed(Count + 1);
	Points[0] = From;
	Points[Count] = To;
	double Aside = Way.Length() * Stroke.Jag;
	for (int32 Step = Count / 2; Step > 0; Step /= 2)
	{
		for (int32 Index = Step; Index < Count; Index += Step * 2)
		{
			Points[Index] = (Points[Index - Step] + Points[Index + Step]) * 0.5 + (Side * Dice.FRandRange(-1.f, 1.f) + Over * Dice.FRandRange(-0.7f, 0.7f)) * Aside;
		}
		Aside *= 0.52;
	}
	TArray<float> Widths;
	for (int32 Index = 0; Index <= Count; ++Index)
	{
		const float Share = static_cast<float>(Index) / Count;
		Widths.Add(Width * (Stroke.Jag > 0.f ? 1.f - 0.75f * Share : FMath::Max(0.04f, FMath::Sin(UE_PI * FMath::Min(Share + 0.25f, 1.f)))));
	}
	Ribbon(Points, Widths, Power, Dice.FRand(), Stroke.Made);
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
	const UAOEGameSettings* Settings = UAOEGameSettings::Get();
	const bool bSoft = Settings && Settings->IsFlashReduced();
	// Softened, it is a third as bright and dies away more slowly.
	Seconds *= bSoft ? 1.5f : 1.f;
	Candelas *= bSoft ? 0.32f : 1.f;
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
	if (Warmed < static_cast<int32>(EAOEFxKind::Count) + 4)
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

	for (int32 Index = Slabs.Num() - 1; Index >= 0; --Index)
	{
		FSlab& Slab = Slabs[Index];
		Slab.Age += DeltaTime;
		if (Slab.Age >= Slab.Seconds)
		{
			Slabs.RemoveAtSwap(Index, EAllowShrinking::No);
			continue;
		}
		// Up in an instant, a breath too far and back, and at the end slowly down again.
		const float Rise = FMath::Clamp(Slab.Age / 0.09f, 0.f, 1.f);
		const float Settle = 1.f + 0.16f * FMath::Sin(FMath::Clamp((Slab.Age - 0.06f) / 0.16f, 0.f, 1.f) * UE_PI);
		const float Sink = FMath::SmoothStep(0.62f, 1.f, Slab.Age / Slab.Seconds);
		const double Hidden = 1.0 - FMath::Sqrt(Rise) * Settle * (1.f - Sink);
		FTransform Place = Slab.Up;
		Place.AddToTranslation(Slab.Down * Hidden);
		Stones.Add({ Place, Slab.Colour });
	}

	for (int32 Kind = 0; Kind < static_cast<int32>(EAOEFxKind::Count); ++Kind)
	{
		TArray<FParticle>& Pool = Particles[Kind];
		const EAOEFxKind What = static_cast<EAOEFxKind>(Kind);
		for (int32 Index = Pool.Num() - 1; Index >= 0; --Index)
		{
			FParticle& Particle = Pool[Index];
			Particle.Age += DeltaTime;
			if (Particle.Age >= Particle.Life)
			{
				Pool.RemoveAtSwap(Index, EAllowShrinking::No);
				continue;
			}
			if (Particle.Age < 0.f)
			{
				// Its time has not come.
				continue;
			}
			if (Particle.bHoming)
			{
				const double Way = FMath::SmoothStep(0.0, 1.0, static_cast<double>(Particle.Age / Particle.Life));
				const FVector There = FMath::Lerp(Particle.Start, Particle.Home, Way) + Particle.Aside * FMath::Sin(Way * UE_DOUBLE_PI);
				Particle.Velocity = (There - Particle.Location) / FMath::Max(DeltaTime, 0.001f);
				Particle.Location = There;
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
			if (What == EAOEFxKind::Chip)
			{
				Particle.Roll += DeltaTime * FMath::Min(static_cast<float>(Particle.Velocity.Length()) * 0.03f, 16.f);
				if (Particle.Location.Z < Particle.Floor && Particle.Velocity.Z < 0.0)
				{
					Particle.Location.Z = Particle.Floor;
					Particle.Velocity = FVector(Particle.Velocity.X * 0.45, Particle.Velocity.Y * 0.45, Particle.Velocity.Z < -90.0 ? Particle.Velocity.Z * -0.28 : 0.0);
				}
			}
		}
		const int32 Own = Pool.Num();
		Pool.Append(Guests[Kind]);
		Guests[Kind].Reset();
		Draw(Kind, Eye, EyeUp);
		Pool.SetNum(Own, EAllowShrinking::No);
	}
	for (int32 Index = Strokes.Num() - 1; Index >= 0; --Index)
	{
		FStroke& Stroke = Strokes[Index];
		if (Stroke.Age >= Stroke.Seconds)
		{
			Strokes.RemoveAt(Index, EAllowShrinking::No);
			continue;
		}
		const float Left = 1.f - Stroke.Age / Stroke.Seconds;
		// The same shape for a moment, then another: that is what makes it crackle.
		FRandomStream Dice(Stroke.Seed + (Stroke.Jag > 0.f ? FMath::FloorToInt32(Stroke.Age * 26.f) : 0) * 7919);
		const float Power = Stroke.Made == EAOERibbon::Storm ? Left * Dice.FRandRange(0.65f, 1.f) : FMath::Min(1.f, Left * 1.6f) * FMath::Min(1.f, Stroke.Age / Stroke.Seconds * 7.f);
		Bolt(Stroke, Stroke.From, Stroke.To, Stroke.Width, Power, Dice);
		for (int32 Branch = 0; Branch < Stroke.Branches; ++Branch)
		{
			const FVector Way = Stroke.To - Stroke.From;
			const FVector Root = Stroke.From + Way * Dice.FRandRange(0.2f, 0.75f);
			Bolt(Stroke, Root, Root + Dice.VRandCone(Way.GetSafeNormal(), 0.8f) * Way.Length() * Dice.FRandRange(0.2f, 0.42f), Stroke.Width * 0.45f, Power * 0.7f, Dice);
		}
		Stroke.Age += DeltaTime;
	}
	DrawRibbons(Eye);
	Pieces.Reset();
	Stones.Reset();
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
	UE_LOG(LogAOE, Display, TEXT("Effects: preparing %d of %d"), Warmed + 1, Kinds + 4);
	if (Warmed < Kinds)
	{
		FAOEFxBurst Speck;
		Speck.Kind = static_cast<EAOEFxKind>(Warmed);
		Speck.Count = 1;
		Speck.Speed = 0.f;
		Speck.SizeStart = Speck.SizeEnd = 0.4f;
		Speck.Life = 9.f;
		Burst(Player->GetActorLocation(), Speck);
		Ribbon({ Player->GetActorLocation(), Player->GetActorLocation() + FVector(0.4, 0.0, 0.0) }, { 0.1f, 0.1f }, 1.f, 0.f);
		Ribbon({ Player->GetActorLocation(), Player->GetActorLocation() + FVector(0.4, 0.0, 0.0) }, { 0.1f, 0.1f }, 1.f, 0.f, EAOERibbon::Storm);
	}
	else if (UAOEMarksSubsystem* Marks = UAOEMarksSubsystem::Get(this))
	{
		static constexpr EAOEMark Each[] = { EAOEMark::Spatter, EAOEMark::Scorch, EAOEMark::Crack, EAOEMark::Lattice };
		Marks->Add(Each[FMath::Clamp(Warmed - Kinds, 0, 3)], Player->GetActorLocation() - FVector(0.0, 0.0, 92.0), FVector::UpVector, FVector::ForwardVector, 1.5f, EAOESurface::Earth, 0.1f, 9.f);
	}
	++Warmed;
}

void UAOEFxSubsystem::Draw(int32 Kind, const FVector& Eye, const FVector& EyeUp)
{
	UInstancedStaticMeshComponent* Sheet = Sheets[Kind];
	const TArray<FParticle>& Pool = Particles[Kind];
	const EAOEFxKind What = static_cast<EAOEFxKind>(Kind);

	Transforms.Reset(Pool.Num());
	if (What == EAOEFxKind::Chip)
	{
		for (const FParticle& Particle : Pool)
		{
			// Whole until the very end, and then it is gone before anyone looks at it.
			const float Left = FMath::Clamp((1.f - Particle.Age / Particle.Life) * 6.f, 0.f, 1.f);
			const FQuat Turn = FQuat(Particle.Way.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector), Particle.Roll) * FRotator(Particle.Seed * 360.f, Particle.Seed * 1370.f, Particle.Seed * 530.f).Quaternion();
			const double Size = Particle.SizeStart * Left * 0.01;
			Transforms.Emplace(Turn, Particle.Location, FVector(Size, Size * (0.65 + 0.35 * FMath::Frac(Particle.Seed * 9.f)), Size * (0.5 + 0.4 * FMath::Frac(Particle.Seed * 23.f))));
		}
		for (const FStone& Stone : Stones)
		{
			Transforms.Add(Stone.Place);
		}
		if (!Fit(*Sheet))
		{
			return;
		}
		for (int32 Index = 0; Index < Pool.Num() + Stones.Num(); ++Index)
		{
			const bool bLoose = Index < Pool.Num();
			const FLinearColor& Colour = bLoose ? Pool[Index].Colour : Stones[Index - Pool.Num()].Colour;
			const float Custom[CustomFloats] = { 0.f, bLoose ? Pool[Index].Seed : 0.37f, Colour.R, Colour.G, Colour.B, 1.f };
			Sheet->SetCustomData(Index, MakeArrayView(Custom, CustomFloats), false);
		}
		Sheet->BatchUpdateInstancesTransforms(0, Transforms, true, true, true);
		return;
	}
	for (const FParticle& Particle : Pool)
	{
		if (Particle.Age < 0.f)
		{
			Transforms.Emplace(FQuat::Identity, FVector(0.0, 0.0, -100000.0), FVector::ZeroVector);
			continue;
		}
		if (What == EAOEFxKind::Lightning || What == EAOEFxKind::Shaft)
		{
			// Laid exactly along the way it goes, and turned about that until it faces the eye.
			const FVector End = What == EAOEFxKind::Lightning ? Particle.End : Particle.Location + Particle.Way * Particle.SizeStart;
			const FVector Along = End - Particle.Location;
			const double Far = FMath::Max(Along.Length(), 1.0);
			const FVector Middle = (Particle.Location + End) * 0.5;
			const FMatrix Lie = FRotationMatrix::MakeFromXZ(Along.IsNearlyZero() ? FVector::UpVector : Along, Eye - Middle);
			// The channel begins and ends a little inside its picture, which is eight times as long as it is high.
			const double Wide = What == EAOEFxKind::Lightning ? Far * 0.125 * Particle.SizeStart * (FMath::Frac(Particle.Seed * 57.f) > 0.5f ? -1.0 : 1.0) : Particle.SizeEnd;
			Transforms.Emplace(Lie.Rotator(), Middle, FVector(Far * (What == EAOEFxKind::Lightning ? 0.01025 : 0.01), Wide * 0.01, 1.0));
			continue;
		}
		const float Age = Particle.Age / Particle.Life;
		const float Size = FMath::Lerp(Particle.SizeStart, Particle.SizeEnd, FMath::Sqrt(Age));
		const FVector Out = (Eye - Particle.Location).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		FVector Place = Particle.Location;
		// Long is the way across the picture. The engine's plane faces up its own Z axis and is one metre wide.
		FVector Long;
		FVector Scale(Size * 0.01);
		if (What == EAOEFxKind::Sweep)
		{
			// It lies in the plane the blade turns in, not towards the eye.
			Transforms.Emplace(FRotationMatrix::MakeFromZX(Particle.Velocity, Particle.Way).Rotator(), Place, Scale);
			continue;
		}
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
			// It was filmed falling, so what is below in the picture has to be below here, whichever way it is thrown.
			Scale.Y *= FVector::DotProduct(FVector::CrossProduct(Out, Flat), EyeUp) > 0.0 ? -1.0 : 1.0;
			Place += Flat.GetSafeNormal() * Size * 0.42 * Seen;
			break;
		}
		case EAOEFxKind::Bed:
		{
			// Upright and half as high again as it is wide. Its foot is a twentieth of the way up the picture.
			Long = FVector::CrossProduct(Out, EyeUp).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
			Place += FVector::CrossProduct(Long, Out).GetSafeNormal() * Size * 1.5 * 0.44;
			Place += Out * 14.0;
			Scale.Y *= 1.5;
			Scale.X *= Particle.Seed > 0.5f ? -1.0 : 1.0;
			break;
		}
		case EAOEFxKind::Tongue:
		{
			// Thrown from a tenth of the way across. Thrown at the eye it grows shorter, but never into a ball.
			const FVector Flat = Particle.Way - Out * FVector::DotProduct(Particle.Way, Out);
			const double Seen = FMath::Max(Flat.Length(), 0.5);
			Long = Flat;
			Scale.X *= Seen;
			Scale.Y *= Particle.Seed > 0.5f ? -0.5 : 0.5;
			Place += Flat.GetSafeNormal() * Size * 0.40 * Seen;
			break;
		}
		case EAOEFxKind::Flame:
		{
			// Its tip leans the way it is carried, or streams out behind.
			const FVector Up = Particle.bShown ? Particle.Way : Particle.bTrailing ? EyeUp * 0.15 - Particle.Way : EyeUp + Particle.Velocity * 0.006;
			Long = FVector::CrossProduct(Out, Up).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector).RotateAngleAxisRad(Particle.bShown ? 0.f : (Particle.Seed - 0.5f) * (Particle.bTrailing ? 0.3f : 0.5f), Out);
			// The film is taller than the flame, and its root is a little above the lower edge. The root is what belongs at this point.
			Scale *= FlameFilm;
			Place += FVector::CrossProduct(Long, Out).GetSafeNormal() * Size * FlameFilm * (0.5 - FlameRoot);
			Scale.X *= (FMath::Frac(Particle.Seed * 7.f) > 0.5f ? -1.0 : 1.0) / 1.5;
			break;
		}
		case EAOEFxKind::Veil:
		case EAOEFxKind::Comet:
		{
			// Coming at the eye it grows shorter, but never so short that it is only a ball.
			const FVector Flat = Particle.Way - Out * FVector::DotProduct(Particle.Way, Out);
			const double Seen = FMath::Max(Flat.Length(), 0.62);
			Long = Flat;
			Scale.X *= Seen;
			Scale.Y *= Particle.Seed > 0.5f ? -0.5 : 0.5;
			Place -= Flat.GetSafeNormal() * Size * 0.30 * Seen;
			break;
		}
		case EAOEFxKind::Gout:
		{
			const FVector Flat = Particle.Way - Out * FVector::DotProduct(Particle.Way, Out);
			const double Seen = FMath::Max(Flat.Length(), 0.55);
			Long = Flat;
			Scale.X *= Seen;
			// Four times as long as it is high, the nose close to the right edge.
			Scale.Y *= Particle.Seed > 0.5f ? -0.25 : 0.25;
			Place -= Flat.GetSafeNormal() * Size * 0.455 * Seen;
			break;
		}
		case EAOEFxKind::Dust:
		case EAOEFxKind::Blast:
		{
			// Upright, as it was filmed: the fire stands on the ground and the smoke rises. Drawn a little nearer the eye and as much smaller, so the ground does not cut it.
			Long = FVector::CrossProduct(Out, EyeUp).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
			Place.Z += Size * (What == EAOEFxKind::Dust ? DustMiddle : BlastMiddle);
			const double Far = FMath::Max((Eye - Place).Length(), 1.0), Near = FMath::Min(Size * 0.34, Far * 0.5);
			Place += (Eye - Place) / Far * Near;
			Scale *= (Far - Near) / Far;
			Scale.X *= Particle.Seed > 0.5f ? -1.0 : 1.0;
			break;
		}
		default:
			Long = EyeUp.RotateAngleAxisRad(Particle.Roll + Age * (Particle.Seed - 0.5f) * 1.2f, Out);
			break;
		}
		const FMatrix Facing = FRotationMatrix::MakeFromZX(Out, Long.IsNearlyZero() ? EyeUp : Long);
		Transforms.Emplace(Facing.Rotator(), Place, Scale);
	}

	if (!Fit(*Sheet))
	{
		return;
	}
	for (int32 Index = 0; Index < Pool.Num(); ++Index)
	{
		const FParticle& Particle = Pool[Index];
		const float Custom[CustomFloats] = { Particle.bShown ? -1.f : Particle.Age / Particle.Life, Particle.Seed, Particle.Colour.R, Particle.Colour.G, Particle.Colour.B, Particle.Colour.A };
		Sheet->SetCustomData(Index, MakeArrayView(Custom, CustomFloats), false);
	}
	Sheet->BatchUpdateInstancesTransforms(0, Transforms, true, true, true);
}

bool UAOEFxSubsystem::Fit(UInstancedStaticMeshComponent& Sheet)
{
	const int32 Have = Sheet.GetInstanceCount();
	if (Have < Transforms.Num())
	{
		const TArray<FTransform> More(Transforms.GetData() + Have, Transforms.Num() - Have);
		Sheet.AddInstances(More, false, true);
	}
	const int32 Total = Sheet.GetInstanceCount();
	while (Transforms.Num() < Total)
	{
		Transforms.Emplace(FQuat::Identity, FVector(0.0, 0.0, -100000.0), FVector::ZeroVector);
	}
	return Total > 0;
}

void UAOEFxSubsystem::DrawRibbons(const FVector& Eye)
{
	DrawCords(Cords, Eye, false);
	DrawCords(Arcs, Eye, true);
}

void UAOEFxSubsystem::DrawCords(UInstancedStaticMeshComponent* Sheet, const FVector& Eye, bool bLit)
{
	Transforms.Reset(Pieces.Num());
	for (const FPiece& Piece : Pieces)
	{
		if ((Piece.Made != EAOERibbon::Blood) != bLit)
		{
			continue;
		}
		const double Wide = FMath::Max(Piece.Wide[0], Piece.Wide[1]);
		const FVector Way = Piece.To - Piece.From;
		const FVector Middle = (Piece.From + Piece.To) * 0.5;
		// Lies along the cord and turns its broad side to the eye. The picture reaches past both ends by its own half width, for the round caps.
		const FMatrix Facing = FRotationMatrix::MakeFromXZ(Way.IsNearlyZero() ? FVector::ForwardVector : Way, Eye - Middle);
		Transforms.Emplace(Facing.Rotator(), Middle, FVector((Way.Length() + Wide * 2.0) * 0.01, Wide * 0.02, 1.0));
	}
	if (!Sheet || !Fit(*Sheet))
	{
		return;
	}
	int32 Index = 0;
	for (const FPiece& Piece : Pieces)
	{
		if ((Piece.Made != EAOERibbon::Blood) != bLit)
		{
			continue;
		}
		const float Wide = FMath::Max(Piece.Wide[0], Piece.Wide[1]);
		// How far along, seed, both widths as shares of the greater, the length in half widths, strength.
		const float Custom[CustomFloats] = { Piece.Along, Piece.Seed, Piece.Wide[0] / Wide, Piece.Wide[1] / Wide, static_cast<float>(FVector::Dist(Piece.From, Piece.To)) / Wide, Piece.Made == EAOERibbon::Light ? Piece.Power + 2.f : Piece.Power };
		Sheet->SetCustomData(Index++, MakeArrayView(Custom, CustomFloats), false);
	}
	Sheet->BatchUpdateInstancesTransforms(0, Transforms, true, true, true);
}

#include "FX/AOEMarksSubsystem.h"

#include "Components/DecalComponent.h"
#include "Components/SceneComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"

namespace
{
	constexpr int32 MostMarks = 130;
	/** Past this many, the oldest start to go early. */
	constexpr int32 Crowded = 105;
	constexpr float FadeSeconds = 4.f;
	constexpr float EarlyFadeSeconds = 1.2f;
	/** More layers than this in one place add nothing to see and cost a great deal. */
	constexpr int32 MostLayers = 3;

	bool IsBlood(EAOEMark Kind)
	{
		return Kind < EAOEMark::Scorch;
	}
}

UAOEMarksSubsystem* UAOEMarksSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<UAOEMarksSubsystem>() : nullptr;
}

bool UAOEMarksSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAOEMarksSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOEMarksSubsystem, STATGROUP_Tickables);
}

void UAOEMarksSubsystem::Deinitialize()
{
	Marks.Reset();
	Free.Reset();
	Decals.Reset();
	Stage = nullptr;
	Super::Deinitialize();
}

UDecalComponent* UAOEMarksSubsystem::TakeDecal(int32& OutSlot)
{
	if (!Stage)
	{
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		Stage = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
		if (!Stage)
		{
			return nullptr;
		}
		USceneComponent* Root = NewObject<USceneComponent>(Stage);
		Stage->SetRootComponent(Root);
		Root->RegisterComponent();
	}
	if (Free.IsEmpty() && Decals.Num() >= MostMarks && !Marks.IsEmpty())
	{
		Release(0);
	}
	if (!Free.IsEmpty())
	{
		OutSlot = Free.Pop(EAllowShrinking::No);
		return Decals[OutSlot];
	}
	UDecalComponent* Decal = NewObject<UDecalComponent>(Stage);
	Decal->SetupAttachment(Stage->GetRootComponent());
	Decal->RegisterComponent();
	OutSlot = Decals.Add(Decal);
	return Decal;
}

void UAOEMarksSubsystem::Release(int32 Index)
{
	const int32 Slot = Marks[Index].Slot;
	Decals[Slot]->SetVisibility(false);
	Free.Add(Slot);
	Marks.RemoveAt(Index, EAllowShrinking::No);
}

void UAOEMarksSubsystem::ClearBlood()
{
	for (int32 Index = Marks.Num() - 1; Index >= 0; --Index)
	{
		if (IsBlood(Marks[Index].Kind))
		{
			Release(Index);
		}
	}
}

void UAOEMarksSubsystem::Add(EAOEMark Kind, const FVector& Location, const FVector& Normal, const FVector& Along, float Size, EAOESurface Surface, float Spread, float Seconds)
{
	if (!bLooked)
	{
		bLooked = true;
		Blood = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_MarkBlood.M_MarkBlood"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Scorch = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_MarkScorch.M_MarkScorch"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Crack = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_MarkCrack.M_MarkCrack"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Lattice = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_MarkLattice.M_MarkLattice"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Blood || !Scorch)
		{
			UE_LOG(LogAOE, Warning, TEXT("Mark materials are missing, so blood and burns leave nothing behind. Run Tools/setup_project.py effects."));
		}
	}
	UMaterialInterface* Material = IsBlood(Kind) ? Blood : Kind == EAOEMark::Scorch ? Scorch : Kind == EAOEMark::Crack ? Crack : Lattice;
	if (!Material || (Kind == EAOEMark::Scorch && Surface == EAOESurface::Water))
	{
		return;
	}

	// Already covered here: wet the newest mark again rather than laying one more over it.
	int32 Layers = 0;
	for (int32 Index = Marks.Num() - 1; Index >= 0; --Index)
	{
		FMark& Old = Marks[Index];
		const bool bSameKind = IsBlood(Kind) ? IsBlood(Old.Kind) : Old.Kind == Kind;
		if (bSameKind && Kind != EAOEMark::Pool && Kind != EAOEMark::Lattice && FVector::DistSquared(Old.Location, Location) < FMath::Square(0.45f * FMath::Max(Old.Size, Size)))
		{
			if (++Layers >= (IsBlood(Kind) ? MostLayers : 1))
			{
				Old.Dry = 0.f;
				Old.Life = FMath::Max(Old.Life, FMath::Min(Old.Age, Old.Spread) + Seconds);
				Old.NextLook = 0.f;
				return;
			}
		}
	}

	FMark Mark;
	UDecalComponent* Decal = TakeDecal(Mark.Slot);
	if (!Decal)
	{
		return;
	}
	const int32 Row = IsBlood(Kind) ? static_cast<int32>(Kind) : 0;
	Mark.Code = static_cast<int32>(Surface) * 16 + Row * 4 + Random.RandHelper(4);
	Mark.Kind = Kind;
	Mark.Spread = FMath::Max(Spread, 0.02f);
	Mark.Life = Seconds;
	Mark.DrySeconds = Surface == EAOESurface::Earth ? 9.f : (Surface == EAOESurface::Stone ? 38.f : 22.f);
	Mark.Location = Location;
	Mark.Size = Size;

	// A decal looks along its X axis. Across the picture is its Z axis, and down the picture is its Y axis.
	const FVector Into = -Normal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	FVector Flat = Along - Into * FVector::DotProduct(Along, Into);
	FMatrix Turn;
	if (Kind == EAOEMark::Run)
	{
		const FVector Down = FVector::DownVector - Into * FVector::DotProduct(FVector::DownVector, Into);
		Turn = FRotationMatrix::MakeFromXY(Into, Down);
	}
	else
	{
		if (Kind != EAOEMark::Streak || Flat.IsNearlyZero())
		{
			Flat = FVector::CrossProduct(Into, Random.GetUnitVector());
		}
		Turn = FRotationMatrix::MakeFromXZ(Into, Flat);
	}
	// A streak starts where it landed and runs on from there.
	const FVector Middle = Kind == EAOEMark::Streak ? Location + Flat.GetSafeNormal() * Size * 0.55 : (Kind == EAOEMark::Run ? Location + FVector(0.0, 0.0, -0.35 * Size) : Location);
	Decal->SetDecalMaterial(Material);
	Decal->DecalSize = FVector(Kind == EAOEMark::Run ? 26.0 : 20.0, Size, Size);
	Decal->SetFadeScreenSize(0.004f);
	Decal->SetSortOrder(IsBlood(Kind) ? 1 : 0);
	Decal->SetWorldTransform(FTransform(Turn.Rotator(), Middle));
	Decal->SetVisibility(true);
	Decal->MarkRenderStateDirty();
	Show(Mark);
	Marks.Add(Mark);

	if (Marks.Num() > Crowded)
	{
		for (int32 Index = 0; Index < Marks.Num() - Crowded; ++Index)
		{
			Marks[Index].Life = FMath::Min(Marks[Index].Life, Marks[Index].Age + EarlyFadeSeconds);
			Marks[Index].NextLook = 0.f;
		}
	}
}

void UAOEMarksSubsystem::Show(const FMark& Mark) const
{
	const float Share = FMath::Clamp(Mark.Age / Mark.Spread, 0.f, 1.f);
	const float Reach = 1.f - FMath::Square(1.f - Share);
	const float Solid = FMath::Clamp((Mark.Life - Mark.Age) / FMath::Min(FadeSeconds, Mark.Life * 0.5f), 0.f, 1.f);
	Decals[Mark.Slot]->SetDecalColor(FLinearColor(Reach, FMath::Min(Mark.Dry, 1.f), static_cast<float>(Mark.Code), Solid));
}

void UAOEMarksSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	for (int32 Index = Marks.Num() - 1; Index >= 0; --Index)
	{
		FMark& Mark = Marks[Index];
		Mark.Age += DeltaTime;
		Mark.Dry += DeltaTime / Mark.DrySeconds;
		if (Mark.Age >= Mark.Life)
		{
			Release(Index);
			continue;
		}
		// Every frame while it moves; now and then while it only dries.
		Mark.NextLook -= DeltaTime;
		const bool bMoving = Mark.Age < Mark.Spread + 0.05f || Mark.Life - Mark.Age < FadeSeconds || (Mark.Kind == EAOEMark::Scorch && Mark.Dry < 1.f) || Mark.Kind == EAOEMark::Lattice;
		if (bMoving || Mark.NextLook <= 0.f)
		{
			Mark.NextLook = 0.4f;
			Show(Mark);
		}
	}
}

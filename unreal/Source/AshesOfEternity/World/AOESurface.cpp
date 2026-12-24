#include "World/AOESurface.h"

#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace
{
	const FName SurfaceTags[] = { TEXT("Surface.Earth"), TEXT("Surface.Litter"), TEXT("Surface.Stone"), TEXT("Surface.Wood"), TEXT("Surface.Water") };
}

AAOESurfaceMap::AAOESurfaceMap()
{
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AAOESurfaceMap::Fill(FVector2D InCorner, float InSquare, int32 InColumns, const FString& InSquares)
{
	Corner = InCorner;
	Square = FMath::Max(InSquare, 1.f);
	Columns = InColumns;
	Squares.Reset(InSquares.Len());
	for (const TCHAR Digit : InSquares)
	{
		Squares.Add(static_cast<uint8>(FMath::Clamp(Digit - TEXT('0'), 0, 4)));
	}
	MarkPackageDirty();
}

void AAOESurfaceMap::MarkSurface(UPrimitiveComponent* Component, EAOESurface Surface)
{
	if (Component)
	{
		Component->ComponentTags.AddUnique(SurfaceTags[static_cast<int32>(Surface)]);
	}
}

EAOESurface AAOESurfaceMap::AtPoint(const FVector& Point) const
{
	const int32 Column = FMath::FloorToInt32((Point.X - Corner.X) / Square);
	const int32 Row = FMath::FloorToInt32((Point.Y - Corner.Y) / Square);
	const int32 Index = Row * Columns + Column;
	return Column >= 0 && Column < Columns && Squares.IsValidIndex(Index) ? static_cast<EAOESurface>(Squares[Index]) : EAOESurface::Earth;
}

EAOESurface AAOESurfaceMap::At(const FHitResult& Hit)
{
	const UPrimitiveComponent* Component = Hit.GetComponent();
	if (!Component)
	{
		return EAOESurface::Earth;
	}
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(SurfaceTags); ++Index)
	{
		if (Component->ComponentHasTag(SurfaceTags[Index]))
		{
			return static_cast<EAOESurface>(Index);
		}
	}
	for (TActorIterator<AAOESurfaceMap> It(Component->GetWorld()); It; ++It)
	{
		return It->AtPoint(Hit.ImpactPoint);
	}
	return EAOESurface::Earth;
}

bool AAOESurfaceMap::FindPatch(EAOESurface Surface, const FVector& Near, FVector& OutPoint) const
{
	const int32 Rows = Columns > 0 ? Squares.Num() / Columns : 0;
	double Best = TNumericLimits<double>::Max();
	for (int32 Row = 1; Row < Rows - 1; ++Row)
	{
		for (int32 Column = 1; Column < Columns - 1; ++Column)
		{
			int32 Same = 0;
			for (int32 Step = 0; Step < 9; ++Step)
			{
				Same += Squares[(Row + Step / 3 - 1) * Columns + Column + Step % 3 - 1] == static_cast<uint8>(Surface) ? 1 : 0;
			}
			const FVector Middle(Corner.X + (Column + 0.5) * Square, Corner.Y + (Row + 0.5) * Square, Near.Z);
			const double Away = FVector::DistSquared2D(Middle, Near);
			if (Same >= 9 && Away < Best)
			{
				Best = Away;
				OutPoint = Middle;
			}
		}
	}
	return Best < TNumericLimits<double>::Max();
}

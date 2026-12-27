#include "World/AOEWays.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"

bool AOEWays::IsClear(const UWorld& World, const FVector& From, const FVector& To)
{
	const FVector Lift(0.0, 0.0, -10.0);
	const FVector Level(To.X, To.Y, From.Z);
	return !World.SweepTestByObjectType(From + Lift, Level + Lift, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeCapsule(33.f, 52.f));
}

TArray<FVector> AOEWays::Find(const UWorld& World, const FVector& From, const FVector& To, int32 Tries)
{
	constexpr double Pace = 85.0;
	constexpr int32 Reach = 34;
	constexpr int32 Wide = Reach * 2 + 1;
	TArray<FVector> Route;
	const FVector Middle((From.X + To.X) * 0.5, (From.Y + To.Y) * 0.5, From.Z);
	const auto Place = [&](int32 Cell) { return Middle + FVector((Cell % Wide - Reach) * Pace, (Cell / Wide - Reach) * Pace, 0.0); };
	const auto CellAt = [&](const FVector& At) { return FMath::Clamp(FMath::RoundToInt32((At.Y - Middle.Y) / Pace) + Reach, 0, Wide - 1) * Wide + FMath::Clamp(FMath::RoundToInt32((At.X - Middle.X) / Pace) + Reach, 0, Wide - 1); };
	TArray<float> Cost;
	TArray<int32> Came;
	Cost.Init(TNumericLimits<float>::Max(), Wide * Wide);
	Came.Init(INDEX_NONE, Wide * Wide);
	struct FStep
	{
		float Guess;
		int32 Cell;
		bool operator<(const FStep& Other) const { return Guess < Other.Guess; }
	};
	TArray<FStep> Open;
	const int32 First = CellAt(From);
	const int32 Last = CellAt(To);
	Cost[First] = 0.f;
	Open.HeapPush({ 0.f, First });
	int32 Nearest = First;
	double Best = FVector::Dist2D(Place(First), To);
	for (int32 Count = 0; Count < Tries && !Open.IsEmpty(); ++Count)
	{
		FStep Now;
		Open.HeapPop(Now, EAllowShrinking::No);
		const FVector Here = Now.Cell == First ? From : Place(Now.Cell);
		const double Left = FVector::Dist2D(Here, To);
		if (Left < Best)
		{
			Best = Left;
			Nearest = Now.Cell;
		}
		if (Now.Cell == Last || Left < Pace * 1.5)
		{
			Nearest = Now.Cell;
			break;
		}
		for (int32 Side = 0; Side < 9; ++Side)
		{
			const int32 X = Now.Cell % Wide + Side % 3 - 1;
			const int32 Y = Now.Cell / Wide + Side / 3 - 1;
			if (Side == 4 || X < 0 || Y < 0 || X >= Wide || Y >= Wide)
			{
				continue;
			}
			const int32 Next = Y * Wide + X;
			const float Price = Cost[Now.Cell] + static_cast<float>(FVector::Dist2D(Here, Place(Next)));
			if (Price < Cost[Next] - 1.f && IsClear(World, Here, Place(Next)))
			{
				Cost[Next] = Price;
				Came[Next] = Now.Cell;
				Open.HeapPush({ Price + static_cast<float>(FVector::Dist2D(Place(Next), To)), Next });
			}
		}
	}
	for (int32 Cell = Nearest; Cell != INDEX_NONE && Cell != First; Cell = Came[Cell])
	{
		Route.Insert(Place(Cell), 0);
	}
	return Route;
}

bool AOEWays::TakeTurn()
{
	static uint64 Last = 0;
	if (Last == GFrameCounter)
	{
		return false;
	}
	Last = GFrameCounter;
	return true;
}

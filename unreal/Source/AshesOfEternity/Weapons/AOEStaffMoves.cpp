#include "Weapons/AOEStaffMoves.h"

namespace
{
	const TArray<FAOEStaffMove>& Moves()
	{
		// Thrust, Wheel, Sweep and Rake are the plain attack. Call, Plant and CastDown are for great spells.
		// Pour, Ward, Heave, Jab and Lift belong to the schools that come after Fire.
		static const TArray<FAOEStaffMove> All =
		{
			{ TEXT("Thrust"), 0.62f, 0.18f, TEXT("CastThrust"), 0.667f,
				{
					{ 0.09f, FVector(-34, -10, 120), FVector(0.3, 0.95, 0.12), 1.0f, -0.42f, -0.05f },
					{ 0.18f, FVector(-6, 62, 130), FVector(0, 1, 0.05), 1.0f, 0.34f, 0.2f },
					{ 0.29f, FVector(-10, 52, 128), FVector(0.05, 1, 0.1), 1.0f, 0.22f, 0.12f },
					{ 0.45f, FVector(-36, 30, 110), FVector(0.12, 0.6, 0.8), 0.3f, 0.0f, 0.0f }
				} },
			{ TEXT("Wheel"), 0.7f, 0.33f, TEXT("CastWheel"), 0.667f,
				{
					{ 0.07f, FVector(-34, 36, 118), FVector(0.65, 0.15, 0.74), 0.0f, -0.2f, 0.0f },
					{ 0.13f, FVector(-24, 46, 124), FVector(0.98, 0.15, -0.1), 0.0f, -0.1f, 0.0f },
					{ 0.19f, FVector(-20, 48, 126), FVector(0.1, 0.15, -0.98), 0.0f, 0.05f, 0.0f },
					{ 0.25f, FVector(-20, 48, 128), FVector(-0.96, 0.25, 0.05), 0.0f, 0.1f, 0.02f },
					{ 0.33f, FVector(-12, 54, 132), FVector(-0.05, 0.9, 0.42), 1.0f, 0.24f, 0.12f },
					{ 0.43f, FVector(-12, 50, 128), FVector(0.05, 0.93, 0.36), 1.0f, 0.18f, 0.08f },
					{ 0.57f, FVector(-38, 28, 108), FVector(0.08, 0.36, 0.92), 0.2f, 0.0f, 0.0f }
				} },
			{ TEXT("Sweep"), 0.72f, 0.23f, TEXT("CastSweep"), 0.600f,
				{
					{ 0.1f, FVector(-30, 14, 114), FVector(-0.92, -0.3, 0.14), 1.0f, -0.62f, 0.0f },
					{ 0.17f, FVector(-16, 42, 110), FVector(-0.62, 0.78, 0.02), 1.0f, -0.15f, 0.1f },
					{ 0.23f, FVector(0, 50, 110), FVector(0.1, 1, 0.02), 1.0f, 0.22f, 0.14f },
					{ 0.31f, FVector(12, 36, 114), FVector(0.86, 0.44, 0.1), 1.0f, 0.62f, 0.06f },
					{ 0.42f, FVector(-2, 36, 126), FVector(0.62, 0.22, 0.74), 0.6f, 0.35f, 0.0f },
					{ 0.58f, FVector(-38, 26, 108), FVector(0.18, 0.14, 0.97), 0.1f, 0.0f, 0.0f }
				} },
			{ TEXT("Call"), 0.95f, 0.42f, NAME_None, 0.000f,
				{
					{ 0.1f, FVector(-22, 26, 152), FVector(-0.5, -0.2, 0.8), 0.6f, -0.22f, -0.08f },
					{ 0.19f, FVector(-10, 24, 174), FVector(-0.8, 0.42, 0.42), 0.0f, 0.0f, -0.12f },
					{ 0.27f, FVector(-8, 24, 178), FVector(0.4, 0.82, 0.42), 0.0f, 0.1f, -0.14f },
					{ 0.34f, FVector(-8, 28, 170), FVector(0.2, -0.2, 0.96), 0.7f, 0.0f, -0.1f },
					{ 0.42f, FVector(-6, 56, 126), FVector(0, 0.94, 0.34), 1.0f, 0.18f, 0.22f },
					{ 0.62f, FVector(-8, 54, 124), FVector(0.02, 0.92, 0.4), 1.0f, 0.12f, 0.16f },
					{ 0.8f, FVector(-36, 30, 108), FVector(0.08, 0.36, 0.92), 0.2f, 0.0f, 0.0f }
				} },
			{ TEXT("Plant"), 0.95f, 0.36f, NAME_None, 0.000f,
				{
					{ 0.12f, FVector(-16, 40, 144), FVector(0.1, 0.1, 0.98), 1.0f, -0.1f, -0.12f },
					{ 0.24f, FVector(-8, 42, 162), FVector(0, -0.12, 1), 1.0f, 0.0f, -0.16f },
					{ 0.36f, FVector(-6, 52, 112), FVector(0, 0.1, 0.99), 1.0f, 0.0f, 0.26f },
					{ 0.66f, FVector(-6, 52, 112), FVector(0, 0.1, 0.99), 1.0f, 0.0f, 0.2f },
					{ 0.82f, FVector(-32, 32, 108), FVector(0.04, 0.1, 0.99), 0.3f, 0.0f, 0.0f }
				} },
			{ TEXT("Rake"), 0.78f, 0.24f, TEXT("CastSweep"), 0.600f,
				{
					{ 0.1f, FVector(-38, -4, 98), FVector(-0.86, -0.38, -0.34), 1.0f, -0.78f, 0.1f },
					{ 0.18f, FVector(-18, 40, 96), FVector(-0.62, 0.76, -0.22), 1.0f, -0.2f, 0.22f },
					{ 0.24f, FVector(2, 54, 108), FVector(0.22, 0.97, 0.06), 1.0f, 0.34f, 0.18f },
					{ 0.33f, FVector(16, 36, 124), FVector(0.9, 0.26, 0.34), 1.0f, 0.8f, 0.04f },
					{ 0.46f, FVector(2, 30, 134), FVector(0.52, -0.05, 0.85), 0.7f, 0.45f, -0.06f },
					{ 0.62f, FVector(-36, 26, 110), FVector(0.16, 0.14, 0.97), 0.1f, 0.05f, 0.0f }
				} },
			{ TEXT("CastDown"), 0.8f, 0.34f, TEXT("CastWheel"), 0.667f,
				{
					{ 0.12f, FVector(-30, -2, 140), FVector(-0.15, -0.48, 0.86), 0.5f, -0.46f, -0.14f },
					{ 0.24f, FVector(-18, 24, 152), FVector(0, 0.28, 0.96), 1.0f, -0.1f, -0.06f },
					{ 0.34f, FVector(-6, 60, 116), FVector(0.05, 0.95, -0.3), 1.0f, 0.36f, 0.3f },
					{ 0.46f, FVector(-8, 58, 110), FVector(0.06, 0.97, -0.22), 1.0f, 0.28f, 0.24f },
					{ 0.64f, FVector(-38, 30, 106), FVector(0.08, 0.5, 0.86), 0.2f, 0.0f, 0.04f }
				} },
			{ TEXT("Pour"), 0.94f, 0.42f, TEXT("CastSweep"), 0.600f,
				{
					{ 0.12f, FVector(-32, 16, 112), FVector(-0.7, -0.35, 0.62), 0.8f, -0.4f, 0.0f },
					{ 0.22f, FVector(-12, 36, 136), FVector(-0.1, 0.1, 0.98), 1.0f, -0.12f, -0.06f },
					{ 0.32f, FVector(10, 44, 128), FVector(0.78, 0.5, 0.36), 1.0f, 0.26f, 0.02f },
					{ 0.42f, FVector(0, 56, 114), FVector(0.18, 0.98, -0.08), 1.0f, 0.16f, 0.18f },
					{ 0.54f, FVector(-14, 48, 116), FVector(-0.42, 0.89, 0.16), 1.0f, -0.1f, 0.12f },
					{ 0.74f, FVector(-36, 28, 110), FVector(-0.06, 0.32, 0.94), 0.3f, 0.0f, 0.0f }
				} },
			{ TEXT("Ward"), 0.86f, 0.32f, NAME_None, 0.000f,
				{
					{ 0.12f, FVector(-12, 40, 118), FVector(-0.3, 0.05, 0.95), 1.0f, -0.14f, 0.06f },
					{ 0.22f, FVector(-2, 30, 114), FVector(0, -0.05, 1), 1.0f, 0.0f, 0.16f },
					{ 0.32f, FVector(-2, 46, 136), FVector(0, 0.06, 1), 1.0f, 0.0f, -0.12f },
					{ 0.56f, FVector(-4, 44, 132), FVector(0, 0.06, 1), 0.8f, 0.0f, -0.07f },
					{ 0.72f, FVector(-34, 28, 110), FVector(0.05, 0.1, 0.99), 0.2f, 0.0f, 0.0f }
				} },
			{ TEXT("Heave"), 1.02f, 0.46f, NAME_None, 0.000f,
				{
					{ 0.14f, FVector(-12, 44, 92), FVector(0.62, 0.66, -0.42), 1.0f, 0.1f, 0.34f },
					{ 0.28f, FVector(-10, 50, 86), FVector(0.4, 0.7, -0.6), 1.0f, 0.06f, 0.42f },
					{ 0.46f, FVector(-6, 48, 144), FVector(0, 0.7, 0.72), 1.0f, 0.0f, -0.2f },
					{ 0.62f, FVector(-8, 42, 146), FVector(0, 0.38, 0.92), 1.0f, 0.0f, -0.16f },
					{ 0.84f, FVector(-36, 28, 110), FVector(0.05, 0.14, 0.98), 0.3f, 0.0f, 0.0f }
				} },
			{ TEXT("Jab"), 0.46f, 0.12f, TEXT("CastJab"), 0.567f,
				{
					{ 0.06f, FVector(-40, 2, 124), FVector(0.1, 0.97, 0.22), 1.0f, -0.34f, -0.02f },
					{ 0.12f, FVector(-8, 66, 136), FVector(0, 1, 0.1), 1.0f, 0.38f, 0.14f },
					{ 0.19f, FVector(-16, 50, 132), FVector(0.05, 0.97, 0.22), 1.0f, 0.18f, 0.06f },
					{ 0.32f, FVector(-38, 28, 112), FVector(0.1, 0.5, 0.84), 0.3f, 0.0f, 0.0f }
				} },
			{ TEXT("Lift"), 1.0f, 0.44f, NAME_None, 0.000f,
				{
					{ 0.16f, FVector(-20, 40, 126), FVector(0.05, 0.16, 0.98), 0.6f, -0.06f, 0.0f },
					{ 0.32f, FVector(-10, 44, 158), FVector(0, 0.04, 1), 0.4f, 0.0f, -0.1f },
					{ 0.44f, FVector(-8, 52, 160), FVector(0, 0.58, 0.8), 0.6f, 0.04f, -0.04f },
					{ 0.66f, FVector(-10, 50, 152), FVector(0, 0.52, 0.84), 0.6f, 0.02f, -0.04f },
					{ 0.84f, FVector(-36, 30, 112), FVector(0.05, 0.24, 0.96), 0.2f, 0.0f, 0.0f }
				} },
			{ TEXT("Charge"), 999.0f, 0.0f, NAME_None, 0.000f,
				{
					{ 0.16f, FVector(-20, 42, 120), FVector(0.2, 0.18, 0.96), 1.0f, -0.08f, 0.04f },
					{ 0.34f, FVector(-5, 44, 140), FVector(0, 0.08, 1), 1.0f, 0.0f, -0.1f },
					{ 998.0f, FVector(-5, 44, 140), FVector(0, 0.08, 1), 1.0f, 0.0f, -0.1f }
				} },
			// ---- The sword. From his right shoulder down to his left hip, back up the way it came, and straight in.
			{ TEXT("CutDown"), 0.66f, 0.22f, TEXT("CastSweep"), 0.600f,
				{
					{ 0.10f, FVector(-40, 4, 158), FVector(-0.35, -0.62, 0.70), 0.35f, -0.62f, -0.08f },
					{ 0.17f, FVector(-24, 34, 146), FVector(-0.28, 0.72, 0.64), 0.35f, -0.10f, 0.08f },
					{ 0.22f, FVector(-2, 50, 118), FVector(0.34, 0.93, -0.12), 0.2f, 0.30f, 0.20f },
					{ 0.29f, FVector(20, 36, 92), FVector(0.76, 0.42, -0.50), 0.0f, 0.62f, 0.20f },
					{ 0.42f, FVector(20, 26, 94), FVector(0.86, -0.06, -0.50), 0.0f, 0.50f, 0.10f }
				} },
			{ TEXT("CutBack"), 0.64f, 0.20f, TEXT("CastWheel"), 0.667f,
				{
					{ 0.09f, FVector(28, 22, 104), FVector(0.88, -0.36, -0.30), 0.0f, 0.70f, 0.06f },
					{ 0.15f, FVector(14, 44, 114), FVector(0.72, 0.66, 0.00), 0.0f, 0.34f, 0.12f },
					{ 0.20f, FVector(-10, 54, 122), FVector(-0.10, 0.98, 0.16), 0.0f, -0.08f, 0.12f },
					{ 0.28f, FVector(-40, 32, 132), FVector(-0.86, 0.38, 0.34), 0.0f, -0.52f, 0.02f },
					{ 0.42f, FVector(-46, 12, 128), FVector(-0.80, -0.20, 0.56), 0.0f, -0.36f, 0.0f }
				} },
			{ TEXT("CutThrust"), 0.72f, 0.24f, TEXT("CastThrust"), 0.667f,
				{
					{ 0.13f, FVector(-40, -12, 116), FVector(0.14, 0.97, 0.16), 0.5f, -0.56f, -0.06f },
					{ 0.24f, FVector(-10, 68, 124), FVector(0.03, 0.99, 0.04), 0.0f, 0.42f, 0.28f },
					{ 0.34f, FVector(-14, 58, 122), FVector(0.05, 0.99, 0.04), 0.0f, 0.30f, 0.20f },
					{ 0.52f, FVector(-34, 26, 104), FVector(0.02, 0.86, 0.20), 0.0f, 0.05f, 0.04f }
				} },
			{ TEXT("CutGreat"), 0.94f, 0.26f, TEXT("CastWheel"), 0.667f,
				{
					{ 0.10f, FVector(-16, 6, 176), FVector(-0.10, -0.80, 0.58), 1.0f, -0.18f, -0.16f },
					{ 0.19f, FVector(-10, 40, 164), FVector(-0.04, 0.55, 0.83), 1.0f, 0.0f, 0.06f },
					{ 0.26f, FVector(-4, 58, 108), FVector(0.03, 0.94, -0.32), 1.0f, 0.12f, 0.38f },
					{ 0.44f, FVector(-4, 54, 90), FVector(0.03, 0.86, -0.50), 1.0f, 0.10f, 0.36f },
					{ 0.68f, FVector(-28, 28, 96), FVector(0.02, 0.80, 0.10), 0.4f, 0.0f, 0.10f }
				} },
			{ TEXT("CutCharge"), 999.0f, 0.0f, NAME_None, 0.000f,
				{
					{ 0.18f, FVector(-26, 8, 156), FVector(-0.20, -0.52, 0.83), 1.0f, -0.40f, -0.06f },
					{ 0.36f, FVector(-22, 4, 164), FVector(-0.16, -0.62, 0.76), 1.0f, -0.50f, -0.10f },
					{ 998.0f, FVector(-22, 4, 164), FVector(-0.16, -0.62, 0.76), 1.0f, -0.50f, -0.10f }
				} },
			// ---- The bow. He stands side on to what he shoots, so his chest turns to the right.
			{ TEXT("Shoot"), 0.74f, 0.34f, NAME_None, 0.000f,
				{
					{ 0.10f, FVector(20, 50, 128), FVector(0.10, 0.04, 0.99), 0.15f, -0.42f, 0.0f },
					{ 0.20f, FVector(4, 66, 146), FVector(0.05, 0.0, 1.0), 0.55f, -0.70f, 0.0f },
					{ 0.33f, FVector(-3, 70, 151), FVector(0.04, 0.0, 1.0), 1.0f, -0.82f, -0.02f },
					{ 0.36f, FVector(-2, 71, 150), FVector(0.05, 0.08, 0.99), 0.0f, -0.80f, -0.02f },
					{ 0.54f, FVector(18, 56, 128), FVector(0.12, 0.22, 0.97), 0.0f, -0.45f, 0.0f }
				} },
			{ TEXT("ShootFull"), 0.72f, 0.05f, NAME_None, 0.000f,
				{
					{ 0.04f, FVector(-4, 71, 151), FVector(0.04, 0.0, 1.0), 1.0f, -0.92f, -0.04f },
					{ 0.08f, FVector(-3, 72, 150), FVector(0.05, 0.14, 0.99), 0.0f, -0.90f, -0.02f },
					{ 0.30f, FVector(2, 68, 144), FVector(0.07, 0.18, 0.98), 0.0f, -0.78f, 0.0f },
					{ 0.52f, FVector(20, 54, 126), FVector(0.12, 0.22, 0.97), 0.0f, -0.40f, 0.0f }
				} },
			{ TEXT("DrawCharge"), 999.0f, 0.0f, NAME_None, 0.000f,
				{
					{ 0.14f, FVector(18, 54, 132), FVector(0.08, 0.02, 1.0), 0.3f, -0.50f, 0.0f },
					{ 0.42f, FVector(-4, 71, 151), FVector(0.04, 0.0, 1.0), 1.0f, -0.92f, -0.04f },
					{ 998.0f, FVector(-4, 71, 151), FVector(0.04, 0.0, 1.0), 1.0f, -0.92f, -0.04f }
				} }
		};
		return All;
	}

	/** Cubic interpolation that respects uneven spacing between keys. Works on numbers and vectors. */
	template <typename T>
	T Through(const T& From, const T& To, const T& Before, const T& After, float Alpha, float ToTime, float BeforeTime, float AfterTime)
	{
		const float Time = ToTime * Alpha;
		const T A1 = FMath::Lerp(Before, From, FMath::IsNearlyZero(BeforeTime) ? 0.f : (Time - BeforeTime) / -BeforeTime);
		const T A2 = FMath::Lerp(From, To, FMath::IsNearlyZero(ToTime) ? 0.5f : Time / ToTime);
		const T A3 = FMath::Lerp(To, After, FMath::IsNearlyEqual(AfterTime, ToTime) ? 1.f : (Time - ToTime) / (AfterTime - ToTime));
		const T B1 = FMath::Lerp(A1, A2, FMath::IsNearlyEqual(ToTime, BeforeTime) ? 0.f : (Time - BeforeTime) / (ToTime - BeforeTime));
		const T B2 = FMath::Lerp(A2, A3, FMath::IsNearlyZero(AfterTime) ? 1.f : Time / AfterTime);
		return FMath::Lerp(B1, B2, FMath::IsNearlyZero(ToTime) ? 0.5f : Time / ToTime);
	}
}

const FAOEStaffMove* AOEStaffMoves::Find(FName Name)
{
	return Moves().FindByPredicate([Name](const FAOEStaffMove& Move) { return Move.Name == Name; });
}

const FAOEStaffKey& AOEStaffMoves::Rest(EAOEWeaponKind Kind)
{
	// The sword hangs low at his right, point forward and down. The bow is in his left hand, along his leg.
	static const FAOEStaffKey Sword = { 0.f, FVector(-41.0, 12.0, 86.0), FVector(0.06, 0.78, -0.42).GetSafeNormal(), 0.f, 0.f, 0.f };
	static const FAOEStaffKey Bow = { 0.f, FVector(42.0, 16.0, 90.0), FVector(0.10, 0.62, 0.78).GetSafeNormal(), 0.f, 0.f, 0.f };
	if (Kind == EAOEWeaponKind::Sword || Kind == EAOEWeaponKind::Bow)
	{
		return Kind == EAOEWeaponKind::Sword ? Sword : Bow;
	}
	static const FAOEStaffKey Key = { 0.f, FVector(-47.0, 20.0, 100.0), FVector(0.05, 0.10, 1.0), 0.f, 0.f, 0.f };
	return Key;
}

FAOEStaffKey AOEStaffMoves::Sample(const FAOEStaffMove& Move, float Time, EAOEWeaponKind Kind)
{
	// The rest pose comes before the first key and after the last.
	const int32 Last = Move.Keys.Num() + 1;
	FAOEStaffKey End = Rest(Kind);
	End.Time = Move.Length;
	const auto Key = [&](int32 Index) -> const FAOEStaffKey&
	{
		return Index <= 0 ? Rest(Kind) : (Index >= Last ? End : Move.Keys[Index - 1]);
	};

	int32 Index = 0;
	while (Index < Last - 1 && Time > Key(Index + 1).Time)
	{
		++Index;
	}
	const FAOEStaffKey& A = Key(Index);
	const FAOEStaffKey& B = Key(Index + 1);
	const FAOEStaffKey& Before = Key(Index - 1);
	const FAOEStaffKey& After = Key(FMath::Min(Index + 2, Last));
	const float Span = FMath::Max(B.Time - A.Time, 0.001f);
	const float Alpha = FMath::Clamp((Time - A.Time) / Span, 0.f, 1.f);

	FAOEStaffKey Out;
	Out.Time = Time;
	if (Span > 20.f) // Holding still, as while charging.
	{
		Out.Middle = FMath::Lerp(A.Middle, B.Middle, static_cast<double>(Alpha));
		Out.Direction = FMath::Lerp(A.Direction, B.Direction, static_cast<double>(Alpha)).GetSafeNormal();
		Out.BothHands = FMath::Lerp(A.BothHands, B.BothHands, Alpha);
		Out.Twist = FMath::Lerp(A.Twist, B.Twist, Alpha);
		Out.Lean = FMath::Lerp(A.Lean, B.Lean, Alpha);
		return Out;
	}
	const float Pre = Before.Time - A.Time;
	const float Post = FMath::Min(After.Time - A.Time, 20.f);
	Out.Middle = Through(A.Middle, B.Middle, Before.Middle, After.Middle, Alpha, Span, Pre, Post);
	Out.Direction = Through(A.Direction, B.Direction, Before.Direction, After.Direction, Alpha, Span, Pre, Post).GetSafeNormal();
	Out.BothHands = FMath::Clamp(FMath::SmoothStep(0.f, 1.f, Alpha) * (B.BothHands - A.BothHands) + A.BothHands, 0.f, 1.f);
	Out.Twist = Through(A.Twist, B.Twist, Before.Twist, After.Twist, Alpha, Span, Pre, Post);
	Out.Lean = Through(A.Lean, B.Lean, Before.Lean, After.Lean, Alpha, Span, Pre, Post);
	return Out;
}

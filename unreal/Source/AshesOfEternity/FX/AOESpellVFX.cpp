#include "FX/AOESpellVFX.h"

#include "Combat/Gore/AOEGoreSubsystem.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "FX/AOEMarksSubsystem.h"
#include "FX/AOESchoolLooks.h"
#include "Magic/AOESpellDefinition.h"
#include "World/AOESurface.h"

/** Fire: tongues, embers, a rolling blast. Two flames wound round each other on the way. */
namespace AOEFireLook
{
	void Gather(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		Trace.Debt += M.Step * (14.f + 60.f * M.Held + FMath::Min(M.Speed * 0.05f, 45.f));
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			// Laid along the path since the last frame, so a fast sweep draws an unbroken line.
			const FVector At = FMath::Lerp(M.Before, M.At, FMath::FRand());
			FAOEFxBurst Lick;
			Lick.Kind = EAOEFxKind::Flame;
			Lick.Count = 1;
			Lick.ConeDegrees = 24.f;
			Lick.Speed = 70.f;
			Lick.Rise = 90.f;
			Lick.Radius = 3.f + 5.f * M.Held;
			Lick.SizeStart = 26.f + 34.f * M.Held;
			Lick.SizeEnd = 22.f + 26.f * M.Held;
			Lick.Life = 0.34f + 0.12f * M.Held;
			if (M.Direction.Length() > 260.0)
			{
				// Swung through the air, the fire is dragged along and streams back off the crystal.
				Lick.Direction = M.Direction;
				Lick.bTrailing = true;
				Lick.ConeDegrees = 6.f;
				Lick.Speed = FMath::Min(static_cast<float>(M.Direction.Length()) * 0.8f, 900.f);
				Lick.Drag = 5.f;
				Lick.SizeStart *= 1.5f;
				Lick.Life *= 0.75f;
			}
			Fx.Burst(At, Lick);
			if (M.Held > 0.05f)
			{
				// Drawn in from the air round him, turning as it comes.
				const float Around = M.Age * 7.f + FMath::FRand() * UE_TWO_PI;
				const float Far = (M.bCharging ? 105.f : 60.f) * FMath::FRandRange(0.5f, 1.f);
				const FVector Out = FVector(FMath::Cos(Around), FMath::Sin(Around), FMath::FRandRange(-0.7f, 0.5f)) * Far;
				const FVector Across = FVector::CrossProduct(FVector::UpVector, Out).GetSafeNormal();
				FAOEFxBurst Drawn;
				Drawn.Count = 1;
				Drawn.Direction = -Out.GetSafeNormal() + Across * 0.55;
				Drawn.ConeDegrees = 5.f;
				Drawn.Speed = Far * 4.6f;
				Drawn.Drag = 0.6f;
				Drawn.SizeStart = 2.2f;
				Drawn.SizeEnd = 1.6f;
				Drawn.Life = 0.30f;
				Drawn.Radius = 1.f;
				Fx.Burst(M.At + Out, Drawn);
			}
		}
	}

	void Release(UAOEFxSubsystem& Fx, const UAOESpellDefinition& Spell, const FAOESpellMoment& M)
	{
		// The fire lets go of the staff: a tongue forwards, sparks round it, light on everything near.
		FAOEFxBurst Tongue;
		Tongue.Kind = EAOEFxKind::Flame;
		Tongue.Count = 3 + FMath::RoundToInt(6.f * M.Charge);
		Tongue.Direction = M.Direction;
		Tongue.ConeDegrees = 22.f;
		Tongue.Speed = 480.f;
		Tongue.Drag = 5.f;
		Tongue.SizeStart = 40.f;
		Tongue.SizeEnd = 74.f + 60.f * M.Charge;
		Tongue.Life = 0.36f;
		Fx.Burst(M.At, Tongue);
		FAOEFxBurst Sparks;
		Sparks.Count = 18 + FMath::RoundToInt(40.f * M.Charge);
		Sparks.Direction = M.Direction;
		Sparks.ConeDegrees = 38.f;
		Sparks.Speed = 850.f;
		Sparks.Drag = 2.4f;
		Sparks.Rise = -260.f;
		Sparks.SizeStart = 2.1f;
		Sparks.SizeEnd = 0.8f;
		Sparks.Life = 0.55f;
		Sparks.Swirl = 500.f;
		Fx.Burst(M.At, Sparks);
		Fx.Flash(M.At + FVector(0.0, 0.0, 70.0), Spell.Colour, 9.f + 34.f * M.Charge, 900.f, 0.28f + 0.2f * M.Charge);
	}

	void Travel(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		const FVector Ahead = M.Direction;
		const FVector Right = FVector::CrossProduct(FVector::UpVector, Ahead).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector Up = FVector::CrossProduct(Ahead, Right);
		const float Spread = FMath::Min(1.f, M.Age * 6.f) * (9.f + 5.f * M.Charge);
		Trace.Debt += M.Step * (62.f + 40.f * M.Charge);
		const int32 Puffs = FMath::FloorToInt(Trace.Debt);
		Trace.Debt -= static_cast<float>(Puffs);
		for (int32 Strand = 0; Strand < 2; ++Strand)
		{
			const float Angle = M.Age * 17.f + Strand * UE_PI;
			const FVector At = M.At + (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * Spread;
			for (int32 Puff = 0; Puff < Puffs; ++Puff)
			{
				FAOEFxBurst Flame;
				Flame.Kind = EAOEFxKind::Flame;
				Flame.Count = 1;
				// Carried along with the bolt, each at its own pace, so together they are one body of fire with a ragged tail.
				Flame.Direction = Ahead;
				Flame.bTrailing = true;
				Flame.ConeDegrees = 2.f;
				Flame.Speed = M.Speed * 0.4f; // Any faster and it flies on through whatever the bolt hits.
				Flame.Drag = 6.f;
				Flame.Rise = 60.f;
				Flame.Radius = 3.f + 9.f * M.Charge;
				Flame.SizeStart = 84.f + 80.f * M.Charge;
				Flame.SizeEnd = 52.f + 60.f * M.Charge;
				Flame.Life = 0.17f + 0.09f * M.Charge;
				Fx.Burst(FMath::Lerp(Trace.Strand[Strand], At, (Puff + 0.5) / Puffs), Flame);
			}
			Trace.Strand[Strand] = At;
		}
		FAOEFxBurst Ember;
		Ember.Count = 1 + FMath::RoundToInt(2.f * M.Charge);
		Ember.Direction = -Ahead;
		Ember.ConeDegrees = 55.f;
		Ember.Speed = 420.f;
		Ember.Drag = 1.6f;
		Ember.Rise = -120.f;
		Ember.SizeStart = 1.9f;
		Ember.SizeEnd = 0.6f;
		Ember.Life = 0.7f;
		Ember.Radius = 12.f;
		Ember.Swirl = 420.f;
		Fx.Burst(M.At, Ember);
	}

	void Impact(const UObject* World, UAOEFxSubsystem& Fx, const UAOESpellDefinition& Spell, const FAOESpellMoment& M)
	{
		const FVector Away = M.Normal.IsNearlyZero() ? -M.Direction : M.Normal;
		const float Big = 1.f + 1.7f * M.Charge;
		// One ball of fire that opens, with a few tongues torn off it. Fewer, larger and better than many small.
		FAOEFxBurst Fire;
		Fire.Kind = EAOEFxKind::Blast;
		// Large enough to be proud of, gone soon enough to see what it did.
		const float Ball = 1.f + 0.75f * M.Charge;
		Fire.Count = M.Charge > 0.4f ? 2 : 1;
		Fire.Speed = 60.f * Big;
		Fire.Drag = 4.f;
		Fire.Rise = 60.f;
		Fire.SizeStart = 58.f * Ball;
		Fire.SizeEnd = 175.f * Ball;
		Fire.Life = 0.50f + 0.06f * M.Charge;
		Fire.Radius = M.Charge > 0.4f ? 34.f : 6.f;
		Fx.Burst(M.At + Away * 14.0, Fire);
		FAOEFxBurst Tongues;
		Tongues.Kind = EAOEFxKind::Flame;
		Tongues.Count = 5 + FMath::RoundToInt(9.f * M.Charge);
		Tongues.Direction = Away + FVector(0.0, 0.0, 0.5);
		Tongues.ConeDegrees = 80.f;
		Tongues.Speed = 330.f * Big;
		Tongues.Drag = 4.5f;
		Tongues.Rise = 90.f;
		Tongues.SizeStart = 62.f * Big;
		Tongues.SizeEnd = 105.f * Big;
		Tongues.Life = 0.45f + 0.10f * M.Charge;
		Tongues.Radius = 12.f * Big;
		Fx.Burst(M.At + Away * 8.0, Tongues);
		FAOEFxBurst Sparks;
		Sparks.Count = 22 + FMath::RoundToInt(60.f * M.Charge);
		Sparks.Direction = Away + FVector(0.0, 0.0, 0.6);
		Sparks.ConeDegrees = 72.f;
		Sparks.Speed = 900.f * FMath::Sqrt(Big);
		Sparks.Drag = 1.3f;
		Sparks.Rise = -980.f;
		Sparks.SizeStart = 2.2f;
		Sparks.SizeEnd = 0.8f;
		Sparks.Life = 0.9f;
		Fx.Burst(M.At, Sparks);
		FAOEFxBurst Drift = Sparks; // A few that do not fall, and take their time going out.
		Drift.Count = 12 + FMath::RoundToInt(20.f * M.Charge);
		Drift.Speed = 160.f;
		Drift.Rise = 70.f;
		Drift.Swirl = 380.f;
		Drift.Life = 2.4f;
		Drift.SizeStart = 1.7f;
		Fx.Burst(M.At, Drift);
		FAOEFxBurst Smoke;
		Smoke.Kind = EAOEFxKind::Smoke;
		Smoke.Count = 5 + FMath::RoundToInt(8.f * M.Charge);
		Smoke.Direction = Away;
		Smoke.ConeDegrees = 80.f;
		Smoke.Speed = 160.f * Big;
		Smoke.Drag = 2.2f;
		Smoke.Rise = 80.f;
		Smoke.SizeStart = 46.f * Big;
		Smoke.SizeEnd = 150.f * Big;
		Smoke.Life = 1.5f;
		Smoke.Radius = 20.f;
		Smoke.Colour = FLinearColor(0.035f, 0.030f, 0.028f, 0.42f);
		Fx.Burst(M.At + Away * 12.0, Smoke);
		// Held above the ground: seen from high up, a light lying on it only burns a white hole.
		Fx.Flash(M.At + Away * 25.0 + FVector(0.0, 0.0, 120.0), Spell.Colour, 15.f + 24.f * M.Charge, 900.f * Big, 0.32f + 0.2f * M.Charge);
		// The ground under it is burnt, whether it met a body or the earth.
		FHitResult Ground;
		if (UAOEMarksSubsystem* Marks = UAOEMarksSubsystem::Get(World); Marks && World->GetWorld()->LineTraceSingleByObjectType(Ground, M.At + FVector(0.0, 0.0, 20.0), M.At - FVector(0.0, 0.0, 170.0), FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			Marks->Add(EAOEMark::Scorch, Ground.ImpactPoint, Ground.ImpactNormal, M.Direction, 58.f * (1.f + 1.7f * M.Charge), AAOESurfaceMap::At(Ground), 0.12f, 26.f);
		}
	}
}

/**
 * Blood: heavy, dark and wet. Ribbons, cords and drops that fall. It gives no light and throws no sparks, so it can never be
 * taken for red fire. The owner's note: a school is told by how it moves, not by its colour.
 */
namespace AOEBloodLook
{
	const FLinearColor Drop(0.105f, 0.006f, 0.006f);
	const FLinearColor Mist(0.026f, 0.0030f, 0.0038f, 0.40f);

	/** With blood turned off the spell keeps its shape, but nothing is splashed about. */
	bool IsBloodShown()
	{
		return UAOEGoreSubsystem::GetGoreLevel() != EAOEGoreLevel::Off;
	}

	void Fog(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Speed, float From, float To, float Life, float Thick)
	{
		FAOEFxBurst Puff;
		Puff.Kind = EAOEFxKind::Smoke;
		Puff.Count = Count;
		Puff.Direction = Way;
		Puff.ConeDegrees = 50.f;
		Puff.Speed = Speed;
		Puff.Drag = 3.2f;
		// Heavier than air: it sinks.
		Puff.Rise = -22.f;
		Puff.SizeStart = From;
		Puff.SizeEnd = To;
		Puff.Life = Life;
		Puff.Radius = From * 0.3f;
		Puff.Colour = Mist;
		Puff.Colour.A *= Thick;
		Fx.Burst(At, Puff);
	}

	void Drops(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Cone, float Speed, float Size, float Life)
	{
		FAOEFxBurst Wet;
		Wet.Kind = EAOEFxKind::Drop;
		Wet.Count = Count;
		Wet.Direction = Way;
		Wet.ConeDegrees = Cone;
		Wet.Speed = Speed;
		Wet.Drag = 0.7f;
		Wet.Rise = -900.f;
		Wet.Radius = 4.f;
		Wet.SizeStart = Size;
		Wet.SizeEnd = Size * 0.8f;
		Wet.Life = Life;
		Wet.Colour = Drop;
		Fx.Burst(At, Wet);
	}

	void Splash(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, float Size, float Cone)
	{
		FAOEFxBurst Sheet;
		Sheet.Kind = EAOEFxKind::Blood;
		Sheet.Count = 1;
		Sheet.Direction = Way;
		Sheet.ConeDegrees = Cone;
		Sheet.Speed = 45.f;
		Sheet.Drag = 3.f;
		Sheet.Rise = -90.f;
		Sheet.Radius = 2.f;
		Sheet.SizeStart = Sheet.SizeEnd = Size;
		Sheet.Life = 0.46f;
		Sheet.Colour = Drop;
		Fx.Burst(At, Sheet);
	}

	void Gather(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// One cord of it winds slowly round the crystal at rest. A second joins when a spell comes together, and both draw tight.
		const int32 Cords = M.Held > 0.12f ? 2 : 1;
		constexpr int32 Long = 15;
		for (int32 Cord = 0; Cord < Cords; ++Cord)
		{
			TArray<FVector> Points;
			TArray<float> Widths;
			Points.Reserve(Long);
			Widths.Reserve(Long);
			const float Radius = FMath::Lerp(8.5f, 12.5f, M.Held) * (M.bCharging ? 1.f + 0.10f * FMath::Sin(M.Age * 6.5f) : 1.f);
			const float Sweep = FMath::Lerp(3.6f, 5.6f, M.Held);
			const float Turn = M.Age * (1.5f + 5.5f * M.Held) * (Cord == 0 ? 1.f : -1.f) + Cord * 2.1f;
			for (int32 Index = 0; Index < Long; ++Index)
			{
				const float Share = static_cast<float>(Index) / static_cast<float>(Long - 1);
				const float Angle = Turn - Share * Sweep;
				const float Out = Radius * (1.f + 0.22f * FMath::Sin(Angle * 2.f + M.Age * 1.3f + Cord));
				const double Lift = (Share - 0.5f) * (17.f + 9.f * M.Held) * (Cord == 0 ? 1.f : -1.f) + 2.2f * FMath::Sin(M.Age * 2.1f + Share * 5.f);
				// Swung about, the tail is left behind.
				const FVector Drag = (M.Direction * -0.028 * static_cast<double>(Share)).GetClampedToMaxSize(38.0);
				Points.Add(M.At + FVector(FMath::Cos(Angle) * Out, FMath::Sin(Angle) * Out, Lift) + Drag);
				// Fat in the middle and drawn out to nothing at both ends.
				Widths.Add((2.3f + 2.9f * M.Held) * FMath::Pow(FMath::Sin(UE_PI * FMath::Clamp(Share, 0.02f, 0.98f)), 0.7f));
			}
			Fx.Ribbon(Points, Widths, 1.f, 0.31f + 0.4f * Cord);
		}

		Trace.Debt += M.Step * (1.1f + 34.f * M.Held);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			if (M.Held < 0.05f)
			{
				// Now and then a drop too heavy to stay.
				Drops(Fx, M.At - FVector(0.0, 0.0, 9.0), FVector(0.0, 0.0, -1.0), 1, 12.f, 8.f, 2.8f, 0.6f);
				continue;
			}
			// Drawn in from all round him, slowly at first and then all at once.
			const float Around = FMath::FRand() * UE_TWO_PI;
			const float Far = (M.bCharging ? 120.f : 70.f) * FMath::FRandRange(0.55f, 1.f);
			FAOEFxBurst Drawn;
			Drawn.Kind = EAOEFxKind::Drop;
			Drawn.Count = 1;
			Drawn.bHoming = true;
			Drawn.Home = M.At;
			Drawn.Bend = Far * 0.42f;
			Drawn.Radius = 2.f;
			Drawn.SizeStart = 3.2f + 1.8f * M.Held;
			Drawn.SizeEnd = 2.2f;
			Drawn.Life = 0.46f;
			Drawn.Colour = Drop;
			Fx.Burst(M.At + FVector(FMath::Cos(Around) * Far, FMath::Sin(Around) * Far, FMath::FRandRange(-0.9f, 0.15f) * Far), Drawn);
		}
	}

	void Release(UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		// What does not go with the lance is flung after it.
		if (IsBloodShown())
		{
			Splash(Fx, M.At, M.Direction, 58.f + 42.f * M.Charge, 10.f);
		}
		Drops(Fx, M.At, M.Direction + FVector(0.0, 0.0, 0.12), 9 + FMath::RoundToInt(12.f * M.Charge), 26.f, 420.f, 3.6f, 0.7f);
		Fog(Fx, M.At, M.Direction, 2 + FMath::RoundToInt(3.f * M.Charge), 110.f, 14.f, 52.f, 0.8f, 1.f);
	}

	void Travel(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// Its tail: two cords that wind about each other and pull out thin behind.
		constexpr int32 Longest = 12;
		constexpr double Apart = 17.0;
		if (Trace.Path.IsEmpty() || FVector::DistSquared(Trace.Path[0], M.At) > Apart * Apart)
		{
			// Fast as it is, a frame covers more than one step. Fill them all, or the cord has corners.
			const FVector Last = Trace.Path.IsEmpty() ? M.Before : Trace.Path[0];
			const int32 Steps = FMath::Clamp(FMath::FloorToInt32(FVector::Dist(Last, M.At) / Apart), 1, Longest);
			for (int32 Step = 1; Step <= Steps; ++Step)
			{
				Trace.Path.Insert(FMath::Lerp(Last, M.At, static_cast<double>(Step) / Steps), 0);
			}
			Trace.Path.SetNum(FMath::Min(Trace.Path.Num(), Longest + FMath::RoundToInt(5.f * M.Charge)));
		}
		const FVector Right = FVector::CrossProduct(FVector::UpVector, M.Direction).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector Up = FVector::CrossProduct(M.Direction, Right);
		const float Big = 1.f + 0.75f * M.Charge;
		for (int32 Cord = 0; Cord < 2; ++Cord)
		{
			TArray<FVector> Points;
			TArray<float> Widths;
			for (int32 Index = 0; Index < Trace.Path.Num(); ++Index)
			{
				const float Share = static_cast<float>(Index) / static_cast<float>(FMath::Max(Trace.Path.Num() - 1, 1));
				// Bound to the place, not to the clock: the cord hangs in the air and the lance runs out of it.
				const float Angle = static_cast<float>(FVector::DotProduct(Trace.Path[Index], M.Direction)) * 0.045f + Cord * UE_PI;
				const float Out = (2.6f + 11.f * Share) * Big;
				Points.Add(Trace.Path[Index] + (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * Out - FVector(0.0, 0.0, 9.0 * Share * Share));
				Widths.Add((Cord == 0 ? 7.4f : 4.4f) * Big * (1.f - Share) * FMath::Min(1.f, 0.35f + Share * 5.5f) * (0.75f + 0.25f * FMath::Sin(Angle * 2.7f)));
			}
			Fx.Ribbon(Points, Widths, 1.f, 0.17f + 0.5f * Cord);
		}
		Trace.Debt += M.Step * (44.f + 40.f * M.Charge);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			const FVector From = FMath::Lerp(M.Before, M.At, FMath::FRand());
			Drops(Fx, From, -M.Direction * 0.4 - FVector(0.0, 0.0, 0.5), 1, 48.f, 95.f, 3.6f + 1.3f * M.Charge, 0.65f);
			if (FMath::FRand() < 0.20f)
			{
				Fog(Fx, From, M.Direction, 1, 60.f, 17.f, 52.f * Big, 0.6f, 1.2f);
			}
		}
	}

	void Impact(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		const FVector Away = M.Normal.IsNearlyZero() ? -M.Direction : M.Normal;
		const float Big = 1.f + 0.7f * M.Charge;
		if (M.bThrough)
		{
			// In at one side and out at the other. The body bleeds by its own rules; this is only what the lance drags with it.
			Drops(Fx, M.At + M.Direction * 26.0, M.Direction + FVector(0.0, 0.0, 0.1), 7 + FMath::RoundToInt(8.f * M.Charge), 20.f, 520.f, 3.4f, 0.6f);
			Fog(Fx, M.At + M.Direction * 20.0, M.Direction, 2, 120.f, 12.f, 46.f * Big, 0.7f, 0.9f);
			return;
		}
		// It breaks, and is only blood again.
		const FVector Back = (Away * 1.2 + M.Direction * 0.35 + FVector(0.0, 0.0, 0.25)).GetSafeNormal();
		if (IsBloodShown())
		{
			Splash(Fx, M.At + Away * 4.0, Back, 78.f * Big, 24.f);
			if (M.Charge > 0.4f)
			{
				Splash(Fx, M.At + Away * 4.0, Back, 70.f * Big, 70.f);
			}
		}
		Drops(Fx, M.At + Away * 5.0, Back, 16 + FMath::RoundToInt(18.f * M.Charge), 62.f, 360.f * Big, 3.8f, 0.9f);
		Fog(Fx, M.At + Away * 8.0, Back, 4 + FMath::RoundToInt(4.f * M.Charge), 95.f, 17.f, 68.f * Big, 1.1f, 1.f);
		if (UAOEMarksSubsystem* Marks = IsBloodShown() && !M.bFlesh ? UAOEMarksSubsystem::Get(World) : nullptr)
		{
			const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
			FHitResult Met;
			if (World->GetWorld()->LineTraceSingleByObjectType(Met, M.At - M.Direction * 25.0, M.At + M.Direction * 30.0, Solid))
			{
				const bool bUpright = FMath::Abs(Met.ImpactNormal.Z) < 0.55;
				Marks->Add(bUpright ? EAOEMark::Run : EAOEMark::Streak, Met.ImpactPoint, Met.ImpactNormal, M.Direction, 30.f * Big, AAOESurfaceMap::At(Met), 0.16f, 30.f);
			}
			FHitResult Under;
			if (World->GetWorld()->LineTraceSingleByObjectType(Under, M.At + Away * 22.0, M.At + Away * 22.0 - FVector(0.0, 0.0, 190.0), Solid))
			{
				Marks->Add(EAOEMark::Spatter, Under.ImpactPoint, Under.ImpactNormal, M.Direction, 26.f * Big, AAOESurfaceMap::At(Under), 0.3f, 26.f);
			}
		}
	}
}

void FAOESpellVFX::Play(const UObject* World, const UAOESpellDefinition& Spell, EAOESpellStage Stage, const FAOESpellMoment& Moment, FAOESpellTrace& Trace)
{
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(World);
	if (!Fx)
	{
		return;
	}
	switch (Spell.School)
	{
	case EAOESkill::Earth:
	case EAOESkill::Storm:
	case EAOESkill::Celestial:
	{
		// Nothing in the game casts these yet. They are drawn for the owner to judge.
		const bool bEarth = Spell.School == EAOESkill::Earth, bStorm = Spell.School == EAOESkill::Storm;
		switch (Stage)
		{
		case EAOESpellStage::Gather: (bEarth ? AOEEarthLook::Gather : bStorm ? AOEStormLook::Gather : AOECelestialLook::Gather)(World, *Fx, Moment, Trace); break;
		case EAOESpellStage::Release: (bEarth ? AOEEarthLook::Release : bStorm ? AOEStormLook::Release : AOECelestialLook::Release)(World, *Fx, Moment); break;
		case EAOESpellStage::Travel: (bEarth ? AOEEarthLook::Travel : bStorm ? AOEStormLook::Travel : AOECelestialLook::Travel)(World, *Fx, Moment, Trace); break;
		case EAOESpellStage::Impact: (bEarth ? AOEEarthLook::Impact : bStorm ? AOEStormLook::Impact : AOECelestialLook::Impact)(World, *Fx, Moment); break;
		}
		return;
	}
	default:
		break;
	}
	const bool bBlood = Spell.School == EAOESkill::Blood;
	switch (Stage)
	{
	case EAOESpellStage::Gather:
		bBlood ? AOEBloodLook::Gather(*Fx, Moment, Trace) : AOEFireLook::Gather(*Fx, Moment, Trace);
		break;
	case EAOESpellStage::Release:
		bBlood ? AOEBloodLook::Release(*Fx, Moment) : AOEFireLook::Release(*Fx, Spell, Moment);
		break;
	case EAOESpellStage::Travel:
		bBlood ? AOEBloodLook::Travel(*Fx, Moment, Trace) : AOEFireLook::Travel(*Fx, Moment, Trace);
		break;
	case EAOESpellStage::Impact:
		bBlood ? AOEBloodLook::Impact(World, *Fx, Moment) : AOEFireLook::Impact(World, *Fx, Spell, Moment);
		break;
	}
}

void FAOESpellVFX::Play(const UObject* World, const UAOESpellDefinition& Spell, EAOESpellStage Stage, const FAOESpellMoment& Moment)
{
	FAOESpellTrace Trace;
	Play(World, Spell, Stage, Moment, Trace);
}

void FAOESpellVFX::Flow(const UObject* World, const FVector& From, const FVector& To, float Strength)
{
	if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(World))
	{
		FAOEFxBurst Life;
		Life.Kind = EAOEFxKind::Drop;
		Life.Count = 4 + FMath::RoundToInt(7.f * FMath::Clamp(Strength, 0.f, 1.f));
		Life.bHoming = true;
		Life.Home = To;
		Life.Bend = static_cast<float>(FMath::Clamp(FVector::Dist(From, To) * 0.16, 14.0, 70.0));
		Life.Radius = 9.f;
		Life.SizeStart = 3.0f;
		Life.SizeEnd = 1.8f;
		// It keeps the same pace whatever the distance, within reason, so near and far read alike.
		Life.Life = static_cast<float>(FMath::Clamp(FVector::Dist(From, To) / 900.0, 0.42, 0.85));
		Life.Colour = AOEBloodLook::Drop;
		Fx->Burst(From, Life);
	}
}

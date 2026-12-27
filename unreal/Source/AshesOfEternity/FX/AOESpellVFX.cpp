#include "FX/AOESpellVFX.h"

#include "Combat/Gore/AOEGoreSubsystem.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "FX/AOEMarksSubsystem.h"
#include "FX/AOESchoolLooks.h"
#include "Magic/AOESpellDefinition.h"
#include "World/AOESurface.h"

/**
 * Fire. The owner's note of 26 December: it must burn as fire burns, not as a drawing of it. So the flame on the staff, the ball in flight and the
 * blast are films of simulated gas, and each cast has its four moments: the fire gathers, leaves, strikes, and what it struck goes on burning.
 */
namespace AOEFireLook
{
	void Sparks(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Cone, float Speed, float Life, float Rise, float Swirl, float Size = 2.1f)
	{
		FAOEFxBurst Hot;
		Hot.Count = Count;
		Hot.Direction = Way;
		Hot.ConeDegrees = Cone;
		Hot.Speed = Speed;
		Hot.Drag = Rise < 0.f ? 1.1f : 1.8f;
		Hot.Rise = Rise;
		Hot.SizeStart = Size;
		Hot.SizeEnd = Size * 0.35f;
		Hot.Life = Life;
		Hot.Swirl = Swirl;
		Fx.Burst(At, Hot);
	}

	void Smoke(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Speed, float From, float To, float Life, float Thick)
	{
		FAOEFxBurst Puff;
		Puff.Kind = EAOEFxKind::Smoke;
		Puff.Count = Count;
		Puff.Direction = Way;
		Puff.ConeDegrees = 40.f;
		Puff.Speed = Speed;
		Puff.Drag = 1.8f;
		Puff.Rise = 60.f;
		Puff.SizeStart = From;
		Puff.SizeEnd = To;
		Puff.Life = Life;
		Puff.Radius = From * 0.25f;
		Puff.Colour = FLinearColor(0.040f, 0.036f, 0.033f, Thick);
		Fx.Burst(At, Puff);
	}

	void Heat(UAOEFxSubsystem& Fx, const FVector& At, float Size, float Life, float Rise)
	{
		FAOEFxBurst Air;
		Air.Kind = EAOEFxKind::Haze;
		Air.Count = 1;
		Air.Speed = 0.f;
		Air.Rise = Rise;
		Air.SizeStart = Size * 0.8f;
		Air.SizeEnd = Size * 1.2f;
		Air.Life = Life;
		Fx.Burst(At, Air);
	}

	void Gather(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// One standing flame, never put together out of puffs. Swung about, it lies back along the way it came.
		const FVector Lean = FVector(0.0, 0.0, 330.0) - M.Direction.GetClampedToMaxSize(1500.0);
		const float Tall = 46.f + 74.f * M.Held;
		const float Breath = M.bCharging ? 1.f + 0.07f * FMath::Sin(M.Age * 9.f) : 1.f;
		Fx.Show(EAOEFxKind::Flame, M.At - FVector(0.0, 0.0, 4.0), Lean, Tall * Breath, 0.31f, 1.f + 0.5f * M.Held);
		if (M.Held > 0.08f)
		{
			// The spell comes together: two more round the first, turning, and the air over them starts to swim.
			for (int32 Side = 0; Side < 2; ++Side)
			{
				const float Around = M.Age * 5.f + Side * UE_PI;
				const FVector Out(FMath::Cos(Around), FMath::Sin(Around), 0.0);
				Fx.Show(EAOEFxKind::Flame, M.At + Out * (4.0 + 7.0 * M.Held), Lean + Out * 170.0, Tall * 0.72f * FMath::Min(1.f, M.Held * 2.f), 0.62f + 0.23f * Side, M.Held);
			}
			Fx.Show(EAOEFxKind::Haze, M.At + FVector(0.0, 0.0, Tall * 0.75), FVector::UpVector, 130.f * M.Held + 50.f, 0.2f, FMath::Min(1.f, M.Held * 1.4f));
			Trace.Debt += M.Step * (18.f + 60.f * M.Held);
		}
		else
		{
			Trace.Debt += M.Step * 3.f;
		}
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			if (M.Held < 0.05f)
			{
				Sparks(Fx, FMath::Lerp(M.Before, M.At, FMath::FRand()) + FVector(0.0, 0.0, 14.0), FVector::UpVector, 1, 25.f, 70.f, 0.9f, 60.f, 240.f, 1.3f);
				continue;
			}
			// Embers are drawn in out of the air round him, turning as they come.
			const float Around = M.Age * 7.f + FMath::FRand() * UE_TWO_PI;
			const float Far = (M.bCharging ? 130.f : 70.f) * FMath::FRandRange(0.5f, 1.f);
			FAOEFxBurst Drawn;
			Drawn.Count = 1;
			Drawn.bHoming = true;
			Drawn.Home = M.At + FVector(0.0, 0.0, 8.0);
			Drawn.Bend = Far * 0.5f;
			Drawn.SizeStart = 1.9f;
			Drawn.SizeEnd = 1.3f;
			Drawn.Life = 0.42f;
			Drawn.Radius = 1.f;
			Fx.Burst(M.At + FVector(FMath::Cos(Around), FMath::Sin(Around), FMath::FRandRange(-0.8f, 0.4f)) * Far, Drawn);
		}
	}

	void Release(UAOEFxSubsystem& Fx, const UAOESpellDefinition& Spell, const FAOESpellMoment& M)
	{
		// It lets go of the staff: a jet the way it is thrown, that is over almost before it is seen.
		FAOEFxBurst Jet;
		Jet.Kind = EAOEFxKind::Comet;
		Jet.Count = 1;
		Jet.Direction = M.Direction;
		Jet.ConeDegrees = 1.f;
		Jet.Speed = 520.f;
		Jet.Drag = 4.f;
		Jet.Radius = 0.f;
		Jet.SizeStart = 120.f + 90.f * M.Charge;
		Jet.SizeEnd = 210.f + 150.f * M.Charge;
		Jet.Life = 0.20f + 0.05f * M.Charge;
		Fx.Burst(M.At + M.Direction * 34.0, Jet);
		Sparks(Fx, M.At, M.Direction, 16 + FMath::RoundToInt(34.f * M.Charge), 30.f, 900.f, 0.55f, -260.f, 420.f);
		Smoke(Fx, M.At + M.Direction * 20.0, M.Direction, 1 + FMath::RoundToInt(2.f * M.Charge), 120.f, 26.f, 90.f + 50.f * M.Charge, 1.1f, 0.30f);
		Heat(Fx, M.At + FVector(0.0, 0.0, 20.0), 130.f + 110.f * M.Charge, 0.7f, 60.f);
		Fx.Flash(M.At + FVector(0.0, 0.0, 60.0), Spell.Colour, 10.f + 34.f * M.Charge, 900.f, 0.26f + 0.18f * M.Charge);
	}

	void Travel(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// One body of fire with its own head and tail, and a second in it that burns otherwise, so that it never looks like a picture sliding by.
		const float Lit = FMath::Min(1.f, 0.35f + M.Age * 9.f);
		const float Long = (178.f + 150.f * M.Charge) * Lit;
		Fx.Show(EAOEFxKind::Comet, M.At + M.Direction * 14.0, M.Direction, Long, 0.27f, 1.15f);
		Fx.Show(EAOEFxKind::Comet, M.At + M.Direction * 8.0, M.Direction, Long * 0.72f, 0.81f, 0.9f);
		Fx.Show(EAOEFxKind::Haze, M.At - M.Direction * (Long * 0.45), FVector::UpVector, Long * 0.8f, 0.4f, 0.8f);
		Trace.Debt += M.Step * (46.f + 60.f * M.Charge);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			const FVector From = FMath::Lerp(M.Before, M.At, FMath::FRand());
			Sparks(Fx, From, -M.Direction * 0.7 + FVector(0.0, 0.0, 0.2), 1, 42.f, 330.f, 0.8f, -150.f, 380.f, 1.9f);
			if (FMath::FRand() < 0.30f)
			{
				Smoke(Fx, From - M.Direction * (Long * 0.55), M.Direction, 1, 60.f, 18.f + 14.f * M.Charge, 62.f + 50.f * M.Charge, 0.85f, 0.22f);
			}
		}
	}

	void Impact(const UObject* World, UAOEFxSubsystem& Fx, const UAOESpellDefinition& Spell, const FAOESpellMoment& M)
	{
		const FVector Away = M.Normal.IsNearlyZero() ? -M.Direction : M.Normal;
		FHitResult Ground;
		const bool bGround = World->GetWorld()->LineTraceSingleByObjectType(Ground, M.At + FVector(0.0, 0.0, 20.0), M.At - FVector(0.0, 0.0, 190.0), FCollisionObjectQueryParams(ECC_WorldStatic));
		const FVector Foot = bGround ? FVector(Ground.ImpactPoint) : M.At - FVector(0.0, 0.0, 90.0);
		// As wide as what it burns: the ball fills about six tenths of its picture.
		const float Reach = Spell.BlastRadius * (1.f + 1.4f * M.Charge);
		FAOEFxBurst Ball;
		Ball.Kind = EAOEFxKind::Blast;
		Ball.Count = 1;
		Ball.Speed = 0.f;
		Ball.Radius = 0.f;
		Ball.SizeStart = Ball.SizeEnd = Reach * 2.f / 0.62f * (M.Charge > 0.4f ? 0.80f : 1.05f);
		Ball.Life = 1.9f + 0.4f * M.Charge;
		Fx.Burst(Foot, Ball);
		if (M.Charge > 0.4f)
		{
			// A full charge is not one picture blown up. A second goes off beside the first.
			const FVector Side = FVector::CrossProduct(FVector::UpVector, M.Direction).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
			Ball.SizeStart = Ball.SizeEnd = Ball.SizeStart * 0.78f;
			Fx.Burst(Foot + Side * Reach * (FMath::FRand() < 0.5f ? 0.42 : -0.42) + M.Direction * Reach * 0.25, Ball);
		}
		FAOEFxBurst Push;
		Push.Kind = EAOEFxKind::Shock;
		Push.Count = 1;
		Push.Speed = 0.f;
		Push.Radius = 0.f;
		Push.SizeStart = Push.SizeEnd = Reach * 4.4f;
		Push.Life = 0.34f;
		Fx.Burst(Foot + FVector(0.0, 0.0, 60.0), Push);
		// Burning crumbs that fly out, fall and lie, and light ones that hang about and take their time going out.
		Sparks(Fx, M.At, Away + FVector(0.0, 0.0, 0.8), 26 + FMath::RoundToInt(60.f * M.Charge), 74.f, 880.f * (1.f + 0.35f * M.Charge), 1.0f, -980.f, 0.f, 2.4f);
		Sparks(Fx, Foot + FVector(0.0, 0.0, 70.0), FVector::UpVector, 14 + FMath::RoundToInt(22.f * M.Charge), 70.f, 210.f, 2.8f, 65.f, 420.f, 1.7f);
		Smoke(Fx, Foot + FVector(0.0, 0.0, 90.0), FVector::UpVector, 2 + FMath::RoundToInt(3.f * M.Charge), 70.f, Reach * 0.7f, Reach * 1.7f, 3.2f, 0.26f);
		Heat(Fx, Foot + FVector(0.0, 0.0, 110.0), Reach * 3.f, 2.2f, 40.f);
		// Two lights: the white crack of it, and the red that rolls after. Held above the ground, or they only burn a hole in the picture.
		const FVector Over = M.At + Away * 25.0 + FVector(0.0, 0.0, 130.0);
		Fx.Flash(Over, FLinearColor(1.f, 0.72f, 0.42f), 30.f + 34.f * M.Charge, 1000.f + 700.f * M.Charge, 0.12f);
		Fx.Flash(Over, Spell.Colour, 15.f + 22.f * M.Charge, 900.f + 900.f * M.Charge, 0.60f + 0.35f * M.Charge);
		if (!bGround)
		{
			return;
		}
		// What it struck goes on burning for a little: small flames where the ground is black.
		const int32 Left = 4 + FMath::RoundToInt(6.f * M.Charge);
		for (int32 Index = 0; Index < Left; ++Index)
		{
			const float Around = (Index + FMath::FRand() * 0.7f) * UE_TWO_PI / Left;
			const float Far = Reach * FMath::FRandRange(0.12f, 0.62f);
			FAOEFxBurst Lick;
			Lick.Kind = EAOEFxKind::Flame;
			Lick.Count = 1;
			Lick.Speed = 0.f;
			Lick.Radius = 0.f;
			Lick.SizeStart = FMath::FRandRange(34.f, 62.f) * (1.f + 0.35f * M.Charge);
			Lick.SizeEnd = Lick.SizeStart * 0.55f;
			Lick.Life = FMath::FRandRange(1.5f, 2.9f);
			Fx.Burst(Foot + FVector(FMath::Cos(Around) * Far, FMath::Sin(Around) * Far, 2.0), Lick);
		}
		if (UAOEMarksSubsystem* Marks = UAOEMarksSubsystem::Get(World))
		{
			Marks->Add(EAOEMark::Scorch, Ground.ImpactPoint, Ground.ImpactNormal, M.Direction, Reach * 0.60f, AAOESurfaceMap::At(Ground), 0.10f, 26.f);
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

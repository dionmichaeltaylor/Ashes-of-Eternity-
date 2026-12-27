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
		Puff.Colour = FLinearColor(0.066f, 0.060f, 0.055f, Thick);
		Fx.Burst(At, Puff);
	}

	void Tongue(UAOEFxSubsystem& Fx, const FVector& From, const FVector& Way, float Size, float Life)
	{
		FAOEFxBurst Lick;
		Lick.Kind = EAOEFxKind::Tongue;
		Lick.Count = 1;
		Lick.Direction = Way;
		Lick.ConeDegrees = 1.f;
		Lick.Speed = 30.f;
		Lick.Drag = 2.f;
		Lick.Rise = 40.f;
		Lick.Radius = 0.f;
		Lick.SizeStart = Size * 0.88f;
		Lick.SizeEnd = Size;
		Lick.Life = Life;
		Fx.Burst(From, Lick);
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
		// It lets go of the staff: a tongue the way it is thrown, and two that are torn off beside it.
		Tongue(Fx, M.At, M.Direction, 190.f + 110.f * M.Charge, 0.34f + 0.08f * M.Charge);
		for (int32 Side = -1; Side <= 1; Side += 2)
		{
			Tongue(Fx, M.At, M.Direction.RotateAngleAxis(Side * FMath::FRandRange(26.f, 44.f), FVector::UpVector) + FVector(0.0, 0.0, 0.25), (95.f + 60.f * M.Charge) * FMath::FRandRange(0.8f, 1.15f), 0.30f);
		}
		Sparks(Fx, M.At, M.Direction, 16 + FMath::RoundToInt(34.f * M.Charge), 30.f, 900.f, 0.55f, -260.f, 420.f);
		Smoke(Fx, M.At + M.Direction * 20.0, M.Direction, 1 + FMath::RoundToInt(2.f * M.Charge), 120.f, 26.f, 90.f + 50.f * M.Charge, 1.1f, 0.30f);
		Heat(Fx, M.At + FVector(0.0, 0.0, 20.0), 130.f + 110.f * M.Charge, 0.7f, 60.f);
		Fx.Flash(M.At + FVector(0.0, 0.0, 60.0), Spell.Colour, 9.f + 14.f * M.Charge, 900.f, 0.26f + 0.18f * M.Charge);
	}

	void Travel(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// One body of fire with its own head and tail, and a second in it that burns otherwise, so that it never looks like a picture sliding by.
		const float Lit = FMath::Min(1.f, 0.35f + M.Age * 9.f);
		const float Long = (205.f + 150.f * M.Charge) * Lit;
		Fx.Show(EAOEFxKind::Comet, M.At + M.Direction * 14.0, M.Direction, Long, 0.27f, 1.15f);
		Fx.Show(EAOEFxKind::Comet, M.At + M.Direction * 6.0, M.Direction, Long * 0.66f, 0.81f, 0.55f);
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
		// As wide as what it burns: at its widest the body of the film fills three quarters of its picture.
		const float Reach = Spell.BlastRadius * (1.f + 1.4f * M.Charge);
		const bool bFull = M.Charge > 0.4f;
		const FVector On = FVector(M.Direction.X, M.Direction.Y, 0.0).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		FAOEFxBurst Ball;
		Ball.Kind = EAOEFxKind::Blast;
		Ball.Count = 1;
		Ball.Speed = 0.f;
		Ball.Radius = 0.f;
		Ball.SizeStart = Ball.SizeEnd = Reach * 2.f / 0.80f * (bFull ? 0.80f : 0.95f);
		Ball.Life = 1.15f + 0.35f * M.Charge;
		// The picture stands on the ground it is given. When a body is struck it opens where the body is struck, or the fire burns beside it (internal review, 27 December).
		const FVector Stand = M.bFlesh ? FVector(M.At.X, M.At.Y, FMath::Max(Foot.Z, M.At.Z - 0.22 * Ball.SizeEnd)) + On * 12.0 : Foot;
		Fx.Burst(Stand, Ball);
		// It does not stop where it strikes: fire goes on the way it flew, in tongues that tear loose. A few come back over it.
		// Not more of them for a full charge, only longer ones: laid over one another they burned out to cream.
		const FVector Root = FMath::Lerp(M.At, Foot + FVector(0.0, 0.0, 25.0), M.bFlesh ? 0.12 : 0.45);
		const int32 Forward = 5 + FMath::RoundToInt(2.f * M.Charge);
		for (int32 Index = 0; Index < Forward; ++Index)
		{
			const float Off = FMath::Lerp(-58.f, 58.f, (Index + FMath::FRandRange(0.2f, 0.8f)) / Forward);
			const float Far = Reach * (bFull ? 0.72f : 1.f) * FMath::FRandRange(1.0f, 1.55f) * (1.f - 0.35f * FMath::Abs(Off) / 58.f);
			Tongue(Fx, Root, On.RotateAngleAxis(Off, FVector::UpVector) + FVector(0.0, 0.0, FMath::FRandRange(0.05f, 0.55f)), Far * 1.5f, FMath::FRandRange(0.38f, 0.60f) + 0.12f * M.Charge);
		}
		for (int32 Index = 0; Index < 2; ++Index)
		{
			Tongue(Fx, Root, -On.RotateAngleAxis(FMath::FRandRange(-70.f, 70.f), FVector::UpVector) + FVector(0.0, 0.0, FMath::FRandRange(0.7f, 1.4f)), Reach * FMath::FRandRange(0.7f, 1.0f), 0.42f);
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
		Sparks(Fx, M.At, On * 0.9 + FVector(0.0, 0.0, 0.7), 22 + FMath::RoundToInt(46.f * M.Charge), 58.f, 980.f * (1.f + 0.35f * M.Charge), 1.0f, -980.f, 0.f, 2.4f);
		Sparks(Fx, M.At, Away + FVector(0.0, 0.0, 0.8), 12 + FMath::RoundToInt(20.f * M.Charge), 74.f, 620.f, 0.9f, -980.f, 0.f, 2.1f);
		Sparks(Fx, Foot + FVector(0.0, 0.0, 70.0), FVector::UpVector, 14 + FMath::RoundToInt(22.f * M.Charge), 70.f, 210.f, 2.8f, 65.f, 420.f, 1.7f);
		Smoke(Fx, Foot + FVector(0.0, 0.0, 90.0), FVector::UpVector + On * 0.5, 2 + FMath::RoundToInt(2.f * M.Charge), 70.f, Reach * 0.55f, Reach * 1.7f, 2.9f, 0.30f);
		Heat(Fx, Foot + FVector(0.0, 0.0, 110.0), Reach * 3.f, 2.2f, 40.f);
		// Two lights: the white crack of it, and the red that rolls after. Held above the ground, or they only burn a hole in the picture.
		const FVector Over = M.At + Away * 25.0 + FVector(0.0, 0.0, 130.0);
		Fx.Flash(Over, FLinearColor(1.f, 0.62f, 0.30f), 22.f + 16.f * M.Charge, 1000.f + 500.f * M.Charge, 0.12f);
		Fx.Flash(Over, Spell.Colour, 13.f + 13.f * M.Charge, 900.f + 700.f * M.Charge, 0.60f + 0.35f * M.Charge);
		if (!bGround)
		{
			return;
		}
		// What it struck goes on burning for a little: low fire where the ground is black, the most of it along the way the bolt went.
		// A body that is struck burns by itself (AAOEEnemy::TickBurning): then only a little is left on the ground, close about its feet.
		const int32 Left = M.bFlesh ? 2 + FMath::RoundToInt(2.f * M.Charge) : 4 + FMath::RoundToInt(4.f * M.Charge);
		for (int32 Index = 0; Index < Left; ++Index)
		{
			const float Around = (Index + FMath::FRand() * 0.7f) * UE_TWO_PI / Left;
			const float Far = Reach * FMath::FRandRange(0.08f, M.bFlesh ? 0.24f : 0.40f);
			FAOEFxBurst Lick;
			Lick.Kind = EAOEFxKind::Bed;
			Lick.Count = 1;
			Lick.Speed = 0.f;
			Lick.Radius = 0.f;
			Lick.SizeStart = FMath::FRandRange(52.f, 108.f) * (1.f + 0.25f * M.Charge);
			Lick.SizeEnd = Lick.SizeStart * 0.7f;
			Lick.Life = FMath::FRandRange(1.4f, 2.8f);
			Fx.Burst(Foot + On * Reach * 0.18 + FVector(FMath::Cos(Around) * Far, FMath::Sin(Around) * Far, 2.0), Lick);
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
	const FLinearColor Mist(0.034f, 0.0030f, 0.0036f, 0.24f);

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
		Sheet.Speed = 60.f;
		Sheet.Drag = 3.f;
		Sheet.Rise = -90.f;
		Sheet.Radius = 2.f;
		Sheet.SizeStart = Sheet.SizeEnd = Size;
		Sheet.Life = 0.46f + 0.0011f * Size; // It is heavy: it takes its time to open and to tear.
		Sheet.Colour = Drop;
		Fx.Burst(At, Sheet);
	}

	/** A length of the stream that follows the lance: it still flies a little, and gravity has it at once. */
	void Stream(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, float Size)
	{
		FAOEFxBurst Sheet;
		Sheet.Kind = EAOEFxKind::Blood;
		Sheet.Count = 1;
		Sheet.Direction = Way;
		Sheet.ConeDegrees = 15.f; // no two lengths of it lie alike
		Sheet.Speed = 300.f;
		Sheet.Drag = 3.4f;
		Sheet.Rise = -260.f;
		Sheet.Radius = 3.f;
		Sheet.SizeStart = Sheet.SizeEnd = Size;
		Sheet.Life = FMath::FRandRange(0.42f, 0.60f);
		Sheet.Colour = Drop;
		Fx.Burst(At, Sheet);
		// It ends as drops that fall, not as a lace that fades.
		Drops(Fx, At, Way * 0.8 - FVector(0.0, 0.0, 0.3), 3, 40.f, 210.f, 4.2f, 0.75f);
	}

	void Gather(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// Liquid, not a glow: a mass of it turns slowly about the crystal at rest. A second joins when a spell comes together, and both swell and draw tight.
		const int32 Masses = M.Held > 0.55f ? 3 : M.Held > 0.12f ? 2 : 1;
		for (int32 Index = 0; Index < Masses; ++Index)
		{
			const float Side = Index == 0 ? 1.f : -1.f;
			const float Angle = M.Age * (2.2f + 6.5f * M.Held) + Index * UE_TWO_PI / Masses;
			const float Radius = FMath::Lerp(8.f, 15.f, M.Held) * (M.bCharging ? 1.f + 0.10f * FMath::Sin(M.Age * 6.5f) : 1.f);
			const FVector Out(FMath::Cos(Angle), FMath::Sin(Angle), 0.0);
			const FVector Along(-FMath::Sin(Angle), FMath::Cos(Angle), 0.22 * Side * FMath::Sin(Angle * 1.3f));
			// Swung about, it is left behind a little.
			const FVector Drag = (M.Direction * -0.020).GetClampedToMaxSize(24.0);
			Fx.Show(EAOEFxKind::Gout, M.At + Out * Radius + Along * 7.0 + FVector(0.0, 0.0, Side * 2.5 * M.Held) + Drag, Along, FMath::Lerp(34.f, 100.f, M.Held), 0.23f + 0.27f * Index, 1.f);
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
			Splash(Fx, M.At, M.Direction, 105.f + 50.f * M.Charge, 10.f);
		}
		Drops(Fx, M.At, M.Direction + FVector(0.0, 0.0, 0.12), 9 + FMath::RoundToInt(12.f * M.Charge), 26.f, 420.f, 3.6f, 0.7f);
		Fog(Fx, M.At, M.Direction, 2 + FMath::RoundToInt(3.f * M.Charge), 110.f, 14.f, 52.f, 0.8f, 1.f);
	}

	void Travel(UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		const float Big = 1.f + 0.55f * M.Charge;
		// One body: a long point with ropes wound round it. It is drawn out of the staff, so it is short at first and reaches its length in a tenth of a second.
		const float Out = FMath::Min(1.f, 0.40f + M.Age * 6.f);
		Fx.Show(EAOEFxKind::Gout, M.At + M.Direction * 34.0, M.Direction, 250.f * Big * Out, 0.31f, 1.f);
		// The lance leaves a torn stream behind it that hangs together for a moment and falls. Without it the throw and the wound were two stains with nothing between them (seen 27 December).
		if (IsBloodShown())
		{
			const double Pace = 62.0 * Big;
			const double Went = FVector::Dist(M.Before, M.At);
			for (double Step = Pace - FMath::Fmod(static_cast<double>(Trace.Way), Pace); Step <= Went; Step += Pace)
			{
				Stream(Fx, FMath::Lerp(M.Before, M.At, Step / FMath::Max(Went, 0.01)) - M.Direction * 40.0, M.Direction, FMath::FRandRange(92.f, 128.f) * Big);
			}
			Trace.Way = FMath::Fmod(Trace.Way + static_cast<float>(Went), static_cast<float>(Pace));
		}
		Trace.Debt += M.Step * (26.f + 24.f * M.Charge);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			const FVector From = FMath::Lerp(M.Before, M.At, FMath::FRand());
			Drops(Fx, From, -M.Direction * 0.4 - FVector(0.0, 0.0, 0.5), 1, 48.f, 95.f, 4.4f + 1.4f * M.Charge, 0.65f);
			if (FMath::FRand() < 0.20f)
			{
				Fog(Fx, From, M.Direction, 1, 60.f, 17.f, 52.f * Big, 0.6f, 1.2f);
			}
		}
	}

	void Impact(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		const FVector Away = M.Normal.IsNearlyZero() ? -M.Direction : M.Normal;
		const float Big = 1.f + 0.95f * M.Charge;
		if (M.bThrough)
		{
			// In at one side and out at the other. The body bleeds by its own rules; this is only what the lance drags with it.
			if (IsBloodShown())
			{
				Splash(Fx, M.At + M.Direction * 14.0, M.Direction, 205.f * Big, 6.f);
				Splash(Fx, M.At - M.Direction * 12.0, M.Direction * -0.7 + FVector(0.0, 0.0, 0.6), 100.f * Big, 18.f);
				// Two more to either side of the way out, each with a throw of its own, so that it opens and is not one flat shape.
				const FVector Side = FVector::CrossProduct(M.Direction, FVector::UpVector).GetSafeNormal();
				for (const double Hand : { -1.0, 1.0 })
				{
					Splash(Fx, M.At + M.Direction * 10.0, M.Direction + Side * Hand * FMath::FRandRange(0.5, 0.9) + FVector(0.0, 0.0, FMath::FRandRange(0.05, 0.45)), FMath::FRandRange(110.f, 150.f) * Big, 6.f);
				}
			}
			Drops(Fx, M.At + M.Direction * 26.0, M.Direction + FVector(0.0, 0.0, 0.25), 14 + FMath::RoundToInt(14.f * M.Charge), 26.f, 480.f, 4.2f, 0.8f);
			Fog(Fx, M.At + M.Direction * 20.0, M.Direction, 2, 120.f, 12.f, 46.f * Big, 0.7f, 0.9f);
			// What was thrown through him has to come down somewhere: behind him, along the throw, a moment later.
			if (UAOEMarksSubsystem* Marks = IsBloodShown() ? UAOEMarksSubsystem::Get(World) : nullptr)
			{
				const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
				const FVector Level = FVector(M.Direction.X, M.Direction.Y, 0.0).GetSafeNormal();
				const FVector Side(-Level.Y, Level.X, 0.0);
				const int32 Falls = M.Charge > 0.5f ? 3 : 2;
				for (int32 Index = 0; Index < Falls; ++Index)
				{
					const FVector Over = M.At + Level * (70.0 + 62.0 * Index * Big) + Side * FMath::FRandRange(-26.0, 26.0);
					FHitResult Under;
					if (World->GetWorld()->LineTraceSingleByObjectType(Under, Over, Over - FVector(0.0, 0.0, 260.0), Solid))
					{
						Marks->Add(Index == 1 ? EAOEMark::Streak : EAOEMark::Spatter, Under.ImpactPoint, Under.ImpactNormal, Level, FMath::FRandRange(24.f, 34.f) * Big, AAOESurfaceMap::At(Under), 0.26f + 0.09f * Index, 30.f);
					}
				}
			}
			return;
		}
		// It breaks, and is only blood again.
		const FVector Back = (Away * 1.2 + M.Direction * 0.35 + FVector(0.0, 0.0, 0.25)).GetSafeNormal();
		if (IsBloodShown())
		{
			// It opens like a crown: a tongue straight back, and others round it, each a different throw.
			const FVector Side = FVector::CrossProduct(Back, FMath::Abs(Back.Z) > 0.8 ? FVector::ForwardVector : FVector::UpVector).GetSafeNormal();
			Splash(Fx, M.At + Away * 4.0, Back, 200.f * Big, 10.f);
			const int32 Round = 3;
			for (int32 Index = 0; Index < Round; ++Index)
			{
				const FVector Lean = Side.RotateAngleAxis(360.0 * (Index + FMath::FRandRange(-0.25f, 0.25f)) / Round, Back);
				Splash(Fx, M.At + Away * 4.0, (Back * 0.55 + Lean).GetSafeNormal(), FMath::FRandRange(115.f, 165.f) * Big, 8.f);
			}
		}
		Drops(Fx, M.At + Away * 5.0, Back, 20 + FMath::RoundToInt(20.f * M.Charge), 62.f, 360.f * Big, 4.4f, 0.9f);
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

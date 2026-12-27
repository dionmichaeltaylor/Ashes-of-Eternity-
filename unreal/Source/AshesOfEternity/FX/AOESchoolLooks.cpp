#include "FX/AOESchoolLooks.h"

#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "FX/AOEMarksSubsystem.h"
#include "World/AOESurface.h"

namespace
{
	bool FindGround(const UObject* World, const FVector& At, FHitResult& Out, double Down = 220.0)
	{
		return World->GetWorld()->LineTraceSingleByObjectType(Out, At + FVector(0.0, 0.0, 20.0), At - FVector(0.0, 0.0, Down), FCollisionObjectQueryParams(ECC_WorldStatic));
	}

	FVector Around(float Angle, double Out, double Up = 0.0)
	{
		return FVector(FMath::Cos(Angle) * Out, FMath::Sin(Angle) * Out, Up);
	}
}

/** Earth: broken stone, grit and low dust. It gives no light of its own. */
namespace AOEEarthLook
{
	const FLinearColor Rock(0.205f, 0.180f, 0.152f);
	const FLinearColor Dust(0.078f, 0.057f, 0.040f, 0.44f);

	void Haze(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Cone, float Speed, float From, float To, float Life, float Thick)
	{
		FAOEFxBurst Puff;
		Puff.Kind = EAOEFxKind::Smoke;
		Puff.Count = Count;
		Puff.Direction = Way;
		Puff.ConeDegrees = Cone;
		Puff.Speed = Speed;
		Puff.Drag = 3.4f;
		Puff.Rise = -14.f;
		Puff.SizeStart = From;
		Puff.SizeEnd = To;
		Puff.Life = Life;
		Puff.Radius = From * 0.3f;
		Puff.Colour = Dust;
		Puff.Colour.A *= Thick;
		Fx.Burst(At, Puff);
	}

	void Chips(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Cone, float Speed, float Size, float Life, float Floor)
	{
		FAOEFxBurst Broken;
		Broken.Kind = EAOEFxKind::Chip;
		Broken.Count = Count;
		Broken.Direction = Way;
		Broken.ConeDegrees = Cone;
		Broken.Speed = Speed;
		Broken.Drag = 0.25f;
		Broken.Rise = -980.f;
		Broken.Radius = Size;
		Broken.SizeStart = Broken.SizeEnd = Size;
		Broken.Life = Life;
		Broken.Floor = Floor;
		Broken.Colour = Rock;
		Fx.Burst(At, Broken);
	}

	/** A burst of ground, filmed: it stands on the ground and rolls outwards. */
	void Plume(UAOEFxSubsystem& Fx, const FVector& Ground, float Size, float Life, float Thick)
	{
		FAOEFxBurst Film;
		Film.Kind = EAOEFxKind::Dust;
		Film.Count = 1;
		Film.Speed = 0.f;
		Film.Radius = 0.f;
		Film.SizeStart = Film.SizeEnd = Size * 0.80f;
		Film.Life = Life;
		Film.Colour = FLinearColor(0.225f, 0.160f, 0.108f, Thick * 0.80f);
		Fx.Burst(Ground, Film);
	}

	/** The thing itself: one great piece with lesser ones round it, grinding as they turn. */
	void Body(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Ahead, float Age, float Big)
	{
		Fx.Stone(At, FRotator(Age * 310.f, Age * 190.f, Age * 90.f), 30.f * Big, Rock);
		const FVector Right = FVector::CrossProduct(FVector::UpVector, Ahead).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector Up = FVector::CrossProduct(Ahead, Right);
		for (int32 Index = 0; Index < 5; ++Index)
		{
			const float Angle = Age * (5.f + Index) + Index * 1.257f;
			const double Out = (17.0 + 3.0 * (Index % 3)) * Big;
			Fx.Stone(At + (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * Out - Ahead * (4.0 + 7.0 * Index) * Big, FRotator(Age * 420.f + Index * 71.f, Index * 113.f, Age * -260.f), (15.f - 1.7f * Index) * Big, Rock * (0.85f + 0.08f * Index));
		}
	}

	void Gather(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// At rest three splinters stand in the air round the crystal and barely turn. Gathering, more and larger ones are dragged up out of the ground.
		const int32 Held = 3 + FMath::RoundToInt32(4.f * M.Held);
		for (int32 Index = 0; Index < Held; ++Index)
		{
			const float Angle = M.Age * (0.9f + 3.f * M.Held) + Index * UE_TWO_PI / Held;
			Fx.Stone(M.At + Around(Angle, 10.0 + 5.0 * M.Held, FMath::Sin(M.Age * 1.7f + Index * 2.1f) * 4.0), FRotator(M.Age * 50.f + Index * 80.f, Index * 140.f, M.Age * 34.f), 4.f + 4.5f * M.Held + (Index % 2), Rock);
		}
		if (M.Held < 0.05f)
		{
			return;
		}
		Trace.Debt += M.Step * (10.f + 34.f * M.Held);
		FHitResult Ground;
		const FVector Low = FindGround(World, M.At, Ground, 260.0) ? Ground.ImpactPoint : M.At - FVector(0.0, 0.0, 130.0);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			const FVector From = Low + Around(FMath::FRand() * UE_TWO_PI, (M.bCharging ? 105.0 : 60.0) * FMath::FRandRange(0.4f, 1.f), 3.0);
			FAOEFxBurst Lifted;
			Lifted.Kind = EAOEFxKind::Chip;
			Lifted.Count = 1;
			Lifted.bHoming = true;
			Lifted.Home = M.At;
			Lifted.Bend = 34.f;
			Lifted.Radius = 3.f;
			Lifted.SizeStart = Lifted.SizeEnd = 3.5f + 4.f * M.Held;
			Lifted.Life = 0.62f;
			Lifted.Colour = Rock;
			Fx.Burst(From, Lifted);
			if (FMath::FRand() < 0.5f)
			{
				Haze(Fx, From, FVector::UpVector, 1, 40.f, 55.f, 16.f, 58.f, 0.8f, 0.6f);
			}
		}
	}

	void Release(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		Haze(Fx, M.At, M.Direction, 3 + FMath::RoundToInt32(4.f * M.Charge), 40.f, 190.f, 20.f, 84.f, 0.7f, 0.9f);
		// The weight of it is taken by the ground under the one who throws it.
		FHitResult Stand;
		if (FindGround(World, M.At, Stand, 260.0))
		{
			Plume(Fx, Stand.ImpactPoint, 190.f + 70.f * M.Charge, 1.2f, 0.7f);
		}
		Chips(Fx, M.At, M.Direction + FVector(0.0, 0.0, 0.25), 6 + FMath::RoundToInt32(8.f * M.Charge), 34.f, 430.f, 7.f, 1.8f, static_cast<float>(M.At.Z) - 130.f);
	}

	void Travel(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		const float Big = 1.f + 0.8f * M.Charge;
		Body(Fx, M.At, M.Direction, M.Age, Big);
		Trace.Debt += M.Step * (46.f + 26.f * M.Charge);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			const FVector From = FMath::Lerp(M.Before, M.At, FMath::FRand());
			Haze(Fx, From, M.Direction, 1, 24.f, 130.f, 15.f * Big, 54.f * Big, 0.55f, 0.75f);
			if (FMath::FRand() < 0.55f)
			{
				Chips(Fx, From, -M.Direction * 0.3 - FVector(0.0, 0.0, 0.4), 1, 60.f, 110.f, 3.4f, 1.2f, static_cast<float>(M.At.Z) - 110.f);
			}
		}
	}

	void Impact(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		const FVector Away = M.Normal.IsNearlyZero() ? -M.Direction : M.Normal;
		const float Big = 1.f + 0.8f * M.Charge;
		FHitResult Ground;
		const bool bGround = FindGround(World, M.At + Away * 10.0, Ground);
		const float Floor = bGround ? static_cast<float>(Ground.ImpactPoint.Z) + 2.f : static_cast<float>(M.At.Z) - 110.f;
		// It goes to pieces: a few that are as heavy as they look and hardly bounce, many small, and the ground itself answers.
		Chips(Fx, M.At + Away * 8.0, Away * 0.7 + FVector(0.0, 0.0, 0.9), 9 + FMath::RoundToInt32(6.f * M.Charge), 52.f, 420.f * Big, 23.f * Big, 4.5f, Floor + 5.f);
		Chips(Fx, M.At + Away * 8.0, Away * 0.6 + FVector(0.0, 0.0, 0.8), 30 + FMath::RoundToInt32(26.f * M.Charge), 70.f, 700.f * Big, 9.5f, 4.0f, Floor + 2.f);
		Chips(Fx, M.At + Away * 8.0, FVector::UpVector, 34, 80.f, 820.f * Big, 3.6f, 2.6f, Floor + 1.f);
		if (bGround)
		{
			Plume(Fx, Ground.ImpactPoint, 420.f * Big, 2.1f, 1.f);
			Fx.Heave(Ground.ImpactPoint, Ground.ImpactNormal, 74.f * Big, 8 + FMath::RoundToInt32(5.f * M.Charge), 52.f * Big, Rock * 0.72f, 2.6f);
		}
		Haze(Fx, M.At + Away * 12.0, Away + FVector(0.0, 0.0, 0.5), 4, 60.f, 180.f * Big, 34.f * Big, 105.f * Big, 0.9f, 0.8f);
		if (UAOEMarksSubsystem* Marks = bGround ? UAOEMarksSubsystem::Get(World) : nullptr)
		{
			Marks->Add(EAOEMark::Crack, Ground.ImpactPoint, Ground.ImpactNormal, M.Direction, 105.f * Big, AAOESurfaceMap::At(Ground), 0.16f, 16.f);
		}
	}
}

/** Storm: it does not travel, it is there. White at the heart, blue-violet round it, and dark again before the eye has followed. */
namespace AOEStormLook
{
	const FLinearColor Spark(0.55f, 0.70f, 1.f);
	const FLinearColor Lamp(0.52f, 0.66f, 1.f);

	void Sparks(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Cone, float Speed, float Life)
	{
		FAOEFxBurst Hot;
		Hot.Count = Count;
		Hot.Direction = Way;
		Hot.ConeDegrees = Cone;
		Hot.Speed = Speed;
		Hot.Drag = 3.f;
		Hot.Rise = -700.f;
		Hot.SizeStart = 1.7f;
		Hot.SizeEnd = 0.5f;
		Hot.Life = Life;
		Hot.Radius = 3.f;
		Hot.Colour = Spark;
		Fx.Burst(At, Hot);
	}

	void Gather(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// At rest a thread of it now and then jumps across the crystal. Charging, it reaches for the ground.
		Trace.Debt += M.Step * (3.2f + 26.f * M.Held);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			const FVector Out = FMath::VRand();
			const double Far = 9.0 + 20.0 * M.Held;
			Fx.Strike(M.At + Out * Far, M.At - Out * Far * 0.6 + FMath::VRand() * 6.0, 0.8f + 1.4f * M.Held, 0.20f, FMath::FRandRange(0.06f, 0.14f), EAOERibbon::Storm);
			if (M.bCharging && FMath::FRand() < 0.16f * M.Held)
			{
				FHitResult Ground;
				if (FindGround(World, M.At, Ground, 260.0))
				{
					const FVector Foot = Ground.ImpactPoint + Around(FMath::FRand() * UE_TWO_PI, FMath::FRandRange(20.f, 75.f), 2.0);
					Fx.Strike(M.At, Foot, 1.8f, 0.14f, 0.17f, EAOERibbon::Storm);
					Sparks(Fx, Foot, FVector::UpVector, 4, 70.f, 260.f, 0.35f);
				}
			}
		}
		if (M.Held > 0.1f && FMath::FRand() < M.Step * 16.f)
		{
			Sparks(Fx, M.At, FVector::UpVector, 1, 180.f, 240.f, 0.3f);
		}
	}

	void Release(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		for (int32 Index = 0; Index < 3 + FMath::RoundToInt32(3.f * M.Charge); ++Index)
		{
			Fx.Strike(M.At, M.At + FMath::VRandCone(M.Direction, 0.42f) * FMath::FRandRange(90.f, 220.f), 2.1f, 0.16f, FMath::FRandRange(0.09f, 0.18f), EAOERibbon::Storm);
		}
		Sparks(Fx, M.At, M.Direction, 10 + FMath::RoundToInt32(14.f * M.Charge), 40.f, 900.f, 0.32f);
		Fx.Flash(M.At + FVector(0.0, 0.0, 70.0), Lamp, 14.f + 30.f * M.Charge, 900.f, 0.13f);
	}

	void Travel(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// The bolt is the way it has come, drawn anew in every frame, with feelers put out to the ground it passes over.
		if (Trace.Path.IsEmpty())
		{
			Trace.Path.Add(M.Before);
		}
		const double Tail = 330.0 + 160.0 * M.Charge;
		const FVector From = FVector::Dist(Trace.Path[0], M.At) < Tail ? Trace.Path[0] : M.At - M.Direction * Tail;
		const float Big = 1.f + 0.7f * M.Charge;
		Fx.Strike(From, M.At, 4.6f * Big, 0.085f, 0.075f, EAOERibbon::Storm);
		Trace.Debt += M.Step * (17.f + 10.f * M.Charge);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			FHitResult Ground;
			if (FindGround(World, M.At, Ground))
			{
				const FVector Foot = Ground.ImpactPoint + Around(FMath::FRand() * UE_TWO_PI, FMath::FRandRange(10.f, 70.f), 2.0) + M.Direction * 40.0;
				Fx.Strike(M.At, Foot, 1.5f * Big, 0.15f, 0.12f, EAOERibbon::Storm);
				Sparks(Fx, Foot, FVector::UpVector, 2, 70.f, 240.f, 0.3f);
			}
		}
	}

	void Impact(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		const FVector Away = M.Normal.IsNearlyZero() ? -M.Direction : M.Normal;
		const float Big = 1.f + 0.7f * M.Charge;
		FHitResult Ground;
		const bool bGround = FindGround(World, M.At + Away * 10.0, Ground);
		const FVector Low = bGround ? Ground.ImpactPoint + FVector(0.0, 0.0, 4.0) : M.At;
		const int32 Arms = 6 + FMath::RoundToInt32(4.f * M.Charge);
		for (int32 Index = 0; Index < Arms; ++Index)
		{
			// It runs out along the ground in every direction, as it does when it finds wet stone.
			const FVector End = Low + Around((Index + FMath::FRandRange(-0.3f, 0.3f)) * UE_TWO_PI / Arms, FMath::FRandRange(110.f, 230.f) * Big);
			Fx.Strike(Low, End, 2.8f * Big, 0.12f, FMath::FRandRange(0.22f, 0.42f), EAOERibbon::Storm, 0, FMath::FRandRange(0.f, 0.05f));
		}
		// The sky answers: always from above, and with everything when it was held to the full.
		const FVector High = Low + FVector(FMath::FRandRange(-120.f, 120.f), FMath::FRandRange(-120.f, 120.f), 820.0);
		Fx.Strike(High, Low, 5.f + 5.f * M.Charge, 0.10f, 0.42f, EAOERibbon::Storm);
		if (M.Charge > 0.4f)
		{
			Fx.Strike(High + FVector(FMath::FRandRange(-160.f, 160.f), FMath::FRandRange(-160.f, 160.f), 0.0), Low + Around(FMath::FRand() * UE_TWO_PI, 40.0), 6.f, 0.12f, 0.36f, EAOERibbon::Storm, 0, 0.11f);
		}
		// What is left of it crawls about the place for a while and dies.
		for (int32 Index = 0; Index < 9; ++Index)
		{
			const FVector One = Low + Around(FMath::FRand() * UE_TWO_PI, FMath::FRandRange(15.f, 95.f) * Big, 3.0);
			Fx.Strike(One, One + Around(FMath::FRand() * UE_TWO_PI, FMath::FRandRange(28.f, 80.f), FMath::FRandRange(0.f, 14.f)), 1.3f, 0.18f, FMath::FRandRange(0.07f, 0.16f), EAOERibbon::Storm, 0, 0.22f + 0.09f * Index + FMath::FRandRange(0.f, 0.06f));
		}
		Sparks(Fx, M.At, Away + FVector(0.0, 0.0, 0.6), 26 + FMath::RoundToInt32(30.f * M.Charge), 80.f, 780.f * Big, 0.55f);
		FAOEFxBurst Steam;
		Steam.Kind = EAOEFxKind::Smoke;
		Steam.Count = 3 + FMath::RoundToInt32(3.f * M.Charge);
		Steam.Direction = Away + FVector(0.0, 0.0, 0.6);
		Steam.ConeDegrees = 70.f;
		Steam.Speed = 90.f;
		Steam.Drag = 2.4f;
		Steam.Rise = 40.f;
		Steam.SizeStart = 26.f * Big;
		Steam.SizeEnd = 88.f * Big;
		Steam.Life = 1.1f;
		Steam.Radius = 14.f;
		Steam.Colour = FLinearColor(0.085f, 0.095f, 0.115f, 0.30f);
		Fx.Burst(M.At + Away * 8.0, Steam);
		Fx.Flash(M.At + Away * 25.0 + FVector(0.0, 0.0, 130.0), Lamp, 34.f + 44.f * M.Charge, 1150.f, 0.17f + 0.08f * M.Charge);
		if (UAOEMarksSubsystem* Marks = bGround ? UAOEMarksSubsystem::Get(World) : nullptr)
		{
			Marks->Add(EAOEMark::Scorch, Ground.ImpactPoint, Ground.ImpactNormal, M.Direction, 34.f * Big, AAOESurfaceMap::At(Ground), 0.06f, 14.f);
		}
	}
}

/** Celestial: ivory and gold light with depth in it: silk of light that streams and folds, and shafts that open from a thread, stand, and thin away. Slow, and never a drawn figure. */
namespace AOECelestialLook
{
	const FLinearColor Mote(1.f, 0.80f, 0.46f);
	const FLinearColor Lamp(1.f, 0.84f, 0.58f);

	const FLinearColor Silk(1.f, 0.78f, 0.47f);
	const FLinearColor Beam(1.30f, 0.90f, 0.47f);

	void Drift(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Cone, float Speed, float Size, float Life, float Power)
	{
		FAOEFxBurst Veil;
		Veil.Kind = EAOEFxKind::Veil;
		Veil.Count = Count;
		Veil.Direction = Way;
		Veil.ConeDegrees = Cone;
		Veil.Speed = Speed;
		Veil.Drag = 1.6f;
		Veil.Radius = 6.f;
		Veil.SizeStart = Size;
		Veil.SizeEnd = Size * 1.35f;
		Veil.Life = Life;
		Veil.Colour = Silk;
		Veil.Colour.A = Power;
		Fx.Burst(At, Veil);
	}

	void Motes(UAOEFxSubsystem& Fx, const FVector& At, const FVector& Way, int32 Count, float Cone, float Speed, float Rise, float Spread, float Life)
	{
		FAOEFxBurst Gold;
		Gold.Count = Count;
		Gold.Direction = Way;
		Gold.ConeDegrees = Cone;
		Gold.Speed = Speed;
		Gold.Drag = 2.6f;
		Gold.Rise = Rise;
		Gold.Radius = Spread;
		Gold.SizeStart = 1.5f;
		Gold.SizeEnd = 0.7f;
		Gold.Life = Life;
		Gold.Colour = Mote;
		Fx.Burst(At, Gold);
	}

	void Gather(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		// Silk of light turns slowly about the crystal. As it gathers there is more of it, it runs faster and closer, and a thread of light stands up through the middle.
		const int32 Folds = M.Held > 0.1f ? 3 : 2;
		for (int32 Index = 0; Index < Folds; ++Index)
		{
			const float Angle = M.Age * (0.9f + 3.4f * M.Held) + Index * UE_TWO_PI / Folds;
			const double Radius = FMath::Lerp(15.0, 11.0, static_cast<double>(M.Held)) + 2.0 * FMath::Sin(M.Age * 1.1 + Index);
			const FVector Along(-FMath::Sin(Angle), FMath::Cos(Angle), 0.35 * FMath::Sin(M.Age * 0.8f + Index * 2.1f));
			Fx.Show(EAOEFxKind::Veil, M.At + Around(Angle, Radius, 4.0 * FMath::Sin(M.Age * 1.3f + Index * 1.7f)) + Along * 12.0, Along, FMath::Lerp(46.f, 92.f, M.Held), 0.17f + 0.31f * Index, 0.55f + 0.9f * M.Held);
		}
		Trace.Debt += M.Step * (2.f + 26.f * M.Held);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			if (M.Held < 0.05f)
			{
				Motes(Fx, M.At, FVector::UpVector, 1, 180.f, 9.f, 5.f, 14.f, 1.6f);
				continue;
			}
			FAOEFxBurst Drawn;
			Drawn.Count = 1;
			Drawn.bHoming = true;
			Drawn.Home = M.At;
			Drawn.Bend = 12.f;
			Drawn.SizeStart = 1.6f;
			Drawn.SizeEnd = 0.9f;
			Drawn.Life = 0.8f;
			Drawn.Colour = Mote;
			Fx.Burst(M.At + Around(FMath::FRand() * UE_TWO_PI, (M.bCharging ? 95.0 : 55.0) * FMath::FRandRange(0.6f, 1.f), FMath::FRandRange(-20.f, 60.f)), Drawn);
		}
	}

	void Release(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		// It lets go like a breath: silk opens forwards, and light falls on the one who gave it.
		Drift(Fx, M.At, M.Direction, 5 + FMath::RoundToInt32(3.f * M.Charge), 34.f, 260.f, 105.f + 45.f * M.Charge, 0.75f, 0.9f);
		FHitResult Stand;
		if (FindGround(World, M.At, Stand, 260.0))
		{
			Fx.Shaft(Stand.ImpactPoint, FVector(0.10, -0.06, 1.0), 330.f, 70.f + 30.f * M.Charge, Beam * 0.55f, 0.85f);
		}
		Motes(Fx, M.At, M.Direction, 9 + FMath::RoundToInt32(12.f * M.Charge), 55.f, 230.f, 12.f, 5.f, 1.1f);
		Fx.Flash(M.At + FVector(0.0, 0.0, 90.0), Lamp, 4.f + 5.f * M.Charge, 850.f, 0.42f);
	}

	void Travel(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M, FAOESpellTrace& Trace)
	{
		if (Trace.Path.IsEmpty())
		{
			Trace.Path.Add(M.Before);
		}
		const float Big = 1.f + 0.7f * M.Charge;
		const double Tail = FMath::Min(FVector::Dist(Trace.Path[0], M.At), 210.0 * Big);
		TArray<FVector> Points;
		TArray<float> Widths;
		for (int32 Index = 0; Index <= 6; ++Index)
		{
			const float Share = Index / 6.f;
			Points.Add(M.At + M.Direction * (16.0 * Big - (Tail * 0.45 + 16.0 * Big) * Share));
			Widths.Add(4.6f * Big * FMath::Max(0.02f, FMath::Min(Share * 5.f + 0.08f, 1.f) * FMath::Square(1.f - Share)));
		}
		Fx.Ribbon(Points, Widths, 1.f, 0.5f, EAOERibbon::Light);
		// Three folds of silk stream from it, each a little aside of the others and turning about the way it goes.
		const FVector Right = FVector::CrossProduct(FVector::UpVector, M.Direction).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector Up = FVector::CrossProduct(M.Direction, Right);
		const float Open = FMath::Clamp(static_cast<float>(Tail / 150.0), 0.25f, 1.f);
		for (int32 Index = 0; Index < 3; ++Index)
		{
			const float Angle = M.Age * 5.f + Index * UE_TWO_PI / 3.f;
			Fx.Show(EAOEFxKind::Veil, M.At + (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * 5.0 * Big, M.Direction, (170.f + 40.f * Index) * Big * Open, 0.13f + 0.37f * Index, 1.15f);
		}
		Trace.Debt += M.Step * (34.f + 18.f * M.Charge);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			Motes(Fx, FMath::Lerp(M.Before, M.At, FMath::FRand()), FVector::UpVector, 1, 180.f, 26.f, 9.f, 8.f, 1.3f);
		}
	}

	void Impact(const UObject* World, UAOEFxSubsystem& Fx, const FAOESpellMoment& M)
	{
		const FVector Away = M.Normal.IsNearlyZero() ? -M.Direction : M.Normal;
		const float Big = 1.f + 0.6f * M.Charge;
		FHitResult Ground;
		const bool bGround = FindGround(World, M.At + Away * 10.0, Ground);
		const FVector Low = bGround ? Ground.ImpactPoint : M.At;
		// A thread of light finds the place, and opens. Lesser ones stand round it, each a moment later and leaning its own way, and silk rises among them.
		Fx.Shaft(Low, FVector(0.05, -0.03, 1.0), 720.f + 260.f * M.Charge, 150.f * Big, Beam * 1.25f, 1.5f + 0.4f * M.Charge);
		const int32 Round = 5 + FMath::RoundToInt32(2.f * M.Charge);
		for (int32 Index = 0; Index < Round; ++Index)
		{
			const float Angle = (Index + FMath::FRandRange(-0.25f, 0.25f)) * UE_TWO_PI / Round;
			const FVector Foot = Low + Around(Angle, FMath::FRandRange(48.f, 105.f) * Big);
			Fx.Shaft(Foot, FVector(FMath::Cos(Angle) * 0.10, FMath::Sin(Angle) * 0.10, 1.0), FMath::FRandRange(220.f, 430.f) * Big, FMath::FRandRange(34.f, 64.f) * Big, Beam * 0.62f, FMath::FRandRange(0.8f, 1.35f), 0.06f + 0.05f * Index);
			Drift(Fx, Foot, FVector(FMath::Cos(Angle) * 0.35, FMath::Sin(Angle) * 0.35, 1.0), 1, 14.f, 170.f, 130.f * Big, 1.25f, 0.8f);
			Motes(Fx, Foot, FVector::UpVector, 4, 24.f, 95.f, 34.f, 14.f, 1.7f);
		}
		Drift(Fx, Low + FVector(0.0, 0.0, 20.0), FVector::UpVector, 5, 55.f, 210.f, 150.f * Big, 1.1f, 1.f);
		Motes(Fx, M.At, FVector::UpVector, 16 + FMath::RoundToInt32(18.f * M.Charge), 80.f, 210.f, 30.f, 20.f, 1.9f);
		Fx.Flash(M.At + Away * 25.0 + FVector(0.0, 0.0, 120.0), Lamp, 9.f + 9.f * M.Charge, 950.f * Big, 0.8f);
	}
}

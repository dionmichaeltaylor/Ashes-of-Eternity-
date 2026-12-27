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
	const FLinearColor Dust(0.092f, 0.074f, 0.058f, 0.46f);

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
		// It goes to pieces: a few that are as heavy as they look, many small, and dust that runs out along the ground.
		Chips(Fx, M.At + Away * 8.0, Away * 0.7 + FVector(0.0, 0.0, 0.8), 8 + FMath::RoundToInt32(6.f * M.Charge), 58.f, 400.f * Big, 21.f * Big, 4.5f, Floor + 5.f);
		Chips(Fx, M.At + Away * 8.0, Away * 0.6 + FVector(0.0, 0.0, 0.7), 26 + FMath::RoundToInt32(26.f * M.Charge), 74.f, 660.f * Big, 9.5f, 4.0f, Floor + 2.f);
		const FVector Low(M.At.X, M.At.Y, FMath::Max(static_cast<double>(Floor) + 14.0, M.At.Z - 60.0));
		for (int32 Index = 0; Index < 8; ++Index)
		{
			Haze(Fx, Low + Away * 12.0, Around(Index * UE_TWO_PI / 8.f + FMath::FRand() * 0.6f, 1.0, 0.12), 1 + (M.Charge > 0.4f ? 1 : 0), 14.f, 430.f * Big, 30.f * Big, 118.f * Big, 1.25f, 0.95f);
		}
		Haze(Fx, M.At + Away * 12.0, Away + FVector(0.0, 0.0, 0.5), 5, 60.f, 180.f * Big, 34.f * Big, 105.f * Big, 0.9f, 1.f);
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
			const double Far = 8.0 + 15.0 * M.Held;
			Fx.Strike(M.At + Out * Far, M.At - Out * Far * 0.6 + FMath::VRand() * 6.0, 0.9f + 1.1f * M.Held, 0.30f, 0.09f, EAOERibbon::Storm, M.Held > 0.4f ? 1 : 0);
			if (M.bCharging && FMath::FRand() < 0.16f * M.Held)
			{
				FHitResult Ground;
				if (FindGround(World, M.At, Ground, 260.0))
				{
					const FVector Foot = Ground.ImpactPoint + Around(FMath::FRand() * UE_TWO_PI, FMath::FRandRange(20.f, 75.f), 2.0);
					Fx.Strike(M.At, Foot, 1.7f, 0.16f, 0.11f, EAOERibbon::Storm, 2);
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
			Fx.Strike(M.At, M.At + FMath::VRandCone(M.Direction, 0.42f) * FMath::FRandRange(70.f, 170.f), 2.1f, 0.20f, 0.10f, EAOERibbon::Storm, 1);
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
		Fx.Strike(M.At, From, 4.6f * Big, 0.055f, 0.045f, EAOERibbon::Storm, 2);
		Fx.Strike(M.At, From + FMath::VRand() * 14.0, 2.1f * Big, 0.10f, 0.045f, EAOERibbon::Storm, 1);
		Trace.Debt += M.Step * (17.f + 10.f * M.Charge);
		while (Trace.Debt >= 1.f)
		{
			Trace.Debt -= 1.f;
			FHitResult Ground;
			if (FindGround(World, M.At, Ground))
			{
				const FVector Foot = Ground.ImpactPoint + Around(FMath::FRand() * UE_TWO_PI, FMath::FRandRange(10.f, 70.f), 2.0) + M.Direction * 40.0;
				Fx.Strike(M.At, Foot, 1.5f * Big, 0.17f, 0.08f, EAOERibbon::Storm, 1);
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
			const FVector End = Low + Around((Index + FMath::FRandRange(-0.3f, 0.3f)) * UE_TWO_PI / Arms, FMath::FRandRange(95.f, 190.f) * Big);
			Fx.Strike(M.At, End, 2.8f * Big, 0.13f, FMath::FRandRange(0.13f, 0.30f), EAOERibbon::Storm, 2);
		}
		if (M.Charge > 0.4f)
		{
			// Held to the full, the sky answers.
			Fx.Strike(M.At + FVector(FMath::FRandRange(-90.f, 90.f), FMath::FRandRange(-90.f, 90.f), 760.0), Low, 8.5f, 0.075f, 0.26f, EAOERibbon::Storm, 4);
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

/** Celestial: ivory and gold, thin, slow and exact. Everything lines up before anything happens. */
namespace AOECelestialLook
{
	const FLinearColor Mote(1.f, 0.80f, 0.46f);
	const FLinearColor Lamp(1.f, 0.84f, 0.58f);

	/** A closed figure of so many sides, drawn with one thread. Turning it out of true and back is all the movement it has. */
	void Ring(UAOEFxSubsystem& Fx, const FVector& At, const FQuat& Lie, double Radius, int32 Sides, float Turn, float Width, float Power)
	{
		TArray<FVector> Points;
		TArray<float> Widths;
		for (int32 Index = 0; Index <= Sides; ++Index)
		{
			Points.Add(At + Lie.RotateVector(Around(Turn + Index * UE_TWO_PI / Sides, Radius)));
			Widths.Add(Width);
		}
		Fx.Ribbon(Points, Widths, Power, 0.5f, EAOERibbon::Light);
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
		// Three rings, each leaning its own way. As it gathers they come level, one inside the other.
		for (int32 Index = 0; Index < 3; ++Index)
		{
			const float Lean = (1.f - FMath::SmoothStep(0.f, 0.9f, M.Held)) * (0.55f + 0.35f * Index);
			const FQuat Lie = FQuat(Around(M.Age * (0.5f + 0.17f * Index) + Index * 2.09f, 1.0), Lean);
			Ring(Fx, M.At, Lie, 11.0 + (4.0 + 5.0 * M.Held) * Index, 18, M.Age * (Index % 2 ? -0.7f : 0.7f), 0.55f + 0.45f * M.Held, 0.42f + 0.55f * M.Held);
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
		const FVector Right = FVector::CrossProduct(FVector::UpVector, M.Direction).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector Up = FVector::CrossProduct(M.Direction, Right);
		// Seven short rays, evenly, square to the way it goes.
		for (int32 Index = 0; Index < 7; ++Index)
		{
			const float Angle = Index * UE_TWO_PI / 7.f;
			const FVector Out = Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle);
			Fx.Strike(M.At + Out * 9.0, M.At + Out * (40.0 + 34.0 * M.Charge), 1.1f, 0.f, 0.26f, EAOERibbon::Light);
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
			Points.Add(M.At + M.Direction * (22.0 * Big - (Tail + 22.0 * Big) * Share));
			Widths.Add(5.2f * Big * FMath::Max(0.02f, FMath::Min(Share * 5.f + 0.08f, 1.f) * FMath::Square(1.f - Share)));
		}
		Fx.Ribbon(Points, Widths, 1.f, 0.5f, EAOERibbon::Light);
		// Two seven-sided figures ride with it, square to its flight, turning against each other.
		const FQuat Lie = FQuat::FindBetweenNormals(FVector::UpVector, M.Direction);
		Ring(Fx, M.At - M.Direction * 16.0, Lie, 15.0 * Big, 7, M.Age * 2.6f, 0.8f, 0.85f);
		Ring(Fx, M.At - M.Direction * 48.0 * Big, Lie, 9.0 * Big, 7, M.Age * -2.6f, 0.65f, 0.6f);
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
		const double Radius = 78.0 * Big;
		if (UAOEMarksSubsystem* Marks = bGround ? UAOEMarksSubsystem::Get(World) : nullptr)
		{
			Marks->Add(EAOEMark::Lattice, Ground.ImpactPoint, Ground.ImpactNormal, FVector::ForwardVector, static_cast<float>(Radius) * 1.28f, AAOESurfaceMap::At(Ground), 0.34f, 1.5f + 0.5f * M.Charge);
		}
		// A shaft stands on every point of the figure, and a taller one in the middle.
		for (int32 Index = 0; Index < 7; ++Index)
		{
			const FVector Foot = Low + Around(Index * UE_TWO_PI / 7.f, Radius);
			Fx.Strike(Foot + FVector(0.0, 0.0, (105.0 + 55.0 * M.Charge)), Foot, 2.6f * Big, 0.f, 0.9f + 0.05f * Index, EAOERibbon::Light);
			Motes(Fx, Foot, FVector::UpVector, 2, 24.f, 95.f, 34.f, 9.f, 1.7f);
		}
		Fx.Strike(Low + FVector(0.0, 0.0, 330.0 + 330.0 * M.Charge), Low, 6.5f * Big, 0.f, 0.55f + 0.15f * M.Charge, EAOERibbon::Light);
		Motes(Fx, M.At, FVector::UpVector, 16 + FMath::RoundToInt32(18.f * M.Charge), 80.f, 210.f, 30.f, 20.f, 1.9f);
		Fx.Flash(M.At + Away * 25.0 + FVector(0.0, 0.0, 120.0), Lamp, 9.f + 9.f * M.Charge, 950.f * Big, 0.8f);
	}
}

#include "World/AOEAmbience.h"

#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "World/AOEWeatherSubsystem.h"

AAOEAmbience::AAOEAmbience()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AAOEAmbience::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this);
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Fx || !Player || (Kind != EAOEMovingAir::Mist && FVector::DistSquared2D(Player->GetActorLocation(), GetActorLocation()) > FMath::Square(3500.0)))
	{
		return;
	}
	const float Step = FMath::Min(DeltaTime, 0.1f) * Amount;
	const FVector Wind = UAOEWeatherSubsystem::GetWind(this);
	const UAOEWeatherSubsystem* Weather = UAOEWeatherSubsystem::Get(this);
	const float Rain = Weather ? Weather->GetState().Rain : 0.f;
	FAOEFxBurst Puff;
	Puff.Count = 1;
	switch (Kind)
	{
	case EAOEMovingAir::Chimney:
		Debt += Step * 5.f;
		Puff.Kind = EAOEFxKind::Smoke;
		// The harder it blows, the lower the smoke lies.
		Puff.Direction = FVector(Wind.X, Wind.Y, 75.0);
		Puff.ConeDegrees = 14.f;
		Puff.Speed = 62.f + static_cast<float>(Wind.Size()) * 0.7f;
		Puff.Drag = 0.25f;
		Puff.Radius = 12.f;
		Puff.SizeStart = 34.f;
		Puff.SizeEnd = 210.f;
		Puff.Life = 5.f;
		Puff.Swirl = 30.f;
		Puff.Colour = FLinearColor(0.030f, 0.032f, 0.038f, 0.42f);
		for (; Debt >= 1.f; Debt -= 1.f)
		{
			Fx->Burst(GetActorLocation(), Puff);
		}
		break;
	case EAOEMovingAir::Candles:
		SparkDebt += Step * 0.8f * (1.f - 0.8f * Rain);
		Puff.Direction = FVector::UpVector;
		Puff.ConeDegrees = 30.f;
		Puff.Speed = 34.f;
		Puff.Drag = 0.4f;
		Puff.Rise = 24.f;
		Puff.Swirl = 90.f;
		Puff.Radius = 45.f;
		Puff.SizeStart = 1.5f;
		Puff.SizeEnd = 0.4f;
		Puff.Life = 2.2f;
		for (; SparkDebt >= 1.f; SparkDebt -= 1.f)
		{
			Fx->Burst(GetActorLocation(), Puff);
		}
		break;
	case EAOEMovingAir::Mist:
	{
		const FVector Here = Player->GetActorLocation();
		const float Thick = Weather ? FMath::Clamp(Weather->GetState().Fog, 0.4f, 3.f) : 1.f;
		Debt += Step * 3.2f * FMath::Lerp(1.f, Thick, 0.6f);
		SparkDebt += Step * 9.f * (1.f - Rain);
		Puff.Kind = EAOEFxKind::Smoke;
		Puff.Direction = FVector(Wind.X, Wind.Y, 1.0).GetSafeNormal();
		Puff.ConeDegrees = 12.f;
		Puff.Speed = 14.f + static_cast<float>(Wind.Size()) * 0.8f;
		Puff.Drag = 0.02f;
		Puff.Radius = 20.f;
		Puff.SizeStart = 520.f;
		Puff.SizeEnd = 760.f;
		Puff.Life = 9.f;
		Puff.Colour = FLinearColor(0.060f, 0.075f, 0.100f, 0.085f * FMath::Min(1.7f, FMath::Lerp(1.f, Thick, 0.45f)));
		for (; Debt >= 1.f; Debt -= 1.f)
		{
			Fx->Burst(Here + FVector(FMath::FRandRange(-1300.f, 1300.f), FMath::FRandRange(-1100.f, 1300.f), FMath::FRandRange(-85.f, -30.f)), Puff);
		}
		FAOEFxBurst Ash;
		Ash.Kind = EAOEFxKind::Ember;
		Ash.Count = 1;
		Ash.Direction = FVector(Wind.X, Wind.Y, -10.0);
		Ash.ConeDegrees = 40.f;
		Ash.Speed = 40.f;
		Ash.Drag = 0.05f;
		Ash.Swirl = 40.f;
		Ash.SizeStart = Ash.SizeEnd = 1.1f;
		Ash.Life = 6.f;
		Ash.Colour = FLinearColor(0.012f, 0.012f, 0.014f);
		for (; SparkDebt >= 1.f; SparkDebt -= 1.f)
		{
			Fx->Burst(Here + FVector(FMath::FRandRange(-1100.f, 1100.f), FMath::FRandRange(-1000.f, 1000.f), FMath::FRandRange(0.f, 420.f)), Ash);
		}
		break;
	}
	case EAOEMovingAir::Fire:
	{
		Debt += Step * 17.f;
		SparkDebt += Step * 9.f;
		FAOEFxBurst Tongue;
		Tongue.Kind = EAOEFxKind::Flame;
		Tongue.Count = 1;
		Tongue.Direction = FVector(Wind.X * 0.5, Wind.Y * 0.5, 130.0);
		Tongue.ConeDegrees = 12.f;
		Tongue.Speed = 70.f;
		Tongue.Drag = 1.2f;
		Tongue.Rise = 60.f;
		Tongue.SizeEnd = 70.f;
		for (; Debt >= 1.f; Debt -= 1.f)
		{
			// Tall in the middle, licking at the edges.
			const double Out = FMath::FRand();
			const double Round = FMath::FRand() * UE_TWO_PI;
			Tongue.SizeStart = static_cast<float>(FMath::Lerp(130.0, 62.0, Out));
			Tongue.Life = static_cast<float>(FMath::Lerp(0.85, 0.5, Out));
			Fx->Burst(GetActorLocation() + FVector(FMath::Cos(Round), FMath::Sin(Round), 0.0) * 42.0 * Out, Tongue);
			if (FMath::FRand() < 0.34f)
			{
				Puff.Kind = EAOEFxKind::Smoke;
				Puff.Direction = FVector(Wind.X, Wind.Y, 120.0);
				Puff.ConeDegrees = 12.f;
				Puff.Speed = 110.f + static_cast<float>(Wind.Size()) * 0.6f;
				Puff.Drag = 0.2f;
				Puff.Radius = 22.f;
				Puff.SizeStart = 60.f;
				Puff.SizeEnd = 330.f;
				Puff.Life = 4.6f;
				Puff.Swirl = 46.f;
				Puff.Colour = FLinearColor(0.012f, 0.011f, 0.011f, 0.50f);
				Fx->Burst(GetActorLocation() + FVector(0.0, 0.0, 120.0), Puff);
			}
		}
		FAOEFxBurst Spark;
		Spark.Count = 1;
		Spark.Direction = FVector(Wind.X, Wind.Y, 160.0);
		Spark.ConeDegrees = 30.f;
		Spark.Speed = 210.f;
		Spark.Drag = 0.7f;
		Spark.Rise = 60.f;
		Spark.Swirl = 260.f;
		Spark.Radius = 34.f;
		Spark.SizeStart = 2.0f;
		Spark.SizeEnd = 0.5f;
		Spark.Life = 2.1f;
		for (; SparkDebt >= 1.f; SparkDebt -= 1.f)
		{
			Fx->Burst(GetActorLocation() + FVector(0.0, 0.0, 60.0), Spark);
		}
		break;
	}
	case EAOEMovingAir::Eaves:
	{
		const float Running = Weather ? FMath::Max(Rain, Weather->GetPool() * 0.10f) : 0.f;
		if (Running <= 0.015f)
		{
			break;
		}
		Debt += Step * Running * 34.f * static_cast<float>(FMath::Max(Extent.Size() / 250.0, 0.4));
		Puff.Kind = EAOEFxKind::Drop;
		Puff.Direction = FVector(Wind.X * 0.002, Wind.Y * 0.002, -1.0);
		Puff.ConeDegrees = 2.f;
		Puff.Speed = 60.f;
		Puff.Drag = 0.f;
		Puff.Rise = -980.f;
		Puff.Radius = 1.f;
		Puff.SizeStart = Puff.SizeEnd = 2.6f;
		Puff.Life = 0.75f;
		Puff.Colour = FLinearColor(0.20f, 0.24f, 0.28f, 1.f);
		for (; Debt >= 1.f; Debt -= 1.f)
		{
			// The same few places let go again and again: that is where the shakes end.
			const double Along = (FMath::FloorToDouble(FMath::FRand() * 23.0) + 0.5) / 23.0 * 2.0 - 1.0;
			Fx->Burst(GetActorLocation() + GetActorRotation().RotateVector(Extent) * Along, Puff);
		}
		break;
	}
	}
}

#include "World/AOEAmbience.h"

#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"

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
	FAOEFxBurst Puff;
	Puff.Count = 1;
	switch (Kind)
	{
	case EAOEMovingAir::Chimney:
		Debt += Step * 5.f;
		Puff.Kind = EAOEFxKind::Smoke;
		Puff.Direction = FVector(0.35, 0.15, 1.0);
		Puff.ConeDegrees = 14.f;
		Puff.Speed = 75.f;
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
		SparkDebt += Step * 0.8f;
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
		Debt += Step * 3.2f;
		SparkDebt += Step * 9.f;
		Puff.Kind = EAOEFxKind::Smoke;
		Puff.Direction = FVector(0.8, -0.5, 0.02);
		Puff.ConeDegrees = 12.f;
		Puff.Speed = 42.f;
		Puff.Drag = 0.02f;
		Puff.Radius = 20.f;
		Puff.SizeStart = 520.f;
		Puff.SizeEnd = 760.f;
		Puff.Life = 9.f;
		Puff.Colour = FLinearColor(0.060f, 0.075f, 0.100f, 0.085f);
		for (; Debt >= 1.f; Debt -= 1.f)
		{
			Fx->Burst(Here + FVector(FMath::FRandRange(-1300.f, 1300.f), FMath::FRandRange(-1100.f, 1300.f), FMath::FRandRange(-85.f, -30.f)), Puff);
		}
		FAOEFxBurst Ash;
		Ash.Kind = EAOEFxKind::Ember;
		Ash.Count = 1;
		Ash.Direction = FVector(0.7, -0.4, -0.25);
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
	}
}

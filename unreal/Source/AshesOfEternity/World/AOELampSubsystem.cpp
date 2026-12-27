#include "World/AOELampSubsystem.h"

#include "Components/LightComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/PointLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	TAutoConsoleVariable<int32> LampShadows(TEXT("AOE.LampShadows"), 2, TEXT("How many lamps may cast shadows: the nearest ones. -1 lets every lamp."));
	constexpr float LookEvery = 0.2f;
	/** A lamp that already casts keeps its place until another is this much nearer, so two of them never trade places back and forth. */
	constexpr double Loyalty = 220.0;
}

void UAOELampSubsystem::Gather()
{
	bGathered = true;
	Lamps.Reset();
	for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
	{
		// Only what the level was built with. Spells and torches carry their own lights and cast none.
		if (ULightComponent* Light = It->GetLightComponent(); Light && Light->CastShadows)
		{
			Lamps.Add({ Light, true });
		}
	}
	UE_LOG(LogAOE, Display, TEXT("Lamps that can cast shadows: %d, allowed at once: %d"), Lamps.Num(), LampShadows.GetValueOnGameThread());
}

void UAOELampSubsystem::Choose(const FVector& Here, int32 Allowed)
{
	Lamps.RemoveAllSwap([](const FLamp& Lamp) { return !Lamp.Light.IsValid(); });
	Lamps.Sort([&Here](const FLamp& A, const FLamp& B)
	{
		const auto Far = [&Here](const FLamp& Lamp)
		{
			// A lamp that is out has no claim.
			return FVector::Dist2D(Lamp.Light->GetComponentLocation(), Here) - (Lamp.bCasts ? Loyalty : 0.0) + (Lamp.Light->IsVisible() ? 0.0 : 1.0e6);
		};
		return Far(A) < Far(B);
	});
	for (int32 Index = 0; Index < Lamps.Num(); ++Index)
	{
		const bool bCasts = Allowed < 0 || Index < Allowed;
		if (Lamps[Index].bCasts != bCasts)
		{
			Lamps[Index].bCasts = bCasts;
			Lamps[Index].Light->SetCastShadows(bCasts);
		}
	}
}

void UAOELampSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Since += DeltaTime;
	const int32 Allowed = LampShadows.GetValueOnGameThread();
	if (Since < LookEvery && Allowed == LastAllowed)
	{
		return;
	}
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Player || !GetWorld()->HasBegunPlay())
	{
		return;
	}
	Since = 0.f;
	LastAllowed = Allowed;
	if (!bGathered)
	{
		Gather();
	}
	Choose(Player->GetActorLocation(), Allowed);
}

TStatId UAOELampSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOELampSubsystem, STATGROUP_Tickables);
}

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOELampSubsystem.generated.h"

class ULightComponent;

/**
 * Only the lamps nearest the player cast shadows. The others go on shining.
 *
 * Measured in Greyhaven on 26 December 2026, GTX 1660 Ti, 1080p: eight lamps with shadows cost 6.5 of 17.7 milliseconds a
 * frame, because each one draws everything near it six times over. AOE.LampShadows says how many may; -1 lets all of them.
 */
UCLASS()
class ASHESOFETERNITY_API UAOELampSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	void Gather();
	void Choose(const FVector& Here, int32 Allowed);

	struct FLamp
	{
		TWeakObjectPtr<ULightComponent> Light;
		bool bCasts = true;
	};
	TArray<FLamp> Lamps;
	float Since = 0.f;
	int32 LastAllowed = MIN_int32;
	bool bGathered = false;
};

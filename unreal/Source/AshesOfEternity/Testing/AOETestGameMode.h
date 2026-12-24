#pragma once

#include "CoreMinimal.h"
#include "Core/AOEGameMode.h"
#include "AOETestGameMode.generated.h"

/** Adds the test arena to whichever level is open. Real levels should use AOEGameMode. */
UCLASS()
class ASHESOFETERNITY_API AAOETestGameMode : public AAOEGameMode
{
	GENERATED_BODY()

public:
	virtual void StartPlay() override;
};

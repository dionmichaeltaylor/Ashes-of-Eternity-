#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "AOEGameMode.generated.h"

/** Base game mode: wires up the pawn, controller and HUD. */
UCLASS()
class ASHESOFETERNITY_API AAOEGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AAOEGameMode();
};

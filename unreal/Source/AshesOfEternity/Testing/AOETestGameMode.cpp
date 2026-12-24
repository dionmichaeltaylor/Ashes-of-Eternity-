#include "Testing/AOETestGameMode.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Testing/AOETestActors.h"

void AAOETestGameMode::StartPlay()
{
	Super::StartPlay();

	if (!TActorIterator<AAOETestArena>(GetWorld()))
	{
		GetWorld()->SpawnActor<AAOETestArena>();
	}
}

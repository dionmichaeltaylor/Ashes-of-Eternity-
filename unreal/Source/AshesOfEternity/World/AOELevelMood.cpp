#include "World/AOELevelMood.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Core/AOEPlayerController.h"
#include "Engine/World.h"
#include "TimerManager.h"

void AAOELevelMood::BeginPlay()
{
	Super::BeginPlay();
	// A frame later, when the player's screen exists.
	GetWorldTimerManager().SetTimerForNextTick(this, &AAOELevelMood::Begin);
}

void AAOELevelMood::Begin()
{
	UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this);
	if (Audio)
	{
		Audio->PlayAmbience(this, Ambience);
	}
	AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController());
	if (bOpensOnTitle && Player)
	{
		Player->ShowTitle(Music);
	}
	else if (Audio)
	{
		Audio->PlayMusic(this, Music);
	}
}

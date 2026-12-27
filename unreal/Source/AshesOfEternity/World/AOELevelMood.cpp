#include "World/AOELevelMood.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Core/AOEPlayerController.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "TimerManager.h"
#include "World/AOEStory.h"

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
	// A film or a measurement starts at once.
	if (bOpensOnTitle && Player && AOEStory::IsTold() && !FParse::Param(FCommandLine::Get(), TEXT("AOEStoryFilm")))
	{
		Player->ShowTitle(Music);
	}
	else if (Audio)
	{
		Audio->PlayMusic(this, Music);
	}
	if (Player)
	{
		// What a film before the game gives way to, title or no title.
		Player->SetLevelMusic(Music);
	}
}

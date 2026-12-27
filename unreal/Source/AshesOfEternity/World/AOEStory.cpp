#include "World/AOEStory.h"

#include "Engine/GameInstance.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "World/AOEWorldStateSubsystem.h"

bool AOEStory::IsTold()
{
	static const bool bTold = []
	{
		for (const TCHAR* Other : { TEXT("AOENoStory"), TEXT("AOEFilm"), TEXT("AOEMoveFilm"), TEXT("AOECreatureFilm"), TEXT("AOEPlaceFilm"), TEXT("AOETownFilm"), TEXT("AOEPeopleFilm"), TEXT("AOESchoolFilm"), TEXT("AOESpeedTest") })
		{
			if (FParse::Param(FCommandLine::Get(), Other))
			{
				return false;
			}
		}
		return true;
	}();
	return bTold;
}

bool& AOEStory::IsHeld()
{
	static bool bHeld = FParse::Param(FCommandLine::Get(), TEXT("AOEStoryFilm"));
	return bHeld;
}

bool AOEStory::Has(const UObject* WorldContext, FName Milestone)
{
	if (!IsTold())
	{
		return true;
	}
	const UGameInstance* Game = UGameplayStatics::GetGameInstance(WorldContext);
	const UAOEWorldStateSubsystem* State = Game ? Game->GetSubsystem<UAOEWorldStateSubsystem>() : nullptr;
	return State && State->HasMilestone(Greyhaven, Milestone);
}

void AOEStory::Set(const UObject* WorldContext, FName Milestone)
{
	const UGameInstance* Game = UGameplayStatics::GetGameInstance(WorldContext);
	if (UAOEWorldStateSubsystem* State = Game ? Game->GetSubsystem<UAOEWorldStateSubsystem>() : nullptr)
	{
		State->SetMilestone(Greyhaven, Milestone);
	}
}

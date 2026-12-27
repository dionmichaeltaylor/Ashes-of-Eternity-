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
		for (const TCHAR* Other : { TEXT("AOENoStory"), TEXT("AOEFilm"), TEXT("AOEMoveFilm"), TEXT("AOECreatureFilm"), TEXT("AOEPlaceFilm"), TEXT("AOETownFilm"), TEXT("AOEPeopleFilm"), TEXT("AOESchoolFilm"), TEXT("AOEDeathTest"), TEXT("AOESpeedTest"), TEXT("AOECineFilm") })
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

TOptional<bool>& AOEStory::Stage()
{
	static TOptional<bool> Wanted;
	return Wanted;
}

bool AOEStory::LooksFree(const UObject* WorldContext)
{
	return Stage().IsSet() ? Stage().GetValue() : Has(WorldContext, Freed);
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

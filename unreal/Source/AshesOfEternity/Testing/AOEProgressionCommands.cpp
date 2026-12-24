#include "Characters/AOECharacter.h"
#include "Core/AshesOfEternity.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Progression/AOEProgressionComponent.h"

// Console shortcuts for testing levels and perks without fighting for them.
namespace
{
	UAOEProgressionComponent* FindProgression(UWorld* World)
	{
		const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		const AAOECharacter* Player = Controller ? Cast<AAOECharacter>(Controller->GetPawn()) : nullptr;
		return Player ? Player->GetProgression() : nullptr;
	}

	void GiveXP(const TArray<FString>& Args, UWorld* World)
	{
		if (UAOEProgressionComponent* Progression = FindProgression(World))
		{
			Progression->AddXP(Args.IsEmpty() ? 500.f : FCString::Atof(*Args[0]));
		}
	}

	void GiveSkillXP(const TArray<FString>& Args, UWorld* World)
	{
		UAOEProgressionComponent* Progression = FindProgression(World);
		const int64 Skill = Args.IsEmpty() ? INDEX_NONE : StaticEnum<EAOESkill>()->GetValueByNameString(Args[0]);
		if (!Progression || Skill < 0 || Skill >= static_cast<int64>(EAOESkill::Count))
		{
			UE_LOG(LogAOE, Warning, TEXT("Usage: AOE.GiveSkillXP <Swords|Bows|Staffs|Blood|Dark|Storm|Pyromancy|Earth|Celestial|Survival|Sorcery> [Amount]"));
			return;
		}
		Progression->AddSkillXP(static_cast<EAOESkill>(Skill), Args.Num() > 1 ? FCString::Atof(*Args[1]) : 1000.f);
	}

	FAutoConsoleCommandWithWorldAndArgs GiveXPCommand(
		TEXT("AOE.GiveXP"),
		TEXT("Gives the player experience. Usage: AOE.GiveXP [Amount]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&GiveXP));

	FAutoConsoleCommandWithWorldAndArgs GiveSkillXPCommand(
		TEXT("AOE.GiveSkillXP"),
		TEXT("Practises one skill. Usage: AOE.GiveSkillXP <Skill> [Amount]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&GiveSkillXP));
}

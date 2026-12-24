#pragma once

#include "CoreMinimal.h"
#include "Progression/AOEProgressionTypes.h"

/**
 * Read-only list of every class and perk, plus the levelling curves.
 * The content lives in AOEProgressionTable.inl.
 */
class ASHESOFETERNITY_API FAOEProgressionCatalogue
{
public:
	static const FAOEProgressionCatalogue& Get();

	static constexpr int32 MaxSkillLevel = 100;

	/** There is no level cap, so every perk can be earned in the end. */
	static float XPToNextLevel(int32 Level);
	static float XPToNextSkillLevel(int32 SkillLevel);

	const TArray<FAOEPerkDefinition>& GetPerks() const { return Perks; }
	const TArray<FAOEClassDefinition>& GetClasses() const { return Classes; }
	const FAOEPerkDefinition* FindPerk(FName Id) const;
	const FAOEClassDefinition* FindClass(FName Id) const;

private:
	FAOEProgressionCatalogue();

	TArray<FAOEPerkDefinition> Perks;
	TArray<FAOEClassDefinition> Classes;
	TMap<FName, int32> PerkIndex;
};

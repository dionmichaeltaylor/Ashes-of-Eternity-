#include "Progression/AOEProgressionCatalogue.h"

#include <initializer_list>

#include "Core/AshesOfEternity.h"

namespace
{
	struct FBonusEntry
	{
		EAOEStat Stat;
		float Value;
	};

	TArray<FAOEStatBonus> MakeBonuses(std::initializer_list<FBonusEntry> Entries)
	{
		TArray<FAOEStatBonus> Bonuses;
		for (const FBonusEntry& Entry : Entries)
		{
			FAOEStatBonus& Bonus = Bonuses.AddDefaulted_GetRef();
			Bonus.Stat = Entry.Stat;
			Bonus.Value = Entry.Value;
		}
		return Bonuses;
	}
}

const FAOEProgressionCatalogue& FAOEProgressionCatalogue::Get()
{
	static const FAOEProgressionCatalogue Catalogue;
	return Catalogue;
}

float FAOEProgressionCatalogue::XPToNextLevel(int32 Level)
{
	// 73 at level 1, 1,778 at level 10 and about 10,000 at level 40. The first levels come quickly.
	return FMath::RoundToFloat(100.f * FMath::Pow(static_cast<float>(FMath::Max(Level, 1)), 1.25f) * (Level < 10 ? 0.7f + 0.03f * static_cast<float>(Level) : 1.f));
}

float FAOEProgressionCatalogue::XPToNextSkillLevel(int32 SkillLevel)
{
	return 40.f + 9.f * static_cast<float>(FMath::Max(SkillLevel, 0));
}

FAOEProgressionCatalogue::FAOEProgressionCatalogue()
{
	const auto AddPerk = [this](const TCHAR* Id, const TCHAR* Name, const TCHAR* Description, EAOESkill Skill, EAOESkill SecondSkill,
		int32 SkillLevel, int32 MaxRank, std::initializer_list<const TCHAR*> RequiredPerks, std::initializer_list<FBonusEntry> Bonuses)
	{
		FAOEPerkDefinition& Perk = Perks.AddDefaulted_GetRef();
		Perk.Id = FName(Id);
		Perk.Name = FText::FromString(Name);
		Perk.Description = FText::FromString(Description);
		Perk.Skill = Skill;
		Perk.SecondSkill = SecondSkill;
		Perk.SkillLevel = SkillLevel;
		Perk.MaxRank = MaxRank;
		for (const TCHAR* Required : RequiredPerks)
		{
			Perk.RequiredPerks.Add(FName(Required));
		}
		Perk.BonusPerRank = MakeBonuses(Bonuses);
	};

	const auto AddClass = [this](const TCHAR* Id, const TCHAR* Story, EAOESkill MainSkill, EAOESkill SecondSkill,
		std::initializer_list<int32> Attributes, std::initializer_list<FBonusEntry> Bonuses)
	{
		FAOEClassDefinition& Class = Classes.AddDefaulted_GetRef();
		Class.Id = FName(Id);
		Class.Story = FText::FromString(Story);
		Class.MainSkill = MainSkill;
		Class.SecondSkill = SecondSkill;
		Class.Attributes = TArray<int32>(Attributes);
		Class.Bonuses = MakeBonuses(Bonuses);
		const auto Knows = [MainSkill, SecondSkill](EAOESkill Skill) { return MainSkill == Skill || SecondSkill == Skill; };
		Class.Weapon = Knows(EAOESkill::Swords) ? EAOEWeaponKind::Sword : (Knows(EAOESkill::Bows) ? EAOEWeaponKind::Bow : EAOEWeaponKind::Staff);
		Class.bOffered = Classes.Num() <= 3;
	};

#include "Progression/AOEProgressionTable.inl"

	for (int32 Index = 0; Index < Perks.Num(); ++Index)
	{
		PerkIndex.Add(Perks[Index].Id, Index);
	}
	for (const FAOEPerkDefinition& Perk : Perks)
	{
		for (const FName& Required : Perk.RequiredPerks)
		{
			UE_CLOG(!PerkIndex.Contains(Required), LogAOE, Error, TEXT("Perk '%s' needs '%s', which does not exist."), *Perk.Id.ToString(), *Required.ToString());
		}
	}
}

const FAOEPerkDefinition* FAOEProgressionCatalogue::FindPerk(FName Id) const
{
	const int32* Index = PerkIndex.Find(Id);
	return Index ? &Perks[*Index] : nullptr;
}

const FAOEClassDefinition* FAOEProgressionCatalogue::FindClass(FName Id) const
{
	return Classes.FindByPredicate([Id](const FAOEClassDefinition& Class) { return Class.Id == Id; });
}

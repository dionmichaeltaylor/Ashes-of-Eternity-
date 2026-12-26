#include "Progression/AOEProgressionComponent.h"

#include "Core/AshesOfEternity.h"
#include "Progression/AOEProgressionCatalogue.h"

#define LOCTEXT_NAMESPACE "AOEProgression"

namespace
{
	constexpr int32 ClassMainSkillLevel = 12;
	constexpr int32 ClassSecondSkillLevel = 7;
	constexpr int32 AttributePointsPerLevel = 2;
	constexpr float ClassSkillXPBonus = 0.15f;

	bool IsValidSkill(EAOESkill Skill)
	{
		return Skill < EAOESkill::Count;
	}

	/** These improve one weapon or magic school, not the whole character. */
	bool IsSkillSpecific(EAOEStat Stat)
	{
		switch (Stat)
		{
		case EAOEStat::WeaponDamage:
		case EAOEStat::SpellDamage:
		case EAOEStat::Radius:
		case EAOEStat::Duration:
			return true;
		default:
			return false;
		}
	}

	/** Staff and sorcery perks strengthen every school of magic, but never a blade or a bow. */
	bool StrengthensAllMagic(EAOESkill PerkSkill, EAOESkill ForSkill)
	{
		return (PerkSkill == EAOESkill::Staffs || PerkSkill == EAOESkill::Sorcery)
			&& ForSkill != EAOESkill::Swords && ForSkill != EAOESkill::Bows;
	}

	float SumBonuses(const TArray<FAOEStatBonus>& Bonuses, EAOEStat Stat)
	{
		float Total = 0.f;
		for (const FAOEStatBonus& Bonus : Bonuses)
		{
			Total += Bonus.Stat == Stat ? Bonus.Value : 0.f;
		}
		return Total;
	}
}

UAOEProgressionComponent::UAOEProgressionComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

bool UAOEProgressionComponent::ChooseClass(FName ClassId)
{
	const FAOEClassDefinition* Class = FAOEProgressionCatalogue::Get().FindClass(ClassId);
	if (!Class || !Record.ClassId.IsNone())
	{
		return false;
	}

	Record.ClassId = ClassId;
	const auto RaiseTo = [this](EAOESkill Skill, int32 Level)
	{
		if (IsValidSkill(Skill))
		{
			int32& Current = Record.SkillLevels.FindOrAdd(Skill);
			Current = FMath::Max(Current, Level);
		}
	};
	RaiseTo(Class->MainSkill, ClassMainSkillLevel);
	RaiseTo(Class->SecondSkill, ClassSecondSkillLevel);

	// One free perk, so a new class can do something different from the first minute.
	++Record.PerkPoints;
	OnChanged.Broadcast();
	return true;
}

void UAOEProgressionComponent::AddXP(float Amount)
{
	if (Amount <= 0.f)
	{
		return;
	}

	Record.XP += Amount * (1.f + GetStat(EAOEStat::XPGain));
	TArray<int32, TInlineAllocator<4>> NewLevels;
	while (Record.XP >= FAOEProgressionCatalogue::XPToNextLevel(Record.Level))
	{
		Record.XP -= FAOEProgressionCatalogue::XPToNextLevel(Record.Level);
		++Record.Level;
		Record.AttributePoints += AttributePointsPerLevel;
		Record.PerkPoints += Record.Level % 5 == 0 ? 2 : 1;
		NewLevels.Add(Record.Level);
	}

	OnChanged.Broadcast();
	for (const int32 NewLevel : NewLevels)
	{
		OnLevelUp.Broadcast(NewLevel);
	}
}

void UAOEProgressionComponent::AddSkillXP(EAOESkill Skill, float Amount)
{
	if (!IsValidSkill(Skill) || Amount <= 0.f)
	{
		return;
	}

	const FAOEClassDefinition* Class = FAOEProgressionCatalogue::Get().FindClass(Record.ClassId);
	const bool bClassSkill = Class && (Class->MainSkill == Skill || Class->SecondSkill == Skill);
	const float Gain = Amount * (1.f + GetStat(EAOEStat::XPGain) + (bClassSkill ? ClassSkillXPBonus : 0.f));

	int32& SkillLevel = Record.SkillLevels.FindOrAdd(Skill);
	float& Progress = Record.SkillXP.FindOrAdd(Skill);
	const int32 OldLevel = SkillLevel;
	Progress += Gain;
	while (SkillLevel < FAOEProgressionCatalogue::MaxSkillLevel && Progress >= FAOEProgressionCatalogue::XPToNextSkillLevel(SkillLevel))
	{
		Progress -= FAOEProgressionCatalogue::XPToNextSkillLevel(SkillLevel);
		++SkillLevel;
		// Mastery rewards practice directly: one perk point at 25, 50, 75 and 100.
		Record.PerkPoints += SkillLevel % 25 == 0 ? 1 : 0;
	}
	if (SkillLevel >= FAOEProgressionCatalogue::MaxSkillLevel)
	{
		Progress = 0.f;
	}

	const int32 NewLevel = SkillLevel;
	OnChanged.Broadcast();
	if (NewLevel > OldLevel)
	{
		OnSkillUp.Broadcast(Skill, NewLevel);
		// Practising a skill also moves the character level along.
		AddXP(static_cast<float>(5 * NewLevel));
	}
}

bool UAOEProgressionComponent::SpendAttributePoint(EAOEAttribute Attribute)
{
	if (Record.AttributePoints <= 0 || Attribute >= EAOEAttribute::Count)
	{
		return false;
	}
	--Record.AttributePoints;
	++Record.SpentAttributes.FindOrAdd(Attribute);
	OnChanged.Broadcast();
	return true;
}

bool UAOEProgressionComponent::CanBuyPerk(FName PerkId, FText& OutReason) const
{
	const FAOEProgressionCatalogue& Catalogue = FAOEProgressionCatalogue::Get();
	const FAOEPerkDefinition* Perk = Catalogue.FindPerk(PerkId);
	if (!Perk)
	{
		OutReason = LOCTEXT("Unknown", "This perk does not exist");
		return false;
	}
	if (GetPerkRank(PerkId) >= Perk->MaxRank)
	{
		OutReason = LOCTEXT("Learned", "Fully learned");
		return false;
	}

	for (const EAOESkill Skill : { Perk->Skill, Perk->SecondSkill })
	{
		if (IsValidSkill(Skill) && GetSkillLevel(Skill) < Perk->SkillLevel)
		{
			OutReason = FText::Format(LOCTEXT("SkillNeeded", "Needs {0} level {1}"),
				StaticEnum<EAOESkill>()->GetDisplayNameTextByValue(static_cast<int64>(Skill)), FText::AsNumber(Perk->SkillLevel));
			return false;
		}
	}
	for (const FName& Required : Perk->RequiredPerks)
	{
		if (GetPerkRank(Required) == 0)
		{
			const FAOEPerkDefinition* RequiredPerk = Catalogue.FindPerk(Required);
			OutReason = FText::Format(LOCTEXT("PerkNeeded", "Needs {0}"), RequiredPerk ? RequiredPerk->Name : FText::FromName(Required));
			return false;
		}
	}
	if (Record.PerkPoints <= 0)
	{
		OutReason = LOCTEXT("NoPoints", "No perk points left");
		return false;
	}
	OutReason = FText::GetEmpty();
	return true;
}

bool UAOEProgressionComponent::BuyPerk(FName PerkId)
{
	FText Reason;
	if (!CanBuyPerk(PerkId, Reason))
	{
		return false;
	}
	--Record.PerkPoints;
	++Record.PerkRanks.FindOrAdd(PerkId);
	OnChanged.Broadcast();
	return true;
}

int32 UAOEProgressionComponent::GetPerkRank(FName PerkId) const
{
	return Record.PerkRanks.FindRef(PerkId);
}

int32 UAOEProgressionComponent::GetSkillLevel(EAOESkill Skill) const
{
	return Record.SkillLevels.FindRef(Skill);
}

int32 UAOEProgressionComponent::GetAttribute(EAOEAttribute Attribute) const
{
	const FAOEClassDefinition* Class = FAOEProgressionCatalogue::Get().FindClass(Record.ClassId);
	const int32 Index = static_cast<int32>(Attribute);
	const int32 FromClass = Class && Class->Attributes.IsValidIndex(Index) ? Class->Attributes[Index] : 0;
	return BaseAttribute + FromClass + Record.SpentAttributes.FindRef(Attribute);
}

float UAOEProgressionComponent::GetStat(EAOEStat Stat, EAOESkill ForSkill) const
{
	const FAOEProgressionCatalogue& Catalogue = FAOEProgressionCatalogue::Get();
	const auto AboveBase = [this](EAOEAttribute Attribute) { return static_cast<float>(GetAttribute(Attribute) - BaseAttribute); };

	float Total = 0.f;
	switch (Stat)
	{
	case EAOEStat::MaxHealth: Total = 100.f + 8.f * AboveBase(EAOEAttribute::Vitality); break;
	case EAOEStat::MaxAether: Total = 100.f + 6.f * AboveBase(EAOEAttribute::Intelligence) + 3.f * AboveBase(EAOEAttribute::Willpower); break;
	case EAOEStat::MaxStamina: Total = 100.f + 7.f * AboveBase(EAOEAttribute::Endurance); break;
	case EAOEStat::Armour: Total = AboveBase(EAOEAttribute::Endurance); break;
	case EAOEStat::SprintSpeed: Total = 0.005f * AboveBase(EAOEAttribute::Agility); break;
	case EAOEStat::WeaponDamage: Total = 0.02f * AboveBase(ForSkill == EAOESkill::Bows ? EAOEAttribute::Agility : EAOEAttribute::Strength); break;
	case EAOEStat::SpellDamage: Total = 0.02f * AboveBase(EAOEAttribute::Intelligence); break;
	case EAOEStat::CritChance: Total = 0.05f + 0.004f * AboveBase(EAOEAttribute::Agility); break;
	case EAOEStat::CastSpeed: Total = 0.01f * AboveBase(EAOEAttribute::Willpower); break;
	case EAOEStat::LimbDamage: Total = 0.015f * AboveBase(EAOEAttribute::Strength); break;
	case EAOEStat::Stagger: Total = 0.02f * AboveBase(EAOEAttribute::Strength); break;
	default: break;
	}

	if (const FAOEClassDefinition* Class = Catalogue.FindClass(Record.ClassId))
	{
		Total += SumBonuses(Class->Bonuses, Stat);
	}

	for (const TPair<FName, int32>& Owned : Record.PerkRanks)
	{
		const FAOEPerkDefinition* Perk = Catalogue.FindPerk(Owned.Key);
		if (!Perk)
		{
			continue;
		}
		// Staffs strengthen every school, so their spell bonus always counts.
		const bool bApplies = !IsSkillSpecific(Stat) || Perk->Skill == ForSkill || Perk->SecondSkill == ForSkill
			|| (Stat != EAOEStat::WeaponDamage && StrengthensAllMagic(Perk->Skill, ForSkill));
		if (bApplies)
		{
			Total += SumBonuses(Perk->BonusPerRank, Stat) * static_cast<float>(Owned.Value);
		}
	}
	return Total;
}

void UAOEProgressionComponent::SetRecord(const FAOEProgressionRecord& InRecord)
{
	Record = InRecord;
	Record.Level = FMath::Max(Record.Level, 1);
	OnChanged.Broadcast();
}

#undef LOCTEXT_NAMESPACE

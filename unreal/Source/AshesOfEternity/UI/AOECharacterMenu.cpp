#include "UI/AOECharacterMenu.h"

#include "Combat/Gore/AOEGoreSubsystem.h"
#include "Core/AOEGameSettings.h"
#include "Progression/AOEProgressionCatalogue.h"
#include "Progression/AOEProgressionComponent.h"

#define LOCTEXT_NAMESPACE "AOECharacterMenu"

namespace
{
	FText SkillName(EAOESkill Skill)
	{
		return StaticEnum<EAOESkill>()->GetDisplayNameTextByValue(static_cast<int64>(Skill));
	}

	FText AttributeDetail(EAOEAttribute Attribute)
	{
		switch (Attribute)
		{
		case EAOEAttribute::Strength: return LOCTEXT("Strength", "Sword damage, damage to limbs and stagger.");
		case EAOEAttribute::Agility: return LOCTEXT("Agility", "Bow damage, critical hits and running speed.");
		case EAOEAttribute::Intelligence: return LOCTEXT("Intelligence", "Spell damage and mana.");
		case EAOEAttribute::Vitality: return LOCTEXT("Vitality", "Health.");
		case EAOEAttribute::Endurance: return LOCTEXT("Endurance", "Stamina and armour.");
		case EAOEAttribute::Willpower: return LOCTEXT("Willpower", "Casting speed and mana.");
		default: return FText::GetEmpty();
		}
	}
}

void FAOECharacterMenu::Toggle(const UAOEProgressionComponent& Progression)
{
	bOpen = !bOpen;
	SelectedRow = 0;
	if (bOpen)
	{
		Page = Progression.GetRecord().ClassId.IsNone() ? ClassPage : AttributePage;
	}
}

void FAOECharacterMenu::MovePage(int32 Step)
{
	Page = (Page + Step + PageCount) % PageCount;
	SelectedRow = 0;
}

void FAOECharacterMenu::MoveRow(int32 Step, const UAOEProgressionComponent& Progression)
{
	const int32 Count = BuildRows(Progression).Num();
	SelectedRow = Count > 0 ? (SelectedRow + Step + Count) % Count : 0;
}

bool FAOECharacterMenu::Confirm(UAOEProgressionComponent& Progression)
{
	const TArray<FRow> Rows = BuildRows(Progression);
	if (!Rows.IsValidIndex(SelectedRow))
	{
		return false;
	}
	if (Page == ClassPage)
	{
		return Progression.ChooseClass(Rows[SelectedRow].Id);
	}
	if (Page == AttributePage)
	{
		return Progression.SpendAttributePoint(static_cast<EAOEAttribute>(SelectedRow));
	}
	if (Page == OptionsPage)
	{
		UAOEGameSettings* Settings = UAOEGameSettings::Get();
		if (Settings)
		{
			Settings->SetGoreLevel(static_cast<EAOEGoreLevel>(2 - SelectedRow));
		}
		return Settings != nullptr;
	}
	return Progression.BuyPerk(Rows[SelectedRow].Id);
}

FText FAOECharacterMenu::GetPageTitle(const UAOEProgressionComponent& Progression) const
{
	if (Page == ClassPage)
	{
		return LOCTEXT("ClassTitle", "Who were you?");
	}
	if (Page == AttributePage)
	{
		return FText::Format(LOCTEXT("AttributeTitle", "Attributes: {0} points to spend"), Progression.GetRecord().AttributePoints);
	}
	if (Page == CombinedPage)
	{
		return LOCTEXT("CombinedTitle", "Combined paths: two skills each");
	}
	if (Page == OptionsPage)
	{
		return LOCTEXT("OptionsTitle", "Options: blood and gore");
	}
	const EAOESkill Skill = static_cast<EAOESkill>(Page - FirstSkillPage);
	return FText::Format(LOCTEXT("SkillTitle", "{0}: level {1}"), SkillName(Skill), Progression.GetSkillLevel(Skill));
}

TArray<FAOECharacterMenu::FRow> FAOECharacterMenu::BuildRows(const UAOEProgressionComponent& Progression) const
{
	const FAOEProgressionCatalogue& Catalogue = FAOEProgressionCatalogue::Get();
	const FAOEProgressionRecord& Record = Progression.GetRecord();
	TArray<FRow> Rows;

	if (Page == ClassPage)
	{
		for (const FAOEClassDefinition& Class : Catalogue.GetClasses())
		{
			FRow& Row = Rows.AddDefaulted_GetRef();
			Row.Id = Class.Id;
			Row.Title = FText::FromName(Class.Id);
			Row.Detail = Class.Story;
			Row.Value = Class.MainSkill < EAOESkill::Count
				? FText::Format(LOCTEXT("ClassSkills", "{0} and {1}"), SkillName(Class.MainSkill), SkillName(Class.SecondSkill))
				: LOCTEXT("NoSkills", "No starting skills");
			Row.bOwned = Record.ClassId == Class.Id;
			Row.bAvailable = Record.ClassId.IsNone();
			Row.Status = Row.bOwned ? LOCTEXT("YourClass", "Your class") : (Row.bAvailable ? LOCTEXT("Choose", "Enter to choose") : FText::GetEmpty());
		}
		return Rows;
	}

	if (Page == AttributePage)
	{
		for (int32 Index = 0; Index < static_cast<int32>(EAOEAttribute::Count); ++Index)
		{
			const EAOEAttribute Attribute = static_cast<EAOEAttribute>(Index);
			FRow& Row = Rows.AddDefaulted_GetRef();
			Row.Title = StaticEnum<EAOEAttribute>()->GetDisplayNameTextByValue(Index);
			Row.Value = FText::AsNumber(Progression.GetAttribute(Attribute));
			Row.Detail = AttributeDetail(Attribute);
			Row.bAvailable = Record.AttributePoints > 0;
			Row.Status = Row.bAvailable ? LOCTEXT("Raise", "Enter to raise") : LOCTEXT("NoAttributePoints", "Level up for more points");
		}
		return Rows;
	}

	if (Page == OptionsPage)
	{
		const FText Titles[] = { LOCTEXT("GoreFull", "Full"), LOCTEXT("GoreReduced", "Reduced"), LOCTEXT("GoreOff", "Off") };
		const FText Details[] = {
			LOCTEXT("GoreFullDetail", "Blood, wounds that stay, and limbs that can be cut off or destroyed."),
			LOCTEXT("GoreReducedDetail", "Much less blood, and it fades sooner. Limbs can be cut off but are never destroyed."),
			LOCTEXT("GoreOffDetail", "No blood, wounds or lost limbs. Blows raise dust, so you can still see them land.") };
		for (int32 Index = 0; Index < 3; ++Index)
		{
			FRow& Row = Rows.AddDefaulted_GetRef();
			Row.Title = Titles[Index];
			Row.Detail = Details[Index];
			Row.bOwned = static_cast<int32>(UAOEGoreSubsystem::GetGoreLevel()) == 2 - Index;
			Row.bAvailable = true;
			Row.Status = Row.bOwned ? LOCTEXT("InUse", "In use") : LOCTEXT("Use", "Enter to use");
		}
		return Rows;
	}

	const EAOESkill Skill = static_cast<EAOESkill>(Page - FirstSkillPage);
	for (const FAOEPerkDefinition& Perk : Catalogue.GetPerks())
	{
		const bool bCombined = Perk.SecondSkill != EAOESkill::None;
		if (Page == CombinedPage ? !bCombined : (bCombined || Perk.Skill != Skill))
		{
			continue;
		}

		const int32 Rank = Progression.GetPerkRank(Perk.Id);
		FRow& Row = Rows.AddDefaulted_GetRef();
		Row.Id = Perk.Id;
		Row.Title = Perk.Name;
		Row.Detail = Perk.Description;
		Row.Value = FText::Format(LOCTEXT("Rank", "{0} / {1}"), Rank, Perk.MaxRank);
		Row.bOwned = Rank > 0;
		Row.bAvailable = Progression.CanBuyPerk(Perk.Id, Row.Status);
		if (Row.bAvailable)
		{
			Row.Status = LOCTEXT("Learn", "Enter to learn");
		}
	}
	return Rows;
}

#undef LOCTEXT_NAMESPACE

#include "UI/AOECharacterMenu.h"

#include "Audio/AOEAudioSubsystem.h"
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
		case EAOEAttribute::Intelligence: return LOCTEXT("Intelligence", "Spell damage and Aether.");
		case EAOEAttribute::Vitality: return LOCTEXT("Vitality", "Health.");
		case EAOEAttribute::Endurance: return LOCTEXT("Endurance", "Stamina and armour.");
		case EAOEAttribute::Willpower: return LOCTEXT("Willpower", "Casting speed and Aether.");
		default: return FText::GetEmpty();
		}
	}
}

void FAOECharacterMenu::Toggle(const UAOEProgressionComponent& Progression)
{
	bOpen = !bOpen;
	SelectedRow = 0;
	Leaving = 0;
	if (bOpen)
	{
		Page = Progression.GetRecord().ClassId.IsNone() ? ClassPage : AttributePage;
	}
}

void FAOECharacterMenu::ToggleOptions(const UAOEProgressionComponent& Progression)
{
	Toggle(Progression);
	Page = OptionsPage;
}

void FAOECharacterMenu::MovePage(int32 Step)
{
	Page = (Page + Step + PageCount) % PageCount;
	SelectedRow = 0;
	Leaving = 0;
}

void FAOECharacterMenu::MoveRow(int32 Step, const UAOEProgressionComponent& Progression)
{
	const int32 Count = BuildRows(Progression).Num();
	SelectedRow = Count > 0 ? (SelectedRow + Step + Count) % Count : 0;
	Leaving = 0;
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
		if (Settings && SelectedRow == 3)
		{
			Settings->SetGuidanceShown(!Settings->IsGuidanceShown());
		}
		else if (Settings && SelectedRow == 4)
		{
			Settings->SetFlashReduced(!Settings->IsFlashReduced());
		}
		else if (Settings && SelectedRow == 5)
		{
			Settings->SetCaptionsShown(!Settings->AreCaptionsShown());
		}
		else if (Settings && SelectedRow == 6)
		{
			Settings->SetFillsScreen(!Settings->FillsScreen());
		}
		else if (SelectedRow == 7 || SelectedRow == 8)
		{
			if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(&Progression))
			{
				// A quarter less each time, and from silence back to full.
				const float Now = SelectedRow == 7 ? Audio->GetMusicVolume() : Audio->GetEffectsVolume();
				const float Wanted = Now < 0.05f ? 1.f : FMath::Max(0.f, 0.25f * FMath::CeilToFloat(Now * 4.f - 1.02f));
				SelectedRow == 7 ? Audio->SetMusicVolume(Wanted) : Audio->SetEffectsVolume(Wanted);
			}
		}
		else if (SelectedRow == 9)
		{
			++Leaving;
		}
		else if (Settings)
		{
			Settings->SetGoreLevel(static_cast<EAOEGoreLevel>(2 - SelectedRow));
		}
		return Settings != nullptr;
	}
	if (Page == ControlsPage)
	{
		return false;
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
		return LOCTEXT("OptionsTitle", "Options");
	}
	if (Page == ControlsPage)
	{
		return LOCTEXT("ControlsTitle", "Controls");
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
			if (!Class.bOffered && Record.ClassId != Class.Id)
			{
				continue;
			}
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
		const FText Titles[] = { LOCTEXT("GoreFull", "Blood: full"), LOCTEXT("GoreReduced", "Blood: reduced"), LOCTEXT("GoreOff", "Blood: off") };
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
		const UAOEGameSettings* Settings = UAOEGameSettings::Get();
		const bool bShown = Settings && Settings->IsGuidanceShown();
		FRow& Guidance = Rows.AddDefaulted_GetRef();
		Guidance.Title = bShown ? LOCTEXT("GuidanceOn", "Guidance: on") : LOCTEXT("GuidanceOff", "Guidance: off");
		Guidance.Detail = LOCTEXT("GuidanceDetail", "Short lines for a first-time player. Turned off and on again, they start from the beginning.");
		Guidance.bAvailable = true;
		Guidance.Status = bShown ? LOCTEXT("TurnOff", "Enter to turn off") : LOCTEXT("TurnOn", "Enter to turn on");
		const bool bSoft = Settings && Settings->IsFlashReduced();
		// Rows moves when it grows, so nothing above may be touched after this.
		FRow& Flashes = Rows.AddDefaulted_GetRef();
		Flashes.Title = bSoft ? LOCTEXT("FlashSoft", "Flashes: softened") : LOCTEXT("FlashFull", "Flashes: full");
		Flashes.Detail = LOCTEXT("FlashDetail", "How brightly spells light up everything round them.");
		Flashes.bAvailable = true;
		Flashes.Status = bSoft ? LOCTEXT("FlashToFull", "Enter for full") : LOCTEXT("FlashToSoft", "Enter to soften");
		const bool bWritten = Settings && Settings->AreCaptionsShown();
		FRow& Captions = Rows.AddDefaulted_GetRef();
		Captions.Title = bWritten ? LOCTEXT("CaptionsOn", "Captions: on") : LOCTEXT("CaptionsOff", "Captions: off");
		Captions.Detail = LOCTEXT("CaptionsDetail", "What is said in a film is written under it.");
		Captions.bAvailable = true;
		Captions.Status = bWritten ? LOCTEXT("TurnOff", "Enter to turn off") : LOCTEXT("TurnOn", "Enter to turn on");
		const bool bFills = Settings && Settings->FillsScreen();
		FRow& Screen = Rows.AddDefaulted_GetRef();
		Screen.Title = bFills ? LOCTEXT("ScreenFull", "Picture: the whole screen") : LOCTEXT("ScreenWindow", "Picture: a window");
		Screen.Detail = LOCTEXT("ScreenDetail", "Drawn equally fine either way, and equally fast.");
		Screen.bAvailable = true;
		Screen.Status = bFills ? LOCTEXT("ToWindow", "Enter for a window") : LOCTEXT("ToFull", "Enter for the whole screen");
		const UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(&Progression);
		const auto Loud = [&Rows](const FText& Title, const FText& Detail, float Volume)
		{
			FRow& Row = Rows.AddDefaulted_GetRef();
			Row.Title = Volume < 0.05f ? FText::Format(LOCTEXT("Silent", "{0}: off"), Title) : FText::Format(LOCTEXT("Loudness", "{0}: {1}"), Title, FText::AsPercent(Volume));
			Row.Detail = Detail;
			Row.bAvailable = true;
			Row.Status = Volume < 0.05f ? LOCTEXT("TurnOn", "Enter to turn on") : LOCTEXT("Quieter", "Enter for quieter");
		};
		Loud(LOCTEXT("Music", "Music"), LOCTEXT("MusicDetail", "It makes room by itself when somebody speaks."), Audio ? Audio->GetMusicVolume() : 1.f);
		Loud(LOCTEXT("Sounds", "Sounds and voices"), LOCTEXT("SoundsDetail", "Everything else that can be heard."), Audio ? Audio->GetEffectsVolume() : 1.f);
		FRow& Out = Rows.AddDefaulted_GetRef();
		Out.Title = LOCTEXT("Leave", "Leave the game");
		Out.Detail = LOCTEXT("LeaveDetail", "What has not been saved with F6 is lost.");
		Out.bAvailable = true;
		Out.Status = Leaving > 0 ? LOCTEXT("LeaveSure", "Enter again to leave") : LOCTEXT("LeaveAsk", "Enter to leave");
		return Rows;
	}

	if (Page == ControlsPage)
	{
		// As bound in UAOEInputConfig::CreateDefault.
		const auto Add = [this, &Rows](const FText& Title, const FText& Keys, const FText& Pad, const FText& Detail)
		{
			FRow& Row = Rows.AddDefaulted_GetRef();
			Row.Title = Title;
			Row.Value = bPad ? Pad : Keys;
			Row.Detail = Detail;
			Row.bAvailable = true;
		};
		Add(LOCTEXT("Walk", "Walk"), LOCTEXT("WalkKeys", "W A S D"), LOCTEXT("WalkPad", "Left stick"), LOCTEXT("WalkDetail", "Hold left Alt to go slowly."));
		Add(LOCTEXT("Sprint", "Sprint"), LOCTEXT("SprintKeys", "Left Shift"), LOCTEXT("SprintPad", "Hold left stick in"), LOCTEXT("SprintDetail", "Uses stamina. Running is heard."));
		Add(LOCTEXT("Aim", "Aim"), LOCTEXT("AimKeys", "Mouse"), LOCTEXT("AimPad", "Right stick"), LOCTEXT("AimDetail", "He turns to where you point."));
		Add(LOCTEXT("Attack", "Attack"), LOCTEXT("AttackKeys", "Left mouse button"), LOCTEXT("AttackPad", "Right trigger"), LOCTEXT("AttackDetail", "Ember Bolt is free. Other spells use Aether."));
		Add(LOCTEXT("NextSpell", "Next spell"), LOCTEXT("NextSpellKeys", "Q"), LOCTEXT("NextSpellPad", "Left shoulder"), LOCTEXT("NextSpellDetail", "With the staff. Blows that land, dodges and interruptions earn Aether."));
		Add(LOCTEXT("Charge", "Charged attack"), LOCTEXT("ChargeKeys", "Hold right mouse button"), LOCTEXT("ChargePad", "Hold right shoulder"), LOCTEXT("ChargeDetail", "Let go to release it."));
		Add(LOCTEXT("Dodge", "Dodge"), LOCTEXT("DodgeKeys", "Left Control"), LOCTEXT("DodgePad", "B"), LOCTEXT("DodgeDetail", "Uses stamina."));
		Add(LOCTEXT("Jump", "Jump"), LOCTEXT("JumpKeys", "Space"), LOCTEXT("JumpPad", "A"), FText::GetEmpty());
		Add(LOCTEXT("UseAct", "Use"), LOCTEXT("UseKeys", "E"), LOCTEXT("UsePad", "X"), LOCTEXT("UseDetail", "Whatever is within reach names itself."));
		Add(LOCTEXT("Zoom", "Zoom"), LOCTEXT("ZoomKeys", "Mouse wheel, or Z"), LOCTEXT("ZoomPad", "Press right stick"), FText::GetEmpty());
		Add(LOCTEXT("MenuRow", "Menu"), LOCTEXT("MenuKeys", "K, or Escape for the options"), LOCTEXT("MenuPad", "View"), LOCTEXT("MenuDetail", "The world stands still while it is open."));
		Add(LOCTEXT("Save", "Save and load"), LOCTEXT("SaveKeys", "F6 and F7"), LOCTEXT("SavePad", "Keyboard only"), FText::GetEmpty());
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

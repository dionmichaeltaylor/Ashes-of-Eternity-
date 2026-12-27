#pragma once

#include "CoreMinimal.h"
#include "Progression/AOEProgressionTypes.h"

class UAOEProgressionComponent;

/**
 * What the character screen shows and which row is selected. It knows nothing about drawing,
 * so the placeholder canvas version can be swapped for UMG without touching the logic.
 */
class FAOECharacterMenu
{
public:
	struct FRow
	{
		FText Title;
		FText Value;
		FText Detail;
		FText Status;
		FName Id;
		bool bAvailable = false;
		bool bOwned = false;
	};

	void Toggle(const UAOEProgressionComponent& Progression);
	/** Straight to the player's own choices, where the way out is. */
	void ToggleOptions(const UAOEProgressionComponent& Progression);
	bool IsOpen() const { return bOpen; }

	void MovePage(int32 Step);
	void MoveRow(int32 Step, const UAOEProgressionComponent& Progression);

	/** Picks a class, spends an attribute point, buys a perk or changes an option, depending on the page. */
	bool Confirm(UAOEProgressionComponent& Progression);

	FText GetPageTitle(const UAOEProgressionComponent& Progression) const;
	TArray<FRow> BuildRows(const UAOEProgressionComponent& Progression) const;
	/** Which buttons to name. */
	void SetPad(bool bInPad) { bPad = bInPad; }
	int32 GetSelectedRow() const { return SelectedRow; }
	/** He has said twice that he wants to leave. */
	bool IsLeaving() const { return Leaving > 1; }

private:
	/** Class and attributes, then one page per skill, then combined perks, then the controls, then the player's own choices. */
	static constexpr int32 ClassPage = 0;
	static constexpr int32 AttributePage = 1;
	static constexpr int32 FirstSkillPage = 2;
	static constexpr int32 CombinedPage = FirstSkillPage + static_cast<int32>(EAOESkill::Count);
	static constexpr int32 ControlsPage = CombinedPage + 1;
	static constexpr int32 OptionsPage = ControlsPage + 1;
	static constexpr int32 PageCount = OptionsPage + 1;

	bool bOpen = false;
	bool bPad = false;
	int32 Leaving = 0;
	int32 Page = ClassPage;
	int32 SelectedRow = 0;
};

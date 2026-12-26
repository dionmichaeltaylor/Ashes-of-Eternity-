#pragma once

#include "CoreMinimal.h"
#include "UI/AOECharacterMenu.h"

class AAOECharacter;

/** What the merchant has, and which row is chosen. Like FAOECharacterMenu it knows nothing about drawing. */
class FAOEShop
{
public:
	void Open() { bOpen = true; SelectedRow = 0; }
	void Close() { bOpen = false; }
	bool IsOpen() const { return bOpen; }

	void MoveRow(int32 Step);
	/** Buys what is chosen and puts it on, or puts on what he already owns. */
	bool Confirm(AAOECharacter& Customer);

	TArray<FAOECharacterMenu::FRow> BuildRows(const AAOECharacter& Customer) const;
	int32 GetSelectedRow() const { return SelectedRow; }

private:
	bool bOpen = false;
	int32 SelectedRow = 0;
};

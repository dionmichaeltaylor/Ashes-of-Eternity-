#include "Trade/AOEShop.h"

#include "Characters/AOECharacter.h"
#include "Equipment/AOEWardrobeComponent.h"

#define LOCTEXT_NAMESPACE "AOEShop"

namespace
{
	/** Everything with a price on it, in the order it was written down. */
	TArray<const FAOEWearable*> Stock()
	{
		TArray<const FAOEWearable*> Goods;
		for (const FAOEWearable& Item : UAOEWardrobeComponent::Catalogue())
		{
			if (Item.Price > 0)
			{
				Goods.Add(&Item);
			}
		}
		return Goods;
	}
}

void FAOEShop::MoveRow(int32 Step)
{
	const int32 Count = Stock().Num();
	SelectedRow = Count > 0 ? (SelectedRow + Step + Count) % Count : 0;
}

TArray<FAOECharacterMenu::FRow> FAOEShop::BuildRows(const AAOECharacter& Customer) const
{
	TArray<FAOECharacterMenu::FRow> Rows;
	const UAOEWardrobeComponent* Clothes = Customer.GetWardrobe();
	for (const FAOEWearable* Item : Stock())
	{
		FAOECharacterMenu::FRow& Row = Rows.AddDefaulted_GetRef();
		Row.Id = Item->Id;
		Row.Title = Item->Name;
		Row.Detail = Item->Detail;
		Row.Value = FText::Format(LOCTEXT("Armour", "Armour {0}"), FText::AsNumber(FMath::RoundToInt32(Item->Armour)));
		const bool bOwned = Clothes->Owns(Item->Id);
		Row.bOwned = Clothes->GetWorn(Item->Slot) == Item->Id;
		Row.bAvailable = !Row.bOwned && (bOwned || Customer.GetCoins() >= Item->Price);
		Row.Status = Row.bOwned ? LOCTEXT("Worn", "Worn")
			: (bOwned ? LOCTEXT("PutOn", "Enter to put on")
			: FText::Format(LOCTEXT("Price", "{0} coins"), Item->Price));
	}
	return Rows;
}

bool FAOEShop::Confirm(AAOECharacter& Customer)
{
	const TArray<const FAOEWearable*> Goods = Stock();
	if (!Goods.IsValidIndex(SelectedRow))
	{
		return false;
	}
	const FAOEWearable& Item = *Goods[SelectedRow];
	UAOEWardrobeComponent* Clothes = Customer.GetWardrobe();
	if (Clothes->GetWorn(Item.Slot) == Item.Id)
	{
		return false;
	}
	const bool bOwned = Clothes->Owns(Item.Id);
	if (!bOwned && Customer.GetCoins() < Item.Price)
	{
		return false;
	}
	// Put on first, paid for afterwards: nothing is ever charged for something that cannot be worn.
	if (!Clothes->Wear(Item.Id))
	{
		return false;
	}
	if (!bOwned)
	{
		Customer.AddCoins(-Item.Price);
	}
	return true;
}

#undef LOCTEXT_NAMESPACE

#include "Equipment/AOEWardrobeComponent.h"

#include "Components/SkeletalMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"

#define LOCTEXT_NAMESPACE "AOEWardrobe"

namespace
{
	FAOEWearable Make(const TCHAR* Id, const FText& Name, EAOEWearSlot Slot, const TCHAR* Asset)
	{
		FAOEWearable Made;
		Made.Id = Id;
		Made.Name = Name;
		Made.Slot = Slot;
		Made.Mesh = TSoftObjectPtr<USkeletalMesh>(FSoftObjectPath(FString::Printf(TEXT("/Game/Characters/Vessel/%s.%s"), Asset, Asset)));
		return Made;
	}
}

UAOEWardrobeComponent::UAOEWardrobeComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

const TArray<FAOEWearable>& UAOEWardrobeComponent::Catalogue()
{
	static const TArray<FAOEWearable> All = []()
	{
		TArray<FAOEWearable> List;
		List.Add(Make(TEXT("RagTunic"), LOCTEXT("RagTunic", "Worn Tunic"), EAOEWearSlot::Chest, TEXT("SK_Vessel_Tunic")));
		List.Add(Make(TEXT("RagTrousers"), LOCTEXT("RagTrousers", "Patched Trousers"), EAOEWearSlot::Legs, TEXT("SK_Vessel_Trousers")));
		List.Add(Make(TEXT("RagBoots"), LOCTEXT("RagBoots", "Split Boots"), EAOEWearSlot::Feet, TEXT("SK_Vessel_Boots")));
		List.Add(Make(TEXT("RagWraps"), LOCTEXT("RagWraps", "Linen Wraps"), EAOEWearSlot::Hands, TEXT("SK_Vessel_Wraps")));
		FAOEWearable Hood = Make(TEXT("RagHood"), LOCTEXT("RagHood", "Rough Hood"), EAOEWearSlot::Head, TEXT("SK_Vessel_Hood"));
		Hood.bHidesHair = true;
		List.Add(Hood);

		// What the merchant has. Plain, whole and warm: nothing here is a hero's.
		const auto Sell = [&List](const TCHAR* Id, const FText& Name, const FText& Detail, EAOEWearSlot Slot, const TCHAR* Part, float Armour, int32 Price)
		{
			FAOEWearable Item = Make(Id, Name, Slot, Part);
			Item.Mesh = TSoftObjectPtr<USkeletalMesh>(FSoftObjectPath(FString::Printf(TEXT("/Game/Characters/Traveller/%s.%s"), Part, Part)));
			Item.Detail = Detail;
			Item.Armour = Armour;
			Item.Price = Price;
			Item.bHidesHair = Slot == EAOEWearSlot::Head;
			List.Add(Item);
		};
		Sell(TEXT("RoadHood"), LOCTEXT("RoadHood", "Wool Hood"), LOCTEXT("RoadHoodDetail", "Thick, and dry on the inside."), EAOEWearSlot::Head, TEXT("SK_Traveller_Hood"), 3.f, 14);
		Sell(TEXT("RoadTunic"), LOCTEXT("RoadTunic", "Padded Tunic"), LOCTEXT("RoadTunicDetail", "Two layers of wool, sewn through. No holes yet."), EAOEWearSlot::Chest, TEXT("SK_Traveller_Tunic"), 9.f, 32);
		Sell(TEXT("RoadTrousers"), LOCTEXT("RoadTrousers", "Heavy Trousers"), LOCTEXT("RoadTrousersDetail", "Cut for someone who walks all day."), EAOEWearSlot::Legs, TEXT("SK_Traveller_Trousers"), 5.f, 20);
		Sell(TEXT("RoadBoots"), LOCTEXT("RoadBoots", "Sound Boots"), LOCTEXT("RoadBootsDetail", "Both soles are where they should be."), EAOEWearSlot::Feet, TEXT("SK_Traveller_Boots"), 4.f, 18);
		return List;
	}();
	return All;
}

const FAOEWearable* UAOEWardrobeComponent::Find(FName Id)
{
	return Catalogue().FindByPredicate([Id](const FAOEWearable& Each) { return Each.Id == Id; });
}

TArray<FName> UAOEWardrobeComponent::StartingRags()
{
	return { TEXT("RagTunic"), TEXT("RagTrousers"), TEXT("RagBoots"), TEXT("RagWraps") };
}

void UAOEWardrobeComponent::Initialise(USkeletalMeshComponent* InBody)
{
	Body = InBody;
	Pieces.SetNum(SlotCount);
	if (!Body)
	{
		return;
	}
	auto Follow = [this](const TCHAR* Name)
	{
		USkeletalMeshComponent* Piece = NewObject<USkeletalMeshComponent>(GetOwner(), Name);
		Piece->SetupAttachment(Body);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->LightingChannels = Body->LightingChannels;
		Piece->bUseAttachParentBound = true;
		Piece->RegisterComponent();
		Piece->SetLeaderPoseComponent(Body);
		return Piece;
	};
	for (int32 Index = 0; Index < static_cast<int32>(EAOEWearSlot::MainHand); ++Index)
	{
		Pieces[Index] = Follow(*FString::Printf(TEXT("Worn%d"), Index));
	}
	Hair = Follow(TEXT("Hair"));
	Hair->SetCastShadow(false); // His head casts the same one.
	Hair->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Vessel/SK_Vessel_Hair.SK_Vessel_Hair"), nullptr, LOAD_NoWarn | LOAD_Quiet));

	bool bBare = true;
	for (const FName& Id : Worn)
	{
		bBare &= Id.IsNone();
	}
	if (bBare)
	{
		SetRecord(StartingRags());
	}
	else
	{
		ShowAll();
	}
}

bool UAOEWardrobeComponent::Wear(FName Id)
{
	const FAOEWearable* Item = Find(Id);
	if (!Item)
	{
		UE_LOG(LogAOE, Warning, TEXT("Nothing called %s can be worn."), *Id.ToString());
		return false;
	}
	if (Body && !Item->Mesh.LoadSynchronous())
	{
		// Better to keep what he has on than to undress him.
		UE_LOG(LogAOE, Warning, TEXT("%s has not been imported, so it was not put on."), *Id.ToString());
		return false;
	}
	Worn[static_cast<int32>(Item->Slot)] = Id;
	Owned.AddUnique(Id);
	ShowAll();
	OnChanged.Broadcast(Item->Slot, Id);
	return true;
}

void UAOEWardrobeComponent::TakeOff(EAOEWearSlot Slot)
{
	const int32 Index = static_cast<int32>(Slot);
	if (Index < SlotCount && !Worn[Index].IsNone())
	{
		Worn[Index] = NAME_None;
		ShowAll();
		OnChanged.Broadcast(Slot, NAME_None);
	}
}

FName UAOEWardrobeComponent::GetWorn(EAOEWearSlot Slot) const
{
	return Slot < EAOEWearSlot::Count ? Worn[static_cast<int32>(Slot)] : NAME_None;
}

float UAOEWardrobeComponent::GetArmour() const
{
	float Sum = 0.f;
	for (const FName& Id : Worn)
	{
		const FAOEWearable* Item = Id.IsNone() ? nullptr : Find(Id);
		Sum += Item ? Item->Armour : 0.f;
	}
	return Sum;
}

TArray<FName> UAOEWardrobeComponent::GetRecord() const
{
	TArray<FName> Ids;
	for (const FName& Id : Worn)
	{
		if (!Id.IsNone())
		{
			Ids.Add(Id);
		}
	}
	return Ids;
}

void UAOEWardrobeComponent::SetRecord(const TArray<FName>& Ids)
{
	for (FName& Id : Worn)
	{
		Id = NAME_None;
	}
	for (const FName& Id : Ids)
	{
		if (const FAOEWearable* Item = Find(Id))
		{
			Worn[static_cast<int32>(Item->Slot)] = Id;
			Owned.AddUnique(Id);
		}
	}
	ShowAll();
}

void UAOEWardrobeComponent::ShowAll()
{
	for (int32 Index = 0; Index < SlotCount; ++Index)
	{
		Show(static_cast<EAOEWearSlot>(Index));
	}
	const FAOEWearable* OnHead = Find(GetWorn(EAOEWearSlot::Head));
	if (Hair)
	{
		Hair->SetVisibility(!OnHead || !OnHead->bHidesHair);
	}
}

void UAOEWardrobeComponent::Show(EAOEWearSlot Slot)
{
	const int32 Index = static_cast<int32>(Slot);
	USkeletalMeshComponent* Piece = Pieces.IsValidIndex(Index) ? Pieces[Index].Get() : nullptr;
	if (!Piece)
	{
		return;
	}
	bool bCovered = false;
	for (const FName& Id : Worn)
	{
		const FAOEWearable* Other = Id.IsNone() ? nullptr : Find(Id);
		bCovered |= Other && Other->Slot != Slot && Other->Covers.Contains(Slot);
	}
	const FAOEWearable* Item = Find(Worn[Index]);
	USkeletalMesh* Asset = Item && !bCovered ? Item->Mesh.LoadSynchronous() : nullptr;
	if (Piece->GetSkeletalMeshAsset() != Asset)
	{
		Piece->SetSkeletalMeshAsset(Asset);
		if (Asset)
		{
			Piece->SetLeaderPoseComponent(Body, true);
		}
	}
	Piece->SetVisibility(Asset != nullptr);
}

#undef LOCTEXT_NAMESPACE

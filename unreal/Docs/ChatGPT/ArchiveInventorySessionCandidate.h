#pragma once
// Source candidate for Claude to integrate after reviewing authoritative equipment API.
// Not in active Source; no Unreal compile/runtime claim.
#include "CoreMinimal.h"
#include "Templates/Function.h"
#include "Characters/AOECharacter.h"
#include "Equipment/AOEWardrobeComponent.h"

struct FAOEArchiveInventorySession
{
    struct FRow
    {
        FName Id;
        EAOEWearSlot Slot = EAOEWearSlot::Count;
        FText Name;
        float Armour = 0.f;
        float Delta = 0.f;
        bool bEquipped = false;
    };

    void Open(AAOECharacter& Hero)
    {
        Player = &Hero;
        CancelPreview();
    }
    void Close()
    {
        CancelPreview();
        Player.Reset();
    }
    void CancelPreview()
    {
        Staged = NAME_None;
        Baseline.Reset();
    }
    TArray<FRow> Rows(EAOEWearSlot Filter = EAOEWearSlot::Count) const
    {
        TArray<FRow> Result;
        const AAOECharacter* Hero = Player.Get();
        const UAOEWardrobeComponent* Gear = Hero ? Hero->GetWardrobe() : nullptr;
        if (!Gear) return Result;
        for (const FAOEWearable& Item : UAOEWardrobeComponent::Catalogue())
        {
            if (!Gear->Owns(Item.Id) || Item.Slot >= EAOEWearSlot::MainHand ||
                (Filter != EAOEWearSlot::Count && Item.Slot != Filter)) continue;
            const FName Worn = Gear->GetWorn(Item.Slot);
            const FAOEWearable* Old = UAOEWardrobeComponent::Find(Worn);
            FRow Row;
            Row.Id = Item.Id;
            Row.Slot = Item.Slot;
            Row.Name = Item.Name;
            Row.Armour = Item.Armour;
            Row.Delta = Item.Armour - (Old ? Old->Armour : 0.f);
            Row.bEquipped = Worn == Item.Id;
            Result.Add(MoveTemp(Row));
        }
        return Result;
    }
    bool Stage(FName Id)
    {
        CancelPreview();
        const AAOECharacter* Hero = Player.Get();
        const UAOEWardrobeComponent* Gear = Hero ? Hero->GetWardrobe() : nullptr;
        const FAOEWearable* Item = UAOEWardrobeComponent::Find(Id);
        if (!Gear || !Item || !Gear->Owns(Id) || Item->Slot >= EAOEWearSlot::MainHand) return false;
        Baseline = Gear->GetRecord();
        Staged = Id;
        return true;
    }
    // Presentation-only snapshot; renderer never invokes Wear or SetRecord.
    // Asset readiness and skeleton compatibility are checked by the appearance resolver.
    bool TryPreviewRecord(TArray<FName>& Out) const
    {
        Out.Reset();
        const AAOECharacter* Hero = Player.Get();
        const UAOEWardrobeComponent* Gear = Hero ? Hero->GetWardrobe() : nullptr;
        if (!Gear) return false;
        Out = Gear->GetRecord();
        if (Staged.IsNone()) return true;
        const FAOEWearable* Item = UAOEWardrobeComponent::Find(Staged);
        if (!Item || !Gear->Owns(Staged) || Out != Baseline) return false;
        Out.RemoveAll([Item](FName Id)
        {
            const FAOEWearable* Existing = UAOEWardrobeComponent::Find(Id);
            return Existing && Existing->Slot == Item->Slot;
        });
        Out.Add(Staged);
        return true;
    }
    // Do not wire to legacy Wear() alone. Adapter validates body/mesh,
    // ownership and transaction invariant immediately before committing.
    // Damage never closes this session. Death denies mutation here; lifecycle UI policy pending.
    bool Confirm(TFunctionRef<bool(AAOECharacter&, FName)> CommitOwnedEquip)
    {
        AAOECharacter* Hero = Player.Get();
        if (!Hero || !Hero->IsAlive() || Staged.IsNone() || bCommitting) return false;
        TArray<FName> Candidate;
        if (!TryPreviewRecord(Candidate)) { CancelPreview(); return false; }
        const FName ToEquip = Staged;
        TGuardValue<bool> Guard(bCommitting, true);
        CancelPreview();
        return CommitOwnedEquip(*Hero, ToEquip);
    }
private:
    TWeakObjectPtr<AAOECharacter> Player;
    FName Staged = NAME_None;
    TArray<FName> Baseline;
    bool bCommitting = false;
};

#include "SaveSystem/AOESaveSubsystem.h"

#include "Characters/AOECharacter.h"
#include "Core/AshesOfEternity.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "SaveSystem/AOESaveGame.h"
#include "World/AOESiege.h"
#include "World/AOEWorldStateSubsystem.h"

const FString UAOESaveSubsystem::QuickSaveSlot = TEXT("QuickSave");

namespace
{
	AAOECharacter* FindPlayer(const UGameInstance* GameInstance)
	{
		const APlayerController* Controller = GameInstance->GetFirstLocalPlayerController();
		return Controller ? Cast<AAOECharacter>(Controller->GetPawn()) : nullptr;
	}
}

bool UAOESaveSubsystem::SaveToSlot(const FString& SlotName)
{
	const UGameInstance* GameInstance = GetGameInstance();
	const AAOECharacter* Player = FindPlayer(GameInstance);
	if (!Player)
	{
		UE_LOG(LogAOE, Warning, TEXT("Save to '%s' skipped: there is no player character."), *SlotName);
		return false;
	}

	UAOESaveGame* Save = NewObject<UAOESaveGame>(this);
	Save->Version = UAOESaveGame::CurrentVersion;
	Save->MapName = UGameplayStatics::GetCurrentLevelName(Player);
	Save->SavedAt = FDateTime::UtcNow();
	// A creature that fell in this very moment is dead in the save as well.
	for (TActorIterator<AAOESiege> It(Player->GetWorld()); It; ++It)
	{
		It->Remember();
	}
	Save->Regions = GameInstance->GetSubsystem<UAOEWorldStateSubsystem>()->GetRegions();
	Player->WriteSaveRecord(Save->Player);

	const bool bSaved = UGameplayStatics::SaveGameToSlot(Save, SlotName, 0);
	UE_CLOG(!bSaved, LogAOE, Error, TEXT("Could not write save slot '%s'."), *SlotName);
	return bSaved;
}

bool UAOESaveSubsystem::LoadFromSlot(const FString& SlotName)
{
	if (!UGameplayStatics::DoesSaveGameExist(SlotName, 0))
	{
		UE_LOG(LogAOE, Warning, TEXT("Save slot '%s' does not exist."), *SlotName);
		return false;
	}

	const UAOESaveGame* Save = Cast<UAOESaveGame>(UGameplayStatics::LoadGameFromSlot(SlotName, 0));
	if (!Save || Save->Version < 1 || Save->Version > UAOESaveGame::CurrentVersion)
	{
		UE_LOG(LogAOE, Error, TEXT("Save slot '%s' is unreadable or from a newer version of the game."), *SlotName);
		return false;
	}

	const UGameInstance* GameInstance = GetGameInstance();
	AAOECharacter* Player = FindPlayer(GameInstance);
	if (!Player)
	{
		UE_LOG(LogAOE, Warning, TEXT("Load of '%s' skipped: there is no player character."), *SlotName);
		return false;
	}

	const FString CurrentMap = UGameplayStatics::GetCurrentLevelName(Player);
	if (Save->MapName != CurrentMap)
	{
		UE_LOG(LogAOE, Warning, TEXT("Save '%s' is for map '%s' but '%s' is open."), *SlotName, *Save->MapName, *CurrentMap);
		return false;
	}

	// World first, so the player is never placed among objects in their old state.
	GameInstance->GetSubsystem<UAOEWorldStateSubsystem>()->ReplaceAll(Save->Regions);
	Player->ApplySaveRecord(Save->Player);
	return true;
}

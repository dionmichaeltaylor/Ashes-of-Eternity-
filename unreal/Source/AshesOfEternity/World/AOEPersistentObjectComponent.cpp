#include "World/AOEPersistentObjectComponent.h"

#include "Core/AshesOfEternity.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "World/AOEWorldStateSubsystem.h"

void UAOEPersistentObjectComponent::OnRegister()
{
	Super::OnRegister();
#if WITH_EDITOR
	const UWorld* World = GetWorld();
	if (!PersistentId.IsValid() && World && World->WorldType == EWorldType::Editor && !IsTemplate())
	{
		PersistentId = FGuid::NewGuid();
	}
#endif
}

void UAOEPersistentObjectComponent::PostDuplicate(bool bDuplicateForPIE)
{
	Super::PostDuplicate(bDuplicateForPIE);
	// Play In Editor duplicates the whole level; those copies are the same objects.
	if (!bDuplicateForPIE && PersistentId.IsValid())
	{
		PersistentId = FGuid::NewGuid();
	}
}

#if WITH_EDITOR
void UAOEPersistentObjectComponent::PostEditImport()
{
	Super::PostEditImport();
	// Copy-paste and alt-drag arrive here. Two objects sharing an ID would share their fate.
	PersistentId = FGuid::NewGuid();
}
#endif

void UAOEPersistentObjectComponent::SetIdentity(FName InRegionId, const FGuid& InId)
{
	ensureMsgf(!HasBegunPlay(), TEXT("SetIdentity must be called before BeginPlay."));
	RegionId = InRegionId;
	PersistentId = InId;
}

void UAOEPersistentObjectComponent::BeginPlay()
{
	Super::BeginPlay();

	if (!PersistentId.IsValid())
	{
		UE_LOG(LogAOE, Error, TEXT("%s has no persistent ID, so its changes will not be saved."), *GetNameSafe(GetOwner()));
	}
	if (UAOEWorldStateSubsystem* WorldState = UGameInstance::GetSubsystem<UAOEWorldStateSubsystem>(GetWorld()->GetGameInstance()))
	{
		ReplacedHandle = WorldState->OnReplaced.AddUObject(this, &UAOEPersistentObjectComponent::RefreshFromWorldState);
	}
	RefreshFromWorldState();
}

void UAOEPersistentObjectComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UAOEWorldStateSubsystem* WorldState = UGameInstance::GetSubsystem<UAOEWorldStateSubsystem>(GetWorld()->GetGameInstance()))
	{
		WorldState->OnReplaced.Remove(ReplacedHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void UAOEPersistentObjectComponent::RefreshFromWorldState()
{
	const UAOEWorldStateSubsystem* WorldState = UGameInstance::GetSubsystem<UAOEWorldStateSubsystem>(GetWorld()->GetGameInstance());
	if (!WorldState || !WorldState->FindRecord(RegionId, PersistentId, Current))
	{
		Current = OriginalState;
	}
	OnStateApplied.Broadcast(Current);
}

void UAOEPersistentObjectComponent::CommitRecord(const FAOEObjectRecord& NewRecord)
{
	Current = NewRecord;
	if (UAOEWorldStateSubsystem* WorldState = UGameInstance::GetSubsystem<UAOEWorldStateSubsystem>(GetWorld()->GetGameInstance()))
	{
		WorldState->SetRecord(RegionId, PersistentId, Current);
	}
	OnStateApplied.Broadcast(Current);
}

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "World/AOEWorldStateTypes.h"
#include "AOEPersistentObjectComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAOEObjectStateApplied, const FAOEObjectRecord&, Record);

/** Add this to any actor whose changes must survive saving, streaming and reloading. */
UCLASS(ClassGroup = (AOE), meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOEPersistentObjectComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Fires on load, on streaming in, and on every change. The owner updates its looks here. */
	UPROPERTY(BlueprintAssignable, Category = "World State")
	FAOEObjectStateApplied OnStateApplied;

	UFUNCTION(BlueprintPure, Category = "World State")
	const FAOEObjectRecord& GetRecord() const { return Current; }

	/** Records a change and applies it straight away. */
	UFUNCTION(BlueprintCallable, Category = "World State")
	void CommitRecord(const FAOEObjectRecord& NewRecord);

	/** For actors spawned by code. Call before BeginPlay, with an ID that never changes. */
	void SetIdentity(FName InRegionId, const FGuid& InId);

	virtual void OnRegister() override;
	virtual void PostDuplicate(bool bDuplicateForPIE) override;
#if WITH_EDITOR
	virtual void PostEditImport() override;
#endif

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Assigned automatically when placed in a level. Copies receive a new one. */
	UPROPERTY(VisibleAnywhere, Category = "World State")
	FGuid PersistentId;

	UPROPERTY(EditAnywhere, Category = "World State")
	FName RegionId = TEXT("ForsakenValley");

	/** How the object starts, before the player changes anything. */
	UPROPERTY(EditAnywhere, Category = "World State")
	FAOEObjectRecord OriginalState;

private:
	void RefreshFromWorldState();

	FAOEObjectRecord Current;
	FDelegateHandle ReplacedHandle;
};

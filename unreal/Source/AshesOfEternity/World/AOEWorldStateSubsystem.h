#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "World/AOEWorldStateTypes.h"
#include "AOEWorldStateSubsystem.generated.h"

DECLARE_MULTICAST_DELEGATE(FAOEWorldStateReplaced);
DECLARE_MULTICAST_DELEGATE_TwoParams(FAOEMilestoneReached, FName /*RegionId*/, FName /*Milestone*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FAOERegionCorruptionChanged, FName /*RegionId*/, float /*Corruption*/);

/**
 * The world's memory. It holds data only and never touches actors, so it works the same whether
 * a region is streamed in or not. Objects read their own record when they load.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEWorldStateSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/** Returns false when the object has never changed. */
	UFUNCTION(BlueprintCallable, Category = "World State")
	bool FindRecord(FName RegionId, const FGuid& ObjectId, FAOEObjectRecord& OutRecord) const;

	UFUNCTION(BlueprintCallable, Category = "World State")
	void SetRecord(FName RegionId, const FGuid& ObjectId, const FAOEObjectRecord& Record);

	UFUNCTION(BlueprintPure, Category = "World State")
	float GetRegionCorruption(FName RegionId) const;

	UFUNCTION(BlueprintCallable, Category = "World State")
	void SetRegionCorruption(FName RegionId, float Corruption);

	UFUNCTION(BlueprintPure, Category = "World State")
	bool HasMilestone(FName RegionId, FName Milestone) const;

	/** Once reached it stays reached. Tells everyone the first time only. */
	UFUNCTION(BlueprintCallable, Category = "World State")
	void SetMilestone(FName RegionId, FName Milestone);

	const TMap<FName, FAOERegionState>& GetRegions() const { return Regions; }

	/** Used by the save system after loading. Live objects are told to re-read their state. */
	void ReplaceAll(const TMap<FName, FAOERegionState>& NewRegions);

	FAOEWorldStateReplaced OnReplaced;
	FAOEMilestoneReached OnMilestone;
	FAOERegionCorruptionChanged OnRegionCorruptionChanged;

private:
	UPROPERTY()
	TMap<FName, FAOERegionState> Regions;
};

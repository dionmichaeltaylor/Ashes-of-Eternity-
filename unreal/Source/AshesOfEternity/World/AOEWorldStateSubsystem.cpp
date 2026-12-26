#include "World/AOEWorldStateSubsystem.h"

#include "Core/AshesOfEternity.h"

bool UAOEWorldStateSubsystem::FindRecord(FName RegionId, const FGuid& ObjectId, FAOEObjectRecord& OutRecord) const
{
	const FAOERegionState* Region = Regions.Find(RegionId);
	const FAOEObjectRecord* Record = Region ? Region->Objects.Find(ObjectId) : nullptr;
	if (Record)
	{
		OutRecord = *Record;
	}
	return Record != nullptr;
}

void UAOEWorldStateSubsystem::SetRecord(FName RegionId, const FGuid& ObjectId, const FAOEObjectRecord& Record)
{
	if (!ObjectId.IsValid() || RegionId.IsNone())
	{
		UE_LOG(LogAOE, Error, TEXT("World state rejected a record with no object ID or region. It would be lost on load."));
		return;
	}
	Regions.FindOrAdd(RegionId).Objects.Add(ObjectId, Record);
}

float UAOEWorldStateSubsystem::GetRegionCorruption(FName RegionId) const
{
	const FAOERegionState* Region = Regions.Find(RegionId);
	return Region ? Region->Corruption : 0.f;
}

void UAOEWorldStateSubsystem::SetRegionCorruption(FName RegionId, float Corruption)
{
	if (RegionId.IsNone())
	{
		return;
	}
	const float Clamped = FMath::Clamp(Corruption, 0.f, 1.f);
	Regions.FindOrAdd(RegionId).Corruption = Clamped;
	OnRegionCorruptionChanged.Broadcast(RegionId, Clamped);
}

bool UAOEWorldStateSubsystem::HasMilestone(FName RegionId, FName Milestone) const
{
	const FAOERegionState* Region = Regions.Find(RegionId);
	return Region && Region->Milestones.Contains(Milestone);
}

void UAOEWorldStateSubsystem::SetMilestone(FName RegionId, FName Milestone)
{
	if (RegionId.IsNone() || Milestone.IsNone() || HasMilestone(RegionId, Milestone))
	{
		return;
	}
	Regions.FindOrAdd(RegionId).Milestones.Add(Milestone);
	UE_LOG(LogAOE, Display, TEXT("%s: %s"), *RegionId.ToString(), *Milestone.ToString());
	OnMilestone.Broadcast(RegionId, Milestone);
}

void UAOEWorldStateSubsystem::ReplaceAll(const TMap<FName, FAOERegionState>& NewRegions)
{
	Regions = NewRegions;
	OnReplaced.Broadcast();
}

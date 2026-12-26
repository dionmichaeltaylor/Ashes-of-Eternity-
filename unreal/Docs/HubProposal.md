# Greyhaven as a lasting home: findings and proposal

For Packet 016. Written 25 December 2026. The first step of it was written on the 26th: see `Opening.md`. The rest is still a proposal.

## What is in the project now

| Looked for | Found |
|---|---|
| World state | `UAOEWorldStateSubsystem`: regions by name, each with object records and a corruption value. Data only, no actors |
| Flags | `FAOEObjectRecord::QuestFlags`, a list of names per object. Nothing writes to it yet |
| Saving | `UAOESaveGame` version 3 stores the player and all regions. One map only: a save from another map is refused |
| Quests, objectives, encounters | **None.** No class, no event for "this fight is over" |
| Travel between maps | **None** |
| Residents | `AAOEResident`: smith, merchant, villager. Written, not built |
| Trade | **None.** No money, items or prices |

## Proposal

1. **Owner of the state.** `UAOEWorldStateSubsystem`. Add `TMap<FName, int32> Milestones` to `FAOERegionState`. Greyhaven is freed when region `Greyhaven` has milestone `Liberated`. One number, one place, no second progression system.
2. **What sets it.** A new actor, `AAOEEncounter`, placed in the map with a list of its enemies. When the last of them is dead it sets one milestone, named in the editor. It checks the milestone first, so it can fire only once, and an encounter already won does not come back after loading. This class can be used for every later fight.
3. **How people and services ask.** `HasMilestone(Region, Name)` and one event, `OnMilestone`. A resident gets an optional milestone it waits for. Until then it stays indoors or away. The merchant and smith ask the same question before they offer their services.
4. **Saving.** Regions are saved already, so this needs only save version 4. Older saves load with no milestones.
5. **Later changes.** A data asset, `UAOEHubStage`: for each milestone, which residents come, which props appear and which sounds change. Adding a stage later means adding a row, not code. The names of later stages stay empty until the story is approved.
6. **What the player sees.** Before: shutters closed, smithy cold, stall covered, nobody outside, wind only. After: smoke, hammering, light in the stall, people in the lane. The change comes as he walks on, without a cutscene and without touching the camera.

## What is missing

- **Which fight frees the village.** The owner's choice. Until then it can be built and tested with a test fight, but not shipped.
- **Travel between maps.** Needed for "leave and come back". Saves must then remember more than one map.
- **Trade**, for the merchant's service. See `REVIEW.md`, Blocked.

## Order of work

Milestones and saving first, then the encounter, then residents and the look of the village before and after, then travel.

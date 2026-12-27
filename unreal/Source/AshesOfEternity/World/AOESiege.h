#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Residents/AOEResident.h"
#include "AOESiege.generated.h"

class AAOEAmbience;
class AAOEEnemy;
class AAOEResident;
class AAOEPlayerController;
class APointLight;

/** What one of the attackers is about when he is found. */
UENUM(BlueprintType)
enum class EAOESiegeManner : uint8
{
	/** Stands, looks about, wanders a little. */
	Watching,
	/** At a door, with his back to the lane, breaking it in. */
	Breaking,
	/** Among the dead, and not dead. */
	Fallen
};

/** One of the attackers, and where it is found. */
USTRUCT(BlueprintType)
struct FAOESiegePost
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	FVector Place = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege", meta = (Units = "deg"))
	float Yaw = 180.f;

	/** Those of one group fall for good together: a saved game never brings back a group that was cleared. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	int32 Group = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	EAOESiegeManner Manner = EAOESiegeManner::Watching;
};

/** A part of the village that is taken back by itself, in whatever order he likes, and stays free. The first of them is the road in. */
USTRUCT(BlueprintType)
struct FAOESiegeFront
{
	GENERATED_BODY()

	/** Road, Square, Smithy or Stall. The words on the screen go by it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	FName Name;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	int32 Group = 0;

	/** Its middle. Its fires go out and its lamps come on this far round it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	FVector Heart = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege", meta = (Units = "cm"))
	float Reach = 420.f;

	/** What is being broken in, by those who are breaking. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	FVector Door = FVector::ZeroVector;

	/** He gets up here if he falls later on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	FVector Wake = FVector::ZeroVector;

	/** Somebody is behind the door, and runs for the tavern when it is safe. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	bool bSomebody = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	EAOEResidentRole Who = EAOEResidentRole::Villager;

	/** The way he runs, from the door to the tavern. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	TArray<FVector> Run;
};

/**
 * Greyhaven under attack, and how it is taken back (Docs/SiegeMission.md). First the road in. Then three places in trouble, in any order: the square, the
 * smith's door, the merchant's corner. Each stays free once it is freed, and whoever hid there runs for the tavern. Then what is left of the attackers comes for the
 * tavern's door from three sides, in waves. Then their leader. When he is dead the village is free. That is only the beginning of its recovery: it stays
 * run down, but people come out and the stall opens.
 */
UCLASS()
class ASHESOFETERNITY_API AAOESiege : public AActor
{
	GENERATED_BODY()

public:
	AAOESiege();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaTime) override;

	/** Writes down who has fallen so far. Called when somebody falls, and once more by whoever is about to save. */
	void Remember();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	TArray<FAOESiegePost> Posts;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	TArray<FAOESiegeFront> Fronts;

	/** The tavern's door, and the ground before it where one stands to break it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	FVector Tavern = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	FVector Threshold = FVector::ZeroVector;

	/** Where the waves come from: west along the road, east along it, and out of the side lane. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	TArray<FVector> Gates;

	/** The leader walks in from here, to where the fight is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	FVector LeaderFrom = FVector::ZeroVector;

	/** What is burning. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Siege")
	TArray<FVector> Fires;

	/** What there is to do, in a few words. Empty when there is nothing. */
	FText GetObjective() const;
	AAOEEnemy* GetLeader() const { return Leader.Get(); }
	bool IsOver() const { return Step == EStep::Quiet; }
	/** How much of the tavern's door is left, 0 to 1. Below nought while nobody is after it. */
	float GetDoorShare() const { return Step == EStep::Hold ? DoorLeft : -1.f; }
	/** Where somebody who knows nothing would go next. For the test player. */
	FVector GetNextPlace(const FVector& From) const;

private:
	enum class EStep : uint8 { Waiting, Attackers, Gathering, Hold, Broken, Lull, Leader, Won, Quiet };

	/** Sets the village out as the saved world says it should be. */
	void Refresh();
	void Clear();
	void Light();
	/** Everywhere, or only this far round a place. */
	void PutOut(const FVector* Round = nullptr, float Reach = 0.f);
	AAOEEnemy* Place(const FVector& At, float Yaw, bool bLeader);
	int32 CountLeft() const;
	int32 CountLeft(int32 Group) const;
	bool IsFree(const FAOESiegeFront& Front) const;
	/** Its fires die, its lamps come on, and whoever hid there runs. */
	void Free(const FAOESiegeFront& Front, bool bJustNow);
	void SendWave();
	void SendOne();
	void BreakDoor();
	void Say(const FText& What, float Seconds) const;
	FName GroupName(int32 Group) const { return FName(*FString::Printf(TEXT("Group%d"), Group)); }
	FName PostName(int32 Post) const { return FName(*FString::Printf(TEXT("Post%d"), Post)); }
	AAOEPlayerController* GetPlayer() const;

	struct FAttacker
	{
		TWeakObjectPtr<AAOEEnemy> Who;
		int32 Group = 0;
		int32 Post = 0;
		bool bCounted = false;
	};
	TArray<FAttacker> Attackers;
	TWeakObjectPtr<AAOEEnemy> Leader;
	/** The two that come when he calls. */
	TArray<TWeakObjectPtr<AAOEEnemy>> Called;
	TArray<TWeakObjectPtr<AAOEAmbience>> Burning;
	TArray<TWeakObjectPtr<APointLight>> Glows;
	FDelegateHandle Replaced;
	EStep Step = EStep::Waiting;
	float StepTime = 0.f;
	int32 Left = 0;
	bool bCalled = false;
	bool bTurned = false;
	float Life = 0.f;
	TSet<int32> Freed;
	int32 LastFreed = INDEX_NONE;
	float KeepWait = 0.f;
	int32 Wave = 0;
	/** Gates that the rest of this wave will come through, in order. */
	TArray<int32> Coming;
	float NextComes = 0.f;
	int32 Sent = 0;
	float SinceWave = 0.f;
	float DoorLeft = 1.f;
};

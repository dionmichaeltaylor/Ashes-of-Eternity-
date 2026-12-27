#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOESiege.generated.h"

class AAOEAmbience;
class AAOEEnemy;
class AAOEPlayerController;
class APointLight;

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
};

/**
 * Greyhaven under attack. The attackers stand along the lane; when the last of them is dead their leader comes, and when he is
 * dead the village is freed. That is only the beginning of its recovery: it stays run down, but people come out and the stall opens.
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

private:
	enum class EStep : uint8 { Waiting, Attackers, Lull, Leader, Won, Quiet };

	/** Sets the village out as the saved world says it should be. */
	void Refresh();
	void Clear();
	void Light();
	void PutOut();
	AAOEEnemy* Place(const FVector& At, float Yaw, bool bLeader);
	int32 CountLeft() const;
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
	/** Bounded retry for missing unresolved attackers; a failed spawn is not a kill. */
	float RetryPostsIn = 0.f;
	int32 Left = 0;
	bool bCalled = false;
	bool bTurned = false;
	float Life = 0.f;
};

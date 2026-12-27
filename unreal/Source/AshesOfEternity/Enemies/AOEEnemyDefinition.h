#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AOEEnemyDefinition.generated.h"

class UAOEGoreProfile;
class USkeletalMesh;

/** One way of hurting the player. */
USTRUCT(BlueprintType)
struct FAOEEnemyAttack
{
	GENERATED_BODY()

	/** Name of the recorded movement. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	FName Motion = TEXT("AttackClaw");

	/** Where in the recording the blow lands, in seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (Units = "s"))
	float MotionHit = 0.6f;

	/** The warning: how long it takes to raise the blow. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0.15", Units = "s"))
	float WindUp = 0.55f;

	/** How long it is open to a counter afterwards. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "s"))
	float Recovery = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "50", Units = "cm"))
	float Range = 165.f;

	/** Half angle in front of it that is struck. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "5", ClampMax = "180", Units = "deg"))
	float Arc = 55.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float Damage = 9.f;

	/** How long the blow can still land. Nothing means the one instant the warning ends. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "s"))
	float Active = 0.f;

	/** Not begun from closer than this. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "cm"))
	float MinRange = 0.f;

	/** How far its hands reach from wherever it has got to. Nothing means a little past Range. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "cm"))
	float Reach = 0.f;

	/** The way it goes is settled when the warning begins. Step aside and it misses. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	bool bCommits = false;

	/** Scrapes the ash along the way it is about to come. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	bool bScrapes = false;

	/** Pitch of the breath it draws first. Nothing leaves it to chance whether there is a sound at all. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float WarningPitch = 0.f;

	/** Speed of the step taken into the blow. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "cm/s"))
	float Lunge = 320.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	bool bHeavy = false;
};

/** Everything that makes one kind of enemy different from another. A new enemy is a new one of these. */
UCLASS(BlueprintType)
class ASHESOFETERNITY_API UAOEEnemyDefinition : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** The first enemy: a villager who is no longer in charge of his own body. */
	static UAOEEnemyDefinition* CreateHusk(UObject* Outer);
	/** Not an enemy of the finished game: the knight's own body in plain ash, to fight against until creatures are approved. */
	/** The Ashen Hollow: slow to notice, heavy, committed. Numbers from Docs/ChatGPT/AshenHollow_FightSheet.md on the design branch. */
	static UAOEEnemyDefinition* CreateAshenHollow(UObject* Outer);
	/** Who leads the attack on Greyhaven. How he fights is written; his own body is still to be designed and approved, and until then he wears a Hollow's. */
	static UAOEEnemyDefinition* CreateLeader(UObject* Outer);
	static UAOEEnemyDefinition* CreateShade(UObject* Outer, bool bLarge);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TSoftObjectPtr<USkeletalMesh> Mesh;

	/** Folder and prefix of its movements. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FString MotionFolder;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FString MotionPrefix;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (Units = "cm"))
	float WalkStrideMetres = 0.44f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	float RunStrideMetres = 2.21f;

	/** The body as it was modelled is 1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	float BodyScale = 1.f;

	/** How far it raises its head towards whoever it is after, in radians. For those that stoop, or their eyes are never seen from above. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	float HeadLift = 0.f;

	/** Always drawn whole. The camera is never far away, and the lighter copies the engine makes of him turn his horns into splinters. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body")
	bool bWhole = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TObjectPtr<UAOEGoreProfile> Gore;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "1"))
	float Health = 60.f;

	/** Damage in one blow that knocks it off balance. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0"))
	float Poise = 12.f;

	/** 1 is thrown about normally. A heavy enemy takes less. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0"))
	float PushTaken = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (Units = "cm/s"))
	float WanderSpeed = 60.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (Units = "cm/s"))
	float ChaseSpeed = 330.f;

	/** The last few steps, and the walk to look at a noise. Nothing means it always comes at ChaseSpeed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (Units = "cm/s"))
	float ApproachSpeed = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (Units = "deg/s"))
	float TurnSpeed = 260.f;

	/** Goes round you with its face to you. Otherwise it holds its ground until it is its turn. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement")
	bool bCircles = true;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses", meta = (Units = "cm"))
	float SightRange = 1300.f;

	/** Half angle it can see in. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses", meta = (Units = "deg"))
	float SightAngle = 65.f;

	/** Notices anything this close, even behind it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses", meta = (Units = "cm"))
	float HearingRange = 450.f;

	/** Others this close wake with it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses", meta = (Units = "cm"))
	float AlertRange = 800.f;

	/** Gives up beyond this distance. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses", meta = (Units = "cm"))
	float LoseRange = 2600.f;

	/** Hears only noise (running, dodging, casting), and not through walls. Otherwise it simply notices whatever is near. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses")
	bool bNeedsNoise = false;

	/** Between seeing someone and coming for them: the head turns first. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses", meta = (ClampMin = "0", Units = "s"))
	float NoticeSeconds = 0.f;

	/** Out of sight for this long and it goes to look where it saw you last. Nothing means it always knows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses", meta = (ClampMin = "0", Units = "s"))
	float SearchSeconds = 0.f;

	/** Stands and looks about when it gets there. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Senses", meta = (ClampMin = "0", Units = "s"))
	float InvestigatePause = 1.2f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	TArray<FAOEEnemyAttack> Attacks;

	/** How many of any kind may be striking when this one begins. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "1"))
	int32 AttackersAtOnce = 2;

	/** Rest between blows, on top of the recovery: least and most. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	FVector2f Rest = FVector2f(0.3f, 1.1f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0", Units = "s"))
	float StaggerSeconds = 0.62f;

	/** How long the body lies there before it sinks away. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0", Units = "s"))
	float CorpseSeconds = 11.6f;

	/** Speed the recorded fall is played at. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0.1"))
	float FallRate = 1.05f;

	/** The camera always makes room for a boss, from further away. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera")
	bool bBoss = false;

	/** Space the camera keeps round it: its reach, more or less. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera", meta = (ClampMin = "0", Units = "cm"))
	float FramingMargin = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	float Experience = 14.f;

	/** Coins found on it: least and most. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	FIntPoint Coins = FIntPoint(2, 5);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound")
	TArray<FName> Voices;
};

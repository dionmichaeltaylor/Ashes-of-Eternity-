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

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	TArray<FAOEEnemyAttack> Attacks;

	/** The camera always makes room for a boss, from further away. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera")
	bool bBoss = false;

	/** Space the camera keeps round it: its reach, more or less. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera", meta = (ClampMin = "0", Units = "cm"))
	float FramingMargin = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat")
	float Experience = 14.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound")
	TArray<FName> Voices;
};

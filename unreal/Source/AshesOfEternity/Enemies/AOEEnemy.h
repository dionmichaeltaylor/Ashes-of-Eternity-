#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemInterface.h"
#include "Combat/AOEDamageable.h"
#include "Combat/Gore/AOEGoreProfile.h"
#include "GameFramework/Character.h"
#include "AOEEnemy.generated.h"

class UAOEAnimInstance;
class UAOEAttributeSet;
class UAOEDismembermentComponent;
class UAOEEnemyDefinition;

UENUM(BlueprintType)
enum class EAOEEnemyState : uint8
{
	/** Has not noticed anyone. Stands, looks about, wanders a little. */
	Idle,
	/** Has just seen someone. The head comes round first. */
	Notice,
	/** Going to look at where it last saw or heard someone. */
	Investigate,
	/** Coming for the player, or circling while others take their turn. */
	Chase,
	/** Raising a blow. This is the warning. */
	WindUp,
	/** The blow itself, and being open after it. */
	Strike,
	/** Knocked off balance. */
	Stagger,
	Dead
};

/**
 * The foundation every enemy stands on: it notices, approaches, waits its turn, attacks with a
 * warning, takes hits, loses its balance and dies. What it looks like and how it fights is all in its
 * definition, so a new enemy needs no new code until it does something none of these can.
 */
UCLASS()
class ASHESOFETERNITY_API AAOEEnemy : public ACharacter, public IAbilitySystemInterface, public IAOEDamageable
{
	GENERATED_BODY()

public:
	AAOEEnemy();

	virtual void Tick(float DeltaTime) override;
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	virtual void ReceiveHit(const FAOEHit& Hit) override;
	virtual bool IsAlive() const override { return State != EAOEEnemyState::Dead; }
	virtual FVector GetAimPoint() const override;

	/** Notices the player at once, and tells the others nearby. */
	UFUNCTION(BlueprintCallable, Category = "Enemy")
	void Alert(APawn* Who);

	UFUNCTION(BlueprintPure, Category = "Enemy")
	EAOEEnemyState GetState() const { return State; }

	UFUNCTION(BlueprintPure, Category = "Enemy")
	float GetHealthShare() const;

	/** Awake and after someone. The camera frames these. */
	/**
	 * Gives it something to break: it goes to Stand, turns to At and strikes it again and again, until somebody is noticed. OnBlow is called each time a blow lands there.
	 */
	/** Notices: from how near he lets himself be drawn off, in cm. Below nought he looks about as always. A blow always turns him. */
	void SetTask(const FVector& Stand, const FVector& At, TFunction<void()> OnBlow, float Notices = -1.f);
	/** Leaves whoever he is fighting and goes to do it. */
	void LeaveFor(const FVector& Stand, const FVector& At, TFunction<void()> OnBlow);
	bool HasTask() const { return bTask; }
	void DropTask();
	/** It lies like one of the dead, with no light in its eyes, until somebody comes close or strikes it. Then it gets up. */
	void PlayDead(float Notices);
	bool IsLying() const { return bLying; }

	bool IsFighting() const { return State != EAOEEnemyState::Idle && State != EAOEEnemyState::Investigate && State != EAOEEnemyState::Dead; }

	/** Something loud happened here. Whoever is close enough, and has no wall in between, goes to look. */
	static void MakeNoise(const UObject* WorldContext, const FVector& Where, AActor* Maker);

	/** Seconds since it was last hurt. The health bar uses this. */
	float GetTimeSinceHurt() const { return SinceHurt; }
	const UAOEEnemyDefinition* GetDefinition() const { return Definition; }

	/** Empty makes a Husk. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy")
	TObjectPtr<UAOEEnemyDefinition> Definition;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Enemy")
	TObjectPtr<UAbilitySystemComponent> AbilitySystem;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Enemy")
	TObjectPtr<UAOEDismembermentComponent> Dismemberment;

	UPROPERTY()
	TObjectPtr<UAOEAttributeSet> Attributes;

private:
	void Enter(EAOEEnemyState NewState);
	void TickIdle(float DeltaTime);
	void TickNotice(float DeltaTime);
	void TickInvestigate(float DeltaTime);
	void Hear(const FVector& Where);
	void TickChase(float DeltaTime);
	void TickWindUp(float DeltaTime);
	void TickStrike(float DeltaTime);
	void TickBurning(float DeltaTime);
	void TickBleeding(float DeltaTime);

	bool CanSee(const APawn* Who) const;
	/** Only a few may strike at once. The rest go round, looking for an opening. */
	bool IsMyTurn() const;
	void ChooseAttack(float Distance);
	void Throw(float Since);
	void Land();
	/** True once it has struck the player, or can no longer. */
	bool TryStrike();
	/** Nothing solid between it and there, for something its width. */
	bool IsLaneClear(const FVector& To) const;
	void Voice(float Loud, float Pitch) const;
	/** Dry ash pushed up from the ground. */
	void Scuff(const FVector& Where, const FVector& Way, int32 Count) const;
	void Watch(const FVector& Point);
	void TurnTowards(const FVector& Point, float DegreesPerSecond, float DeltaTime);
	void Walk(const FVector& Direction, float Speed);
	void Die(const FAOEHit& Hit, bool bContactBloodAlreadyShown = false);
	void TickDead(float DeltaTime);
	/** Time stops for the one that is struck, for a few hundredths of a second. It is what gives a blow weight. */
	void Hold(float Seconds);
	/** Opens a wound on the skin itself, which stays there. */
	void OpenWound(const FVector& Point, FName Bone, float Force);
	UAOEAnimInstance* GetAnimation() const;

	UFUNCTION()
	void HandleLimbLost(FName Limb, EAOELimbFate Fate, bool bFatal);

	UPROPERTY(Transient)
	TWeakObjectPtr<APawn> Target;

	FVector Home = FVector::ZeroVector;
	FVector WanderPoint = FVector::ZeroVector;
	/** Where it last saw or heard someone. */
	FVector LastKnown = FVector::ZeroVector;
	FVector LastLocation = FVector::ZeroVector;
	EAOEEnemyState State = EAOEEnemyState::Idle;
	int32 AttackIndex = INDEX_NONE;
	float StateTime = 0.f;
	float Cooldown = 0.f;
	float Unseen = 0.f;
	float SightTick = 0.f;
	float Arrived = 0.f;
	bool bSees = false;
	bool bClosing = false;
	bool bStruck = false;
	float Boredom = 0.f;
	float Burning = 0.f;
	float BurnTick = 0.f;
	float FlameTick = 0.f;
	float Bleeding = 0.f;
	float BleedTick = 0.f;
	float SinceHurt = 100.f;
	/** Cannot be knocked off balance again until this runs out, so nothing can be held still for ever. */
	float Steady = 0.f;
	float Stuck = 0.f;
	float GoRound = 0.f;
	/** The way round what stands between it and whom it is after, corner by corner. Empty while it can go straight. */
	TArray<FVector> Detour;
	float DetourAge = 10.f;
	float LaneTick = 0.f;
	float Blocked = 0.f;
	float Side = 1.f;
	float FlashLeft = 0.f;
	bool bLanded = false;
	bool bPooled = false;
	double HeldUntil = 0.0;
	/** Which way it turns as it falls. */
	float FallYaw = 0.f;
	int32 NextWound = 0;

	void TickTask(float DeltaTime);
	void TickLying(float DeltaTime);
	bool bTask = false;
	float TaskNotices = -1.f;
	FVector TaskStand = FVector::ZeroVector;
	FVector TaskAt = FVector::ZeroVector;
	TFunction<void()> TaskBlow;
	float TaskWait = 0.5f;
	/** Until the blow that is on its way lands. Below nought when none is. */
	float TaskLands = -1.f;
	bool bLying = false;
	bool bRising = false;
	float LyingNotices = 300.f;
	/** From the moment it noticed to the moment it moves. */
	float RiseIn = -1.f;

	UPROPERTY(Transient)
	TArray<TObjectPtr<class UMaterialInstanceDynamic>> Skin;

	/** A plain dark post, shown only while the definition has no finished body. */
	UPROPERTY(Transient)
	TObjectPtr<class UStaticMeshComponent> StandIn;
};

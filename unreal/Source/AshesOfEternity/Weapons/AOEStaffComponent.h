#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FX/AOESpellVFX.h"
#include "Weapons/AOEStaffMoves.h"
#include "Weapons/AOEWeaponKind.h"
#include "AOEStaffComponent.generated.h"

class UAOEAnimInstance;
class UAOESpellDefinition;
class UAOEVoidCoreComponent;
class UPointLightComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/** Asks the owner where a spell should go. Returns a point in the world. */
DECLARE_DELEGATE_RetVal(FVector, FAOEAimSignature);
/** Tries to spend Aether. A negative cost gives it back. Returns false when there is not enough. */
DECLARE_DELEGATE_RetVal_OneParam(bool, FAOESpendAetherSignature, float);

/**
 * What he fights with: where it is, whose hands are on it, and what comes of it. Written for the staff; the sword and the
 * bow are held, moved and paid for in the same way, and differ in what happens when the movement lands.
 *
 * It moves along a written path, the hands are placed on it, and the body turns with it. Fire is
 * drawn in along the way and leaves at the exact moment the movement lands.
 */
UCLASS(ClassGroup = (AOE), meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOEStaffComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAOEStaffComponent();

	void Initialise(USkeletalMeshComponent* InBody, UAOEVoidCoreComponent* InVoid);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Puts a weapon in his hands, or takes it away. */
	void SetWeapon(EAOEWeaponKind InKind);
	EAOEWeaponKind GetWeapon() const { return Kind; }

	/** Hold to keep attacking. */
	void SetAttacking(bool bInAttacking) { bAttacking = bInAttacking; }
	void BeginCharge();
	void ReleaseCharge();
	/** Drops whatever was being cast, as when he is knocked down or dodges. */
	void Interrupt();

	bool IsCasting() const { return Move != nullptr; }
	bool IsCharging() const { return bCharging; }
	float GetCharge() const { return Charge; }
	/** True while he should face where he is aiming. */
	bool WantsToFace() const { return FaceTime > 0.f; }

	FVector GetTip() const;
	UAOESpellDefinition* GetSpell() const { return Spell; }
	/** One of those he knows, by its Id. False if he does not know it, or has no staff in his hands. */
	bool SelectSpell(FName Id);
	/** The next one he knows. False when there is no other. */
	bool NextSpell();
	/** Puts a spell nobody has learnt on the staff, to look at it. For filming only: it is not saved, and choosing another takes it away. */
	void Study(UAOESpellDefinition* Unlearnt);

	/** For lighting it together with the body. */
	UStaticMeshComponent* GetStaffMesh() const { return Staff; }

	FAOEAimSignature OnAim;
	FAOESpendAetherSignature OnSpendAether;
	/** Multiplies every spell's damage. The owner fills it in from level and perks. */
	float Power = 1.f;
	float BurstBonus = 0.f;

protected:
	virtual void OnUnregister() override;

	/** What the next attack will be. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Staff")
	TObjectPtr<UAOESpellDefinition> Spell;

	/** Everything he can cast with a staff. Empty is filled in with what every bearer of a staff can do. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Staff")
	TArray<TObjectPtr<UAOESpellDefinition>> Known;

private:
	void LearnFirst();
	void StartMove(FName Name, float InPace);
	void Release();
	void CastSpell(const FVector& Tip, const FVector& Direction);
	/** Everyone in front of him, within reach of the blade. */
	void Cut();
	void Shoot(const FVector& Aim);
	void UpdateSteel(float DeltaTime);
	void UpdateBow(float DeltaTime);
	FName GetChargeMove() const;
	void UpdateStaff(float DeltaTime);
	void UpdateFire(float DeltaTime);

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Body;

	UPROPERTY(Transient)
	TObjectPtr<UAOEVoidCoreComponent> Void;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Staff;

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> Glow;

	/** The bow's string, in two halves that meet at the arrow, and the arrow on it. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Strings[2];

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Nocked;

	EAOEWeaponKind Kind = EAOEWeaponKind::Staff;
	/** Which way the edge of the sword looks. It leads in every cut. */
	FVector Edge = FVector::YAxisVector;
	FVector EdgeFrom = FVector::ZeroVector;
	/** How firmly his right hand is on the string. */
	float StringHand = 0.f;
	/** The string goes on trembling a moment after it is let go. */
	float Thrum = 0.f;

	/** The staff's own weight, and the hips under a blow. */
	FVector Sway = FVector::ZeroVector;
	FVector SwaySpeed = FVector::ZeroVector;
	FVector LastVelocity = FVector::ZeroVector;
	double LastTurn = 0.0;
	double LastCarried = 0.0;
	float HipTurn = 0.f;
	float HipDrive = 0.f;
	float Trail = 0.f;

	const FAOEStaffMove* Move = nullptr;
	FAOEStaffKey Now;
	FAOEStaffKey From;
	/** Where it is held, before his chest carries it. */
	FAOEStaffKey Plain;
	FVector LastTip = FVector::ZeroVector;
	/** Which way the blade pointed a moment ago, for the air it leaves behind. */
	struct FSwept
	{
		FVector Blade;
		float Age;
	};
	TArray<FSwept, TInlineAllocator<16>> Swept;
	float Slash = 0.f;
	float MoveTime = 0.f;
	float Pace = 1.f;
	float Blend = 1.f;
	float Wait = 0.f;
	float FaceTime = 0.f;
	float Charge = 0.f;
	/** Charge carried by the spell about to leave. */
	float Loaded = 0.f;
	float Life = 0.f;
	FAOESpellTrace Trace;
	/** Moved on before each blow, so the first one is the first in the list. */
	int32 Combo = -1;
	bool bAttacking = false;
	bool bCharging = false;
	bool bReleased = true;
};

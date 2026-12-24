#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemInterface.h"
#include "Combat/AOEDamageable.h"
#include "Engine/TimerHandle.h"
#include "GameFramework/Character.h"
#include "Progression/AOEProgressionTypes.h"
#include "AOECharacter.generated.h"

class UAOEAttributeSet;
class UAOEInteractionComponent;
class UAOEPerspectiveComponent;
class UAOEProgressionComponent;
class UAOEStaffComponent;
class UAOEVoidCoreComponent;
class UCameraComponent;
class UPointLightComponent;
class USpringArmComponent;
class UStaticMeshComponent;
struct FAOEPlayerRecord;
struct FGameplayAttribute;
struct FInputActionValue;

/**
 * The Void Knight. It connects components: camera, interaction, attributes, staff and Void Core each
 * live in their own class. What is left here is what only a player's body does: answer the controls,
 * dodge, be hurt, die and get up again.
 */
UCLASS()
class ASHESOFETERNITY_API AAOECharacter : public ACharacter, public IAbilitySystemInterface, public IAOEDamageable
{
	GENERATED_BODY()

public:
	AAOECharacter();

	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void Tick(float DeltaTime) override;

	virtual void ReceiveHit(const FAOEHit& Hit) override;
	virtual bool IsAlive() const override { return !bDead; }
	virtual FVector GetAimPoint() const override;

	/** 1 straight after a blow, falling to 0. The screen edge uses it. */
	float GetHurt() const { return Hurt; }
	const UAOEAttributeSet* GetAttributes() const { return Attributes; }
	const UAOEStaffComponent* GetStaff() const { return Staff; }

	UAOEInteractionComponent* GetInteraction() const { return Interaction; }
	UAOEProgressionComponent* GetProgression() const { return Progression; }

	/** Save system hooks. The character decides what about itself is worth saving. */
	void WriteSaveRecord(FAOEPlayerRecord& OutRecord) const;
	void ApplySaveRecord(const FAOEPlayerRecord& Record);

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<UAOEPerspectiveComponent> Perspective;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Interaction")
	TObjectPtr<UAOEInteractionComponent> Interaction;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Abilities")
	TObjectPtr<UAbilitySystemComponent> AbilitySystem;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Progression")
	TObjectPtr<UAOEProgressionComponent> Progression;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	TObjectPtr<UAOEStaffComponent> Staff;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	TObjectPtr<UAOEVoidCoreComponent> VoidCore;

	UPROPERTY()
	TObjectPtr<UAOEAttributeSet> Attributes;

	/** From the camera's side, on him and his staff only, so he reads against dark ground without lighting it. */
	UPROPERTY(VisibleAnywhere, Category = "Camera")
	TObjectPtr<UPointLightComponent> HeroLight;

	/** Stand-in body, shown until a skeletal mesh is assigned. */
	UPROPERTY(VisibleAnywhere, Category = "Placeholder")
	TObjectPtr<UStaticMeshComponent> PlaceholderBody;

	/** Marks which way the character faces. */
	UPROPERTY(VisibleAnywhere, Category = "Placeholder")
	TObjectPtr<UStaticMeshComponent> PlaceholderVisor;

	UPROPERTY(EditDefaultsOnly, Category = "Movement", meta = (Units = "cm/s"))
	float WalkSpeed = 220.f;

	UPROPERTY(EditDefaultsOnly, Category = "Movement", meta = (Units = "cm/s"))
	float RunSpeed = 500.f;

	UPROPERTY(EditDefaultsOnly, Category = "Movement", meta = (Units = "cm/s"))
	float SprintSpeed = 780.f;

	/** Share of his speed left while a spell is in his hands. */
	UPROPERTY(EditDefaultsOnly, Category = "Combat", meta = (ClampMin = "0", ClampMax = "1"))
	float CastingSpeed = 0.55f;

	UPROPERTY(EditDefaultsOnly, Category = "Combat", meta = (Units = "cm/s"))
	float DodgeSpeed = 1050.f;

	UPROPERTY(EditDefaultsOnly, Category = "Combat", meta = (Units = "s"))
	float DodgeSeconds = 0.30f;

	UPROPERTY(EditDefaultsOnly, Category = "Combat")
	float DodgeStamina = 22.f;

	UPROPERTY(EditDefaultsOnly, Category = "Combat")
	float ManaPerSecond = 5.f;

	UPROPERTY(EditDefaultsOnly, Category = "Combat")
	float StaminaPerSecond = 24.f;

	UPROPERTY(EditDefaultsOnly, Category = "Combat")
	float SprintStaminaPerSecond = 13.f;

	UPROPERTY(EditDefaultsOnly, Category = "Combat", meta = (Units = "s"))
	float RespawnSeconds = 4.5f;

	/** Degrees of turn per mouse unit. */
	UPROPERTY(EditDefaultsOnly, Category = "Input")
	float MouseSensitivity = 1.f;

	/** Degrees per second at full stick deflection. */
	UPROPERTY(EditDefaultsOnly, Category = "Input")
	float StickLookRate = 160.f;

private:
	void OnMove(const FInputActionValue& Value);
	void OnLook(const FInputActionValue& Value);
	void OnLookStick(const FInputActionValue& Value);
	void OnSprint(const FInputActionValue& Value);
	void OnWalk(const FInputActionValue& Value);
	void OnInteract();
	void OnAttack(const FInputActionValue& Value);
	void OnCharge(const FInputActionValue& Value);
	void OnDodge();
	void OnJump();
	void OnFootstep(int32 Foot, const FVector& Location);
	/** False on the title screen, and when he is dead. */
	bool CanAct() const;

	FVector FindAim() const;
	bool SpendMana(float Cost);
	void ChangeAttribute(const FGameplayAttribute& Attribute, float By);
	void FaceAim(float DeltaTime);
	void Die();
	void Respawn();
	void LoadBody();
	void OnTogglePerspective();
	void OnZoom(const FInputActionValue& Value);
	bool IsIsometric() const;
	/** Aim for the isometric view: the cursor, or the right stick on a pad. */
	FVector FindAimFromAbove() const;
	void UpdateMoveSpeed();

	/** Pushes level, class and perk totals into health, mana, stamina and speed. */
	UFUNCTION()
	void ApplyProgression();

	UFUNCTION()
	void OnLevelUp(int32 NewLevel);

	UFUNCTION()
	void OnSkillUp(EAOESkill Skill, int32 NewSkillLevel);

	bool bWantsSprint = false;
	bool bWantsWalk = false;
	bool bDead = false;
	/** He has run himself out and has to get his breath back first. */
	bool bWinded = false;
	bool bFacingAim = false;
	bool bCursorAim = false;
	/** True while a pad was the last thing to aim with. */
	bool bPadAim = false;
	FVector2D StickAim = FVector2D::ZeroVector;
	float Hurt = 0.f;
	float DodgeLeft = 0.f;
	float DodgeWait = 0.f;
	float SafeLeft = 0.f;
	float StaminaPause = 0.f;
	FVector DodgeDirection = FVector::ForwardVector;
	FTransform Start;
	FTimerHandle RespawnTimer;
};

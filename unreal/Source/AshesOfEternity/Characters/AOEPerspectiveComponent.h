#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AOEPerspectiveComponent.generated.h"

class UCameraComponent;
class UMaterialParameterCollection;
class UPrimitiveComponent;
class USpringArmComponent;

UENUM(BlueprintType)
enum class EAOEPerspective : uint8
{
	FirstPerson,
	ThirdPerson,
	/** High and to one side, always from the same direction. New values go at the end: saves store the number. */
	Isometric
};

/**
 * Blends one camera between first person, third person and the high isometric view.
 *
 * One camera on a spring arm, rather than two cameras: aiming, interaction and future lock-on
 * all read a single viewpoint, and the switch cannot pop between two transforms. It also
 * absorbs the sudden height change when the capsule climbs a step, so stairs feel like a slope.
 */
UCLASS(ClassGroup = (AOE), meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOEPerspectiveComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAOEPerspectiveComponent();

	void Initialise(USpringArmComponent* InBoom, UCameraComponent* InCamera);

	/** Registers body parts to hide from their owner while the camera is inside the head. */
	void AddBodyPart(UPrimitiveComponent* Part);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintCallable, Category = "Camera")
	void SetPerspective(EAOEPerspective NewPerspective, bool bInstant = false);

	UFUNCTION(BlueprintCallable, Category = "Camera")
	void TogglePerspective();

	UFUNCTION(BlueprintPure, Category = "Camera")
	EAOEPerspective GetPerspective() const { return Perspective; }

	/** The direction "up" on the stick or W means, in degrees. */
	float GetMoveYaw() const;

	/** One notch closer (positive) or further away. Only the isometric view zooms. */
	void Zoom(float Notches);

protected:
	virtual void BeginPlay() override;

	UPROPERTY(EditAnywhere, Category = "Camera")
	EAOEPerspective Perspective = EAOEPerspective::ThirdPerson;

	UPROPERTY(EditAnywhere, Category = "Camera", meta = (ClampMin = "0", Units = "s"))
	float BlendTime = 0.25f;

	/** How quickly the camera catches up after a step. Higher is snappier. 0 turns smoothing off. */
	UPROPERTY(EditAnywhere, Category = "Camera", meta = (ClampMin = "0"))
	float StepSmoothingSpeed = 14.f;

	/** Heights are relative to the capsule centre. */
	UPROPERTY(EditAnywhere, Category = "Camera|First Person", meta = (Units = "cm"))
	float EyeHeight = 68.f;

	UPROPERTY(EditAnywhere, Category = "Camera|First Person", meta = (ClampMin = "60", ClampMax = "120"))
	float FirstPersonFOV = 95.f;

	UPROPERTY(EditAnywhere, Category = "Camera|Third Person", meta = (Units = "cm"))
	float PivotHeight = 60.f;

	UPROPERTY(EditAnywhere, Category = "Camera|Third Person", meta = (ClampMin = "50", Units = "cm"))
	float ThirdPersonDistance = 340.f;

	/** Over-the-shoulder offset. Keeps the crosshair clear of the character. */
	UPROPERTY(EditAnywhere, Category = "Camera|Third Person")
	FVector ThirdPersonOffset = FVector(0.f, 55.f, 20.f);

	UPROPERTY(EditAnywhere, Category = "Camera|Third Person", meta = (ClampMin = "60", ClampMax = "120"))
	float ThirdPersonFOV = 85.f;

	/** Compass direction the isometric camera looks in. Fixed, so the village is learned like a map. */
	UPROPERTY(EditAnywhere, Category = "Camera|Isometric", meta = (Units = "deg"))
	float IsometricYaw = 42.f;

	UPROPERTY(EditAnywhere, Category = "Camera|Isometric", meta = (ClampMin = "-85", ClampMax = "-30", Units = "deg"))
	float IsometricPitch = -50.f;

	/** Long lens from far off: close to a true isometric drawing, but distant things still shrink a little. */
	UPROPERTY(EditAnywhere, Category = "Camera|Isometric", meta = (ClampMin = "20", ClampMax = "80"))
	float IsometricFOV = 40.f;

	UPROPERTY(EditAnywhere, Category = "Camera|Isometric", meta = (Units = "cm"))
	float IsometricDistance = 1900.f;

	UPROPERTY(EditAnywhere, Category = "Camera|Isometric", meta = (Units = "cm"))
	FVector2D IsometricZoomRange = FVector2D(1200.0, 2500.0);

	UPROPERTY(EditAnywhere, Category = "Camera|Isometric", meta = (ClampMin = "0", Units = "s"))
	float IsometricBlendTime = 0.7f;

	/** Seen from above, the same weight reads as delay. He starts, stops and turns faster in this view. */
	UPROPERTY(EditAnywhere, Category = "Camera|Isometric", meta = (ClampMin = "1"))
	float IsometricQuickness = 2.f;

private:
	void UpdateStepSmoothing(float DeltaTime);
	void ApplyBlend();
	void ApplyRotationMode() const;
	/** Tells the scenery where he is, so walls between him and the camera can open up. */
	void ShareCutaway();

	UPROPERTY(Transient)
	TObjectPtr<USpringArmComponent> Boom;

	UPROPERTY(Transient)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UPrimitiveComponent>> BodyParts;

	/** 0 is fully first person, 1 is fully third person. */
	float BlendAlpha = 1.f;

	/** 0 is one of the close views, 1 is fully isometric. */
	float IsoAlpha = 0.f;

	float WantedDistance = 0.f;
	float UsualAcceleration = 0.f;
	float UsualBraking = 0.f;
	float UsualTurn = 0.f;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> ViewParameters;

	/** Camera height still to be made up after a step, in cm. */
	float StepOffset = 0.f;

	FVector LastOwnerLocation = FVector::ZeroVector;
};

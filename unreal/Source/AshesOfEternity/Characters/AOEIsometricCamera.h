#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraComponent.h"
#include "AOEIsometricCamera.generated.h"

class AAOEEnemy;
class UMaterialParameterCollection;

/**
 * The game's one camera: high, three-quarter, always looking the same way.
 *
 * There is no other view and nothing that turns it, by design (owner's decision, 24 December 2026).
 * It places itself in the world instead of hanging from the player, so his turning, dodging and
 * climbing cannot shake it. What it may do is follow, come closer, pull back and lean towards a fight.
 *
 * The order each frame: follow him, lead a little the way he runs, make room for whoever is fighting,
 * never let him leave the middle of the picture, then open whatever stands in front of him.
 */
UCLASS(ClassGroup = (AOE))
class ASHESOFETERNITY_API UAOEIsometricCamera : public UCameraComponent
{
	GENERATED_BODY()

public:
	UAOEIsometricCamera();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** The way "up the screen" points on the ground. Movement and stick aim both use it. */
	float GetGroundYaw() const { return Yaw; }

	/** The player's own zoom: one notch closer (positive) or further away. */
	void Zoom(float Notches);
	/** For a pad: near, middle, far, and round again. */
	void CycleZoom();
	float GetZoom() const { return WantedDistance; }
	void SetZoom(float Distance);

	/** For review pictures only: nearer than a player can ever come. The angle stays what it is. */
	void AllowNear(float InDistance) { ZoomRange.X = InDistance; }

	/** Goes straight to him, for loading, respawning and doors. */
	void Snap();

	/** How far it has pulled back for a fight, in cm. */
	float GetEncounterRoom() const { return Room; }
	/** 1 while something in front of him is held open. */
	float GetOpening() const { return Opening; }

protected:
	virtual void BeginPlay() override;

	UPROPERTY(EditDefaultsOnly, Category = "Isometric|View", meta = (Units = "deg"))
	float Yaw = 42.f;

	UPROPERTY(EditDefaultsOnly, Category = "Isometric|View", meta = (ClampMin = "-70", ClampMax = "-40", Units = "deg"))
	float Pitch = -50.f;

	/** A long lens from far off: nearly parallel lines, as in a drawn isometric map. */
	UPROPERTY(EditDefaultsOnly, Category = "Isometric|View", meta = (ClampMin = "20", ClampMax = "60"))
	float Lens = 40.f;

	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Zoom", meta = (Units = "cm"))
	float StartDistance = 1850.f;

	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Zoom", meta = (Units = "cm"))
	FVector2D ZoomRange = FVector2D(1300.0, 2300.0);

	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Follow", meta = (ClampMin = "0", Units = "s"))
	float FollowSeconds = 0.16f;

	/** Slower up and down, so stairs and jumps do not bounce the picture. */
	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Follow", meta = (ClampMin = "0", Units = "s"))
	float RiseSeconds = 0.38f;

	/** Shows more of what he is running towards. */
	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Follow", meta = (Units = "cm"))
	float LeadDistance = 130.f;

	/** Share of the way from the middle of the picture to its edge that he may drift. */
	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Follow", meta = (ClampMin = "0.1", ClampMax = "0.7"))
	float MostDrift = 0.38f;

	/** Enemies this close count towards the framing. */
	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Encounters", meta = (Units = "cm"))
	float EncounterRadius = 1700.f;

	/** The furthest it will pull back beyond the player's own zoom. */
	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Encounters", meta = (Units = "cm"))
	float MostRoom = 950.f;

	/** Holds the wider picture this long after the last enemy, so it does not pump in and out. */
	UPROPERTY(EditDefaultsOnly, Category = "Isometric|Encounters", meta = (Units = "s"))
	float CalmSeconds = 2.5f;

private:
	void ReadEncounter();
	void OpenTheWay(float DeltaTime);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> ViewParameters;

	/** The point on the ground, more or less, that the picture is centred on. */
	FVector Focus = FVector::ZeroVector;
	FVector FocusRate = FVector::ZeroVector;
	FVector Lead = FVector::ZeroVector;
	FVector Lean = FVector::ZeroVector;
	FVector WantedLean = FVector::ZeroVector;
	float WantedDistance = 0.f;
	float Distance = 0.f;
	float Room = 0.f;
	float WantedRoom = 0.f;
	float Calm = 0.f;
	float ReadWait = 0.f;
	float Opening = 0.f;
};

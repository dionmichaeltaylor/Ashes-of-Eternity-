#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AOECorruptionComponent.generated.h"

class UAOECorruptionProfile;
class UMeshComponent;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EAOECorruptionSource : uint8
{
	/** Wildlife: mutates with the land it lives on, and recovers if the region is cleansed. */
	Region,
	/** Malachar's thralls: scarred and mutated by his direct influence, wherever they are. */
	Malachar
};

/**
 * Turns an ordinary creature into a corrupted one.
 *
 * Three layers, all driven by one 0-1 value: the material (rot, scars, veins), morph targets
 * (warped anatomy) and attached growths (spurs, tumours). One healthy mesh covers every stage.
 *
 * Changes always ease in: flesh warps and growths push out over TransitionTime, never pop.
 */
UCLASS(ClassGroup = (AOE), meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOECorruptionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAOECorruptionComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Custom primitive data slots read by corruption-aware materials. */
	static constexpr int32 CorruptionDataIndex = 0;
	static constexpr int32 SeedDataIndex = 1;

	/** For creatures built in code. Call before BeginPlay. */
	void Configure(UAOECorruptionProfile* InProfile, EAOECorruptionSource InSource, FName InRegionId, float InCorruption, int32 InSeed);

	/** Region-driven creatures ignore this and follow their region instead. */
	UFUNCTION(BlueprintCallable, Category = "Corruption")
	void SetCorruption(float NewCorruption);

	UFUNCTION(BlueprintPure, Category = "Corruption")
	float GetCorruption() const { return Corruption; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Corruption")
	TObjectPtr<UAOECorruptionProfile> Profile;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Corruption")
	EAOECorruptionSource Source = EAOECorruptionSource::Region;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Corruption", meta = (EditCondition = "Source == EAOECorruptionSource::Region"))
	FName RegionId = TEXT("ForsakenValley");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Corruption", meta = (ClampMin = "0", ClampMax = "1"))
	float Corruption = 0.f;

	/** Seconds for one stage of mutation to grow in or heal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Corruption", meta = (ClampMin = "0", Units = "s"))
	float TransitionTime = 2.f;

	/** Decides which growths this individual has. 0 derives one from the actor's name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Corruption")
	int32 Seed = 0;

private:
	void SnapToRegion();
	void OnRegionChanged(FName ChangedRegion, float NewCorruption);
	void Apply(bool bInstant);

	/** Moves every blend towards its target. Returns true once nothing is left to move. */
	bool AdvanceBlends(float MaxStep);
	void UpdateLook();
	void UpdateMorphs();
	void UpdateGrowths();

	UPROPERTY(Transient)
	TObjectPtr<UMeshComponent> BodyMesh;

	/** Keyed by stage and growth index, so a growth survives while corruption rises. */
	UPROPERTY(Transient)
	TMap<int32, TObjectPtr<UStaticMeshComponent>> ActiveGrowths;

	/** One 0-1 blend per profile stage. */
	TArray<float> StageAlphas;

	/** The value on screen, easing towards Corruption. */
	float DisplayedCorruption = 0.f;

	FDelegateHandle RegionHandle;
	FDelegateHandle ReplacedHandle;
};

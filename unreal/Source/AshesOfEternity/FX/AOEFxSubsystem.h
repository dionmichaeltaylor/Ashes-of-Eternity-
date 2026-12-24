#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOEFxSubsystem.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;

UENUM(BlueprintType)
enum class EAOEFxKind : uint8
{
	/** Rolling fire from a film strip of a real explosion. */
	Flame,
	/** A hot point that stretches along its flight. */
	Ember,
	Smoke,
	Count UMETA(Hidden)
};

/** One puff of particles. */
USTRUCT(BlueprintType)
struct FAOEFxBurst
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	EAOEFxKind Kind = EAOEFxKind::Ember;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	int32 Count = 8;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	FVector Direction = FVector::UpVector;

	/** Half angle. 180 is every direction. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float ConeDegrees = 180.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Speed = 300.f;

	/** How quickly the air stops it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Drag = 1.5f;

	/** Upwards is positive. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Rise = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float SizeStart = 20.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float SizeEnd = 40.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Life = 0.6f;

	/** Starts anywhere within this distance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Radius = 5.f;

	/** Turning air. Embers curl instead of flying straight. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	float Swirl = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "FX")
	FLinearColor Colour = FLinearColor(1.f, 0.55f, 0.2f);
};

/**
 * All flame, embers and smoke in the world, in three draw calls and with a fixed ceiling.
 *
 * This stands in for Niagara until there are Niagara systems to use: those are editor assets and
 * cannot be written as text. Callers only say what they want, so swapping the inside of this class
 * will not touch the spells.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEFxSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAOEFxSubsystem* Get(const UObject* WorldContext);

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

	UFUNCTION(BlueprintCallable, Category = "FX")
	void Burst(const FVector& Location, const FAOEFxBurst& Burst);

	/** Light that jumps up and dies away. Four at once; the weakest gives way. */
	UFUNCTION(BlueprintCallable, Category = "FX")
	void Flash(const FVector& Location, FLinearColor Colour, float Candelas, float Radius, float Seconds);

private:
	struct FParticle
	{
		FVector Location;
		FVector Velocity;
		FLinearColor Colour;
		float Age = 0.f;
		float Life = 1.f;
		float SizeStart = 1.f;
		float SizeEnd = 1.f;
		float Drag = 0.f;
		float Rise = 0.f;
		float Swirl = 0.f;
		float Seed = 0.f;
		float Roll = 0.f;
	};

	struct FFlash
	{
		float Age = 1.f;
		float Seconds = 1.f;
		float Candelas = 0.f;
	};

	bool EnsureStage();
	void Draw(int32 Kind, const FVector& Eye, const FVector& EyeUp);

	UPROPERTY(Transient)
	TObjectPtr<AActor> Stage;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Sheets;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UPointLightComponent>> Lights;

	TArray<FParticle> Particles[static_cast<int32>(EAOEFxKind::Count)];
	TArray<FFlash> Flashes;
	TArray<FTransform> Transforms;
	FRandomStream Random = FRandomStream(7151);
	double Clock = 0.0;
};

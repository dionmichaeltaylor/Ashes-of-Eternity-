#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOEWeatherSubsystem.generated.h"

class ADirectionalLight;
class AExponentialHeightFog;
class ASkyLight;
class UMaterialInstanceDynamic;
class UMaterialParameterCollection;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EAOEWeather : uint8
{
	/** Dry, a low sky. The lane as it was built. */
	Overcast,
	LightRain,
	HeavyRain,
	/** Dry, with gusts that come down the lane. */
	Gusts,
	/** Mist lies low between the houses. */
	GroundFog,
	/** The rain has passed: everything drips and dries. */
	Clearing,
	Count UMETA(Hidden)
};

/** What the air is doing now. Everything that answers to weather reads this, and only this. */
USTRUCT(BlueprintType)
struct ASHESOFETERNITY_API FAOEWeatherState
{
	GENERATED_BODY()

	/** 0 dry, 1 pouring. */
	UPROPERTY(BlueprintReadOnly, Category = "Weather")
	float Rain = 0.f;

	/** How much light the cloud takes. */
	UPROPERTY(BlueprintReadOnly, Category = "Weather")
	float Cloud = 0.f;

	/** 1 is as the lane was lit. */
	UPROPERTY(BlueprintReadOnly, Category = "Weather")
	float Fog = 1.f;

	/** 1 is a breeze. */
	UPROPERTY(BlueprintReadOnly, Category = "Weather")
	float Wind = 1.f;

	/** How strongly the wind comes and goes. */
	UPROPERTY(BlueprintReadOnly, Category = "Weather")
	float Gusting = 0.3f;
};

/**
 * One weather for the whole level. It drifts from one kind to the next by itself, and everything takes its cue from here:
 * the ground, walls, clothes and leaves through MPC_View; smoke, mist, embers and cloth through GetWind; sound by layers.
 *
 * Water has memory. Surfaces take half a minute of rain to soak and minutes to dry, and puddles fill later and last longer.
 *
 * Console: AOE.Weather LightRain | HeavyRain | Gusts | GroundFog | Clearing | Overcast | Auto. Start with -AOEWeather=HeavyRain.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEWeatherSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAOEWeatherSubsystem* Get(const UObject* WorldContext);

	/** The wind here and now, in cm/s. A breeze when there is no weather. */
	static FVector GetWind(const UObject* WorldContext);

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

	/** Seconds is how long the change takes. A held weather stays until something else is asked for. */
	UFUNCTION(BlueprintCallable, Category = "Weather")
	void SetWeather(EAOEWeather Kind, float Seconds = 18.f, bool bHold = true);

	/** Lets it wander again. */
	UFUNCTION(BlueprintCallable, Category = "Weather")
	void Release() { bHeld = false; }

	/** For films and tests: as wet as it would be after a long time of this weather. */
	void Settle();

	UFUNCTION(BlueprintPure, Category = "Weather")
	EAOEWeather GetKind() const { return Kind; }

	const FAOEWeatherState& GetState() const { return Now; }
	float GetWet() const { return Wet; }
	float GetPool() const { return Pool; }

	DECLARE_MULTICAST_DELEGATE_OneParam(FOnWeather, EAOEWeather);
	/** Residents go in when it pours, and come out again. */
	FOnWeather OnWeather;

private:
	static const FAOEWeatherState& Aim(EAOEWeather Which);
	void Wander();
	void BuildSheets();
	void MoveSheets();
	void Light();
	void Sound();

	FAOEWeatherState Now;
	FAOEWeatherState From;
	EAOEWeather Kind = EAOEWeather::Overcast;
	float Change = 1.f;
	float ChangeSeconds = 1.f;
	float Stay = 80.f;
	bool bHeld = false;

	float Wet = 0.f;
	float Pool = 0.f;
	float Clock = 0.f;
	/** How far the wind has blown. Leaves use it, so they do not jump when its strength changes. */
	float Blown = 0.f;
	float Gust = 1.f;
	FVector Wind = FVector(26.0, 22.0, 0.0);
	FRandomStream Random = FRandomStream(4099);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> Shared;

	UPROPERTY(Transient)
	TObjectPtr<AActor> Stage;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Sheets;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> SheetLooks;

	TWeakObjectPtr<ADirectionalLight> Sun;
	TWeakObjectPtr<ASkyLight> Sky;
	TWeakObjectPtr<AExponentialHeightFog> Fog;
	float SunBase = 0.f;
	float SkyBase = 0.f;
	float FogBase = 0.f;
	float LastLit = -1.f;
	float LastFog = -1.f;
};

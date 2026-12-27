#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "AOEAudioSubsystem.generated.h"

class UAudioComponent;
class USoundAttenuation;
class USoundBase;

/**
 * Every sound by plain name, from /Game/Audio.
 *
 * Music and ambience cross-fade. Short sounds vary a little in pitch each time, and the same sound
 * cannot stack on itself within a few hundredths of a second. A MetaSound with the same name simply
 * takes the place of a recording.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEAudioSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static UAOEAudioSubsystem* Get(const UObject* WorldContext);

	UFUNCTION(BlueprintCallable, Category = "Audio", meta = (WorldContext = "WorldContext"))
	void PlayAt(const UObject* WorldContext, FName Name, FVector Location, float Volume = 1.f, float Pitch = 1.f, float PitchSpread = 0.06f);

	UFUNCTION(BlueprintCallable, Category = "Audio", meta = (WorldContext = "WorldContext"))
	void PlayMusic(const UObject* WorldContext, FName Name, float FadeSeconds = 2.5f);

	UFUNCTION(BlueprintCallable, Category = "Audio", meta = (WorldContext = "WorldContext"))
	void PlayAmbience(const UObject* WorldContext, FName Name, float FadeSeconds = 2.5f);

	/** A looping bed under everything else, by name, eased towards this loudness. It starts when first heard and stops when silent. */
	void SetLayer(const UObject* WorldContext, FName Name, float Volume);

	/** Somebody speaks, close by and nowhere in particular. Music makes room for it. */
	UAudioComponent* Speak(const UObject* WorldContext, USoundBase* Voice);

	/** 0 to 1. Saved in the player's settings file. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void SetMusicVolume(float Volume);

	UFUNCTION(BlueprintPure, Category = "Audio")
	float GetMusicVolume() const { return MusicVolume; }

	UFUNCTION(BlueprintCallable, Category = "Audio")
	void SetEffectsVolume(float Volume);

	UFUNCTION(BlueprintPure, Category = "Audio")
	float GetEffectsVolume() const { return EffectsVolume; }

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

private:
	USoundBase* Find(FName Name);
	void CrossFade(const UObject* WorldContext, TObjectPtr<UAudioComponent>& Channel, FName Name, float FadeSeconds, float Volume);

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<USoundBase>> Sounds;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Music;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Ambience;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Falloff;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<UAudioComponent>> Layers;

	TMap<FName, float> LayerLoudness;
	TMap<FName, double> LastPlayed;
	FName MusicName;
	FName AmbienceName;
	float MusicVolume = 0.7f;
	float EffectsVolume = 1.f;
};

#include "Audio/AOEAudioSubsystem.h"

#include "Components/AudioComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

namespace
{
	const TCHAR* Section = TEXT("AshesOfEternity.Audio");
}

UAOEAudioSubsystem* UAOEAudioSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	const UGameInstance* Game = World ? World->GetGameInstance() : nullptr;
	return Game ? Game->GetSubsystem<UAOEAudioSubsystem>() : nullptr;
}

void UAOEAudioSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	GConfig->GetFloat(Section, TEXT("Music"), MusicVolume, GGameUserSettingsIni);
	GConfig->GetFloat(Section, TEXT("Effects"), EffectsVolume, GGameUserSettingsIni);

	Falloff = NewObject<USoundAttenuation>(this);
	Falloff->Attenuation.bAttenuate = true;
	Falloff->Attenuation.bSpatialize = true;
	Falloff->Attenuation.AttenuationShapeExtents = FVector(350.0);
	Falloff->Attenuation.FalloffDistance = 3600.f;
}

USoundBase* UAOEAudioSubsystem::Find(FName Name)
{
	if (const TObjectPtr<USoundBase>* Known = Sounds.Find(Name))
	{
		return *Known;
	}
	const FString Path = FString::Printf(TEXT("/Game/Audio/%s.%s"), *Name.ToString(), *Name.ToString());
	USoundBase* Sound = LoadObject<USoundBase>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Sound)
	{
		UE_LOG(LogAOE, Warning, TEXT("Sound missing: %s"), *Path);
	}
	return Sounds.Add(Name, Sound);
}

void UAOEAudioSubsystem::PlayAt(const UObject* WorldContext, FName Name, FVector Location, float Volume, float Pitch, float PitchSpread)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World)
	{
		return;
	}
	const double Now = World->GetTimeSeconds();
	double& Last = LastPlayed.FindOrAdd(Name, -1.0);
	if (Now >= Last && Now - Last < 0.04)
	{
		return;
	}
	Last = Now;
	if (USoundBase* Sound = Find(Name))
	{
		const float Tone = Pitch * FMath::FRandRange(1.f - PitchSpread, 1.f + PitchSpread);
		UGameplayStatics::PlaySoundAtLocation(World, Sound, Location, Volume * EffectsVolume, Tone, 0.f, Falloff);
		if (const APlayerController* Player = ScoreFile.IsEmpty() ? nullptr : World->GetFirstPlayerController())
		{
			FVector Ear;
			FVector Front;
			FVector Right;
			Player->GetAudioListenerPosition(Ear, Front, Right);
			const FVector To = Location - Ear;
			Note(TEXT("at"), Name, Volume * EffectsVolume, Tone, 0.f, static_cast<float>(To.Length()), static_cast<float>(FVector::DotProduct(To.GetSafeNormal(), Right)));
		}
	}
}

void UAOEAudioSubsystem::CrossFade(const UObject* WorldContext, TObjectPtr<UAudioComponent>& Channel, FName Name, float FadeSeconds, float Volume)
{
	if (IsValid(Channel))
	{
		Channel->FadeOut(FadeSeconds, 0.f);
		Channel = nullptr;
	}
	USoundBase* Sound = Name.IsNone() ? nullptr : Find(Name);
	if (Sound)
	{
		// Kept across a level change, so a track can fade out under the next one.
		Channel = UGameplayStatics::CreateSound2D(WorldContext, Sound, 1.f, 1.f, 0.f, nullptr, true, true);
		if (Channel)
		{
			Channel->bIsUISound = true; // Plays on while the character screen pauses the game.
			Channel->FadeIn(FadeSeconds, FMath::Max(Volume, 0.001f));
		}
	}
}

void UAOEAudioSubsystem::PlayMusic(const UObject* WorldContext, FName Name, float FadeSeconds)
{
	if (Name != MusicName || !IsValid(Music))
	{
		MusicName = Name;
		CrossFade(WorldContext, Music, Name, FadeSeconds, MusicVolume);
		Note(TEXT("music"), Name, MusicVolume, 1.f, FadeSeconds);
	}
}

void UAOEAudioSubsystem::PlayAmbience(const UObject* WorldContext, FName Name, float FadeSeconds)
{
	if (Name != AmbienceName || !IsValid(Ambience))
	{
		AmbienceName = Name;
		CrossFade(WorldContext, Ambience, Name, FadeSeconds, EffectsVolume * 0.6f);
		Note(TEXT("ambience"), Name, EffectsVolume * 0.6f, 1.f, FadeSeconds);
	}
}

void UAOEAudioSubsystem::SetLayer(const UObject* WorldContext, FName Name, float Volume)
{
	const float Wanted = FMath::Clamp(Volume, 0.f, 1.f) * EffectsVolume;
	float& Last = LayerLoudness.FindOrAdd(Name, 0.f);
	TObjectPtr<UAudioComponent>& Layer = Layers.FindOrAdd(Name);
	if (Wanted < 0.005f)
	{
		if (IsValid(Layer))
		{
			Layer->FadeOut(0.8f, 0.f);
			Layer = nullptr;
			Note(TEXT("layer"), Name, 0.f, 1.f, 0.8f);
		}
		Last = 0.f;
		return;
	}
	if (!IsValid(Layer))
	{
		USoundBase* Sound = Find(Name);
		Layer = Sound ? UGameplayStatics::CreateSound2D(WorldContext, Sound, 1.f, 1.f, 0.f, nullptr, false, false) : nullptr;
		if (Layer)
		{
			// Never from its first second, or two layers that began together would keep repeating together.
			Layer->FadeIn(1.2f, Wanted, FMath::FRandRange(0.f, FMath::Max(0.f, Sound->GetDuration() < 60.f ? Sound->GetDuration() * 0.8f : 0.f)));
		}
		Last = Wanted;
		Note(TEXT("layer"), Name, Wanted, 1.f, 1.2f);
	}
	else if (FMath::Abs(Wanted - Last) > 0.015f)
	{
		Note(TEXT("layer"), Name, Wanted, 1.f, 0.35f);
		Layer->AdjustVolume(0.35f, Wanted);
		Last = Wanted;
	}
}

UAudioComponent* UAOEAudioSubsystem::Speak(const UObject* WorldContext, USoundBase* Voice)
{
	UAudioComponent* Heard = Voice ? UGameplayStatics::SpawnSound2D(WorldContext, Voice, FMath::Max(EffectsVolume, 0.001f)) : nullptr;
	if (Heard)
	{
		Note(TEXT("voice"), Voice->GetFName(), EffectsVolume);
	}
	if (Heard && IsValid(Music))
	{
		// It comes back up by itself when the line is said.
		Music->AdjustVolume(0.6f, FMath::Max(MusicVolume * 0.42f, 0.001f));
		TWeakObjectPtr<UAudioComponent> Under = Music;
		Heard->OnAudioFinishedNative.AddWeakLambda(this, [this, Under](UAudioComponent*)
		{
			if (Under.IsValid() && Under.Get() == Music)
			{
				Music->AdjustVolume(1.4f, FMath::Max(MusicVolume, 0.001f));
			}
		});
	}
	return Heard;
}

void UAOEAudioSubsystem::Deinitialize()
{
	if (!ScoreFile.IsEmpty())
	{
		FFileHelper::SaveStringToFile(Score, *ScoreFile);
	}
	Super::Deinitialize();
}

void UAOEAudioSubsystem::KeepScore(const FString& File)
{
	ScoreFile = File;
	FilmTime = 0.f;
	Score = TEXT("time,kind,name,volume,pitch,seconds,distance,right\n");
	if (!MusicName.IsNone())
	{
		Note(TEXT("music"), MusicName, MusicVolume);
	}
	if (!AmbienceName.IsNone())
	{
		Note(TEXT("ambience"), AmbienceName, EffectsVolume * 0.6f);
	}
	for (const TPair<FName, float>& Layer : LayerLoudness)
	{
		if (Layer.Value > 0.005f)
		{
			Note(TEXT("layer"), Layer.Key, Layer.Value);
		}
	}
}

void UAOEAudioSubsystem::Note(const TCHAR* Kind, FName Name, float Volume, float Pitch, float Seconds, float Distance, float Right)
{
	if (!ScoreFile.IsEmpty())
	{
		Score += FString::Printf(TEXT("%.3f,%s,%s,%.3f,%.3f,%.2f,%.0f,%.2f\n"), FilmTime, Kind, *Name.ToString(), Volume, Pitch, Seconds, Distance, Right);
	}
}

void UAOEAudioSubsystem::SetMusicVolume(float Volume)
{
	MusicVolume = FMath::Clamp(Volume, 0.f, 1.f);
	GConfig->SetFloat(Section, TEXT("Music"), MusicVolume, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	if (IsValid(Music))
	{
		Music->AdjustVolume(0.2f, FMath::Max(MusicVolume, 0.001f));
	}
}

void UAOEAudioSubsystem::SetEffectsVolume(float Volume)
{
	EffectsVolume = FMath::Clamp(Volume, 0.f, 1.f);
	GConfig->SetFloat(Section, TEXT("Effects"), EffectsVolume, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	if (IsValid(Ambience))
	{
		Ambience->AdjustVolume(0.2f, FMath::Max(EffectsVolume * 0.6f, 0.001f));
	}
}

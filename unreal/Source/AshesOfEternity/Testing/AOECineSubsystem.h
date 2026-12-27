#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOECineSubsystem.generated.h"

class AAOEEnemy;
class ACameraActor;
class ALight;

/**
 * Renders a film picture by picture, as slowly as it needs, with -AOECineFilm. Nothing of the game's camera, screen or light is used: every shot brings its own
 * lens, its own light and its own air, and is written as text in Saved/Cine/film.txt, so a shot can be changed without building the game.
 *
 * A picture's time is cut into many (-AOECineSamples, 16 by default). Those of the first half, while the shutter is open, are added up as light. That is what a real shutter does:
 * what moves is drawn out, edges are clean, and light holds still.
 *
 * One line, one thing. Lengths in cm, x along the road, y to the south, angles in degrees:
 *   shot NAME SECONDS
 *   cam EX EY EZ  LX LY LZ  EX EY EZ  LX LY LZ      the eye and what it looks at, first and at the end
 *   lens DEGREES FSTOP FOCUS [FOCUS AT THE END]     focus in cm; 0 is on what it looks at
 *   grade EXPOSURE SATURATION CONTRAST TEMPERATURE
 *   focuson WHO                                     the lens stays on the eyes of one of the Hollows, counted from 0
 *   fog DENSITY FALLOFF R G B GLOW                  how thick the air is and how far light carries in it
 *   sky SHARE                                       of the daylight that is left
 *   lamp X Y Z R G B CANDELAS RADIUS FLICKER        spot X Y Z  TX TY TZ  R G B CANDELAS RADIUS CONE SOFT
 *   hollow X Y Z YAW MOTION START RATE [TX TY SPEED]   stands, moves, or walks to a place
 *   mesh PATH X Y Z YAW PITCH ROLL SCALE            fire X Y Z      smoke X Y Z SIZE      embers X Y Z COUNT
 *   rain SHARE        fade IN OUT        village taken|free        hide everything|nothing
 */
UCLASS()
class ASHESOFETERNITY_API UAOECineSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	struct FShot
	{
		FString Name;
		float Seconds = 3.f;
		TArray<TArray<FString>> Lines;
	};
	struct FWalker
	{
		TWeakObjectPtr<AAOEEnemy> Who;
		FVector To = FVector::ZeroVector;
		float Speed = 0.f;
	};
	/** Where the camera is at a moment, what it looks at, and how wide it sees. */
	struct FKey
	{
		float Time = 0.f;
		FVector Eye = FVector::ZeroVector;
		FVector Look = FVector::ZeroVector;
		float Wide = 0.f;
	};
	/** A number at a moment: how far the lens is focused, how bright somebody's eyes are, how high he holds his head. */
	struct FMark
	{
		float Time = 0.f;
		float Value = 0.f;
		int32 Who = 0;
	};
	static float At1(const TArray<FMark>& Marks, float Now, float Else, int32 Who = 0);
	TArray<FKey> Keys;
	TArray<FMark> Sharps;
	TArray<FMark> Eyes;
	TArray<FMark> Heads;
	struct FGlow
	{
		TWeakObjectPtr<ALight> Light;
		float Full = 0.f;
		float Flicker = 0.f;
	};

	bool Read();
	void Open(const FShot& Shot);
	void Close();
	void Move(float DeltaTime);
	void OnPicture(int32 Width, int32 Height, const TArray<FColor>& Pixels);

	TArray<FShot> Shots;
	int32 At = INDEX_NONE;
	/** Pictures of this shot that are finished, and how much of the next has been added up. */
	int32 Done = 0;
	int32 Added = 0;
	/** Steps of the clock since the shot began, seen or not. */
	int32 Passed = 0;
	/** Whose eyes the lens follows, or nobody's. */
	int32 FocusOn = INDEX_NONE;
	int32 Samples = 16;
	int32 Exposed = 8;
	int32 Settle = 0;
	float Life = 0.f;
	double Asked = 0.0;
	bool bWaiting = false;
	TArray<uint32> Sum;
	TUniquePtr<FArchive> Film;
	FDelegateHandle PictureHandle;

	UPROPERTY(Transient)
	TObjectPtr<ACameraActor> Camera;
	TArray<TWeakObjectPtr<AActor>> Set;
	TArray<FWalker> Walkers;
	TArray<FGlow> Glows;
	FVector Eye[2] = { FVector::ZeroVector, FVector::ZeroVector };
	FVector Look[2] = { FVector::ZeroVector, FVector::ForwardVector };
	float Focus[2] = { 0.f, 0.f };
	float Degrees = 35.f;
	float Stop = 2.8f;
	float Fade[2] = { 0.f, 0.f };
	/** Density, falloff, red, green, blue, glow. */
	float Air[6] = { 0.02f, 0.2f, 0.3f, 0.35f, 0.4f, 0.8f };
	float Sky = 0.3f;
	float Embers = 0.f;
	FVector EmbersAt = FVector::ZeroVector;
	float EmberDebt = 0.f;
};

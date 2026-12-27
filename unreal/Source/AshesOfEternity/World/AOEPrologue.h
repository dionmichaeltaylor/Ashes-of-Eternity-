#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOEPrologue.generated.h"

class AAOEPlayerController;
class ACameraActor;
class ASpotLight;
class AStaticMeshActor;
class UAudioComponent;
class USoundBase;
class UTexture2D;

/** What the screen has to draw over the picture while the film runs. */
struct FAOEPrologueScreen
{
	/** 1 is black. */
	float Black = 1.f;
	/** How much of the screen's height each bar takes. */
	float Bars = 0.f;
	FString Line;
	float LineShown = 0.f;
	float Hint = 0.f;
	/** Painted distance: layers that slide past one another, the farthest first. */
	TArray<TWeakObjectPtr<UTexture2D>> Plates;
	/** 0 to 1 through the shot. */
	float Push = 0.f;
};

/**
 * The film before the game. It is filmed as it is played, with the village itself and its own people at their work.
 *
 * It changes nothing. The village is dressed for a shot through AOEStory::Stage and undressed again, no milestone is set, nobody
 * is hurt and nothing is given. However it ends, by itself, by a key or because a saved game was loaded, it ends in Finish(),
 * once, and the opening goes on as it always did.
 *
 * What it tells is not part of this file. The shots, the words, the voice and the pictures are read from Content/Cinematic, which
 * belongs to the owner and is not in the repository (see Tools/Cinematic/README.md). What is missing is left out: without a
 * recording a line is only written, without its set a shot stays dark, and without the words there is no film and the game begins
 * in the field. A new take takes the place of an old one by having its name.
 */
UCLASS()
class ASHESOFETERNITY_API AAOEPrologue : public AActor
{
	GENERATED_BODY()

public:
	AAOEPrologue();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaTime) override;

	/** Whether there is anything to show, and whether it is wanted. */
	static bool IsWanted();
	bool IsOver() const { return bOver; }
	void Finish();
	const FAOEPrologueScreen& GetScreen() const { return Screen; }

private:
	/** Painted distance, a piece on a dark stage, the village at peace, the village empty, the village as it stands, the field. */
	enum class EStage : uint8 { Plate, Stone, Home, Empty, Now, Field };
	/** Where the camera looks from is told from something that stands there: a man at his work, a marked place, the one who sleeps. */
	struct FShot
	{
		float From = 0.f;
		float To = 0.f;
		EStage Stage = EStage::Plate;
		FName At;
		/** Eye, eye at the end, look, look at the end: forwards, right and up from the ground at that place, in centimetres. */
		FVector Marks[4];
		float View = 35.f;
		float FadeIn = 0.f;
		float FadeOut = 0.f;
		float Lamp = 55.f;
	};
	struct FLine
	{
		FName Name;
		float At;
		float Until;
		FString Words;
		TWeakObjectPtr<USoundBase> Voice;
		bool bSpoken = false;
	};

	void ReadShots();
	bool FindPlace(FName At, FTransform& Out) const;
	void Cut(int32 To);
	void Dress(EStage Stage);
	void ReadLines();
	void Listen(AAOEPlayerController& Player, float DeltaTime);

	UPROPERTY(Transient)
	TObjectPtr<ACameraActor> Camera;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<AActor>> Set;

	UPROPERTY(Transient)
	TObjectPtr<ASpotLight> Rake;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> Plates;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> Voices;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Voice;

	TArray<TWeakObjectPtr<AActor>> Hidden;
	TArray<FShot> Shots;
	TArray<FLine> Lines;
	FAOEPrologueScreen Screen;
	FTransform Place = FTransform::Identity;
	float Time = 0.f;
	float HintTime = 0.f;
	int32 Shown = INDEX_NONE;
	bool bOver = false;
	bool bPlaced = false;
};

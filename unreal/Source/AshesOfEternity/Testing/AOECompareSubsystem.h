#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOECompareSubsystem.generated.h"

class AAOECharacter;
class AAOEEnemy;
class AAOEPlayerController;
class UInputAction;

/**
 * Plays the same half minute twice, once with each camera, and films it from inside the game.
 *
 * Start the game with -AOECompare. It presses the real controls (through Enhanced Input), steps the
 * clock 1/30 s per frame so slow saving cannot change what happens, and writes
 * Saved/Compare/<view>.mjpeg. Then it measures the frame rate of each view and closes the game.
 */
UCLASS()
class ASHESOFETERNITY_API UAOECompareSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	enum class EStep : uint8 { WarmUp, Settle, Film, Measure, Done };

	void BeginView();
	void Play(float Time, float DeltaTime);
	void Press(const UInputAction* Action, bool bDown);
	void Walk(const FVector& Direction);
	void PointAt(const FVector& Place, float DeltaTime);
	/** A quiet walk past the places marked Tour in the map, to look at the world. Start with -AOETour. */
	void Stroll(float Time, float DeltaTime);
	AAOEEnemy* Nearest() const;
	void OnPicture(int32 Width, int32 Height, const TArray<FColor>& Pixels);
	FString Folder() const;

	TWeakObjectPtr<AAOECharacter> Knight;
	TWeakObjectPtr<AAOEPlayerController> Player;
	TArray<TWeakObjectPtr<AAOEEnemy>> Crowd;
	TUniquePtr<FArchive> Film;
	FDelegateHandle PictureHandle;
	FTransform Start;
	TArray<FVector> Stops;
	bool bTour = false;
	EStep Step = EStep::WarmUp;
	int32 View = 0;
	int32 Pictures = 0;
	float StepTime = 0.f;
	double Began = 0.0;
};

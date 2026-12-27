#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOEKeysTest.generated.h"

class AAOECharacter;
class AAOEHUD;
class AAOEPlayerController;

/**
 * Starts the game as a person would, and presses the keys a person presses: they go in where Windows hands them to the engine, not where the game listens.
 * From the title to leaving by the menu. Runs only with -AOEKeysTest and writes Saved/Film/keys.csv.
 */
UCLASS()
class ASHESOFETERNITY_API UAOEKeysTest : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game; }
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual void Tick(float DeltaTime) override;
	virtual void Deinitialize() override;
	virtual TStatId GetStatId() const override;

private:
	void Press(const FKey& Key);
	void Release();
	void Next(const TCHAR* What, bool bRight);
	/** Waits for something; after so many seconds it is wrong. */
	void Expect(const TCHAR* What, bool bNow, double Within);
	void Write() const;

	FString Report = TEXT("seconds,what,verdict\n");
	FKey Held;
	double HeldUntil = 0.0;
	double Began = 0.0;
	double Since = 0.0;
	double LastTap = 0.0;
	int32 Step = 0;
	bool bPressed = false;
	bool bKept = false;
	float Loudness = 0.f;
	FVector From = FVector::ZeroVector;
};

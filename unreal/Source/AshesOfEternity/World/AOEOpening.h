#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AOEOpening.generated.h"

class AAOECharacter;
class AAOEHUD;
class AAOEPlayerController;

/**
 * How the game begins: he comes to in a field and does not know how he got there. He gets up, says what he is, and takes the
 * weapon that is lying there. The camera never leaves its place, and nothing here can be missed or done twice.
 */
UCLASS()
class ASHESOFETERNITY_API AAOEOpening : public AActor
{
	GENERATED_BODY()

public:
	AAOEOpening();
	virtual void Tick(float DeltaTime) override;

	/** While this is true the screen shows nothing of him: no blood, no aether, no prompts. */
	bool IsAsleep() const { return Step != EStep::Done && Step != EStep::Armed; }

private:
	enum class EStep : uint8 { Waiting, Dark, Lying, Rising, Choosing, Armed, Done };

	void Go(EStep NewStep) { Step = NewStep; StepTime = 0.f; }

	EStep Step = EStep::Waiting;
	float StepTime = 0.f;
};

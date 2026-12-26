#pragma once

#include "CoreMinimal.h"

class AAOECharacter;

/**
 * Two short lines for someone who has never played: how to walk, and where the controls are listed.
 *
 * Each goes as soon as it has been done, goes by itself if it is ignored, and is never shown again once it has gone.
 * What is within reach already names itself (DrawPrompt), and fighting is only listed, not taught, because nothing in the lane is safe to practise on.
 * It decides what to say. AAOEHUD draws it.
 */
class FAOEGuidance
{
public:
	struct FLine
	{
		/** Each on its own iron plate. */
		TArray<FString> Keys;
		FString Text;
		float Alpha = 0.f;
	};

	void Tick(const AAOECharacter& Character, bool bMenuOpen, float DeltaTime);
	/** Empty when there is nothing to say. */
	FLine GetLine(bool bPad) const;
	/** Puts the line away for good. False when there was none. */
	bool Dismiss();

private:
	/** The order is saved as bits, so new ones go at the end. */
	enum class ELesson : uint8 { Walk, Controls, Count };

	void Finish();

	ELesson Lesson = ELesson::Walk;
	bool bBegun = false;
	bool bDone = false;
	float Wait = 0.f;
	float Shown = 0.f;
	float Alpha = 0.f;
	double Walked = 0.0;
	FVector Last = FVector::ZeroVector;
};

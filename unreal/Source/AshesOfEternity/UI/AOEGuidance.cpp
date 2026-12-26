#include "UI/AOEGuidance.h"

#include "Characters/AOECharacter.h"
#include "Core/AOEGameSettings.h"
#include "EngineUtils.h"
#include "Enemies/AOEEnemy.h"

namespace
{
	/** Quiet before a line rises, and how long it stays if nobody answers it. */
	constexpr float QuietBefore = 1.6f;
	constexpr float LongestShown = 16.f;
	constexpr double FarEnough = 260.0;

	bool IsAnyoneFighting(const AAOECharacter& Character)
	{
		for (TActorIterator<AAOEEnemy> It(Character.GetWorld()); It; ++It)
		{
			if (It->IsFighting())
			{
				return true;
			}
		}
		return false;
	}
}

void FAOEGuidance::Tick(const AAOECharacter& Character, bool bMenuOpen, float DeltaTime)
{
	const UAOEGameSettings* Settings = UAOEGameSettings::Get();
	if (!Settings || !Settings->IsGuidanceShown())
	{
		bBegun = false;
		Alpha = 0.f;
		return;
	}
	if (!bBegun || bDone)
	{
		// The first one he has not had yet.
		int32 Next = 0;
		while (Next < static_cast<int32>(ELesson::Count) && Settings->HasLearned(Next))
		{
			++Next;
		}
		if (bDone && Alpha > 0.f)
		{
			Alpha = FMath::Max(0.f, Alpha - DeltaTime * 2.5f);
			return;
		}
		if (Next >= static_cast<int32>(ELesson::Count))
		{
			return;
		}
		Lesson = static_cast<ELesson>(Next);
		bBegun = true;
		bDone = false;
		Wait = QuietBefore;
		Shown = 0.f;
		Alpha = 0.f;
		Walked = 0.0;
		Last = Character.GetActorLocation();
	}

	// A step is walking. A jump across the map is loading a save.
	const FVector Now = Character.GetActorLocation();
	const double Step = FVector::Dist2D(Now, Last);
	Last = Now;
	Walked += Step < 100.0 ? Step : 0.0;
	if ((Lesson == ELesson::Walk && Walked > FarEnough) || (Lesson == ELesson::Controls && bMenuOpen))
	{
		Finish();
		return;
	}
	if (bMenuOpen)
	{
		return;
	}
	// Never while something is after him, and never over his death.
	if (!Character.IsAlive() || IsAnyoneFighting(Character))
	{
		Alpha = FMath::Max(0.f, Alpha - DeltaTime * 4.f);
		return;
	}
	Wait -= DeltaTime;
	if (Wait > 0.f)
	{
		return;
	}
	Alpha = FMath::Min(1.f, Alpha + DeltaTime * 1.8f);
	Shown += DeltaTime;
	if (Shown > LongestShown)
	{
		Finish();
	}
}

void FAOEGuidance::Finish()
{
	if (UAOEGameSettings* Settings = UAOEGameSettings::Get())
	{
		Settings->SetLearned(static_cast<int32>(Lesson));
	}
	bDone = true;
}

bool FAOEGuidance::Dismiss()
{
	if (!bBegun || bDone || Alpha <= 0.f)
	{
		return false;
	}
	Finish();
	return true;
}

FAOEGuidance::FLine FAOEGuidance::GetLine(bool bPad) const
{
	FLine Line;
	if (!bBegun || Alpha <= 0.f)
	{
		return Line;
	}
	Line.Alpha = Alpha;
	if (Lesson == ELesson::Walk)
	{
		Line.Keys = bPad ? TArray<FString>{ TEXT("L") } : TArray<FString>{ TEXT("W"), TEXT("A"), TEXT("S"), TEXT("D") };
		Line.Text = bPad ? TEXT("Left stick to walk") : TEXT("Walk");
	}
	else
	{
		Line.Keys = bPad ? TArray<FString>() : TArray<FString>{ TEXT("K") };
		Line.Text = bPad ? TEXT("View button: character and controls") : TEXT("Character and controls");
	}
	return Line;
}

#pragma once

#include "CoreMinimal.h"

/** What earns Aether without a blow landing. Blocking is among the approved rules, and joins these when he can block. */
enum class EAOEAetherDeed : uint8
{
	/** A blow that would have landed, and did not. */
	Dodge,
	/** An enemy's blow stopped before it fell. */
	Interrupt,
	Count
};

/**
 * How much Aether a deed is worth just now. The owner's rules: the same attack again within five seconds is worth less each
 * time, and a dodge or an interruption is rewarded only every so often. How much each is worth to begin with is in the spell
 * definitions and in AOECharacter.h.
 */
struct FAOEAetherRewards
{
	static constexpr double Window = 5.0;

	/** The full reward the first time, then three quarters, half, and a quarter for as long as it goes on. */
	float ForAttack(FName Attack, double Now, float Amount)
	{
		Recent.RemoveAll([Now](const FLanded& One) { return Now - One.At >= Window; });
		int32 Before = 0;
		for (const FLanded& One : Recent)
		{
			Before += One.Attack == Attack ? 1 : 0;
		}
		Recent.Add({ Attack, Now });
		static constexpr float Shares[] = { 1.f, 0.75f, 0.5f, 0.25f };
		return Amount * Shares[FMath::Min(Before, 3)];
	}

	bool IsReady(EAOEAetherDeed Deed, double Now)
	{
		static constexpr double Rests[] = { 2.0, 3.0 };
		const int32 Index = static_cast<int32>(Deed);
		if (Now - Last[Index] < Rests[Index])
		{
			return false;
		}
		Last[Index] = Now;
		return true;
	}

private:
	struct FLanded
	{
		FName Attack;
		double At = 0.0;
	};
	TArray<FLanded> Recent;
	double Last[static_cast<int32>(EAOEAetherDeed::Count)] = { -100.0, -100.0 };
};

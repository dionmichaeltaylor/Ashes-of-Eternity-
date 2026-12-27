#pragma once

#include "CoreMinimal.h"

class UAOESpellDefinition;

/** The parts of a spell that can be seen, in order. Named in ChatGPT's VFX Framework 1.0; the last, what stays behind, belongs to the impact here. */
enum class EAOESpellStage : uint8
{
	/** At the staff, every frame: from the pilot at rest to a full charge. */
	Gather,
	/** The moment it leaves. */
	Release,
	/** Every frame of its flight. */
	Travel,
	/** It meets something. */
	Impact
};

/** Where and how strongly. Each stage reads only what it needs. */
struct FAOESpellMoment
{
	FVector At = FVector::ZeroVector;
	/** Where it was a frame ago. */
	FVector Before = FVector::ZeroVector;
	/** The way it goes. */
	FVector Direction = FVector::ForwardVector;
	/** Out of the surface it met. */
	FVector Normal = FVector::ZeroVector;
	/** 0 for a plain cast, 1 for a full charge. */
	float Charge = 0.f;
	/** Gather: how much is on the staff. */
	float Held = 0.f;
	/** Gather: a charge is being held, not a quick cast. */
	bool bCharging = false;
	/** Impact: a body, not a wall. */
	bool bFlesh = false;
	/** Impact: it goes on through. */
	bool bThrough = false;
	float Speed = 0.f;
	/** Seconds since it began. */
	float Age = 0.f;
	float Step = 0.f;
};

/** What a stage that lasts has to remember from one frame to the next. Whoever plays it keeps one, and when he is gone so is the effect. */
struct FAOESpellTrace
{
	float Debt = 0.f;
	FVector Strand[2] = { FVector::ZeroVector, FVector::ZeroVector };
	/** How far it has flown since the last length of a stream behind it. */
	float Way = 0.f;
	/** Where it has been, newest first. */
	TArray<FVector> Path;
};

/**
 * One way in for everything a spell shows. It is told what happened and draws it; it never decides a target, a wound or a cost.
 * The idea, and the names of the stages, are from ChatGPT's proposal. What it draws with is UAOEFxSubsystem.
 */
class ASHESOFETERNITY_API FAOESpellVFX
{
public:
	static void Play(const UObject* World, const UAOESpellDefinition& Spell, EAOESpellStage Stage, const FAOESpellMoment& Moment, FAOESpellTrace& Trace);
	/** For the stages that are over at once. */
	static void Play(const UObject* World, const UAOESpellDefinition& Spell, EAOESpellStage Stage, const FAOESpellMoment& Moment);

	/** Life on its way to him: drops that leave From, bend and end at To. For draining and healing, when the rules say either has happened. */
	static void Flow(const UObject* World, const FVector& From, const FVector& To, float Strength);
};

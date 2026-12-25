#pragma once

#include "CoreMinimal.h"

class UAnimSequence;
class UAOEMotionSet;

/** What the body wants to do next, seen from where it stands: X is its left, Y is forward, in cm. */
struct FAOEMoveWish
{
	static constexpr int32 Ahead = 3;
	/** How far ahead, in seconds, the way is compared. */
	static constexpr float Times[Ahead] = { 0.2f, 0.4f, 0.7f };

	FVector2f Velocity = FVector2f::ZeroVector;
	FVector2f Place[Ahead] = {};
	/** Radians, growing the way Unreal's yaw does. */
	float Facing[Ahead] = {};
};

/** What a recording is for. A choice is only made among the ones that suit what he is doing. */
enum class EAOEMoveKind : uint8
{
	None = 0,
	Idle = 1,
	StandTurn = 2,
	Walk = 4,
	Run = 8,
	Sprint = 16,
	/** Not a pace: leave to choose recordings that pull up. */
	Stops = 32
};
ENUM_CLASS_FLAGS(EAOEMoveKind);

/** One recorded movement, with everything about it that has to be known before it is played. */
struct FAOEMoveClip
{
	const UAnimSequence* Sequence = nullptr;
	FName Name;
	float Length = 0.f;
	bool bLoop = false;
	bool bStop = false;
	EAOEMoveKind Kind = EAOEMoveKind::None;
	/** Where its moments start in the library's lists, and how many. Thirty a second. */
	int32 First = 0;
	int32 Num = 0;
};

/**
 * Every recorded step, start, stop and turn, cut into moments a thirtieth of a second long.
 *
 * Given where the feet are now and where the body is about to go, Search() finds the moment that fits
 * best. Nothing says "play the stopping movement": a stop is chosen because it is the recording whose
 * next half second looks like stopping, on the foot he happens to be standing on.
 */
class FAOEMoveLibrary
{
public:
	static constexpr float PerSecond = 30.f;

	/** Reads the movements once and keeps them for as long as anyone uses them. */
	static TSharedPtr<const FAOEMoveLibrary> For(const UAOEMotionSet& Set);

	const FAOEMoveClip& Clip(int32 Index) const { return Clips[Index]; }
	int32 NumClips() const { return Clips.Num(); }
	int32 NumMoments() const { return Moments.Num(); }

	/** The best moment: which clip, and how far into it. NowClip may be INDEX_NONE. bLeave: the present clip is ending. */
	bool Search(const FAOEMoveWish& Wish, EAOEMoveKind Among, int32 NowClip, float NowTime, bool bLeave, int32& OutClip, float& OutTime) const;

	/** How far the body travels and turns between two times, seen from where it stood at the first. */
	void Travel(int32 InClip, float From, float To, FVector2f& OutMove, float& OutTurn) const;
	/** Its speed at that time, seen from where it stands. */
	FVector2f Velocity(int32 InClip, float Time) const;
	bool FootDown(int32 InClip, float Time, int32 Side) const;
	/** Close to the ground, whether or not it is moving over it. */
	bool FootLow(int32 InClip, float Time, int32 Side) const;

private:
	static constexpr int32 Size = 2 + FAOEMoveWish::Ahead * 4 + 12;

	struct FMoment
	{
		int32 Clip = 0;
		FVector2f Place = FVector2f::ZeroVector;
		float Yaw = 0.f;
		FVector2f Velocity = FVector2f::ZeroVector;
		bool bDown[2] = { false, false };
		bool bLow[2] = { false, false };
		bool bStill = false;
	};

	void Build(const UAOEMotionSet& Set);
	int32 MomentAt(int32 InClip, float Time) const;
	/** Place and yaw some way into a clip, carried on past its end. */
	void PlaceAt(const FAOEMoveClip& InClip, float Moment, FVector2f& OutPlace, float& OutYaw) const;

	TArray<FAOEMoveClip> Clips;
	TArray<FMoment> Moments;
	/** Size numbers for each moment, already weighed against each other. */
	TArray<float> Features;
	float Weigh[Size] = {};
};

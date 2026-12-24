#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AOEAnimInstance.generated.h"

class UAnimSequence;
class UAOEMotionSet;

/** Which part of the body a movement takes over. */
UENUM(BlueprintType)
enum class EAOEBodyMask : uint8
{
	Full,
	/** Hips and legs keep walking. */
	Upper
};

/** One recorded movement being played, and how much it counts. */
struct FAOEMotionLayer
{
	const UAnimSequence* Sequence = nullptr;
	float Time = 0.f;
	float Weight = 0.f;
	EAOEBodyMask Mask = EAOEBodyMask::Full;
	bool bLoop = false;
};

/** A turn added on top of the recording, in component space, passed on to everything below that bone. */
struct FAOEBoneTurn
{
	FName Bone;
	FQuat Turn = FQuat::Identity;
};

/** Where a hand has to be. Pole is the way the elbow points. */
struct FAOEHandTarget
{
	FVector Location = FVector::ZeroVector;
	FVector Pole = FVector::ZeroVector;
	float Weight = 0.f;
};

/** Everything the worker thread needs to build a pose. Written on the game thread, only read afterwards. */
struct FAOEPoseRequest
{
	TArray<FAOEMotionLayer, TInlineAllocator<8>> Layers;
	TArray<FAOEBoneTurn, TInlineAllocator<32>> Turns;
	/** Loose pieces: moved and turned from their resting place, in component space. */
	TArray<TPair<FName, FTransform>, TInlineAllocator<12>> Floating;
	FAOEHandTarget RightHand;
	FAOEHandTarget LeftHand;
	/** How far the ground under each foot is above or below the capsule's floor. */
	float FootOffset[2] = { 0.f, 0.f };
	float HipDrop = 0.f;
	float FootWeight = 0.f;
};

struct FAOEAnimInstanceProxy : public FAnimInstanceProxy
{
	FAOEAnimInstanceProxy() = default;
	explicit FAOEAnimInstanceProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	FAOEPoseRequest Request;
};

/**
 * Builds a body's pose from recorded human movement plus everything a recording cannot know:
 * the staff in his hands, the weight of a sudden stop, the slope under each foot, a blow just taken.
 *
 * The locomotion blend, the action layer and the procedural turns are all here rather than in an
 * Animation Blueprint, so every character shares them and they can be compiled and reviewed as text.
 * An Animation Blueprint can still use this class as its parent and add to it.
 */
UCLASS(Transient, Blueprintable)
class ASHESOFETERNITY_API UAOEAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	void SetMotions(UAOEMotionSet* InMotions) { Motions = InMotions; }
	UAOEMotionSet* GetMotions() const { return Motions; }

	/**
	 * Plays a movement over the walking. BlendIn and BlendOut are in seconds.
	 * StartAt skips into it. Rate 1 is the speed it was recorded at.
	 */
	void PlayAction(FName Name, float Rate, float BlendIn, float BlendOut, EAOEBodyMask Mask, float Weight = 1.f, float StartAt = 0.f, bool bHoldAtEnd = false);
	void StopAction(float BlendOut = 0.2f);
	bool IsPlayingAction() const { return Action.Sequence != nullptr && !Action.bLeaving; }
	FName GetActionName() const { return Action.Name; }
	float GetActionTime() const { return Action.Time; }

	/** Changes the speed of the movement being played: fast into a blow, slow out of it. */
	void SetActionRate(float Rate) { Action.Rate = Rate; }

	/** A shove that the body absorbs and springs back from. Direction is in world space. */
	void Jolt(const FVector& WorldDirection, float Strength);

	/**
	 * Being hurt, in two beats: the struck part is knocked away, then the body folds over the wound and
	 * comes back up slowly. Bone is what was hit; none means the chest. Force runs from 0 to 1.
	 */
	void Flinch(FName Bone, const FVector& WorldDirection, float Force);

	/** Set each frame by whoever owns the hands. */
	void SetHands(const FAOEHandTarget& Right, const FAOEHandTarget& Left) { RightHand = Right; LeftHand = Left; }
	/** Twist to the left and lean forward, in radians, spread along the spine. */
	void SetSpine(float Twist, float Lean) { SpineTwist = Twist; SpineLean = Lean; }
	void SetFloating(TArrayView<const TPair<FName, FTransform>> Pieces);

	/** Names of the movements used for getting about. An enemy may shamble where the knight walks. */
	FName IdleName = TEXT("Idle");
	FName WalkName = TEXT("Walk");
	FName RunName = TEXT("Run");
	/** Metres covered by one full cycle of each, so feet do not slide. */
	float WalkStride = 1.38f;
	float RunStride = 2.37f;
	/** Ground speed, in cm/s, where walking has become running. */
	float RunSpeed = 330.f;

	/** Fires as each foot lands: 0 left, 1 right, and where. */
	TFunction<void(int32, const FVector&)> OnFootstep;

	const FAOEPoseRequest& GetRequest() const { return Pending; }

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;

private:
	struct FAction
	{
		const UAnimSequence* Sequence = nullptr;
		FName Name;
		float Time = 0.f;
		float Rate = 1.f;
		float BlendIn = 0.1f;
		float BlendOut = 0.2f;
		float Weight = 0.f;
		float Peak = 1.f;
		EAOEBodyMask Mask = EAOEBodyMask::Full;
		bool bLeaving = false;
		bool bHold = false;
	};

	void UpdateLocomotion(float DeltaSeconds);
	void UpdateFeet(float DeltaSeconds);

	UPROPERTY(Transient)
	TObjectPtr<UAOEMotionSet> Motions;

	FAOEPoseRequest Pending;
	FAction Action;
	/** The last action, still fading while the next one starts. */
	FAction Fading;

	FAOEHandTarget RightHand;
	FAOEHandTarget LeftHand;
	float SpineTwist = 0.f;
	float SpineLean = 0.f;

	enum EPart { Head, LeftArm, RightArm, Legs, Parts };
	/** Loose joints: each part swings on its own spring, forwards and sideways. */
	FVector2f PartSway[Parts] = {};
	FVector2f PartVelocity[Parts] = {};
	float Wring = 0.f;
	float WringVelocity = 0.f;
	/** Seconds since the last wound, how deep the fold is, and which way: 1 forwards, -1 arched back. */
	float SinceHurt = 10.f;
	float Fold = 0.f;
	float FoldNow = 0.f;
	float FoldWay = 1.f;

	float Life = 0.f;
	float Phase = 0.f;
	float Gait = 0.f;
	float RunAlpha = 0.f;
	float LeanForward = 0.f;
	float LeanSide = 0.f;
	float TurnRate = 0.f;
	float LastYaw = 0.f;
	FVector LastVelocity = FVector::ZeroVector;
	FVector2f Sway = FVector2f::ZeroVector;
	FVector2f SwayVelocity = FVector2f::ZeroVector;
	float FootOffset[2] = { 0.f, 0.f };
	float HipDrop = 0.f;
	bool bFootDown[2] = { true, true };
	bool bStarted = false;
};

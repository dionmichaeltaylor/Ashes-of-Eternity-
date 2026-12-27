#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AOEAnimInstance.generated.h"

class FAOEMoveLibrary;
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
	/** Which way the staff runs. Only needed by hands that close round it. */
	FVector Shaft = FVector::ZeroVector;
};

/** A body with weight: one recorded moment at a time, feet that stay down, cloth that follows. */
struct FAOEBodyRequest
{
	/** Only the loose cloth: for bodies that walk by the older recordings. Delta, ToWorld and Wind are enough for it. */
	bool bCloth = false;
	/** How much of the thigh's swing the skirts take over. A gown to the ankles hangs down from the knee, so it takes less than a tunic. */
	float SkirtGive = 1.f;
	/** Feet that stay where they land, for the same bodies. */
	bool bFeet = false;
	bool bOn = false;
	const UAnimSequence* Clip = nullptr;
	float Time = 0.f;
	bool bLoop = false;
	/** Changes when another recording takes over, so the pose can be carried across. */
	int32 Switch = 0;
	float Delta = 0.f;
	FTransform ToWorld = FTransform::Identity;
	bool bDown[2] = { true, true };
	bool bLock = false;
	/** Longer or shorter steps, along the way he is really going. */
	float Stride = 1.f;
	FVector StrideWay = FVector(0.0, 1.0, 0.0);
	float WayTurn = 0.f;
	/** Weight moved over the feet: left, forward, up, in cm. */
	FVector HipShift = FVector::ZeroVector;
	/** Both feet off the ground, in cm, for a lunge. */
	float Lift = 0.f;
	FVector Wind = FVector::ZeroVector;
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
	FVector GripPalm = FVector::ZeroVector;
	FVector GripAcross = FVector::ZeroVector;
	/** How far the ground under each foot is above or below the capsule's floor. */
	float FootOffset[2] = { 0.f, 0.f };
	float HipDrop = 0.f;
	float FootWeight = 0.f;
	/** How far all strength has gone out of it, and what makes this one lie differently from the next. */
	float Limp = 0.f;
	int32 LimpSeed = 0;

	FAOEBodyRequest Body;
};

/** One foot that stays where it was put down. All in world space. */
struct FAOEFootMemory
{
	bool bLocked = false;
	FVector2D At = FVector2D::ZeroVector;
	double Yaw = 0.0;
	/** What is left of the difference after letting go, and a small step to put it right. */
	FVector2D Slip = FVector2D::ZeroVector;
	double SlipYaw = 0.0;
	float StepLeft = 0.f;
	FVector2D Shown = FVector2D::ZeroVector;
	/** How far it is being picked up so as not to scuff. */
	float Picked = 0.f;
};

/** A hanging piece of cloth: a few weights on a string, heavy, wet and never quite still. */
struct FAOEClothMemory
{
	static constexpr int32 Most = 4;
	bool bReady = false;
	FVector Anchor = FVector::ZeroVector;
	FVector Place[Most];
	FVector Speed[Most];
};

struct FAOERig;

struct FAOEAnimInstanceProxy : public FAnimInstanceProxy
{
	FAOEAnimInstanceProxy() = default;
	explicit FAOEAnimInstanceProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	FAOEPoseRequest Request;

private:
	void SampleClip(const FPoseContext& Like, const UAnimSequence* Clip, float Time, bool bLoop, TArray<FTransform>& Out) const;
	/** The recording, without the way it travels, carried over smoothly from whatever came before. */
	void EvaluateBase(FPoseContext& Output);
	void PlantFeet(FAOERig& Rig, const FBoneContainer& Bones, const FVector (&Ankles)[2], const FQuat (&Soles)[2], const FVector (&Knees)[2], const bool (&bDown)[2], bool bLock);
	/** The same for a body that walks by a cycle. False when it is falling or down. */
	bool HoldFeet(FAOERig& Rig, const FBoneContainer& Bones);
	void LetGo(FAOERig& Rig, const FBoneContainer& Bones) const;
	void MoveCloth(FAOERig& Rig, const FBoneContainer& Bones);

	/** Last frame's pose and the one before it, and how far the present recording still is from them. */
	TArray<FTransform> Was;
	TArray<FTransform> Before;
	TArray<FVector> Off;
	TArray<FVector> OffSpeed;
	FVector HipOff = FVector::ZeroVector;
	FVector HipOffSpeed = FVector::ZeroVector;
	int32 Switched = 0;
	TArray<float> UpperMask;
	FAOEFootMemory Feet[2];
	float Crouch = 0.f;
	bool bFootLow[2] = { false, false };
	FAOEClothMemory Cloth[3];
	double ClothYaw = 0.0;
	FVector4f Robe = FVector4f(0.f, 0.f, 0.f, 0.f);
	FVector4f RobeSpeed = FVector4f(0.f, 0.f, 0.f, 0.f);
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

	/**
	 * Where the palm is, seen from the left wrist in the resting pose, and which way a held shaft runs through it.
	 * The right hand mirrors it. Zero means the wrist itself is put on the staff, as a gauntlet allows.
	 */
	void SetGrip(const FVector& Palm, const FVector& Across) { GripPalm = Palm; GripAcross = Across.GetSafeNormal(); }
	/** Set each frame by whoever owns the hands. */
	void SetHands(const FAOEHandTarget& Right, const FAOEHandTarget& Left) { RightHand = Right; LeftHand = Left; }
	/** Twist to the left and lean forward, in radians, spread along the spine. */
	void SetSpine(float Twist, float Lean) { SpineTwist = Twist; SpineLean = Lean; }
	/** Hips leading a blow: a turn to the left in radians, and weight moved left, forward and up in cm. */
	void SetHips(float Twist, const FVector& Shift) { HipTwist = Twist; HipShift = Shift; }
	/** Turns the head and, a little, the shoulders towards something: radians to the left, and down. It gets there in its own time. */
	void SetLook(float Left, float Down) { LookWanted = FVector2f(Left, Down); }
	void SetFloating(TArrayView<const TPair<FName, FTransform>> Pieces);
	/** Arms, legs and head sink to the ground once the body is down, never twice the same way. After is how long until it begins; none at all means it lies like that already. */
	void GoLimp(int32 Seed, float After);
	/** For a gown to the ankles: less than one. */
	void SetSkirtGive(float Give) { Pending.Body.SkirtGive = Give; }
	/** Strength comes back over this many seconds. */
	void WakeUp(float Seconds);

	/**
	 * Gives the body weight: it chooses its own steps from this set, keeps its feet where they land and
	 * comes round behind the capsule rather than with it. Returns false when there is nothing to choose from.
	 */
	bool SetMoves(const UAOEMotionSet* InMoves);
	bool HasWeight() const { return Library.IsValid(); }
	/** Which recording he is in, for the measuring film. */
	FString DescribeMove() const;
	/** One long stride, thrown forwards. */
	void Lunge(float Seconds) { LungeLength = LungeLeft = Seconds; }
	bool IsLunging() const { return LungeLeft > 0.f; }

	/** How far into the resting movement he is, in seconds. Work at an anvil is a resting movement too: its blows land at known times. */
	float GetIdleTime() const;

	/** Names of the movements used for getting about. An enemy may shamble where the knight walks. */
	FName IdleName = TEXT("Idle");
	FName WalkName = TEXT("Walk");
	FName RunName = TEXT("Run");
	/** Metres covered by one full cycle of each, so feet do not slide. */
	float WalkStride = 1.38f;
	float RunStride = 2.37f;

	/** Feet stay where they land. Off only to compare. */
	bool bHoldsFeet = true;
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
	void UpdateMoves(float DeltaSeconds);
	void UpdateFeet(float DeltaSeconds);
	/** Capes and skirts on a body that has the bones for them but walks by the older recordings. */
	void UpdateRags(float DeltaSeconds);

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
	float HipTwist = 0.f;
	FVector HipShift = FVector::ZeroVector;

	UPROPERTY(Transient)
	TObjectPtr<const UAOEMotionSet> MoveSet;
	TSharedPtr<const FAOEMoveLibrary> Library;
	int32 MoveClip = INDEX_NONE;
	float MoveTime = 0.f;
	float SinceSearch = 1.f;
	/** Where the body faces, in world space and radians. The capsule may already be further round. */
	float BodyYaw = 0.f;
	/** The body's own speed: it takes longer to change than the capsule's. */
	FVector2D Momentum = FVector2D::ZeroVector;
	FVector2D LastWanted = FVector2D::ZeroVector;
	bool bLastOrient = true;
	float StrideRatio = 1.f;
	float WayTurn = 0.f;
	float LungeLeft = 0.f;
	float LungeLength = 0.3f;
	float Landing = 0.f;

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
	FVector GripPalm = FVector::ZeroVector;
	FVector GripAcross = FVector::ZeroVector;
	FVector2f LookWanted = FVector2f::ZeroVector;
	FVector2f Look = FVector2f::ZeroVector;
	float FootOffset[2] = { 0.f, 0.f };
	float HipDrop = 0.f;
	bool bFootDown[2] = { true, true };
	bool bStarted = false;
	bool bLimp = false;
	float LimpWait = 0.f;
	float LimpNow = 0.f;
	float LimpRate = 2.5f;
	int32 LimpSeed = 0;
};

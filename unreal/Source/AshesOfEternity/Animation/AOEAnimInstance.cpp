#include "Animation/AOEAnimInstance.h"

#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AOEMotionSet.h"
#include "Animation/AOEMoveLibrary.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "World/AOEWeatherSubsystem.h"

/** A small skeleton that can be bent joint by joint, with everything below each joint following. */
struct FAOERig
{
	TArray<FTransform, FAnimStackAllocator> Local;
	TArray<FTransform, FAnimStackAllocator> World;
	TArray<int32, FAnimStackAllocator> Parent;

	explicit FAOERig(const FCompactPose& Pose)
	{
		const int32 Num = Pose.GetNumBones();
		Local.SetNumUninitialized(Num);
		World.SetNumUninitialized(Num);
		Parent.SetNumUninitialized(Num);
		for (const FCompactPoseBoneIndex Index : Pose.ForEachBoneIndex())
		{
			Local[Index.GetInt()] = Pose[Index];
			Parent[Index.GetInt()] = Pose.GetParentBoneIndex(Index).GetInt();
		}
		Refresh(0);
	}

	/** Parents always come before their children, so one pass is enough. */
	void Refresh(int32 From)
	{
		for (int32 Index = From; Index < Local.Num(); ++Index)
		{
			World[Index] = Parent[Index] == INDEX_NONE ? Local[Index] : Local[Index] * World[Parent[Index]];
		}
	}

	void SetWorldRotation(int32 Bone, const FQuat& Rotation)
	{
		const FQuat Above = Parent[Bone] == INDEX_NONE ? FQuat::Identity : World[Parent[Bone]].GetRotation();
		FQuat Result = Above.Inverse() * Rotation;
		Result.Normalize();
		Local[Bone].SetRotation(Result);
		Refresh(Bone);
	}

	void Turn(int32 Bone, const FQuat& By)
	{
		if (Bone != INDEX_NONE)
		{
			SetWorldRotation(Bone, By * World[Bone].GetRotation());
		}
	}

	/** Bends two joints so the third reaches Target. The end keeps the way it was facing if bKeepEnd. */
	void Reach(int32 Upper, int32 Lower, int32 End, const FVector& Target, const FVector& Pole, float Weight, bool bKeepEnd)
	{
		if (Upper == INDEX_NONE || Lower == INDEX_NONE || End == INDEX_NONE || Weight <= 0.001f)
		{
			return;
		}
		const FVector A = World[Upper].GetLocation();
		const FVector B = World[Lower].GetLocation();
		const FVector C = World[End].GetLocation();
		const FQuat EndRotation = World[End].GetRotation();
		const double First = FVector::Dist(A, B);
		const double Second = FVector::Dist(B, C);
		const FVector Goal = FMath::Lerp(C, Target, static_cast<double>(Weight));
		const FVector Along = Goal - A;
		const double Length = FMath::Clamp(Along.Length(), FMath::Abs(First - Second) + 0.4, (First + Second) * 0.998);
		const FVector Direction = Along.GetSafeNormal();
		const double Cosine = FMath::Clamp((First * First + Length * Length - Second * Second) / (2.0 * First * Length), -1.0, 1.0);
		const FVector Side = (Pole - Direction * FVector::DotProduct(Pole, Direction)).GetSafeNormal();
		if (Side.IsNearlyZero())
		{
			return;
		}
		const FVector Joint = Direction * Cosine * First + Side * FMath::Sqrt(FMath::Max(0.0, 1.0 - Cosine * Cosine)) * First;
		Turn(Upper, FQuat::FindBetweenNormals((B - A).GetSafeNormal(), Joint.GetSafeNormal()));
		const FVector NewB = World[Lower].GetLocation();
		const FVector NewC = World[End].GetLocation();
		Turn(Lower, FQuat::FindBetweenNormals((NewC - NewB).GetSafeNormal(), (A + Direction * Length - NewB).GetSafeNormal()));
		if (bKeepEnd)
		{
			SetWorldRotation(End, EndRotation);
		}
	}
};

namespace
{
	/** Component space: X is his left, Y is forward, Z is up. */
	const FVector AxisLeft(1.0, 0.0, 0.0);
	const FVector AxisForward(0.0, 1.0, 0.0);
	const FVector AxisUp(0.0, 0.0, 1.0);

	/** Bending forward, and leaning to his right, as positive angles. */
	FQuat Bow(float Angle) { return FQuat(AxisLeft, -Angle); }
	FQuat Tip(float Angle) { return FQuat(AxisForward, -Angle); }
	/** Turning to his left. */
	FQuat Twist(float Angle) { return FQuat(AxisUp, -Angle); }

	constexpr double HalfLn = 0.69314718055994531;
	const FName ThighNames[2] = { TEXT("thigh_l"), TEXT("thigh_r") };
	const FName CalfNames[2] = { TEXT("calf_l"), TEXT("calf_r") };
	const FName FootNames[2] = { TEXT("foot_l"), TEXT("foot_r") };

	float Ease(float T)
	{
		return FMath::SmoothStep(0.f, 1.f, T);
	}

	int32 FindBone(const FBoneContainer& Bones, FName Name)
	{
		const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(Name);
		return MeshIndex == INDEX_NONE ? INDEX_NONE : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex)).GetInt();
	}

	FTransform RestOf(const FBoneContainer& Bones, int32 Bone)
	{
		return FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones.GetReferenceSkeleton(), Bones.MakeMeshPoseIndex(FCompactPoseBoneIndex(Bone)).GetInt());
	}

	/** Legs and hips stay with whatever was there before. */
	float MaskWeight(EAOEBodyMask Mask, FName Bone)
	{
		if (Mask == EAOEBodyMask::Full)
		{
			return 1.f;
		}
		const FString Name = Bone.ToString();
		if (Name.StartsWith(TEXT("thigh")) || Name.StartsWith(TEXT("calf")) || Name.StartsWith(TEXT("foot")) || Name == TEXT("pelvis") || Name == TEXT("root") || Name.StartsWith(TEXT("robe")))
		{
			return 0.f;
		}
		return Name == TEXT("spine_01") ? 0.35f : (Name == TEXT("spine_02") ? 0.7f : 1.f);
	}
}

void FAOEAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
}

bool FAOEAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	const bool bBody = Request.Body.bOn && Request.Body.Clip;
	if (bBody)
	{
		EvaluateBase(Output);
	}
	if (UpperMask.Num() != Output.Pose.GetNumBones())
	{
		UpperMask.SetNum(Output.Pose.GetNumBones());
		for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
		{
			UpperMask[Index.GetInt()] = MaskWeight(EAOEBodyMask::Upper, Bones.GetReferenceSkeleton().GetBoneName(Bones.MakeMeshPoseIndex(Index).GetInt()));
		}
	}

	for (const FAOEMotionLayer& Layer : Request.Layers)
	{
		if (!Layer.Sequence || Layer.Weight <= 0.001f || Layer.Sequence->GetSkeleton() == nullptr)
		{
			continue;
		}
		FPoseContext Played(Output);
		Played.ResetToRefPose();
		FAnimationPoseData PoseData(Played);
		const FAnimExtractContext Context(static_cast<double>(Layer.Time), false, FDeltaTimeRecord(), Layer.bLoop);
		Layer.Sequence->GetAnimationPose(PoseData, Context);
		for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
		{
			const float Weight = Layer.Weight * (Layer.Mask == EAOEBodyMask::Full ? 1.f : UpperMask[Index.GetInt()]);
			if (Weight > 0.999f)
			{
				Output.Pose[Index] = Played.Pose[Index];
			}
			else if (Weight > 0.001f)
			{
				FTransform& Bone0 = Output.Pose[Index];
				const FTransform& Bone1 = Played.Pose[Index];
				Bone0.SetRotation(FQuat::Slerp(Bone0.GetRotation(), Bone1.GetRotation(), Weight).GetNormalized());
				Bone0.SetTranslation(FMath::Lerp(Bone0.GetTranslation(), Bone1.GetTranslation(), static_cast<double>(Weight)));
			}
		}
	}

	FAOERig Rig(Output.Pose);

	// Where the recording puts the feet, before the hips are moved over them.
	FVector Ankles[2] = { FVector::ZeroVector, FVector::ZeroVector };
	FVector Knees[2] = { FVector::ZeroVector, FVector::ZeroVector };
	FQuat Soles[2] = { FQuat::Identity, FQuat::Identity };
	if (bBody)
	{
		const FAOEBodyRequest& Body = Request.Body;
		const int32 Pelvis = FindBone(Bones, TEXT("pelvis"));
		const FVector Hips = Rig.World[Pelvis].GetLocation();
		const FQuat Way(AxisUp, Body.WayTurn);
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FTransform& Foot = Rig.World[FindBone(Bones, FootNames[Side])];
			FVector From = Foot.GetLocation() - FVector(Hips.X, Hips.Y, 0.0);
			From += Body.StrideWay * FVector::DotProduct(From, Body.StrideWay) * (Body.Stride - 1.f);
			Ankles[Side] = Way.RotateVector(From) + FVector(Hips.X, Hips.Y, Body.Lift);
			Soles[Side] = Way * Foot.GetRotation();
			const FVector Hip = Rig.World[FindBone(Bones, ThighNames[Side])].GetLocation();
			const FVector Knee = Rig.World[FindBone(Bones, CalfNames[Side])].GetLocation() - Hip;
			const FVector Line = (Foot.GetLocation() - Hip).GetSafeNormal();
			Knees[Side] = Way.RotateVector(Knee - Line * FVector::DotProduct(Knee, Line) + AxisForward * 3.0);
		}
		// Runners in shorts fold up far more than a man in plate: he sinks less, and stays more upright.
		const double Sunk = RestOf(Bones, Pelvis).GetLocation().Z - Hips.Z;
		FTransform Moved = Rig.World[Pelvis];
		Moved.AddToTranslation(Body.HipShift + FVector(0.0, 0.0, FMath::Max(0.0, Sunk - 9.0) * 0.6));
		Rig.Local[Pelvis] = Moved.GetRelativeTransform(Rig.World[Rig.Parent[Pelvis]]);
		Rig.Refresh(Pelvis);
		const int32 Neck = FindBone(Bones, TEXT("neck_01"));
		const FVector Trunk = Rig.World[Neck].GetLocation() - Rig.World[Pelvis].GetLocation();
		const FVector TrunkRest = RestOf(Bones, Neck).GetLocation() - RestOf(Bones, Pelvis).GetLocation();
		const double Bent = FMath::Atan2(Trunk.Y, Trunk.Z) - FMath::Atan2(TrunkRest.Y, TrunkRest.Z);
		const double Allowed = Bent < 0.10 ? Bent : FMath::Min(0.10 + (Bent - 0.10) * 0.5, 0.34);
		const float Lift = static_cast<float>(Bent - Allowed);
		Rig.Turn(FindBone(Bones, TEXT("spine_01")), Bow(Lift * -0.5f));
		Rig.Turn(FindBone(Bones, TEXT("spine_02")), Bow(Lift * -0.5f));
		Rig.Turn(FindBone(Bones, TEXT("spine_03")), Bow(Lift * -0.3f));
		// He watches the ground ahead, not his own boots.
		const int32 Head = FindBone(Bones, TEXT("head"));
		const FVector Gaze = (Rig.World[Head].GetRotation() * RestOf(Bones, Head).GetRotation().Inverse()).RotateVector(AxisForward);
		const float Down = static_cast<float>(FMath::Asin(FMath::Clamp(-Gaze.Z, -1.0, 1.0))) - 0.02f;
		Rig.Turn(Neck, Bow(FMath::Clamp(Down, -0.3f, 0.9f) * -0.35f));
		Rig.Turn(Head, Bow(FMath::Clamp(Down, -0.3f, 0.9f) * -0.45f));
	}

	for (const FAOEBoneTurn& Turn : Request.Turns)
	{
		Rig.Turn(FindBone(Bones, Turn.Bone), Turn.Turn);
	}

	if (bBody)
	{
		PlantFeet(Rig, Bones, Ankles, Soles, Knees, Request.Body.bDown, Request.Body.bLock);
	}
	// Bodies that walk by the older recordings keep their feet where they land as well, as long as they are upright.
	else if (Request.Body.bFeet && Request.FootWeight > 0.5f && HoldFeet(Rig, Bones))
	{
	}
	// The hips come down so the lower foot can reach, then each foot goes to its own ground.
	else if (Request.FootWeight > 0.001f)
	{
		int32 FootBones[2];
		for (int32 Side = 0; Side < 2; ++Side)
		{
			FootBones[Side] = FindBone(Bones, FootNames[Side]);
			if (FootBones[Side] != INDEX_NONE)
			{
				Ankles[Side] = Rig.World[FootBones[Side]].GetLocation();
			}
		}
		const int32 Pelvis = FindBone(Bones, TEXT("pelvis"));
		if (Pelvis != INDEX_NONE)
		{
			FTransform Hips = Rig.World[Pelvis];
			Hips.AddToTranslation(FVector(0.0, 0.0, Request.HipDrop * Request.FootWeight));
			Rig.Local[Pelvis] = Rig.Parent[Pelvis] == INDEX_NONE ? Hips : Hips.GetRelativeTransform(Rig.World[Rig.Parent[Pelvis]]);
			Rig.Refresh(Pelvis);
			for (int32 Side = 0; Side < 2; ++Side)
			{
				const int32 Thigh = FindBone(Bones, ThighNames[Side]);
				const int32 Calf = FindBone(Bones, CalfNames[Side]);
				if (Thigh == INDEX_NONE || Calf == INDEX_NONE || FootBones[Side] == INDEX_NONE)
				{
					continue;
				}
				// The knee keeps pointing the way it was, or forwards when the leg is straight.
				const FVector Hip = Rig.World[Thigh].GetLocation();
				const FVector Line = (Ankles[Side] - Hip).GetSafeNormal();
				const FVector Knee = Rig.World[Calf].GetLocation() - Hip;
				const FVector Pole = Knee - Line * FVector::DotProduct(Knee, Line) + AxisForward * 4.0;
				Rig.Reach(Thigh, Calf, FootBones[Side], Ankles[Side] + FVector(0.0, 0.0, Request.FootOffset[Side] * Request.FootWeight), Pole, 1.f, true);
			}
		}
	}

	for (const bool bLeft : { false, true })
	{
		const FAOEHandTarget& Hand = bLeft ? Request.LeftHand : Request.RightHand;
		const int32 Upper = FindBone(Bones, bLeft ? TEXT("upperarm_l") : TEXT("upperarm_r"));
		const int32 Lower = FindBone(Bones, bLeft ? TEXT("lowerarm_l") : TEXT("lowerarm_r"));
		const int32 End = FindBone(Bones, bLeft ? TEXT("hand_l") : TEXT("hand_r"));
		Rig.Reach(Upper, Lower, End, Hand.Location, Hand.Pole, Hand.Weight, false);
		if (Request.GripPalm.IsNearlyZero() || Hand.Shaft.IsNearlyZero() || Hand.Weight <= 0.01f || Upper == INDEX_NONE || Lower == INDEX_NONE || End == INDEX_NONE)
		{
			continue;
		}
		// A bare hand closes round the shaft: the palm goes to the staff, not the wrist, and the fist turns until the staff runs through it.
		const FVector Mirror(bLeft ? 1.0 : -1.0, 1.0, 1.0);
		const FQuat Unturned = RestOf(Bones, End).GetRotation().Inverse();
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			const FQuat Since = Rig.World[End].GetRotation() * Unturned;
			const FVector Across = Since.RotateVector(Request.GripAcross * Mirror);
			const FVector Shaft = FVector::DotProduct(Across, Hand.Shaft) < 0.0 ? -Hand.Shaft : Hand.Shaft;
			FQuat Round = FQuat::FindBetweenNormals(Across, Shaft);
			// No wrist bends further than this. Past it the staff slants a little in the fist instead.
			const double Angle = Round.GetAngle();
			constexpr double Most = 1.15;
			Round = FQuat::Slerp(FQuat::Identity, Round, (Angle > Most ? Most / Angle : 1.0) * Hand.Weight);
			const FQuat Turned = Round * Rig.World[End].GetRotation();
			const FVector Palm = (Turned * Unturned).RotateVector(Request.GripPalm * Mirror);
			Rig.Reach(Upper, Lower, End, Hand.Location - Palm, Hand.Pole, Hand.Weight, false);
			Rig.SetWorldRotation(End, Turned);
		}
	}

	for (const TPair<FName, FTransform>& Piece : Request.Floating)
	{
		const int32 Bone = FindBone(Bones, Piece.Key);
		if (Bone == INDEX_NONE)
		{
			continue;
		}
		FTransform Placed = Rig.World[Bone];
		// The offset is given facing forwards, so it has to follow the chest round.
		const int32 Chest = Rig.Parent[Bone];
		const FQuat ChestTurn = Chest == INDEX_NONE ? FQuat::Identity
			: Rig.World[Chest].GetRotation() * FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones.GetReferenceSkeleton(), Bones.MakeMeshPoseIndex(FCompactPoseBoneIndex(Chest)).GetInt()).GetRotation().Inverse();
		Placed.AddToTranslation(ChestTurn.RotateVector(Piece.Value.GetLocation()));
		Placed.SetRotation(ChestTurn * Piece.Value.GetRotation() * ChestTurn.Inverse() * Placed.GetRotation());
		Rig.Local[Bone] = Chest == INDEX_NONE ? Placed : Placed.GetRelativeTransform(Rig.World[Chest]);
		Rig.Refresh(Bone);
	}

	if (Request.Limp > 0.001f)
	{
		LetGo(Rig, Bones);
	}
	if (bBody || Request.Body.bCloth)
	{
		MoveCloth(Rig, Bones);
	}

	for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
	{
		Output.Pose[Index] = Rig.Local[Index.GetInt()];
	}
	Output.Pose.NormalizeRotations();
	return true;
}

// ---------------------------------------------------------------- A body with weight

namespace
{
	/** Lets go of a difference without a jolt: it keeps its speed and settles in about twice HalfLife. */
	void Settle(FVector& Value, FVector& Speed, double HalfLife, double Step)
	{
		const double Y = 2.0 * HalfLn / HalfLife;
		const FVector J = Speed + Value * Y;
		const double Fade = FMath::Exp(-Y * Step);
		Value = (Value + J * Step) * Fade;
		Speed = (Speed - J * Y * Step) * Fade;
	}

	FVector Difference(const FQuat& From, const FQuat& To)
	{
		FQuat Turn = To * From.Inverse();
		Turn.EnforceShortestArcWith(FQuat::Identity);
		return Turn.ToRotationVector();
	}
}

void FAOEAnimInstanceProxy::SampleClip(const FPoseContext& Like, const UAnimSequence* Clip, float Time, bool bLoop, TArray<FTransform>& Out) const
{
	FPoseContext Played(Like);
	Played.ResetToRefPose();
	FAnimationPoseData PoseData(Played);
	const FAnimExtractContext Context(static_cast<double>(Time), false, FDeltaTimeRecord(), bLoop);
	Clip->GetAnimationPose(PoseData, Context);
	Out.SetNumUninitialized(Played.Pose.GetNumBones(), EAllowShrinking::No);
	for (const FCompactPoseBoneIndex Index : Played.Pose.ForEachBoneIndex())
	{
		Out[Index.GetInt()] = Played.Pose[Index];
	}
	// The way he travels belongs to the capsule.
	Out[0] = Played.Pose.GetRefPose(FCompactPoseBoneIndex(0));
}

void FAOEAnimInstanceProxy::EvaluateBase(FPoseContext& Output)
{
	const FAOEBodyRequest& Body = Request.Body;
	const double Step = FMath::Max(static_cast<double>(Body.Delta), 0.0005);
	TArray<FTransform> Now;
	SampleClip(Output, Body.Clip, Body.Time, Body.bLoop, Now);
	const int32 Num = Now.Num();
	const int32 Pelvis = FindBone(Output.Pose.GetBoneContainer(), TEXT("pelvis"));
	if (Was.Num() != Num || Before.Num() != Num)
	{
		Was = Now;
		Before = Now;
		Off.Init(FVector::ZeroVector, Num);
		OffSpeed.Init(FVector::ZeroVector, Num);
		HipOff = HipOffSpeed = FVector::ZeroVector;
		Switched = Body.Switch;
	}
	if (Switched != Body.Switch)
	{
		Switched = Body.Switch;
		TArray<FTransform> Earlier;
		SampleClip(Output, Body.Clip, FMath::Max(0.f, Body.Time - static_cast<float>(Step)), Body.bLoop, Earlier);
		for (int32 Index = 1; Index < Num; ++Index)
		{
			Off[Index] = Difference(Now[Index].GetRotation(), Was[Index].GetRotation());
			OffSpeed[Index] = ((Difference(Before[Index].GetRotation(), Was[Index].GetRotation()) - Difference(Earlier[Index].GetRotation(), Now[Index].GetRotation())) * (0.5 / Step)).GetClampedToMaxSize(4.0);
		}
		HipOff = Was[Pelvis].GetLocation() - Now[Pelvis].GetLocation();
		HipOffSpeed = ((Was[Pelvis].GetLocation() - Before[Pelvis].GetLocation() - Now[Pelvis].GetLocation() + Earlier[Pelvis].GetLocation()) * (0.5 / Step)).GetClampedToMaxSize(50.0);
	}
	Swap(Was, Before);
	for (int32 Index = 0; Index < Num; ++Index)
	{
		if (Index > 0)
		{
			Settle(Off[Index], OffSpeed[Index], 0.12, Step);
			Now[Index].SetRotation((FQuat::MakeFromRotationVector(Off[Index]) * Now[Index].GetRotation()).GetNormalized());
		}
		if (Index == Pelvis)
		{
			Settle(HipOff, HipOffSpeed, 0.12, Step);
			Now[Index].AddToTranslation(HipOff);
		}
		Output.Pose[FCompactPoseBoneIndex(Index)] = Now[Index];
	}
	Was = MoveTemp(Now);
}

bool FAOEAnimInstanceProxy::HoldFeet(FAOERig& Rig, const FBoneContainer& Bones)
{
	const int32 Pelvis = FindBone(Bones, TEXT("pelvis"));
	const double Upright = Pelvis == INDEX_NONE ? 0.0 : Rig.World[Pelvis].GetLocation().Z / FMath::Max(1.0, RestOf(Bones, Pelvis).GetLocation().Z);
	if (Upright < 0.50 || Rig.Parent[Pelvis] == INDEX_NONE)
	{
		// Down, or on the way there. The fall was recorded with its own feet.
		Feet[0] = Feet[1] = FAOEFootMemory();
		bFootLow[0] = bFootLow[1] = false;
		Crouch = 0.f;
		return false;
	}
	FVector Ankles[2], Knees[2];
	FQuat Soles[2];
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const int32 Foot = FindBone(Bones, FootNames[Side]);
		const int32 Calf = FindBone(Bones, CalfNames[Side]);
		const int32 Thigh = FindBone(Bones, ThighNames[Side]);
		if (Foot == INDEX_NONE || Calf == INDEX_NONE || Thigh == INDEX_NONE)
		{
			return false;
		}
		Ankles[Side] = Rig.World[Foot].GetLocation();
		Soles[Side] = Rig.World[Foot].GetRotation();
		const FVector Hip = Rig.World[Thigh].GetLocation();
		const FVector Line = (Ankles[Side] - Hip).GetSafeNormal();
		const FVector Knee = Rig.World[Calf].GetLocation() - Hip;
		Knees[Side] = Knee - Line * FVector::DotProduct(Knee, Line) + AxisForward * 4.0;
		// Two heights, so a foot near the line does not chatter.
		const double High = Ankles[Side].Z - RestOf(Bones, Foot).GetLocation().Z;
		bFootLow[Side] = High < (bFootLow[Side] ? 6.0 : 3.0);
	}
	FTransform Hips = Rig.World[Pelvis];
	Hips.AddToTranslation(FVector(0.0, 0.0, Request.HipDrop * Request.FootWeight));
	Rig.Local[Pelvis] = Hips.GetRelativeTransform(Rig.World[Rig.Parent[Pelvis]]);
	Rig.Refresh(Pelvis);
	PlantFeet(Rig, Bones, Ankles, Soles, Knees, bFootLow, Upright > 0.62);
	return true;
}

void FAOEAnimInstanceProxy::PlantFeet(FAOERig& Rig, const FBoneContainer& Bones, const FVector (&Ankles)[2], const FQuat (&Soles)[2], const FVector (&Knees)[2], const bool (&bDown)[2], bool bLock)
{
	const FAOEBodyRequest& Body = Request.Body;
	constexpr float StepSeconds = 0.24f;
	const float Step = Body.Delta;
	const double Turned = Body.ToWorld.Rotator().Yaw;
	FVector Goal[2];
	FQuat Sole[2];
	int32 Foot[2], Calf[2], Thigh[2];
	double Short = 0.0;

	for (int32 Side = 0; Side < 2; ++Side)
	{
		Foot[Side] = FindBone(Bones, FootNames[Side]);
		Calf[Side] = FindBone(Bones, CalfNames[Side]);
		Thigh[Side] = FindBone(Bones, ThighNames[Side]);
		const FTransform Rest = RestOf(Bones, Foot[Side]);
		const double AnkleHeight = Rest.GetLocation().Z;
		// The ball of the foot is what stays put: the heel is free to lift.
		const FVector ToBall = (Soles[Side] * Rest.GetRotation().Inverse()).RotateVector(FVector(0.0, 13.0, -AnkleHeight + 1.0));
		const FVector Pointing = (Soles[Side] * Rest.GetRotation().Inverse()).RotateVector(AxisForward);
		const double FootYaw = Turned + FMath::RadiansToDegrees(FMath::Atan2(Pointing.Y, Pointing.X));
		const FVector Ball = Body.ToWorld.TransformPosition(Ankles[Side] + ToBall);
		const FVector2D There(Ball);

		FAOEFootMemory& Memory = Feet[Side];
		const FAOEFootMemory& Other = Feet[1 - Side];
		const bool bWant = bLock && bDown[Side];
		if (FVector2D::Distance(There, Memory.At) > 200.0 && Memory.bLocked)
		{
			Memory = FAOEFootMemory(); // Moved by something other than his feet.
		}
		if (Memory.bLocked)
		{
			const FVector2D Miss = Memory.At - There;
			const double MissYaw = FMath::FindDeltaAngleDegrees(FootYaw, Memory.Yaw);
			// A leg at full stretch lets go of the ground rather than pulling him down to it.
			const FVector Hip = Rig.World[Thigh[Side]].GetLocation();
			const FVector Held = Body.ToWorld.InverseTransformPosition(Ball + FVector(Miss.X, Miss.Y, 0.0)) - ToBall;
			const double Leg = FVector::Dist(Hip, Rig.World[Calf[Side]].GetLocation()) + FVector::Dist(Rig.World[Calf[Side]].GetLocation(), Rig.World[Foot[Side]].GetLocation());
			const double Stretch = FVector::Dist(Hip, Held) - Leg;
			const double Strain = FMath::Max3(Miss.Length() / 17.0, FMath::Abs(MissYaw) / 32.0, Stretch / 5.0);
			if (!bWant || Strain > (Other.StepLeft > 0.f ? 1.9 : 1.0))
			{
				Memory.bLocked = false;
				Memory.Slip = Miss.GetClampedToMaxSize(40.0);
				Memory.SlipYaw = FMath::Clamp(MissYaw, -70.0, 70.0);
				// Still meant to be standing on it: pick it up and put it down in the right place.
				Memory.StepLeft = bWant ? StepSeconds : 0.f;
			}
		}
		if (!Memory.bLocked)
		{
			const double Fade = FMath::Exp(-static_cast<double>(Step) * HalfLn / 0.045);
			Memory.Slip *= Fade;
			Memory.SlipYaw *= Fade;
			Memory.StepLeft = FMath::Max(0.f, Memory.StepLeft - Step);
			if (bWant && Memory.StepLeft <= 0.f)
			{
				Memory.bLocked = true;
				Memory.At = There + Memory.Slip;
				Memory.Yaw = FootYaw + Memory.SlipYaw;
			}
		}
		const FVector2D Shift = Memory.bLocked ? Memory.At - There : Memory.Slip;
		const double ShiftYaw = Memory.bLocked ? FMath::FindDeltaAngleDegrees(FootYaw, Memory.Yaw) : Memory.SlipYaw;
		// A foot that is going somewhere near the ground is picked up, so it steps and never skates.
		const FVector2D Shown = There + Shift;
		const double Pace = Step > 0.0005f ? FVector2D::Distance(Shown, Memory.Shown) / Step : 0.0;
		Memory.Shown = Shown;
		const float Picked = Memory.bLocked ? 0.f : static_cast<float>(FMath::Clamp((Pace - 50.0) / 160.0, 0.0, 1.0) * FMath::Clamp(7.0 - (Body.ToWorld.InverseTransformPosition(Ball).Z), 0.0, 7.0));
		Memory.Picked = FMath::FInterpTo(Memory.Picked, Picked, Step, Picked > Memory.Picked ? 60.f : 20.f);
		const double Arc = FMath::Max<double>(Memory.Picked, Memory.StepLeft > 0.f ? 6.0 * FMath::Sin(UE_DOUBLE_PI * Memory.StepLeft / StepSeconds) : 0.0);

		Sole[Side] = FQuat(AxisUp, FMath::DegreesToRadians(ShiftYaw)) * Soles[Side];
		FVector BallHere = Body.ToWorld.InverseTransformPosition(Ball + FVector(Shift.X, Shift.Y, 0.0));
		BallHere.Z = FMath::Max(BallHere.Z, 0.5) + Arc + Request.FootOffset[Side] * Request.FootWeight;
		Goal[Side] = BallHere - FQuat(AxisUp, FMath::DegreesToRadians(ShiftYaw)).RotateVector(ToBall);

		// How far the hips have to come down for this leg to reach.
		const FVector Hip = Rig.World[Thigh[Side]].GetLocation();
		const double Leg = 0.985 * (FVector::Dist(Hip, Rig.World[Calf[Side]].GetLocation()) + FVector::Dist(Rig.World[Calf[Side]].GetLocation(), Rig.World[Foot[Side]].GetLocation()));
		const double Across = FVector2D::Distance(FVector2D(Hip), FVector2D(Goal[Side]));
		Short = FMath::Max(Short, Hip.Z - Goal[Side].Z - FMath::Sqrt(FMath::Max(0.0, Leg * Leg - Across * Across)));
	}

	Crouch = FMath::FInterpTo(Crouch, FMath::Clamp(static_cast<float>(Short), 0.f, 7.f), Step, Short > Crouch ? 24.f : 8.f);
	const int32 Pelvis = FindBone(Bones, TEXT("pelvis"));
	FTransform Hips = Rig.World[Pelvis];
	Hips.AddToTranslation(FVector(0.0, 0.0, -Crouch));
	Rig.Local[Pelvis] = Hips.GetRelativeTransform(Rig.World[Rig.Parent[Pelvis]]);
	Rig.Refresh(Pelvis);
	for (int32 Side = 0; Side < 2; ++Side)
	{
		Rig.Reach(Thigh[Side], Calf[Side], Foot[Side], Goal[Side], Knees[Side], 1.f, true);
		Rig.SetWorldRotation(Foot[Side], Sole[Side]);
		// The toes stay flat on the ground while the heel comes up, and hang with the foot in the air.
		const int32 Toe = FindBone(Bones, Side == 0 ? TEXT("ball_l") : TEXT("ball_r"));
		if (Toe != INDEX_NONE)
		{
			const FQuat Tilt = Sole[Side] * RestOf(Bones, Foot[Side]).GetRotation().Inverse();
			const FVector Ahead = Tilt.RotateVector(AxisForward);
			const float Pitch = static_cast<float>(FMath::Asin(FMath::Clamp(-Ahead.Z, -1.0, 1.0)));
			const float Near = 1.f - FMath::Clamp((static_cast<float>(Rig.World[Toe].GetLocation().Z) - Request.FootOffset[Side] - 3.5f) / 9.f, 0.f, 1.f);
			const FVector Hinge = Tilt.RotateVector(AxisLeft);
			Rig.Turn(Toe, FQuat(Hinge, FMath::Clamp(Pitch, 0.f, 0.8f) * Near));
		}
	}
}

void FAOEAnimInstanceProxy::LetGo(FAOERig& Rig, const FBoneContainer& Bones) const
{
	// The recordings end with an actor holding still: hands in the air, always the same. What has no strength in it lies on the ground.
	const int32 Hips = FindBone(Bones, TEXT("pelvis"));
	const int32 Chest = FindBone(Bones, TEXT("spine_03"));
	if (Hips == INDEX_NONE || Chest == INDEX_NONE)
	{
		return;
	}
	const double Weight = Request.Limp * (1.0 - FMath::SmoothStep(30.0, 62.0, Rig.World[Hips].GetLocation().Z));
	if (Weight <= 0.001)
	{
		return;
	}
	const FRandomStream Luck(Request.LimpSeed);
	const auto Drop = [&](const TCHAR* From, const TCHAR* To, double Floor, float Spread, double Outwards)
	{
		const double Aside = Luck.FRandRange(-Spread, Spread);
		const int32 Upper = FindBone(Bones, From);
		const int32 Lower = FindBone(Bones, To);
		if (Upper == INDEX_NONE || Lower == INDEX_NONE)
		{
			return;
		}
		const FVector At = Rig.World[Upper].GetLocation();
		const FVector Bone = Rig.World[Lower].GetLocation() - At;
		const double Length = FMath::Max(Bone.Length(), 1.0);
		const FVector Out = (At - Rig.World[Chest].GetLocation()).GetSafeNormal2D();
		const FVector Flat = FQuat(AxisUp, Aside).RotateVector((FVector(Bone.X, Bone.Y, 0.0) + Out * Length * Outwards).GetSafeNormal());
		if (Flat.IsNearlyZero())
		{
			return;
		}
		const double Fall = FMath::Clamp((Floor - At.Z) / Length, -0.94, 0.94);
		const FVector Wanted = Flat * FMath::Sqrt(1.0 - Fall * Fall) + AxisUp * Fall;
		Rig.Turn(Upper, FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Bone / Length, Wanted), Weight));
	};
	// Heights of the joints above the ground, in cm, when the flesh round them rests on it.
	Drop(TEXT("upperarm_l"), TEXT("lowerarm_l"), 6.0, 0.35f, 0.25);
	Drop(TEXT("upperarm_r"), TEXT("lowerarm_r"), 6.0, 0.35f, 0.25);
	Drop(TEXT("lowerarm_l"), TEXT("hand_l"), 4.5, 0.55f, 0.45);
	Drop(TEXT("lowerarm_r"), TEXT("hand_r"), 4.5, 0.55f, 0.45);
	Drop(TEXT("hand_l"), TEXT("middle_01_l"), 3.0, 0.30f, 0.0);
	Drop(TEXT("hand_r"), TEXT("middle_01_r"), 3.0, 0.30f, 0.0);
	Drop(TEXT("thigh_l"), TEXT("calf_l"), 10.0, 0.14f, 0.0);
	Drop(TEXT("thigh_r"), TEXT("calf_r"), 10.0, 0.14f, 0.0);
	Drop(TEXT("calf_l"), TEXT("foot_l"), 8.0, 0.22f, 0.0);
	Drop(TEXT("calf_r"), TEXT("foot_r"), 8.0, 0.22f, 0.0);
	const int32 Neck = FindBone(Bones, TEXT("neck_01"));
	const int32 Skull = FindBone(Bones, TEXT("head"));
	if (Neck != INDEX_NONE && Skull != INDEX_NONE)
	{
		// The head rolls to one side.
		const float Roll = Luck.FRandRange(0.35f, 0.85f) * (Luck.FRand() < 0.5f ? -1.f : 1.f);
		Rig.Turn(Skull, FQuat((Rig.World[Skull].GetLocation() - Rig.World[Neck].GetLocation()).GetSafeNormal(), Roll * Weight));
	}
}

void FAOEAnimInstanceProxy::MoveCloth(FAOERig& Rig, const FBoneContainer& Bones)
{
	const FAOEBodyRequest& Body = Request.Body;
	static const FName Strings[3][FAOEClothMemory::Most] =
	{
		{ TEXT("cape_1"), TEXT("cape_2"), TEXT("cape_3"), TEXT("cape_4") },
		{ TEXT("cape_l1"), TEXT("cape_l2"), TEXT("cape_l3"), TEXT("cape_l4") },
		{ TEXT("cape_r1"), TEXT("cape_r2"), TEXT("cape_r3"), TEXT("cape_r4") }
	};
	const int32 Pelvis = FindBone(Bones, TEXT("pelvis"));
	const FVector Hips = Rig.World[Pelvis].GetLocation();
	const FVector HipsRest = RestOf(Bones, Pelvis).GetLocation();
	FVector Leg[2][3];
	for (int32 Side = 0; Side < 2; ++Side)
	{
		Leg[Side][0] = Rig.World[FindBone(Bones, ThighNames[Side])].GetLocation();
		Leg[Side][1] = Rig.World[FindBone(Bones, CalfNames[Side])].GetLocation();
		Leg[Side][2] = Rig.World[FindBone(Bones, FootNames[Side])].GetLocation();
	}

	// Set down facing another way, as at the start of a shot: the cloth goes with him.
	const double Facing = Body.ToWorld.Rotator().Yaw;
	const bool bSpunRound = FMath::Abs(FMath::FindDeltaAngleDegrees(ClothYaw, Facing)) > 40.0;
	ClothYaw = Facing;

	for (int32 Which = 0; Which < 3; ++Which)
	{
		int32 Bone[FAOEClothMemory::Most];
		int32 Num = 0;
		while (Num < FAOEClothMemory::Most && (Bone[Num] = FindBone(Bones, Strings[Which][Num])) != INDEX_NONE)
		{
			++Num;
		}
		if (Num == 0)
		{
			continue;
		}
		// Where each weight hangs when nothing moves. The last bone has no child, so its hem is guessed.
		FVector Rest[FAOEClothMemory::Most + 1];
		for (int32 Index = 0; Index < Num; ++Index)
		{
			Rest[Index] = RestOf(Bones, Bone[Index]).GetLocation();
		}
		Rest[Num] = Rest[Num - 1] + (Num > 1 ? Rest[Num - 1] - Rest[Num - 2] : FVector(0.0, -4.0, -40.0));

		FAOEClothMemory& Memory = Cloth[Which];
		const FVector Top = Rig.World[Bone[0]].GetLocation();
		const FVector Anchor = Body.ToWorld.TransformPosition(Top);
		if (!Memory.bReady || FVector::Dist(Anchor, Memory.Anchor) > 200.0 || bSpunRound)
		{
			Memory.bReady = true;
			Memory.Anchor = Anchor;
			for (int32 Index = 0; Index < Num; ++Index)
			{
				Memory.Place[Index] = Body.ToWorld.TransformPosition(Top + Rest[Index + 1] - Rest[0]);
				Memory.Speed[Index] = FVector::ZeroVector;
			}
		}

		const int32 Steps = FMath::Clamp(FMath::CeilToInt(Body.Delta * 120.f), 1, 6);
		const double Step = FMath::Max(static_cast<double>(Body.Delta) / Steps, 0.0005);
		const FVector AnchorSpeed = (Anchor - Memory.Anchor) / (Step * Steps);
		for (int32 Pass = 1; Pass <= Steps; ++Pass)
		{
			FVector Above = FMath::Lerp(Memory.Anchor, Anchor, static_cast<double>(Pass) / Steps);
			for (int32 Index = 0; Index < Num; ++Index)
			{
				const FVector Old = Memory.Place[Index];
				FVector& Speed = Memory.Speed[Index];
				Speed += FVector(0.0, 0.0, -980.0) * Step;
				Speed += (Body.Wind - Speed) * (1.15 * Step);
				Speed += (AnchorSpeed - Speed) * (3.2 * Step);
				FVector Place = Old + Speed * Step;
				// Wool this heavy wants its own folds back.
				const FVector Home = Above + Body.ToWorld.TransformVectorNoScale(Rest[Index + 1] - Rest[Index]);
				Place += (Home - Place) * (3.0 * Step);

				// Never through his back or his legs.
				FVector Here = Body.ToWorld.InverseTransformPosition(Place);
				// Behind the hips below them, and along the line of his back above.
				double Behind = Hips.Y + (Rest[Index + 1].Y - HipsRest.Y) - (Index == 0 ? 13.0 : (Index == 1 ? 9.0 : 4.0));
				if (Here.Z > Hips.Z)
				{
					Behind = FMath::Lerp(Behind, Top.Y - 6.0, FMath::Clamp((Here.Z - Hips.Z) / FMath::Max(Top.Z - Hips.Z, 10.0), 0.0, 1.0));
				}
				for (const auto& L : Leg)
				{
					for (int32 Part = 0; Part < 2; ++Part)
					{
						const double High = L[Part].Z, Low = L[Part + 1].Z;
						if (Here.Z <= High && Here.Z > FMath::Min(Low, High - 1.0))
						{
							const double T = (High - Here.Z) / FMath::Max(High - Low, 1.0);
							const FVector At = FMath::Lerp(L[Part], L[Part + 1], T);
							if (FMath::Abs(Here.X - At.X) < 26.0)
							{
								Behind = FMath::Min(Behind, At.Y - 12.0);
							}
						}
					}
				}
				Here.Y = FMath::Min(Here.Y, Behind);
				Here.X = FMath::Clamp(Here.X, Top.X + Rest[Index + 1].X - Rest[0].X - 34.0, Top.X + Rest[Index + 1].X - Rest[0].X + 34.0);
				Here.Z = FMath::Max(Here.Z, 5.0);
				Place = Body.ToWorld.TransformPosition(Here);
				if (Which > 0 && Cloth[0].bReady)
				{
					// The sides are sewn to the middle: they may lag and ripple, but not come away.
					FVector Middle = RestOf(Bones, FindBone(Bones, TEXT("cape_1"))).GetLocation();
					const FVector Beside = Body.ToWorld.TransformVectorNoScale(FVector(Rest[Index + 1].X - Middle.X, 0.0, 0.0));
					const FVector Apart = Place - (Cloth[0].Place[FMath::Min(Index, FAOEClothMemory::Most - 1)] + Beside);
					Place -= Apart - Apart.GetClampedToMaxSize(9.0 + 4.0 * Index);
				}

				const double Length = FVector::Dist(Rest[Index], Rest[Index + 1]);
				FVector Hang = (Place - Above).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
				// Soaked wool never stands straight out.
				const double Most = -0.62 + 0.10 * Index;
				if (Hang.Z > Most)
				{
					const FVector Flat = FVector(Hang.X, Hang.Y, 0.0).GetSafeNormal();
					Hang = Flat * FMath::Sqrt(1.0 - Most * Most) + FVector(0.0, 0.0, Most);
				}
				Place = Above + Hang * Length;
				Speed = (Place - Old) / Step;
				Memory.Place[Index] = Place;
				Above = Place;
			}
		}
		Memory.Anchor = Anchor;

		for (int32 Index = 0; Index < Num; ++Index)
		{
			const FTransform Resting = RestOf(Bones, Bone[Index]);
			const FVector Hang = (Rig.World[Bone[Index]].GetRotation() * Resting.GetRotation().Inverse()).RotateVector(Rest[Index + 1] - Rest[Index]).GetSafeNormal();
			const FVector Want = (Body.ToWorld.InverseTransformPosition(Memory.Place[Index]) - Rig.World[Bone[Index]].GetLocation()).GetSafeNormal();
			Rig.Turn(Bone[Index], FQuat::FindBetweenNormals(Hang, Want));
		}
	}

	// The skirts of the coat are pushed by the thighs and hang back a little when he moves.
	float Swing[2];
	float Out[2];
	// All of it is reckoned from an upright man. Once he goes down, it is reckoned from his hips instead, or a lying man's skirts stand up in the air.
	const int32 Basin = FindBone(Bones, TEXT("pelvis"));
	FQuat Down = FQuat::Identity;
	if (Basin != INDEX_NONE)
	{
		const FQuat Turned = Rig.World[Basin].GetRotation() * RestOf(Bones, Basin).GetRotation().Inverse();
		const double Tilt = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Turned.RotateVector(FVector::UpVector).Z, -1.0, 1.0)));
		Down = FQuat::Slerp(FQuat::Identity, Turned, FMath::SmoothStep(35.0, 62.0, Tilt));
	}
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FVector Way = Down.UnrotateVector((Leg[Side][1] - Leg[Side][0]).GetSafeNormal());
		Swing[Side] = static_cast<float>(FMath::Atan2(Way.Y, FMath::Max(-Way.Z, 0.05)));
		Out[Side] = static_cast<float>(FMath::Atan2(Way.X, FMath::Max(-Way.Z, 0.05)));
	}
	const FVector Going = Body.ToWorld.InverseTransformVectorNoScale(Body.Wind) - Body.ToWorld.InverseTransformVectorNoScale((Cloth[0].bReady ? Cloth[0].Speed[0] : FVector::ZeroVector));
	const float Drag = FMath::Clamp(static_cast<float>(Going.Y) * 0.00035f, -0.22f, 0.12f);
	const FVector4f Want = FVector4f(
		// Sitting, it lies along the thighs; walking, it lags behind them.
		FMath::Max(FMath::Max(Swing[0], Swing[1]) * (0.78f + 0.22f * FMath::Clamp((FMath::Min(Swing[0], Swing[1]) - 0.7f) * 3.f, 0.f, 1.f)), 0.f) + FMath::Min(Drag, 0.f) * 0.2f,
		FMath::Min(FMath::Min(Swing[0], Swing[1]) * 0.80f, 0.f) + Drag,
		(Swing[0] + Drag) * 0.55f,
		(Swing[1] + Drag) * 0.55f) * Body.SkirtGive;
	RobeSpeed += ((Want - Robe) * 210.f - RobeSpeed * 19.f) * Body.Delta;
	Robe += RobeSpeed * Body.Delta;
	const auto Turn = [&Rig, &Bones, &Down](const TCHAR* Name, const FQuat& By) { Rig.Turn(FindBone(Bones, Name), Down * By * Down.Inverse()); };
	Turn(TEXT("robe_f"), Bow(-Robe.X));
	Turn(TEXT("robe_b"), Bow(-Robe.Y));
	Turn(TEXT("robe_l"), Bow(-Robe.Z) * Tip(FMath::Clamp(Out[0], 0.f, 0.5f) * 0.7f));
	Turn(TEXT("robe_r"), Bow(-Robe.W) * Tip(FMath::Clamp(Out[1], -0.5f, 0.f) * 0.7f));
}

FAnimInstanceProxy* UAOEAnimInstance::CreateAnimInstanceProxy()
{
	return new FAOEAnimInstanceProxy(this);
}

void UAOEAnimInstance::PlayAction(FName Name, float Rate, float BlendIn, float BlendOut, EAOEBodyMask Mask, float Weight, float StartAt, bool bHoldAtEnd)
{
	const UAnimSequence* Sequence = Motions ? Motions->Find(Name) : nullptr;
	if (!Sequence)
	{
		return;
	}
	if (Action.Sequence)
	{
		Fading = Action;
		Fading.bLeaving = true;
		Fading.BlendOut = FMath::Max(BlendIn, 0.05f);
	}
	Action = FAction();
	Action.Sequence = Sequence;
	Action.Name = Name;
	Action.Time = StartAt;
	Action.Rate = Rate;
	Action.BlendIn = BlendIn;
	Action.BlendOut = BlendOut;
	Action.Mask = Mask;
	Action.Peak = Weight;
	Action.bHold = bHoldAtEnd;
}

void UAOEAnimInstance::StopAction(float BlendOut)
{
	Action.BlendOut = BlendOut;
	Action.bLeaving = true;
}

void UAOEAnimInstance::Jolt(const FVector& WorldDirection, float Strength)
{
	if (const USkeletalMeshComponent* Mesh = GetSkelMeshComponent())
	{
		const FVector Local = Mesh->GetComponentTransform().InverseTransformVectorNoScale(WorldDirection);
		SwayVelocity.X = FMath::Clamp(SwayVelocity.X + static_cast<float>(Local.Y) * Strength, -11.f, 11.f);
		SwayVelocity.Y = FMath::Clamp(SwayVelocity.Y - static_cast<float>(Local.X) * Strength, -11.f, 11.f);
	}
}

void UAOEAnimInstance::Flinch(FName Bone, const FVector& WorldDirection, float Force)
{
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	if (!Mesh)
	{
		return;
	}
	const float Hard = FMath::Clamp(Force, 0.f, 1.f);
	const FVector Local = Mesh->GetComponentTransform().InverseTransformVectorNoScale(WorldDirection).GetSafeNormal();
	Jolt(WorldDirection, 3.5f + 8.f * Hard);

	const FString Name = Bone.ToString();
	const bool bLeft = Name.EndsWith(TEXT("_l"));
	int32 Part = INDEX_NONE;
	if (Name.StartsWith(TEXT("head")) || Name.StartsWith(TEXT("neck")))
	{
		Part = Head;
	}
	else if (Name.Contains(TEXT("arm")) || Name.StartsWith(TEXT("hand")) || Name.StartsWith(TEXT("clavicle")))
	{
		Part = bLeft ? LeftArm : RightArm;
	}
	else if (Name.StartsWith(TEXT("thigh")) || Name.StartsWith(TEXT("calf")) || Name.StartsWith(TEXT("foot")))
	{
		Part = Legs;
	}
	const FVector2f Kick = FVector2f(static_cast<float>(Local.Y), -static_cast<float>(Local.X)) * (5.f + 9.f * Hard);
	for (int32 Index = 0; Index < Parts; ++Index)
	{
		// The struck part takes it all. The rest are dragged along, never quite the same way twice.
		const float Share = Index == Part ? 1.f : FMath::FRandRange(0.12f, 0.40f);
		PartVelocity[Index] += Kick * Share;
	}
	// A blow on one side turns the whole trunk.
	const float Side = Part == LeftArm ? 1.f : (Part == RightArm ? -1.f : FMath::FRandRange(-0.6f, 0.6f));
	WringVelocity += -static_cast<float>(Local.Y) * Side * (3.f + 6.f * Hard);

	SinceHurt = 0.f;
	Fold = FMath::Max(FoldNow * 0.6f, 0.16f + 0.42f * Hard);
	FoldWay = Local.Y > 0.25 ? -0.65f : 1.f;
}

void UAOEAnimInstance::SetFloating(TArrayView<const TPair<FName, FTransform>> Pieces)
{
	Pending.Floating.Reset();
	Pending.Floating.Append(Pieces.GetData(), Pieces.Num());
}

void UAOEAnimInstance::GoLimp(int32 Seed, float After)
{
	bLimp = true;
	LimpSeed = Seed;
	LimpWait = After;
	LimpRate = 2.4f;
	LimpNow = After > 0.f ? LimpNow : 1.f;
}

void UAOEAnimInstance::WakeUp(float Seconds)
{
	bLimp = false;
	LimpRate = 1.f / FMath::Max(Seconds, 0.001f);
}

void UAOEAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	const float Step = FMath::Min(DeltaSeconds, 0.05f);
	Life += Step;
	Pending.Layers.Reset();
	Pending.Turns.Reset();

	if (Library)
	{
		UpdateMoves(Step);
	}
	else
	{
		UpdateLocomotion(Step);
		UpdateRags(DeltaSeconds);
	}

	for (FAction* Each : { &Fading, &Action })
	{
		if (!Each->Sequence)
		{
			continue;
		}
		const float Length = Each->Sequence->GetPlayLength();
		Each->Time += FMath::Min(DeltaSeconds, 0.25f) * Each->Rate; // In step with the staff, whatever the frame rate.
		if (!Each->bHold && Each->Time > Length - Each->BlendOut * Each->Rate)
		{
			Each->bLeaving = true;
		}
		Each->Time = FMath::Min(Each->Time, Length - 0.001f);
		// What goes stays until what comes has covered it. If both changed places at once, the standing man underneath would show through in the middle of a fall or between two blows.
		const bool bCovered = Each == &Fading && Action.Sequence && !Action.bLeaving && Action.Mask == Fading.Mask && Action.Weight < 1.f;
		const float Target = bCovered ? Each->Weight : Each->bLeaving ? 0.f : 1.f;
		Each->Weight = FMath::FInterpConstantTo(Each->Weight, Target, Step, 1.f / FMath::Max(Each->bLeaving ? Each->BlendOut : Each->BlendIn, 0.01f));
		if (Each->bLeaving && Each->Weight <= 0.f)
		{
			*Each = FAction();
			continue;
		}
		Pending.Layers.Add({ Each->Sequence, Each->Time, Ease(Each->Weight) * Each->Peak, Each->Mask, false });
	}

	// Blows: a stiff spring, so a hit reads at once and is gone in half a second.
	SwayVelocity += (Sway * -150.f - SwayVelocity * 13.f) * Step;
	Sway += SwayVelocity * Step;

	for (int32 Index = 0; Index < Parts; ++Index)
	{
		PartVelocity[Index] += (PartSway[Index] * -130.f - PartVelocity[Index] * 10.f) * Step;
		PartSway[Index] += PartVelocity[Index] * Step;
	}
	WringVelocity += (Wring * -95.f - WringVelocity * 10.f) * Step;
	Wring += WringVelocity * Step;
	// The fold waits for the knock to pass, holds a moment, and lets go slowly.
	SinceHurt += Step;
	const float Wanted = SinceHurt < 0.07f ? 0.f : (SinceHurt < 0.30f ? Fold : 0.f);
	FoldNow = FMath::FInterpTo(FoldNow, Wanted, Step, Wanted > FoldNow ? 15.f : 3.4f);

	const auto Add = [this](const TCHAR* Bone, const FQuat& Turn) { Pending.Turns.Add({ FName(Bone), Turn }); };
	Look += (LookWanted - Look) * FMath::Min(1.f, Step * 5.f);
	if (!Look.IsNearlyZero(0.002f))
	{
		Add(TEXT("spine_03"), Twist(Look.X * 0.18f));
		Add(TEXT("neck_01"), Twist(Look.X * 0.32f) * Bow(Look.Y * 0.4f));
		Add(TEXT("head"), Twist(Look.X * 0.40f) * Bow(Look.Y * 0.6f));
	}
	Add(TEXT("spine_01"), Twist(SpineTwist * 0.45f) * Bow(SpineLean * 0.55f + LeanForward * 0.65f + Sway.X * 0.55f) * Tip(LeanSide + Sway.Y * 0.55f));
	Add(TEXT("spine_02"), Twist(SpineTwist * 0.40f) * Bow(SpineLean * 0.55f));
	Add(TEXT("spine_03"), Twist(SpineTwist * 0.25f + FMath::Clamp(TurnRate * 0.035f, -0.22f, 0.22f)) * Bow(Sway.X * 0.5f));
	// The head stays on what he is looking at while the body works under it.
	Add(TEXT("head"), Twist(-SpineTwist * 0.85f + FMath::Clamp(TurnRate * 0.05f, -0.30f, 0.30f)) * Bow(-SpineLean * 0.7f - LeanForward * 0.6f - SwayVelocity.X * 0.035f) * Tip(-LeanSide * 0.6f - SwayVelocity.Y * 0.035f));
	Add(TEXT("pelvis"), Bow(LeanForward * 0.35f));
	if (Library)
	{
		// Hips lead, and the way his legs really go is shared between hips and shoulders.
		Add(TEXT("pelvis"), Twist(HipTwist) * FQuat(AxisUp, WayTurn * 0.55f));
		Add(TEXT("spine_02"), FQuat(AxisUp, WayTurn * -0.30f));
		Add(TEXT("spine_03"), FQuat(AxisUp, WayTurn * -0.25f));
	}
	else if (Gait > 0.05f)
	{
		const float Swing = FMath::Sin(Phase * UE_TWO_PI) * Gait * (0.05f + 0.05f * RunAlpha);
		Add(TEXT("pelvis"), Twist(Swing));
		Add(TEXT("spine_02"), Twist(Swing * -1.9f));
		Add(TEXT("head"), Twist(Swing * 0.9f));
	}
	if (FMath::Abs(FoldNow) > 0.002f || SinceHurt < 1.5f)
	{
		const float Bend = FoldNow * FoldWay;
		Add(TEXT("pelvis"), Bow(Bend * 0.22f) * Twist(Wring * 0.25f));
		Add(TEXT("spine_01"), Bow(Bend * 0.55f) * Twist(Wring * 0.35f));
		Add(TEXT("spine_02"), Bow(Bend * 0.50f) * Twist(Wring * 0.40f));
		Add(TEXT("clavicle_l"), Bow(Bend * 0.30f));
		Add(TEXT("clavicle_r"), Bow(Bend * 0.30f));
		Add(TEXT("neck_01"), Bow(PartSway[Head].X * 0.7f + Bend * 0.25f) * Tip(PartSway[Head].Y * 0.7f));
		Add(TEXT("head"), Bow(PartSway[Head].X * 0.8f + Bend * 0.20f) * Tip(PartSway[Head].Y * 0.8f) * Twist(Wring * -0.6f));
		Add(TEXT("upperarm_l"), Bow(PartSway[LeftArm].X * 1.1f) * Tip(PartSway[LeftArm].Y * 1.1f));
		Add(TEXT("lowerarm_l"), Bow(PartSway[LeftArm].X * 0.8f));
		Add(TEXT("upperarm_r"), Bow(PartSway[RightArm].X * 1.1f) * Tip(PartSway[RightArm].Y * 1.1f));
		Add(TEXT("lowerarm_r"), Bow(PartSway[RightArm].X * 0.8f));
		Add(TEXT("thigh_l"), Bow(PartSway[Legs].X * 0.35f));
		Add(TEXT("thigh_r"), Bow(PartSway[Legs].X * 0.20f));
	}
	LimpWait -= Step;
	LimpNow = FMath::FInterpConstantTo(LimpNow, bLimp && LimpWait <= 0.f ? 1.f : (bLimp ? LimpNow : 0.f), Step, LimpRate);
	Pending.Limp = Ease(LimpNow);
	Pending.LimpSeed = LimpSeed;
	// The dead do not breathe. A sleeper does.
	const float Breath = FMath::Sin(Life * (1.5f + 1.2f * RunAlpha)) * (1.f - 0.5f * Gait) * (bLimp && LimpSeed != 0 ? 1.f - LimpNow : 1.f);
	// Under plate a breath shows in the shoulders before it shows in the chest.
	const float Deep = Library ? 1.7f : 1.f;
	Add(TEXT("spine_02"), Bow(-0.012f * Deep * Breath));
	Add(TEXT("spine_03"), Bow(-0.016f * Deep * Breath));
	Add(TEXT("head"), Bow(0.024f * Deep * Breath));
	if (Library)
	{
		const float Raised = 0.035f * FMath::Sin(Life * (1.5f + 1.2f * RunAlpha) - 0.35f) * (1.f - 0.5f * Gait);
		Add(TEXT("clavicle_l"), Tip(-Raised));
		Add(TEXT("clavicle_r"), Tip(Raised));
	}

	UpdateFeet(Step);
	Pending.GripPalm = GripPalm;
	Pending.GripAcross = GripAcross;
	Pending.RightHand = RightHand;
	Pending.LeftHand = LeftHand;
	GetProxyOnGameThread<FAOEAnimInstanceProxy>().Request = Pending;
}

void UAOEAnimInstance::UpdateLocomotion(float DeltaSeconds)
{
	const APawn* Pawn = TryGetPawnOwner();
	const FVector Velocity = Pawn ? Pawn->GetVelocity() : FVector::ZeroVector;
	const float Speed = static_cast<float>(Velocity.Size2D());
	const float Yaw = Pawn ? FMath::DegreesToRadians(static_cast<float>(Pawn->GetActorRotation().Yaw)) : 0.f;
	if (!bStarted)
	{
		bStarted = true;
		LastYaw = Yaw;
		LastVelocity = Velocity;
	}

	// Unreal's yaw grows to the right, and these angles grow to the left.
	const float Turned = -FMath::FindDeltaAngleRadians(LastYaw, Yaw) / FMath::Max(DeltaSeconds, 0.001f);
	LastYaw = Yaw;
	TurnRate = FMath::Lerp(TurnRate, Turned, FMath::Min(1.f, DeltaSeconds * 10.f));

	// Turning on the spot takes small steps, or the feet would skate round.
	const float Shuffle = Speed < 40.f ? FMath::Clamp(FMath::Abs(TurnRate) / 5.f, 0.f, 1.f) : 0.f;
	const bool bMoving = Speed > 40.f;
	Gait += (FMath::Max(bMoving ? 1.f : 0.f, Shuffle * 0.55f) - Gait) * FMath::Min(1.f, DeltaSeconds * (bMoving ? 10.f : 7.f));
	RunAlpha += (Ease((Speed - RunSpeed * 0.45f) / (RunSpeed * 0.55f)) - RunAlpha) * FMath::Min(1.f, DeltaSeconds * 8.f);
	const float Stride = FMath::Lerp(WalkStride, RunStride, RunAlpha) * 100.f;
	Phase = FMath::Frac(Phase + DeltaSeconds * FMath::Max(FMath::Min(2.f, Speed / FMath::Max(Stride, 1.f)), Shuffle * 1.1f));

	const FVector Acceleration = (Velocity - LastVelocity) / FMath::Max(DeltaSeconds, 0.001f);
	LastVelocity = Velocity;
	const FVector Facing = Pawn ? Pawn->GetActorForwardVector() : FVector::ForwardVector;
	const float Push = static_cast<float>(FVector::DotProduct(Acceleration, Facing)) * 0.01f;
	LeanForward = FMath::Lerp(LeanForward, FMath::Clamp(Push * 0.011f, -0.20f, 0.17f) + 0.05f * Gait * RunAlpha, FMath::Min(1.f, DeltaSeconds * 9.f));
	LeanSide = FMath::Lerp(LeanSide, FMath::Clamp(-TurnRate * Speed * 0.01f * 0.012f, -0.20f, 0.20f), FMath::Min(1.f, DeltaSeconds * 7.f));

	const auto Cycle = [this](FName Name, float At, float Weight)
	{
		if (const UAnimSequence* Sequence = Motions ? Motions->Find(Name) : nullptr)
		{
			const float Length = Sequence->GetPlayLength();
			Pending.Layers.Add({ Sequence, FMath::Fmod(At * Length, Length), Weight, EAOEBodyMask::Full, true });
		}
	};
	const UAnimSequence* Idle = Motions ? Motions->Find(IdleName) : nullptr;
	Cycle(IdleName, Idle ? Life / Idle->GetPlayLength() : 0.f, 1.f);
	Cycle(WalkName, Phase, Gait);
	Cycle(RunName, Phase, Gait * RunAlpha);
}

void UAOEAnimInstance::UpdateFeet(float DeltaSeconds)
{
	const ACharacter* Character = Cast<ACharacter>(TryGetPawnOwner());
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	const bool bGrounded = Character && Mesh && Character->GetCharacterMovement()->IsMovingOnGround();
	Pending.FootWeight = FMath::FInterpTo(Pending.FootWeight, bGrounded ? 1.f : 0.f, DeltaSeconds, 10.f);
	if (!bGrounded)
	{
		bFootDown[0] = bFootDown[1] = false;
		Pending.Body.bFeet = false;
		return;
	}

	static const FName Feet[2] = { TEXT("foot_l"), TEXT("foot_r") };
	const double Floor = Character->GetActorLocation().Z - Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEFoot), false, Character);
	float Lowest = 0.f;
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FVector Ankle = Mesh->GetBoneLocation(Feet[Side]);
		FHitResult Hit;
		float Wanted = 0.f;
		if (GetWorld()->LineTraceSingleByChannel(Hit, FVector(Ankle.X, Ankle.Y, Floor + 45.0), FVector(Ankle.X, Ankle.Y, Floor - 45.0), ECC_Visibility, Params))
		{
			Wanted = FMath::Clamp(static_cast<float>(Hit.ImpactPoint.Z - Floor), -35.f, 35.f);
		}
		FootOffset[Side] = FMath::FInterpTo(FootOffset[Side], Wanted, DeltaSeconds, 16.f);
		Pending.FootOffset[Side] = FootOffset[Side];
		Lowest = FMath::Min(Lowest, FootOffset[Side]);

		// Two heights, so a foot resting near the line does not chatter.
		const float Height = static_cast<float>(Ankle.Z - Floor) - FootOffset[Side];
		if (!bFootDown[Side] && Height < 14.f)
		{
			bFootDown[Side] = true;
			if (Gait > 0.3f && OnFootstep)
			{
				OnFootstep(Side, FVector(Ankle.X, Ankle.Y, Floor + FootOffset[Side]));
			}
		}
		else if (bFootDown[Side] && Height > 18.f)
		{
			bFootDown[Side] = false;
		}
	}
	HipDrop = FMath::FInterpTo(HipDrop, Lowest, DeltaSeconds, 11.f);
	Pending.HipDrop = HipDrop;
	Pending.Body.bFeet = bHoldsFeet;
	Pending.Body.Delta = FMath::Min(DeltaSeconds, 0.05f);
	Pending.Body.ToWorld = Mesh->GetComponentTransform();
}

float UAOEAnimInstance::GetIdleTime() const
{
	const UAnimSequence* Idle = Motions ? Motions->Find(IdleName) : nullptr;
	return Idle ? FMath::Fmod(Life, FMath::Max(Idle->GetPlayLength(), 0.1f)) : 0.f;
}

void UAOEAnimInstance::UpdateRags(float DeltaSeconds)
{
	static const FName Hem(TEXT("robe_b"));
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	FAOEBodyRequest& Body = Pending.Body;
	Body.bCloth = Mesh && Mesh->GetBoneIndex(Hem) != INDEX_NONE && DeltaSeconds > UE_SMALL_NUMBER;
	if (Body.bCloth)
	{
		Body.Delta = FMath::Min(DeltaSeconds, 0.05f);
		Body.ToWorld = Mesh->GetComponentTransform();
		Body.Wind = UAOEWeatherSubsystem::GetWind(this) + FVector(FMath::Sin(Life * 0.6f) * 12.0, FMath::Cos(Life * 0.43f) * 10.0, 0.0);
	}
}

bool UAOEAnimInstance::SetMoves(const UAOEMotionSet* InMoves)
{
	Library = InMoves && !InMoves->IsEmpty() ? FAOEMoveLibrary::For(*InMoves) : nullptr;
	if (Library && Library->NumMoments() == 0)
	{
		Library = nullptr;
	}
	MoveSet = Library ? InMoves : nullptr;
	MoveClip = INDEX_NONE;
	return Library.IsValid();
}

void UAOEAnimInstance::UpdateMoves(float DeltaSeconds)
{
	const ACharacter* Him = Cast<ACharacter>(TryGetPawnOwner());
	USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	const UCharacterMovementComponent* Legs = Him ? Him->GetCharacterMovement() : nullptr;
	if (!Legs || !Mesh)
	{
		return;
	}
	const FVector2D Velocity(Him->GetVelocity());
	const float CapsuleYaw = FMath::DegreesToRadians(static_cast<float>(Him->GetActorRotation().Yaw));
	// Set down somewhere else, or turned in a single frame by something other than his own legs.
	const bool bPlaced = FMath::Abs(FMath::FindDeltaAngleRadians(LastYaw, CapsuleYaw)) > (Legs->bOrientRotationToMovement ? 0.9f : 1.7f) && LungeLeft <= 0.f;
	if (!bStarted || bPlaced || FVector::DistSquared(LastVelocity, Him->GetActorLocation()) > 250.0 * 250.0)
	{
		bStarted = true;
		BodyYaw = LastYaw = CapsuleYaw;
		Momentum = Velocity;
	}
	LastVelocity = Him->GetActorLocation(); // Here it keeps the last place, to notice being moved.
	const bool bLunging = LungeLeft > 0.f;
	LungeLeft = FMath::Max(0.f, LungeLeft - DeltaSeconds);

	// The body is slower to change its mind than the capsule.
	const FVector2D OldMomentum = Momentum;
	Momentum += (Velocity - Momentum).GetClampedToMaxSize(bLunging ? 1.e6 : 2100.0 * DeltaSeconds);
	const float Speed = static_cast<float>(Velocity.Size());

	const FVector2D Pushing(Legs->GetCurrentAcceleration());
	const bool bOrient = Legs->bOrientRotationToMovement;
	const FVector2D Wanted = bLunging ? Velocity : (Pushing.SizeSquared() > 1.0 ? Pushing.GetSafeNormal() * Legs->GetMaxSpeed() : FVector2D::ZeroVector);
	const float FacingGoal = bOrient && !Wanted.IsNearlyZero(5.0) ? static_cast<float>(FMath::Atan2(Wanted.Y, Wanted.X)) : CapsuleYaw;
	const float ToGo = FMath::FindDeltaAngleRadians(BodyYaw, FacingGoal);

	// What the next moments should look like, seen from the body. Component space is turned from facing by the mesh's own rest turn.
	const float RestYaw = FMath::DegreesToRadians(static_cast<float>(Him->GetBaseRotationOffsetRotator().Yaw));
	const FVector2D Across(FMath::Cos(BodyYaw + RestYaw), FMath::Sin(BodyYaw + RestYaw));
	const auto Seen = [&Across](const FVector2D& V) { return FVector2f(static_cast<float>(V.X * Across.X + V.Y * Across.Y), static_cast<float>(-V.X * Across.Y + V.Y * Across.X)); };
	FAOEMoveWish Wish;
	Wish.Velocity = Seen(Momentum);
	for (int32 Index = 0; Index < FAOEMoveWish::Ahead; ++Index)
	{
		const double T = FAOEMoveWish::Times[Index];
		const double Slow = HalfLn / 0.15;
		Wish.Place[Index] = Seen(Wanted * T + (Momentum - Wanted) * ((1.0 - FMath::Exp(-Slow * T)) / Slow));
		Wish.Facing[Index] = ToGo * (1.f - FMath::Exp(-static_cast<float>(T) * UE_LN2 / (bOrient ? 0.16f : 0.08f)));
	}

	SinceSearch += DeltaSeconds;
	const float WantedSpeed = static_cast<float>(Wanted.Size());
	const float Carried = static_cast<float>(Momentum.Size());
	const bool bWants = WantedSpeed > 5.f;
	const bool bNews = bWants != !LastWanted.IsNearlyZero(5.0) || FVector2D::Distance(Wanted, LastWanted) > 160.0 || bOrient != bLastOrient;
	const FAOEMoveClip* Playing = MoveClip != INDEX_NONE ? &Library->Clip(MoveClip) : nullptr;
	const bool bEnding = Playing && !Playing->bLoop && MoveTime > Playing->Length - 0.12f;
	// Pulled up: the stop is played out to its end, and then he stands.
	const bool bRestful = Playing && (Playing->bStop || EnumHasAnyFlags(Playing->Kind, EAOEMoveKind::Idle | EAOEMoveKind::StandTurn));
	const bool bSettling = bRestful && !bWants && Carried < 25.f && FMath::Abs(ToGo) < 0.5f;
	EAOEMoveKind Among;
	if (bLunging)
	{
		Among = EAOEMoveKind::Sprint;
	}
	else if (bWants)
	{
		Among = WantedSpeed > 620.f ? (EAOEMoveKind::Sprint | EAOEMoveKind::Run) : (WantedSpeed > 330.f ? EAOEMoveKind::Run : (WantedSpeed > 240.f ? (EAOEMoveKind::Run | EAOEMoveKind::Walk) : EAOEMoveKind::Walk));
	}
	else if (Carried > 60.f)
	{
		Among = Carried > 560.f ? (EAOEMoveKind::Sprint | EAOEMoveKind::Run) : (Carried > 260.f ? EAOEMoveKind::Run : (EAOEMoveKind::Run | EAOEMoveKind::Walk));
	}
	else
	{
		Among = EAOEMoveKind::Idle | EAOEMoveKind::StandTurn;
	}
	if (!bWants || Carried > WantedSpeed * 1.3f)
	{
		Among |= EAOEMoveKind::Stops;
	}
	const bool bWrong = Playing && bWants && (!EnumHasAnyFlags(Among, Playing->Kind) || (Playing->bStop && !EnumHasAnyFlags(Among, EAOEMoveKind::Stops)));
	if (!Playing || bEnding || (!bSettling && (SinceSearch > 0.13f || (bNews && SinceSearch > 0.04f))))
	{
		int32 Next = MoveClip;
		float At = MoveTime;
		// Standing still, nothing that walks may go on playing.
		const bool bLeave = bEnding || bWrong || (!bWants && Carried < 25.f && !bRestful);
		bool bFound = Library->Search(Wish, Among, MoveClip, MoveTime, bLeave, Next, At);
		if (!bFound && bLeave)
		{
			// Nothing of the right kind: anything that fits is better than standing frozen on a last frame.
			constexpr EAOEMoveKind Every = EAOEMoveKind::Idle | EAOEMoveKind::StandTurn | EAOEMoveKind::Walk | EAOEMoveKind::Run | EAOEMoveKind::Sprint | EAOEMoveKind::Stops;
			bFound = Library->Search(Wish, Every, MoveClip, MoveTime, true, Next, At);
		}
		if (bFound)
		{
			MoveClip = Next;
			MoveTime = At;
			++Pending.Body.Switch;
			Playing = &Library->Clip(MoveClip);
		}
		SinceSearch = 0.f;
		LastWanted = Wanted;
		bLastOrient = bOrient;
	}
	if (!Playing)
	{
		return;
	}

	// The recording's pace against his own: part of the difference is made up in time, the rest in length of stride.
	const FVector2f Recorded = Library->Velocity(MoveClip, MoveTime);
	const float RecordedSpeed = Recorded.Size();
	const float Ratio = RecordedSpeed > 80.f && Speed > 40.f ? FMath::Clamp(Speed / RecordedSpeed, 0.55f, 1.75f) : 1.f;
	StrideRatio = FMath::FInterpTo(StrideRatio, Ratio, DeltaSeconds, 14.f);
	const bool bHalted = !bWants && Speed < 30.f;
	// Steel pulls up shorter than the people recorded, so the end of a stop goes by a little quicker.
	const float Rate = bHalted && RecordedSpeed > 30.f ? 1.35f : FMath::Clamp(FMath::Sqrt(StrideRatio), 0.85f, 1.22f);
	const FVector2f Going = Seen(Velocity);
	float Way = 0.f;
	if (RecordedSpeed > 80.f && Speed > 60.f)
	{
		Way = FMath::FindDeltaAngleRadians(FMath::Atan2(Recorded.Y, Recorded.X), FMath::Atan2(Going.Y, Going.X));
		Way = FMath::Abs(Way) > 1.5f ? 0.f : FMath::Clamp(Way, -0.75f, 0.75f);
	}
	WayTurn = FMath::FInterpTo(WayTurn, Way, DeltaSeconds, 12.f);

	FVector2f Moved;
	float TurnedBy = 0.f;
	Library->Travel(MoveClip, MoveTime, MoveTime + DeltaSeconds * Rate, Moved, TurnedBy);
	MoveTime += DeltaSeconds * Rate;
	if (Playing->bLoop)
	{
		MoveTime = FMath::Fmod(MoveTime, (Playing->Num - 1) / FAOEMoveLibrary::PerSecond);
	}
	else
	{
		MoveTime = FMath::Min(MoveTime, Playing->Length - 0.001f);
	}

	// Coming round: by the recorded turn where there is one, and the rest eased in.
	const float Left = FMath::FindDeltaAngleRadians(BodyYaw, CapsuleYaw);
	const float ByFoot = TurnedBy * Left > 0.f ? FMath::Clamp(TurnedBy, -FMath::Abs(Left), FMath::Abs(Left)) : 0.f;
	const float HalfLife = !bOrient || bLunging ? 0.035f : (FMath::Abs(TurnedBy) > 1.5f * DeltaSeconds ? 0.17f : 0.085f);
	float Still = (Left - ByFoot) * FMath::Exp(-DeltaSeconds * UE_LN2 / HalfLife);
	const float Behind = bLunging ? 3.1f : 1.6f;
	Still = FMath::Clamp(Still, -Behind, Behind);
	const float NewYaw = CapsuleYaw - Still;
	const float YawRate = -FMath::FindDeltaAngleRadians(BodyYaw, NewYaw) / FMath::Max(DeltaSeconds, 0.001f);
	BodyYaw = FMath::UnwindRadians(NewYaw);
	LastYaw = CapsuleYaw;
	TurnRate = FMath::Lerp(TurnRate, YawRate, FMath::Min(1.f, DeltaSeconds * 10.f));
	FRotator Placed = Him->GetBaseRotationOffsetRotator();
	Placed.Yaw += FMath::RadiansToDegrees(FMath::FindDeltaAngleRadians(CapsuleYaw, BodyYaw));
	Mesh->SetRelativeRotation(Placed);

	// Leaning into a change of speed or a bend. The recordings already lean, so this only adds to them.
	const FVector2D Change = (Momentum - OldMomentum) / FMath::Max(DeltaSeconds, 0.001f);
	const FVector2f Shove = Seen(Change);
	const bool bMoving = Speed > 40.f;
	Gait += ((bMoving ? 1.f : 0.f) - Gait) * FMath::Min(1.f, DeltaSeconds * 9.f);
	RunAlpha += (Ease((Speed - 180.f) / 260.f) - RunAlpha) * FMath::Min(1.f, DeltaSeconds * 8.f);
	const float LungeLean = bLunging ? 0.46f : 0.f;
	LeanForward = FMath::Lerp(LeanForward, FMath::Clamp(Shove.Y * 0.00003f, -0.08f, 0.07f) + LungeLean, FMath::Min(1.f, DeltaSeconds * (bLunging ? 16.f : 8.f)));
	LeanSide = FMath::Lerp(LeanSide, FMath::Clamp(-TurnRate * Speed * 0.00006f, -0.13f, 0.13f), FMath::Min(1.f, DeltaSeconds * 7.f));

	bool bWholeBody = false;
	for (const FAction* Each : { &Fading, &Action })
	{
		bWholeBody |= Each->Sequence && Each->Mask == EAOEBodyMask::Full && Each->Weight * Each->Peak > 0.3f;
	}

	FAOEBodyRequest& Body = Pending.Body;
	Body.bOn = true;
	Body.Clip = Playing->Sequence;
	Body.Time = MoveTime;
	Body.bLoop = Playing->bLoop;
	Body.Delta = DeltaSeconds;
	Body.ToWorld = Mesh->GetComponentTransform();
	Body.bDown[0] = Library->FootDown(MoveClip, MoveTime, 0) || (bHalted && Library->FootLow(MoveClip, MoveTime, 0));
	Body.bDown[1] = Library->FootDown(MoveClip, MoveTime, 1) || (bHalted && Library->FootLow(MoveClip, MoveTime, 1));
	Body.bLock = Legs->IsMovingOnGround() && !bLunging && !bWholeBody;
	Body.Stride = FMath::Clamp(StrideRatio / Rate, 0.6f, 1.5f);
	Body.StrideWay = RecordedSpeed > 80.f ? FVector(Recorded.X, Recorded.Y, 0.0) / RecordedSpeed : FVector(0.0, 1.0, 0.0);
	Body.WayTurn = WayTurn;
	// Steel is heavy: he never stands quite straight, and sinks a little when he pulls up.
	FVector Sink = HipShift + FVector(0.0, 0.0, -2.0 - 3.0 * (1.0 - Gait) - FMath::Min(4.0, FMath::Max(0.0, -Shove.Y * 0.002)));
	// Standing, his weight goes slowly from one leg to the other.
	const float Shifted = FMath::Sin(Life * 0.41f + 0.8f * FMath::Sin(Life * 0.17f)) * (1.f - Gait);
	Sink += FVector(2.6 * Shifted, 0.5 * FMath::Sin(Life * 0.29f) * (1.f - Gait), -0.7 * Shifted * Shifted);
	const float Along = LungeLength > 0.f ? LungeLeft / LungeLength : 0.f;
	Body.Lift = FMath::FInterpTo(Body.Lift, bLunging ? 13.f * FMath::Sqrt(FMath::Max(0.f, FMath::Sin(UE_PI * Along))) : 0.f, DeltaSeconds, 38.f);
	if (bLunging)
	{
		Sink.Z += 7.0 * FMath::Sin(UE_PI * Along) - 19.0;
		Landing = 1.f;
	}
	else
	{
		// He comes down out of it with bent knees, and then straightens.
		Landing = FMath::Max(0.f, Landing - DeltaSeconds / 0.38f);
		Sink.Z -= 13.0 * Landing * Landing;
	}
	Body.HipShift = FMath::VInterpTo(Body.HipShift, Sink, DeltaSeconds, 15.f);
	Body.Wind = UAOEWeatherSubsystem::GetWind(this) + FVector(FMath::Sin(Life * 0.6f) * 12.0, FMath::Cos(Life * 0.43f) * 10.0, 0.0);
}

FString UAOEAnimInstance::DescribeMove() const
{
	return Library && MoveClip != INDEX_NONE ? FString::Printf(TEXT("%s,%.2f,%d,%.2f"), *Library->Clip(MoveClip).Name.ToString(), MoveTime, Pending.Body.Switch, StrideRatio) : FString(TEXT(",0,0,1"));
}

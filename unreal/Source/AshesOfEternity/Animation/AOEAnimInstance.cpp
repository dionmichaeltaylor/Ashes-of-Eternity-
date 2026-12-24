#include "Animation/AOEAnimInstance.h"

#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AOEMotionSet.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"
#include "BonePose.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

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

	float Ease(float T)
	{
		return FMath::SmoothStep(0.f, 1.f, T);
	}

	/** A small skeleton that can be bent joint by joint, with everything below each joint following. */
	struct FRig
	{
		TArray<FTransform, FAnimStackAllocator> Local;
		TArray<FTransform, FAnimStackAllocator> World;
		TArray<int32, FAnimStackAllocator> Parent;

		explicit FRig(const FCompactPose& Pose)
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

	int32 FindBone(const FBoneContainer& Bones, FName Name)
	{
		const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(Name);
		return MeshIndex == INDEX_NONE ? INDEX_NONE : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex)).GetInt();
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
			const FName Bone = Bones.GetReferenceSkeleton().GetBoneName(Bones.MakeMeshPoseIndex(Index).GetInt());
			const float Weight = Layer.Weight * MaskWeight(Layer.Mask, Bone);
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

	FRig Rig(Output.Pose);
	for (const FAOEBoneTurn& Turn : Request.Turns)
	{
		Rig.Turn(FindBone(Bones, Turn.Bone), Turn.Turn);
	}

	// The hips come down so the lower foot can reach, then each foot goes to its own ground.
	if (Request.FootWeight > 0.001f)
	{
		static const FName Thighs[2] = { TEXT("thigh_l"), TEXT("thigh_r") };
		static const FName Calves[2] = { TEXT("calf_l"), TEXT("calf_r") };
		static const FName Feet[2] = { TEXT("foot_l"), TEXT("foot_r") };
		FVector Ankles[2] = { FVector::ZeroVector, FVector::ZeroVector };
		int32 FootBones[2];
		for (int32 Side = 0; Side < 2; ++Side)
		{
			FootBones[Side] = FindBone(Bones, Feet[Side]);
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
				const int32 Thigh = FindBone(Bones, Thighs[Side]);
				const int32 Calf = FindBone(Bones, Calves[Side]);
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

	Rig.Reach(FindBone(Bones, TEXT("upperarm_r")), FindBone(Bones, TEXT("lowerarm_r")), FindBone(Bones, TEXT("hand_r")), Request.RightHand.Location, Request.RightHand.Pole, Request.RightHand.Weight, false);
	Rig.Reach(FindBone(Bones, TEXT("upperarm_l")), FindBone(Bones, TEXT("lowerarm_l")), FindBone(Bones, TEXT("hand_l")), Request.LeftHand.Location, Request.LeftHand.Pole, Request.LeftHand.Weight, false);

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

	for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
	{
		Output.Pose[Index] = Rig.Local[Index.GetInt()];
	}
	Output.Pose.NormalizeRotations();
	return true;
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

void UAOEAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	const float Step = FMath::Min(DeltaSeconds, 0.05f);
	Life += Step;
	Pending.Layers.Reset();
	Pending.Turns.Reset();

	UpdateLocomotion(Step);

	for (FAction* Each : { &Fading, &Action })
	{
		if (!Each->Sequence)
		{
			continue;
		}
		const float Length = Each->Sequence->GetPlayLength();
		Each->Time += Step * Each->Rate;
		if (!Each->bHold && Each->Time > Length - Each->BlendOut * Each->Rate)
		{
			Each->bLeaving = true;
		}
		Each->Time = FMath::Min(Each->Time, Length - 0.001f);
		const float Target = Each->bLeaving ? 0.f : 1.f;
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
	Add(TEXT("spine_01"), Twist(SpineTwist * 0.45f) * Bow(SpineLean * 0.55f + LeanForward * 0.65f + Sway.X * 0.55f) * Tip(LeanSide + Sway.Y * 0.55f));
	Add(TEXT("spine_02"), Twist(SpineTwist * 0.40f) * Bow(SpineLean * 0.55f));
	Add(TEXT("spine_03"), Twist(SpineTwist * 0.25f + FMath::Clamp(TurnRate * 0.035f, -0.22f, 0.22f)) * Bow(Sway.X * 0.5f));
	// The head stays on what he is looking at while the body works under it.
	Add(TEXT("head"), Twist(-SpineTwist * 0.85f + FMath::Clamp(TurnRate * 0.05f, -0.30f, 0.30f)) * Bow(-SpineLean * 0.7f - LeanForward * 0.6f - SwayVelocity.X * 0.035f) * Tip(-LeanSide * 0.6f - SwayVelocity.Y * 0.035f));
	Add(TEXT("pelvis"), Bow(LeanForward * 0.35f));
	if (Gait > 0.05f)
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
	const float Breath = FMath::Sin(Life * (1.5f + 1.2f * RunAlpha)) * (1.f - 0.5f * Gait);
	Add(TEXT("spine_02"), Bow(-0.012f * Breath));
	Add(TEXT("spine_03"), Bow(-0.016f * Breath));
	Add(TEXT("head"), Bow(0.024f * Breath));

	UpdateFeet(Step);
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
}

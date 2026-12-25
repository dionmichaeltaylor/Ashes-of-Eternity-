#include "Animation/AOEMoveConverter.h"

#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#if WITH_EDITOR
#include "Animation/AnimData/IAnimationDataController.h"
#include "Animation/AnimData/IAnimationDataModel.h"
#endif

#if WITH_EDITOR
namespace
{
	struct FConverterPair
	{
		const TCHAR* Bone;
		const TCHAR* From;
		/** The joint each limb points at, so a different resting pose does not matter. */
		const TCHAR* Next;
		const TCHAR* FromNext;
	};

	const FConverterPair ConverterPairs[] =
	{
		{ TEXT("pelvis"), TEXT("pelvis"), nullptr, nullptr },
		{ TEXT("spine_01"), TEXT("spine_02"), nullptr, nullptr },
		{ TEXT("spine_02"), TEXT("spine_03"), nullptr, nullptr },
		{ TEXT("spine_03"), TEXT("spine_05"), nullptr, nullptr },
		{ TEXT("neck_01"), TEXT("neck_01"), nullptr, nullptr },
		{ TEXT("head"), TEXT("head"), nullptr, nullptr },
		{ TEXT("clavicle_l"), TEXT("clavicle_l"), nullptr, nullptr },
		{ TEXT("upperarm_l"), TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("lowerarm_l") },
		{ TEXT("lowerarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), TEXT("hand_l") },
		{ TEXT("hand_l"), TEXT("hand_l"), nullptr, nullptr },
		{ TEXT("clavicle_r"), TEXT("clavicle_r"), nullptr, nullptr },
		{ TEXT("upperarm_r"), TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("lowerarm_r") },
		{ TEXT("lowerarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), TEXT("hand_r") },
		{ TEXT("hand_r"), TEXT("hand_r"), nullptr, nullptr },
		{ TEXT("thigh_l"), TEXT("thigh_l"), TEXT("calf_l"), TEXT("calf_l") },
		{ TEXT("calf_l"), TEXT("calf_l"), TEXT("foot_l"), TEXT("foot_l") },
		{ TEXT("foot_l"), TEXT("foot_l"), nullptr, nullptr },
		{ TEXT("thigh_r"), TEXT("thigh_r"), TEXT("calf_r"), TEXT("calf_r") },
		{ TEXT("calf_r"), TEXT("calf_r"), TEXT("foot_r"), TEXT("foot_r") },
		{ TEXT("foot_r"), TEXT("foot_r"), nullptr, nullptr },
	};

	TArray<FTransform> StandUp(const FReferenceSkeleton& Bones, const TArray<FTransform>& Local)
	{
		TArray<FTransform> World;
		World.SetNum(Bones.GetNum());
		for (int32 Index = 0; Index < World.Num(); ++Index)
		{
			const int32 Parent = Bones.GetParentIndex(Index);
			World[Index] = Parent == INDEX_NONE ? Local[Index] : Local[Index] * World[Parent];
		}
		return World;
	}
}
#endif

FString UAOEMoveConverter::Convert(UAnimSequence* Source, UAnimSequence* Target)
{
#if WITH_EDITOR
	if (!Source || !Target || !Source->GetSkeleton() || !Target->GetSkeleton())
	{
		return TEXT("FAILED: nothing to convert");
	}
	const FReferenceSkeleton& FromBones = Source->GetSkeleton()->GetReferenceSkeleton();
	const FReferenceSkeleton& Bones = Target->GetSkeleton()->GetReferenceSkeleton();
	const TArray<FTransform>& FromLocal = FromBones.GetRefBonePose();
	const TArray<FTransform>& Local = Bones.GetRefBonePose();
	const TArray<FTransform> FromRest = StandUp(FromBones, FromLocal);
	const TArray<FTransform> Rest = StandUp(Bones, Local);

	constexpr int32 Count = UE_ARRAY_COUNT(ConverterPairs);
	int32 Bone[Count];
	int32 From[Count];
	FQuat Fit[Count];
	FString Missing;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FConverterPair& Pair = ConverterPairs[Index];
		Bone[Index] = Bones.FindBoneIndex(Pair.Bone);
		From[Index] = FromBones.FindBoneIndex(Pair.From);
		Fit[Index] = FQuat::Identity;
		if (Bone[Index] == INDEX_NONE || From[Index] == INDEX_NONE)
		{
			Missing += FString(TEXT(" ")) + Pair.Bone + TEXT("/") + Pair.From;
			continue;
		}
		if (Pair.Next)
		{
			const FVector Mine = Rest[Bones.FindBoneIndex(Pair.Next)].GetLocation() - Rest[Bone[Index]].GetLocation();
			const FVector Theirs = FromRest[FromBones.FindBoneIndex(Pair.FromNext)].GetLocation() - FromRest[From[Index]].GetLocation();
			Fit[Index] = FQuat::FindBetweenNormals(Mine.GetSafeNormal(), Theirs.GetSafeNormal());
		}
		else if (FCString::Strncmp(Pair.Bone, TEXT("hand"), 4) == 0)
		{
			Fit[Index] = Fit[Index - 1];
		}
	}
	if (!Missing.IsEmpty())
	{
		return TEXT("FAILED: no such bone:") + Missing;
	}

	const IAnimationDataModel* Model = Source->GetDataModel();
	const double Length = Source->GetPlayLength();
	const FFrameRate Rate(30, 1);
	const int32 Frames = FMath::Max(2, FMath::RoundToInt(Length * 30.0) + 1);
	const double Scale = Rest[Bone[0]].GetLocation().Z / FromRest[From[0]].GetLocation().Z;

	TArray<bool> bTracked;
	bTracked.SetNumZeroed(FromBones.GetNum());
	for (int32 Index = 0; Index < FromBones.GetNum(); ++Index)
	{
		bTracked[Index] = Model->IsValidBoneTrackName(FromBones.GetBoneName(Index));
	}

	TArray<TArray<FVector3f>> Places;
	TArray<TArray<FQuat4f>> Turns;
	Places.SetNum(Count + 1);
	Turns.SetNum(Count + 1);

	FTransform First, Last;
	double Longest = 0.0;
	for (int32 Frame = 0; Frame < Frames; ++Frame)
	{
		const double Time = FMath::Min(Frame / 30.0, Length);
		const FAnimExtractContext Context(Time, false);
		TArray<FTransform> Pose = FromLocal;
		for (int32 Index = 0; Index < Pose.Num(); ++Index)
		{
			if (bTracked[Index])
			{
				Source->GetBoneTransform(Pose[Index], FSkeletonPoseBoneIndex(Index), Context, true);
			}
		}
		const TArray<FTransform> There = StandUp(FromBones, Pose);

		// How far he has come and turned since the recording's own origin.
		const FQuat Way = There[0].GetRotation() * FromRest[0].GetRotation().Inverse();
		const FVector Come = There[0].GetLocation() - Way.RotateVector(FromRest[0].GetLocation());
		const FTransform Travel(Way, Come * Scale);
		if (Frame == 0)
		{
			First = Travel;
		}
		Last = Travel;

		// The knight's joints, standing at the origin.
		TArray<FTransform> Here = Rest;
		TArray<FTransform> Bent = Local;
		const auto Settle = [&](int32 At)
		{
			const int32 Parent = Bones.GetParentIndex(At);
			Here[At] = Parent == INDEX_NONE ? Bent[At] : Bent[At] * Here[Parent];
		};
		const auto SetTurn = [&](int32 At, const FQuat& World)
		{
			const int32 Parent = Bones.GetParentIndex(At);
			Bent[At].SetRotation((Here[Parent].GetRotation().Inverse() * World).GetNormalized());
			Settle(At);
		};
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const FQuat Turned = Way.Inverse() * There[From[Index]].GetRotation() * FromRest[From[Index]].GetRotation().Inverse();
			const FQuat World = Turned * Fit[Index] * Rest[Bone[Index]].GetRotation();
			if (Index == 0)
			{
				const FVector Hips = Way.UnrotateVector(There[From[0]].GetLocation() - Come);
				const FVector Moved = (Hips - FromRest[From[0]].GetLocation()) * Scale;
				const FTransform Placed(World, Rest[Bone[0]].GetLocation() + Moved);
				Bent[Bone[0]] = Placed.GetRelativeTransform(Here[Bones.GetParentIndex(Bone[0])]);
				Settle(Bone[0]);
			}
			else
			{
				SetTurn(Bone[Index], World);
			}
		}

		// Legs: the same joints, bent until the foot is where the recording had it.
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const int32 Thigh = Bone[14 + Side * 3];
			const int32 Calf = Bone[15 + Side * 3];
			const int32 Foot = Bone[16 + Side * 3];
			const FVector Goal0 = Way.UnrotateVector(There[From[16 + Side * 3]].GetLocation() - Come);
			const FVector FromFoot = FromRest[From[16 + Side * 3]].GetLocation();
			const FVector Goal = FVector(Goal0.X * Scale, Goal0.Y * Scale, Rest[Foot].GetLocation().Z + (Goal0.Z - FromFoot.Z) * Scale);
			const FQuat FootTurn = Here[Foot].GetRotation();
			const FVector A = Here[Thigh].GetLocation();
			const FVector B = Here[Calf].GetLocation();
			const double Upper = FVector::Dist(A, B);
			const double Lower = FVector::Dist(B, Here[Foot].GetLocation());
			const FVector Along = Goal - A;
			const double Reach = FMath::Clamp(Along.Length(), 5.0, (Upper + Lower) * 0.999);
			Longest = FMath::Max(Longest, Along.Length() - Reach);
			const FVector Down = Along.GetSafeNormal();
			const FVector Knee = B - A;
			const FVector Pole = (Knee - Down * FVector::DotProduct(Knee, Down) + FVector(0.0, 2.0, 0.0) - Down * Down.Y * 2.0).GetSafeNormal();
			const double Cosine = FMath::Clamp((Upper * Upper + Reach * Reach - Lower * Lower) / (2.0 * Upper * Reach), -1.0, 1.0);
			const FVector Joint = Down * Cosine * Upper + Pole * FMath::Sqrt(1.0 - Cosine * Cosine) * Upper;
			SetTurn(Thigh, FQuat::FindBetweenNormals(Knee.GetSafeNormal(), Joint.GetSafeNormal()) * Here[Thigh].GetRotation());
			Settle(Calf);
			Settle(Foot);
			const FVector NewB = Here[Calf].GetLocation();
			SetTurn(Calf, FQuat::FindBetweenNormals((Here[Foot].GetLocation() - NewB).GetSafeNormal(), (A + Down * Reach - NewB).GetSafeNormal()) * Here[Calf].GetRotation());
			SetTurn(Foot, FootTurn);
		}

		const auto Key = [&](int32 Track, const FTransform& Value)
		{
			FQuat4f Turn(Value.GetRotation());
			if (Turns[Track].Num() > 0 && (Turns[Track].Last() | Turn) < 0.f)
			{
				Turn = Turn * -1.f;
			}
			Places[Track].Add(FVector3f(Value.GetLocation()));
			Turns[Track].Add(Turn);
		};
		Key(Count, Local[0] * Travel);
		for (int32 Index = 0; Index < Count; ++Index)
		{
			Key(Index, Bent[Bone[Index]]);
		}
	}

	TArray<FVector3f> Ones;
	Ones.Init(FVector3f::OneVector, Frames);
	IAnimationDataController& Writer = Target->GetController();
	Writer.OpenBracket(FText::FromString(TEXT("Convert movement")), false);
	Writer.InitializeModel();
	Writer.RemoveAllBoneTracks(false);
	Writer.SetFrameRate(Rate, false);
	Writer.SetNumberOfFrames(FFrameNumber(Frames - 1), false);
	for (int32 Index = 0; Index <= Count; ++Index)
	{
		const FName Name = Bones.GetBoneName(Index == Count ? 0 : Bone[Index]);
		Writer.AddBoneCurve(Name, false);
		Writer.SetBoneTrackKeys(Name, Places[Index], Turns[Index], Ones, false);
	}
	Writer.NotifyPopulated();
	Writer.CloseBracket(false);
	Target->MarkPackageDirty();

	const FTransform Whole = Last.GetRelativeTransform(First);
	return FString::Printf(TEXT("%.2f s, travels left %.0f forward %.0f cm, turns %.0f deg, size x%.3f, leg short by %.1f cm"),
		Length, Whole.GetLocation().X, Whole.GetLocation().Y, Whole.Rotator().Yaw, Scale, Longest);
#else
	return TEXT("FAILED: editor only");
#endif
}

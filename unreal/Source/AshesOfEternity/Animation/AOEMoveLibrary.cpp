#include "Animation/AOEMoveLibrary.h"

#include "Animation/AnimSequence.h"
#include "Animation/AOEMotionSet.h"
#include "Animation/Skeleton.h"
#include "Core/AshesOfEternity.h"

namespace
{
	FVector2f Turned(const FVector2f& V, float Angle)
	{
		const float C = FMath::Cos(Angle);
		const float S = FMath::Sin(Angle);
		return FVector2f(V.X * C - V.Y * S, V.X * S + V.Y * C);
	}
}

TSharedPtr<const FAOEMoveLibrary> FAOEMoveLibrary::For(const UAOEMotionSet& Set)
{
	static TMap<TWeakObjectPtr<const UAOEMotionSet>, TWeakPtr<const FAOEMoveLibrary>> Known;
	if (const TSharedPtr<const FAOEMoveLibrary> Found = Known.FindRef(&Set).Pin())
	{
		return Found;
	}
	const TSharedRef<FAOEMoveLibrary> Made = MakeShared<FAOEMoveLibrary>();
	Made->Build(Set);
	const TSharedPtr<const FAOEMoveLibrary> Kept = Made;
	Known.Add(&Set, Kept);
	return Kept;
}

void FAOEMoveLibrary::Build(const UAOEMotionSet& Set)
{
	const double Began = FPlatformTime::Seconds();
	static const FName Path[] = { TEXT("root"), TEXT("pelvis"), TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l"), TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r") };
	static const int32 Above[] = { INDEX_NONE, 0, 1, 2, 3, 1, 5, 6 };

	TArray<FName> Names;
	Set.Motions.GetKeys(Names);
	Names.Sort(FNameLexicalLess());
	TArray<FVector3f> Feet;
	/** The balls of the feet: a heel lifts long before the foot has left the ground. */
	TArray<FVector3f> Balls;
	for (const FName Name : Names)
	{
		const UAnimSequence* Sequence = Set.Find(Name);
		if (!Sequence || !Sequence->GetSkeleton())
		{
			continue;
		}
		const FReferenceSkeleton& Bones = Sequence->GetSkeleton()->GetReferenceSkeleton();
		int32 Index[8];
		bool bWhole = true;
		for (int32 At = 0; At < 8; ++At)
		{
			Index[At] = Bones.FindBoneIndex(Path[At]);
			bWhole &= Index[At] != INDEX_NONE;
		}
		if (!bWhole)
		{
			continue;
		}
		const FTransform RootRest = Bones.GetRefBonePose()[Index[0]];
		FTransform AtRest[8];
		FVector ToBall[2];
		for (int32 Bone = 0; Bone < 8; ++Bone)
		{
			const FTransform& Local = Bones.GetRefBonePose()[Index[Bone]];
			AtRest[Bone] = Above[Bone] == INDEX_NONE ? Local : Local * AtRest[Above[Bone]];
		}
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FTransform& Foot = AtRest[4 + Side * 3];
			ToBall[Side] = Foot.GetRotation().UnrotateVector(FVector(0.0, 13.0, 1.0 - Foot.GetLocation().Z));
		}

		FAOEMoveClip Clip;
		Clip.Sequence = Sequence;
		Clip.Name = Name;
		Clip.Length = Sequence->GetPlayLength();
		const FString Text = Name.ToString();
		Clip.bLoop = Text.Contains(TEXT("Loop")) || Text.Contains(TEXT("Arc"));
		// "Transition_Walk_to_Run" is for running: what matters is where it ends.
		const int32 To = Text.Find(TEXT("_to_"));
		const FString About = To == INDEX_NONE ? Text : Text.Mid(To + 4);
		Clip.Kind = About.StartsWith(TEXT("Stand_Turn")) ? EAOEMoveKind::StandTurn : (About.StartsWith(TEXT("Stand")) ? EAOEMoveKind::Idle
			: (About.StartsWith(TEXT("Walk")) ? EAOEMoveKind::Walk : (About.StartsWith(TEXT("Sprint")) ? EAOEMoveKind::Sprint : EAOEMoveKind::Run)));
		Clip.bStop = Text.Contains(TEXT("_Stop_"));
		Clip.First = Moments.Num();
		// A loop's last moment is its first again.
		Clip.Num = FMath::Max(2, FMath::FloorToInt(Clip.Length * PerSecond + 0.01f) + 1);
		float Lowest[2] = { 1.e6f, 1.e6f };
		for (int32 At = 0; At < Clip.Num; ++At)
		{
			const FAnimExtractContext Context(FMath::Min<double>(At / PerSecond, Clip.Length), false);
			FTransform World[8];
			for (int32 Bone = 0; Bone < 8; ++Bone)
			{
				FTransform Local = Bones.GetRefBonePose()[Index[Bone]];
				Sequence->GetBoneTransform(Local, FSkeletonPoseBoneIndex(Index[Bone]), Context, false);
				World[Bone] = Above[Bone] == INDEX_NONE ? Local : Local * World[Above[Bone]];
			}
			const FTransform Travel = RootRest.Inverse() * World[0];
			FMoment Moment;
			Moment.Clip = Clips.Num();
			Moment.Place = FVector2f(FVector2D(Travel.GetLocation()));
			Moment.Yaw = FMath::DegreesToRadians(static_cast<float>(Travel.Rotator().Yaw));
			if (At > 0)
			{
				Moment.Yaw = Moments.Last().Yaw + FMath::FindDeltaAngleRadians(Moments.Last().Yaw, Moment.Yaw);
			}
			Moments.Add(Moment);
			for (int32 Side = 0; Side < 2; ++Side)
			{
				const FVector3f Foot(Travel.InverseTransformPosition(World[4 + Side * 3].GetLocation()));
				Feet.Add(Foot);
				const FTransform& Ankle = World[4 + Side * 3];
				const FVector3f Ball(Travel.InverseTransformPosition(Ankle.GetLocation() + Ankle.GetRotation().RotateVector(ToBall[Side])));
				Balls.Add(Ball);
				Lowest[Side] = FMath::Min(Lowest[Side], Ball.Z);
			}
		}

		for (int32 At = 0; At < Clip.Num; ++At)
		{
			FMoment& Moment = Moments[Clip.First + At];
			const int32 Before = Clip.First + FMath::Max(At - 1, 0);
			const int32 After = Clip.First + FMath::Min(At + 1, Clip.Num - 1);
			const float Span = (After - Before) / PerSecond;
			Moment.Velocity = Turned((Moments[After].Place - Moments[Before].Place) / Span, -Moment.Yaw);
			Moment.bStill = Moment.Velocity.Size() < 12.f && FMath::Abs(Moments[After].Yaw - Moments[Before].Yaw) / Span < 0.35f;
			for (int32 Side = 0; Side < 2; ++Side)
			{
				const auto Ground = [&](int32 M)
				{
					const FVector3f& Foot = Balls[M * 2 + Side];
					return Moments[M].Place + Turned(FVector2f(Foot.X, Foot.Y), Moments[M].Yaw);
				};
				// Down when it is low and is not going anywhere across the ground.
				const float Pace = (Ground(After) - Ground(Before)).Size() / Span;
				const float Height = Balls[(Clip.First + At) * 2 + Side].Z - Lowest[Side];
				Moment.bLow[Side] = Height < 5.f;
				Moment.bDown[Side] = Height < 6.f && Pace < 110.f;
			}
		}
		Clips.Add(Clip);
	}

	// What each moment looks like, and what comes after it.
	Features.SetNumZeroed(Moments.Num() * Size);
	for (const FAOEMoveClip& Clip : Clips)
	{
		for (int32 At = 0; At < Clip.Num; ++At)
		{
			const FMoment& Moment = Moments[Clip.First + At];
			float* Out = &Features[(Clip.First + At) * Size];
			*Out++ = Moment.Velocity.X;
			*Out++ = Moment.Velocity.Y;
			for (int32 Step = 0; Step < FAOEMoveWish::Ahead; ++Step)
			{
				FVector2f Place;
				float Yaw;
				PlaceAt(Clip, At + FAOEMoveWish::Times[Step] * PerSecond, Place, Yaw);
				const FVector2f Way = Turned(Place - Moment.Place, -Moment.Yaw);
				*Out++ = Way.X;
				*Out++ = Way.Y;
				*Out++ = FMath::Cos(Yaw - Moment.Yaw);
				*Out++ = FMath::Sin(Yaw - Moment.Yaw);
			}
			const int32 Before = FMath::Max(At - 1, 0);
			const int32 After = FMath::Min(At + 1, Clip.Num - 1);
			for (int32 Side = 0; Side < 2; ++Side)
			{
				const FVector3f Foot = Feet[(Clip.First + At) * 2 + Side];
				const FVector3f Speed = (Feet[(Clip.First + After) * 2 + Side] - Feet[(Clip.First + Before) * 2 + Side]) * PerSecond / FMath::Max(After - Before, 1);
				*Out++ = Foot.X; *Out++ = Foot.Y; *Out++ = Foot.Z;
				*Out++ = Speed.X; *Out++ = Speed.Y; *Out++ = Speed.Z;
			}
		}
	}

	// Each kind of number is measured against how much it varies, so centimetres and turns can be added up.
	const auto Group = [this](int32 From, int32 Num, int32 Stride, int32 Repeat, float Importance)
	{
		double Sum = 0.0;
		int32 Count = 0;
		TArray<double, TInlineAllocator<8>> Mean;
		for (int32 R = 0; R < Repeat; ++R)
		{
			for (int32 N = 0; N < Num; ++N)
			{
				double M = 0.0;
				for (int32 At = From + R * Stride + N; At < Features.Num(); At += Size) { M += Features[At]; }
				M /= FMath::Max(Moments.Num(), 1);
				for (int32 At = From + R * Stride + N; At < Features.Num(); At += Size) { Sum += FMath::Square(Features[At] - M); ++Count; }
			}
		}
		const float Scale = Importance / FMath::Max(1.e-3f, static_cast<float>(FMath::Sqrt(Sum / FMath::Max(Count, 1))));
		for (int32 R = 0; R < Repeat; ++R)
		{
			for (int32 N = 0; N < Num; ++N) { Weigh[From + R * Stride + N] = Scale; }
		}
	};
	Group(0, 2, 0, 1, 1.0f);
	for (int32 Step = 0; Step < FAOEMoveWish::Ahead; ++Step)
	{
		Group(2 + Step * 4, 2, 0, 1, 1.0f);
		Group(4 + Step * 4, 2, 0, 1, 1.3f);
	}
	const int32 FeetFrom = 2 + FAOEMoveWish::Ahead * 4;
	Group(FeetFrom, 3, 6, 2, 0.75f);
	Group(FeetFrom + 3, 3, 6, 2, 0.75f);
	for (int32 At = 0; At < Features.Num(); ++At)
	{
		Features[At] *= Weigh[At % Size];
	}

	UE_LOG(LogAOE, Display, TEXT("Movement library: %d recordings, %d moments, ready in %.0f ms."), Clips.Num(), Moments.Num(), (FPlatformTime::Seconds() - Began) * 1000.0);
	for (const FAOEMoveClip& Clip : Clips)
	{
		int32 Down[2] = { 0, 0 };
		for (int32 At = 0; At < Clip.Num; ++At)
		{
			Down[0] += Moments[Clip.First + At].bDown[0];
			Down[1] += Moments[Clip.First + At].bDown[1];
		}
		const FMoment& Middle = Moments[Clip.First + Clip.Num / 2];
		UE_LOG(LogAOE, Verbose, TEXT("  %s %.2f s, half way at %.0f, %.0f cm/s, feet down %d%% and %d%%"), *Clip.Name.ToString(), Clip.Length, Middle.Velocity.X, Middle.Velocity.Y, Down[0] * 100 / Clip.Num, Down[1] * 100 / Clip.Num);
	}
}

void FAOEMoveLibrary::PlaceAt(const FAOEMoveClip& InClip, float At, FVector2f& OutPlace, float& OutYaw) const
{
	const int32 End = InClip.Num - 1;
	const FMoment& Start = Moments[InClip.First];
	const FMoment& Stop = Moments[InClip.First + End];
	FVector2f Base = FVector2f::ZeroVector;
	float BaseYaw = 0.f;
	if (At > End && InClip.bLoop)
	{
		// Round again, carried on from where the last round ended.
		const float WholeYaw = Stop.Yaw - Start.Yaw;
		const FVector2f Whole = Turned(Stop.Place - Start.Place, -Start.Yaw);
		FVector2f Place = Start.Place;
		float Yaw = Start.Yaw;
		while (At > End)
		{
			Place += Turned(Whole, Yaw);
			Yaw += WholeYaw;
			At -= End;
		}
		BaseYaw = Yaw - Start.Yaw;
		Base = Place - Turned(Start.Place, BaseYaw);
	}
	if (At >= End)
	{
		const float Over = (At - End) / PerSecond;
		OutYaw = Stop.Yaw + BaseYaw;
		OutPlace = Base + Turned(Stop.Place + Turned(Stop.Velocity, Stop.Yaw) * Over, BaseYaw);
		return;
	}
	const int32 Whole = FMath::Max(0, FMath::FloorToInt(At));
	const float Part = FMath::Clamp(At - Whole, 0.f, 1.f);
	const FMoment& A = Moments[InClip.First + Whole];
	const FMoment& B = Moments[InClip.First + FMath::Min(Whole + 1, End)];
	OutYaw = FMath::Lerp(A.Yaw, B.Yaw, Part) + BaseYaw;
	OutPlace = Base + Turned(FMath::Lerp(A.Place, B.Place, Part), BaseYaw);
}

int32 FAOEMoveLibrary::MomentAt(int32 InClip, float Time) const
{
	const FAOEMoveClip& Clip = Clips[InClip];
	return Clip.First + FMath::Clamp(FMath::RoundToInt(Time * PerSecond), 0, Clip.Num - 1);
}

void FAOEMoveLibrary::Travel(int32 InClip, float From, float To, FVector2f& OutMove, float& OutTurn) const
{
	FVector2f A, B;
	float YawA, YawB;
	PlaceAt(Clips[InClip], From * PerSecond, A, YawA);
	PlaceAt(Clips[InClip], FMath::Min(To, Clips[InClip].bLoop ? To : Clips[InClip].Length) * PerSecond, B, YawB);
	OutMove = Turned(B - A, -YawA);
	OutTurn = YawB - YawA;
}

FVector2f FAOEMoveLibrary::Velocity(int32 InClip, float Time) const
{
	return Moments[MomentAt(InClip, Time)].Velocity;
}

bool FAOEMoveLibrary::FootDown(int32 InClip, float Time, int32 Side) const
{
	return Moments[MomentAt(InClip, Time)].bDown[Side];
}

bool FAOEMoveLibrary::FootLow(int32 InClip, float Time, int32 Side) const
{
	return Moments[MomentAt(InClip, Time)].bLow[Side];
}

bool FAOEMoveLibrary::Search(const FAOEMoveWish& Wish, EAOEMoveKind Among, int32 NowClip, float NowTime, bool bLeave, int32& OutClip, float& OutTime) const
{
	if (Moments.IsEmpty())
	{
		return false;
	}
	float Want[Size];
	float* Out = Want;
	*Out++ = Wish.Velocity.X;
	*Out++ = Wish.Velocity.Y;
	for (int32 Step = 0; Step < FAOEMoveWish::Ahead; ++Step)
	{
		*Out++ = Wish.Place[Step].X;
		*Out++ = Wish.Place[Step].Y;
		*Out++ = FMath::Cos(Wish.Facing[Step]);
		*Out++ = FMath::Sin(Wish.Facing[Step]);
	}
	const int32 Body = 2 + FAOEMoveWish::Ahead * 4;
	for (int32 At = 0; At < Body; ++At)
	{
		Want[At] *= Weigh[At];
	}
	const int32 Now = NowClip == INDEX_NONE ? INDEX_NONE : MomentAt(NowClip, NowTime);
	if (Now != INDEX_NONE)
	{
		FMemory::Memcpy(Want + Body, &Features[Now * Size + Body], sizeof(float) * (Size - Body));
	}
	const int32 Compared = Now == INDEX_NONE ? Body : Size;

	const auto Cost = [&](int32 Moment, float Limit)
	{
		const float* Has = &Features[Moment * Size];
		float Sum = 0.f;
		for (int32 At = 0; At < Body; ++At) { Sum += FMath::Square(Has[At] - Want[At]); }
		if (Sum < Limit)
		{
			for (int32 At = Body; At < Compared; ++At) { Sum += FMath::Square(Has[At] - Want[At]); }
		}
		return Sum;
	};

	// Carrying on is worth something: changing has to be clearly better.
	int32 Best = INDEX_NONE;
	float Least = TNumericLimits<float>::Max();
	if (Now != INDEX_NONE && !bLeave)
	{
		Best = Now;
		Least = FMath::Max(0.f, Cost(Now, Least) * 0.88f - 0.12f);
	}
	for (int32 Index = 0; Index < Clips.Num(); ++Index)
	{
		const FAOEMoveClip& Clip = Clips[Index];
		if (!EnumHasAnyFlags(Among, Clip.Kind) || (Clip.bStop && !EnumHasAnyFlags(Among, EAOEMoveKind::Stops)))
		{
			continue;
		}
		const int32 Last = Clip.bLoop ? Clip.Num - 1 : FMath::Max(1, Clip.Num - FMath::RoundToInt(0.35f * PerSecond));
		for (int32 At = 0; At < Last; ++At)
		{
			const int32 Moment = Clip.First + At;
			if (Index == NowClip && FMath::Abs(Moment - Now) < 9)
			{
				continue;
			}
			const float Sum = Cost(Moment, Least);
			if (Sum < Least)
			{
				Least = Sum;
				Best = Moment;
			}
		}
	}
	if (Best == INDEX_NONE || Best == Now)
	{
		return false;
	}
	OutClip = Moments[Best].Clip;
	OutTime = (Best - Clips[OutClip].First) / PerSecond;
	return true;
}

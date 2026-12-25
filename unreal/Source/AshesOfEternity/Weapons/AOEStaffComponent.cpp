#include "Weapons/AOEStaffComponent.h"

#include "Animation/AOEAnimInstance.h"
#include "AnimationRuntime.h"
#include "Audio/AOEAudioSubsystem.h"
#include "Characters/AOEVoidCoreComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "Magic/AOEFireProjectile.h"
#include "Magic/AOESpellDefinition.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	/** Height of the crystal above the middle of the staff, in cm. */
	constexpr double TipHeight = 92.0;
	constexpr float SecondsToFullCharge = 0.95f;

	FAOEStaffKey Mix(const FAOEStaffKey& A, const FAOEStaffKey& B, float Alpha)
	{
		FAOEStaffKey Out = B;
		Out.Middle = FMath::Lerp(A.Middle, B.Middle, static_cast<double>(Alpha));
		Out.Direction = FMath::Lerp(A.Direction, B.Direction, static_cast<double>(Alpha)).GetSafeNormal();
		Out.BothHands = FMath::Lerp(A.BothHands, B.BothHands, Alpha);
		Out.Twist = FMath::Lerp(A.Twist, B.Twist, Alpha);
		Out.Lean = FMath::Lerp(A.Lean, B.Lean, Alpha);
		return Out;
	}
}

UAOEStaffComponent::UAOEStaffComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
	Now = AOEStaffMoves::Rest();
	Plain = Now;
	From = Now;
}

void UAOEStaffComponent::Initialise(USkeletalMeshComponent* InBody, UAOEVoidCoreComponent* InVoid)
{
	Body = InBody;
	Void = InVoid;
	if (!Spell)
	{
		Spell = UAOESpellDefinition::CreateEmberBolt(this);
	}
	if (!Body)
	{
		return;
	}
	Body->AddTickPrerequisiteComponent(this);

	Staff = NewObject<UStaticMeshComponent>(GetOwner());
	Staff->SetupAttachment(Body);
	Staff->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	UStaticMesh* Model = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Weapons/Staff/SM_Staff.SM_Staff"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Model)
	{
		UE_LOG(LogAOE, Warning, TEXT("The staff has not been imported yet. Run Tools/setup_project.py in the editor. A plain rod stands in for it."));
		Model = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
		Staff->SetWorldScale3D(FVector(0.035, 0.035, 2.2));
	}
	Staff->SetStaticMesh(Model);
	Staff->RegisterComponent();

	Glow = NewObject<UPointLightComponent>(GetOwner());
	Glow->SetupAttachment(Body);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetAttenuationRadius(700.f);
	Glow->SetCastShadows(false);
	Glow->RegisterComponent();
	LastTip = GetTip();
}

void UAOEStaffComponent::OnUnregister()
{
	if (Staff)
	{
		Staff->DestroyComponent();
		Staff = nullptr;
	}
	if (Glow)
	{
		Glow->DestroyComponent();
		Glow = nullptr;
	}
	Super::OnUnregister();
}

FVector UAOEStaffComponent::GetTip() const
{
	const FVector Local = Now.Middle + Now.Direction * TipHeight;
	return Body ? Body->GetComponentTransform().TransformPosition(Local) : GetOwner()->GetActorLocation();
}

void UAOEStaffComponent::StartMove(FName Name, float InPace)
{
	Move = AOEStaffMoves::Find(Name);
	if (!Move)
	{
		UE_LOG(LogAOE, Error, TEXT("No staff movement called %s."), *Name.ToString());
		return;
	}
	From = Plain;
	Blend = 0.f;
	MoveTime = 0.f;
	Pace = InPace;
	bReleased = false;
	if (UAOEAnimInstance* Animation = Body ? Cast<UAOEAnimInstance>(Body->GetAnimInstance()) : nullptr; Animation && !Move->Body.IsNone())
	{
		// The recording joins in so that its own blow lands together with the staff's.
		const float Rate = 34.f / 30.f * Pace;
		// With weight, his legs keep to their own business and only the hips and chest join the blow.
		const bool bWeight = Animation->HasWeight();
		Animation->PlayAction(Move->Body, Rate, 0.10f, bWeight ? 0.38f : 0.22f, bWeight ? EAOEBodyMask::Upper : EAOEBodyMask::Full, 0.75f, FMath::Max(0.f, Move->BodyHit - Move->Hit / Pace * Rate));
	}
}

void UAOEStaffComponent::BeginCharge()
{
	if (bCharging || Wait > 0.f || !Spell)
	{
		return;
	}
	bCharging = true;
	Charge = 0.f;
	StartMove(TEXT("Charge"), 1.f);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("fire"), GetTip(), 0.4f, 0.55f);
	}
}

void UAOEStaffComponent::ReleaseCharge()
{
	if (!bCharging)
	{
		return;
	}
	bCharging = false;
	const float Cost = Spell->ChargeCost * Charge;
	// Checked before anything is paid: a misspelt movement must not leave a charge waiting for the next blow.
	if (Charge < 0.15f || !AOEStaffMoves::Find(Spell->ChargedMove) || (OnSpendMana.IsBound() && !OnSpendMana.Execute(Cost)))
	{
		Interrupt();
		return;
	}
	Loaded = Charge;
	FaceTime = 0.8f;
	StartMove(Spell->ChargedMove, Spell->Pace);
	Wait = (Move ? Move->Hit + 0.35f : 0.5f) / Spell->Pace;
}

void UAOEStaffComponent::Interrupt()
{
	bCharging = false;
	bReleased = true;
	Loaded = 0.f;
	Move = nullptr;
	From = Plain;
	Blend = 0.f;
}

void UAOEStaffComponent::Release()
{
	bReleased = true;
	if (!Spell)
	{
		return;
	}
	const FVector Tip = GetTip();
	const FVector Aim = OnAim.IsBound() ? OnAim.Execute() : Tip + GetOwner()->GetActorForwardVector() * 1000.0;
	const FVector Direction = (Aim - Tip).GetSafeNormal(UE_SMALL_NUMBER, GetOwner()->GetActorForwardVector());

	if (Spell->Delivery == EAOESpellDelivery::Projectile)
	{
		AAOEFireProjectile::Launch(GetWorld(), GetOwner(), *Spell, Tip, Direction, Loaded, Power, BurstBonus);
	}
	if (Loaded <= 0.f && OnSpendMana.IsBound())
	{
		OnSpendMana.Execute(-Spell->ManaReturn);
	}
	if (Void)
	{
		Void->Surge(1.2f + 5.f * Loaded);
	}
	if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this))
	{
		// The fire lets go of the staff: a tongue forwards, sparks round it, light on everything near.
		FAOEFxBurst Tongue;
		Tongue.Kind = EAOEFxKind::Flame;
		Tongue.Count = 3 + FMath::RoundToInt(6.f * Loaded);
		Tongue.Direction = Direction;
		Tongue.ConeDegrees = 22.f;
		Tongue.Speed = 480.f;
		Tongue.Drag = 5.f;
		Tongue.SizeStart = 40.f;
		Tongue.SizeEnd = 74.f + 60.f * Loaded;
		Tongue.Life = 0.36f;
		Fx->Burst(Tip, Tongue);
		FAOEFxBurst Sparks;
		Sparks.Count = 18 + FMath::RoundToInt(40.f * Loaded);
		Sparks.Direction = Direction;
		Sparks.ConeDegrees = 38.f;
		Sparks.Speed = 850.f;
		Sparks.Drag = 2.4f;
		Sparks.Rise = -260.f;
		Sparks.SizeStart = 2.1f;
		Sparks.SizeEnd = 0.8f;
		Sparks.Life = 0.55f;
		Sparks.Swirl = 500.f;
		Fx->Burst(Tip, Sparks);
		Fx->Flash(Tip + FVector(0.0, 0.0, 70.0), Spell->Colour, 9.f + 34.f * Loaded, 900.f, 0.28f + 0.2f * Loaded);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("fire"), Tip, 0.8f, 1.f - 0.25f * Loaded);
	}
	Loaded = 0.f;
}

void UAOEStaffComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Body || !Staff || !Spell)
	{
		return;
	}
	// Real time, even through a slow frame: spells must leave when the clock says so. A long stop is not caught up.
	const float Step = FMath::Min(DeltaTime, 0.25f);
	Life += Step;
	Wait -= Step;
	FaceTime -= Step;

	if (bCharging)
	{
		Charge = FMath::Min(1.f, Charge + Step / SecondsToFullCharge);
		FaceTime = 0.2f;
	}
	else if (bAttacking && Wait <= 0.f && Spell->Moves.Num() > 0 && (!OnSpendMana.IsBound() || OnSpendMana.Execute(Spell->ManaCost)))
	{
		Combo = (Combo + 1) % Spell->Moves.Num();
		FaceTime = 0.5f;
		StartMove(Spell->Moves[Combo], Spell->Pace);
		Wait = (Move ? Move->Hit + 0.22f : 0.5f) / Spell->Pace;
		if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
		{
			Audio->PlayAt(this, TEXT("staff"), GetTip(), 0.5f, Spell->Pace);
		}
	}

	if (Void)
	{
		Void->SetCharge(bCharging ? Charge : 0.f);
	}
	UpdateStaff(Step);
	if (Move && !bReleased && !bCharging && MoveTime >= Move->Hit)
	{
		Release();
	}
	UpdateFire(Step);
}

void UAOEStaffComponent::UpdateStaff(float DeltaTime)
{
	const FVector Velocity = GetOwner()->GetVelocity();
	const double Speed = Velocity.Size2D();
	FAOEStaffKey Goal = AOEStaffMoves::Rest();
	UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(Body->GetAnimInstance());
	const bool bWeight = Animation && Animation->HasWeight();
	// The hips are a moment ahead of the hands, on the way in and on the way out.
	float Turn = 0.f;
	float Drive = 0.f;
	if (Move && bWeight)
	{
		const FAOEStaffKey Ahead = AOEStaffMoves::Sample(*Move, FMath::Min(MoveTime + 0.07f, Move->Length));
		Turn = Ahead.Twist * 0.42f;
		Drive = Ahead.Lean;
	}
	const float Ease = 1.f - FMath::Exp(-DeltaTime * (Move ? 22.f : 6.f));
	HipTurn += (Turn - HipTurn) * Ease;
	HipDrive += (Drive - HipDrive) * Ease;
	if (Move)
	{
		MoveTime += DeltaTime * Pace;
		if (MoveTime >= Move->Length)
		{
			From = Plain;
			Blend = 0.f;
			Move = nullptr;
		}
		else
		{
			Goal = AOEStaffMoves::Sample(*Move, MoveTime);
			if (bCharging)
			{
				// It shakes harder the more it holds.
				const double Shake = 1.0 * Charge * Charge;
				Goal.Middle += FVector(FMath::Sin(Life * 53.f), FMath::Sin(Life * 59.f + 2.f), FMath::Sin(Life * 47.f + 1.f)) * Shake;
				Goal.Direction = (Goal.Direction + FVector(FMath::Sin(Life * 3.1f), FMath::Cos(Life * 3.1f), 0.0) * 0.10).GetSafeNormal();
			}
		}
	}
	if (!Move)
	{
		// Small shifts of grip and weight while he stands; a forward tilt while he runs.
		Goal.Middle += FVector(FMath::Sin(Life * 0.7f) * 1.0, FMath::Sin(Life * 0.9f) * 1.2, FMath::Sin(Life * 1.3f) * 0.6);
		Goal.Direction = (Goal.Direction + FVector(FMath::Sin(Life * 0.53f) * 0.03, 0.16 * FMath::Clamp(Speed / 500.0, 0.0, 1.2) + FMath::Sin(Life * 0.71f) * 0.03, 0.0)).GetSafeNormal();
	}
	// Thrown forwards, he lets the staff trail low behind his shoulder.
	Trail += ((bWeight && Animation->IsLunging() ? 1.f : 0.f) - Trail) * (1.f - FMath::Exp(-DeltaTime * (bWeight && Animation->IsLunging() ? 20.f : 9.f)));
	if (Trail > 0.01f && !Move)
	{
		Goal.Direction = FMath::Lerp(Goal.Direction, FVector(-0.22, -0.80, 0.56), static_cast<double>(Trail)).GetSafeNormal();
		Goal.Middle += FVector(-3.0, -8.0, -2.0) * Trail;
	}
	if (Blend < 1.f)
	{
		Blend = FMath::Min(1.f, Blend + DeltaTime / (Move ? 0.09f : (bWeight ? 0.42f : 0.24f)));
		Goal = Mix(From, Goal, FMath::SmoothStep(0.f, 1.f, Blend));
	}
	Now = Goal;
	Plain = Goal;

	// The chest carries the hands, so the staff has to go where the chest has gone.
	FVector Carried = FVector::ZeroVector;
	if (const USkeletalMesh* Asset = Body->GetSkeletalMeshAsset())
	{
		const int32 Chest = Asset->GetRefSkeleton().FindBoneIndex(TEXT("spine_03"));
		if (Chest != INDEX_NONE)
		{
			const FVector Rest = FAnimationRuntime::GetComponentSpaceTransformRefPose(Asset->GetRefSkeleton(), Chest).GetLocation();
			const FTransform ChestNow = Body->GetSocketTransform(TEXT("spine_03"), RTS_Component);
			Carried = (ChestNow.GetLocation() - Rest) * (bWeight ? 1.0 : 0.8);
			if (bWeight)
			{
				// Shoulders that turn with each stride take the staff round with them, when it is only being carried.
				const FQuat Round = ChestNow.GetRotation() * FAnimationRuntime::GetComponentSpaceTransformRefPose(Asset->GetRefSkeleton(), Chest).GetRotation().Inverse();
				const FVector Way = Round.RotateVector(FVector::YAxisVector);
				const double Yaw = FMath::Clamp(FMath::Atan2(-Way.X, Way.Y), -0.6, 0.6) * (Move ? 0.0 : 0.75);
				Now.Middle = FQuat(FVector::UpVector, Yaw).RotateVector(Now.Middle);
			}
		}
	}
	if (bWeight)
	{
		// The staff has weight of its own: its ends arrive late and swing past.
		const FTransform& Frame = Body->GetComponentTransform();
		const FVector Pull = Frame.InverseTransformVectorNoScale((Velocity - LastVelocity) / FMath::Max(DeltaTime, 0.001f)).GetClampedToMaxSize(2600.0);
		const double Spun = FMath::FindDeltaAngleDegrees(LastTurn, Frame.Rotator().Yaw) / FMath::Max(DeltaTime, 0.001f);
		LastVelocity = Velocity;
		LastTurn = Frame.Rotator().Yaw;
		const double Give = Move ? 0.25 : 1.0;
		const FVector Push = FVector(-Pull.X * 0.011 - FMath::Clamp(Spun, -700.0, 700.0) * 0.010, -Pull.Y * 0.011, (Carried.Z - LastCarried) / FMath::Max(DeltaTime, 0.001f) * 0.05) * Give;
		LastCarried = Carried.Z;
		const double Spring = FMath::Min(DeltaTime, 0.05f);
		SwaySpeed += (Push - Sway * 95.0 - SwaySpeed * 9.0) * Spring;
		Sway += SwaySpeed * Spring;
		Now.Direction = (Now.Direction + FVector(Sway.X, Sway.Y, 0.0)).GetSafeNormal();
		Now.Middle.Z += FMath::Clamp(Sway.Z * -8.0, -3.0, 3.0);
	}
	Now.Middle += Carried;

	const FVector Side = FVector::CrossProduct(Now.Direction, FMath::Abs(Now.Direction.Y) < 0.9 ? FVector::YAxisVector : FVector::XAxisVector).GetSafeNormal();
	Staff->SetRelativeLocationAndRotation(Now.Middle, FRotationMatrix::MakeFromZX(Now.Direction, Side).ToQuat());

	if (Animation)
	{
		FAOEHandTarget Right;
		Right.Location = Now.Middle - Now.Direction * (20.0 * Now.BothHands + 2.0);
		Right.Pole = FVector(-0.75, -0.35, -0.75);
		Right.Weight = 1.f;
		FAOEHandTarget Left;
		Left.Location = Now.Middle + Now.Direction * 24.0;
		Left.Pole = FVector(0.85, -0.20, -0.65);
		Left.Weight = Now.BothHands;
		Right.Shaft = Left.Shaft = Now.Direction;
		Animation->SetHands(Right, Left);
		Animation->SetSpine(Now.Twist - HipTurn, Now.Lean);
		// Back over the rear foot as he gathers, forward and down over the front one as it lands.
		Animation->SetHips(HipTurn, FVector(0.0, HipDrive * 42.0, -FMath::Abs(HipDrive) * 22.0 - FMath::Abs(HipTurn) * 5.0));
	}
}

void UAOEStaffComponent::UpdateFire(float DeltaTime)
{
	const FVector Tip = GetTip();
	const FVector Swing = (Tip - LastTip) / FMath::Max(DeltaTime, 0.001f);
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this);

	// How much fire is on the staff: a pilot flame at rest, more as a spell comes together.
	const bool bGathering = Move && !bReleased && !bCharging;
	const float Held = bCharging ? 0.35f + 0.65f * Charge : (bGathering ? FMath::Clamp(MoveTime / FMath::Max(Move->Hit, 0.05f), 0.f, 1.f) : 0.f);
	FireDebt += DeltaTime * (14.f + 60.f * Held + FMath::Min(static_cast<float>(Swing.Length()) * 0.05f, 45.f) * (Move ? 1.f : 0.f));
	if (Fx)
	{
		while (FireDebt >= 1.f)
		{
			FireDebt -= 1.f;
			// Laid along the path since the last frame, so a fast sweep draws an unbroken line.
			const FVector At = FMath::Lerp(LastTip, Tip, FMath::FRand());
			FAOEFxBurst Lick;
			Lick.Kind = EAOEFxKind::Flame;
			Lick.Count = 1;
			Lick.ConeDegrees = 24.f;
			Lick.Speed = 70.f;
			Lick.Rise = 90.f;
			Lick.Radius = 3.f + 5.f * Held;
			Lick.SizeStart = 26.f + 34.f * Held;
			Lick.SizeEnd = 22.f + 26.f * Held;
			Lick.Life = 0.34f + 0.12f * Held;
			if (Swing.Length() > 260.0)
			{
				// Swung through the air, the fire is dragged along and streams back off the crystal.
				Lick.Direction = Swing;
				Lick.bTrailing = true;
				Lick.ConeDegrees = 6.f;
				Lick.Speed = FMath::Min(static_cast<float>(Swing.Length()) * 0.8f, 900.f);
				Lick.Drag = 5.f;
				Lick.SizeStart *= 1.5f;
				Lick.Life *= 0.75f;
			}
			Fx->Burst(At, Lick);
			if (Held > 0.05f)
			{
				// Drawn in from the air round him, turning as it comes.
				const float Around = Life * 7.f + FMath::FRand() * UE_TWO_PI;
				const float Far = (bCharging ? 105.f : 60.f) * FMath::FRandRange(0.5f, 1.f);
				const FVector Out = FVector(FMath::Cos(Around), FMath::Sin(Around), FMath::FRandRange(-0.7f, 0.5f)) * Far;
				const FVector Across = FVector::CrossProduct(FVector::UpVector, Out).GetSafeNormal();
				FAOEFxBurst Drawn;
				Drawn.Count = 1;
				Drawn.Direction = -Out.GetSafeNormal() + Across * 0.55;
				Drawn.ConeDegrees = 5.f;
				Drawn.Speed = Far * 4.6f;
				Drawn.Drag = 0.6f;
				Drawn.SizeStart = 2.2f;
				Drawn.SizeEnd = 1.6f;
				Drawn.Life = 0.30f;
				Drawn.Radius = 1.f;
				Fx->Burst(Tip + Out, Drawn);
			}
		}
	}
	LastTip = Tip;

	if (Glow)
	{
		// Above the crystal: any closer to him and it burns a gold patch into his breastplate.
		Glow->SetWorldLocation(Tip + FVector(0.0, 0.0, 60.0));
		Glow->SetLightColor(Spell->Colour);
		const float Flicker = 1.f + 0.16f * FMath::Sin(Life * 23.f) + 0.10f * FMath::Sin(Life * 41.f + 1.f);
		Glow->SetIntensity((2.4f + 20.f * Held) * Flicker);
	}
	if (Staff)
	{
		Staff->SetScalarParameterValueOnMaterials(TEXT("Heat"), 0.35f + 2.2f * Held);
	}
}

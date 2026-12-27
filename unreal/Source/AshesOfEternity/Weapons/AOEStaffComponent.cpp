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
#include "Magic/AOEBloodLance.h"
#include "Magic/AOEFireProjectile.h"
#include "Magic/AOESpellDefinition.h"
#include "Combat/AOEDamageable.h"
#include "Engine/HitResult.h"
#include "Engine/OverlapResult.h"
#include "UObject/ConstructorHelpers.h"
#include "Weapons/AOEArrow.h"

namespace
{
	/** Height of the crystal above the middle of the staff, in cm. */
	constexpr double TipHeight = 92.0;
	constexpr float SecondsToFullCharge = 0.95f;
	/** From the grip to the point of the sword. */
	constexpr double BladeLength = 78.0;
	/** The bow, as Tools/Art/arms.py makes it: how far the ends of the limbs are from the grip, and how far behind it the string stands. */
	constexpr double BowHalf = 64.0;
	constexpr double BowBrace = 15.0;
	constexpr double BowDraw = 48.0;

	UStaticMesh* LoadArm(const TCHAR* Name)
	{
		return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Weapons/Starter/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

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
	LearnFirst();
	if (!Spell)
	{
		Spell = Known[0];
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

	UStaticMesh* Thread = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UMaterialInterface* Dark = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Weapons/Starter/M_Arms_String.M_Arms_String"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	const auto Add = [this](UStaticMesh* Model_)
	{
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(GetOwner());
		Piece->SetupAttachment(Body);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->SetStaticMesh(Model_);
		Piece->SetLightingChannels(true, true, false);
		Piece->SetVisibility(false);
		Piece->RegisterComponent();
		return Piece;
	};
	for (TObjectPtr<UStaticMeshComponent>& Half : Strings)
	{
		Half = Add(Thread);
		Half->SetCastShadow(false);
		if (Dark)
		{
			Half->SetMaterial(0, Dark);
		}
	}
	Nocked = Add(LoadArm(TEXT("SM_Arrow")));
	LastTip = GetTip();
}

void UAOEStaffComponent::LearnFirst()
{
	if (Known.IsEmpty())
	{
		// Both ask for skill level 0, so anyone who can hold a staff can cast them.
		Known = { UAOESpellDefinition::CreateEmberBolt(this), UAOESpellDefinition::CreateBloodLance(this) };
	}
}

bool UAOEStaffComponent::SelectSpell(FName Id)
{
	if (Kind != EAOEWeaponKind::Staff)
	{
		return false;
	}
	LearnFirst();
	for (UAOESpellDefinition* One : Known)
	{
		if (One && One->Id == Id)
		{
			if (One != Spell)
			{
				// What was coming together belonged to the other spell.
				Interrupt();
				Spell = One;
				Combo = -1;
				Trace = FAOESpellTrace();
			}
			return true;
		}
	}
	return false;
}

bool UAOEStaffComponent::NextSpell()
{
	const int32 Now_ = Known.IndexOfByKey(Spell);
	return Known.Num() > 1 && Now_ != INDEX_NONE && SelectSpell(Known[(Now_ + 1) % Known.Num()]->Id);
}

void UAOEStaffComponent::Study(UAOESpellDefinition* Unlearnt)
{
	if (Unlearnt && Kind == EAOEWeaponKind::Staff)
	{
		LearnFirst();
		Interrupt();
		Spell = Unlearnt;
		Trace = FAOESpellTrace();
	}
}

void UAOEStaffComponent::SetWeapon(EAOEWeaponKind InKind)
{
	Interrupt();
	bAttacking = false;
	Kind = InKind;
	Combo = -1;
	Wait = 0.35f;
	Plain = From = Now = AOEStaffMoves::Rest(Kind);
	Blend = 1.f;
	StringHand = 0.f;
	switch (Kind)
	{
	case EAOEWeaponKind::Sword: Spell = UAOESpellDefinition::CreateSwordCuts(this); break;
	case EAOEWeaponKind::Bow: Spell = UAOESpellDefinition::CreateBowShot(this); break;
	default: LearnFirst(); Spell = Known[0]; break;
	}
	if (!Staff)
	{
		return;
	}
	const TCHAR* const Asset = Kind == EAOEWeaponKind::Sword ? TEXT("SM_Sword") : TEXT("SM_Bow");
	UStaticMesh* Model = Kind == EAOEWeaponKind::Sword || Kind == EAOEWeaponKind::Bow
		? LoadArm(Asset)
		: LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Weapons/Staff/SM_Staff.SM_Staff"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UE_CLOG(!Model && Kind != EAOEWeaponKind::None, LogAOE, Warning, TEXT("A weapon has not been imported yet. Run the arms and staff stages of Tools/setup_project.py."));
	Staff->SetWorldScale3D(FVector::OneVector);
	Staff->SetStaticMesh(Kind == EAOEWeaponKind::None ? nullptr : Model);
	Staff->SetVisibility(Kind != EAOEWeaponKind::None);
	for (UStaticMeshComponent* Half : Strings)
	{
		Half->SetVisibility(Kind == EAOEWeaponKind::Bow);
	}
	Nocked->SetVisibility(false);
	Glow->SetIntensity(0.f);
	LastTip = GetTip();
}

FName UAOEStaffComponent::GetChargeMove() const
{
	return Kind == EAOEWeaponKind::Sword ? TEXT("CutCharge") : (Kind == EAOEWeaponKind::Bow ? TEXT("DrawCharge") : TEXT("Charge"));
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
	for (TObjectPtr<UStaticMeshComponent>* Piece : { &Strings[0], &Strings[1], &Nocked })
	{
		if (*Piece)
		{
			(*Piece)->DestroyComponent();
			*Piece = nullptr;
		}
	}
	Super::OnUnregister();
}

FVector UAOEStaffComponent::GetTip() const
{
	const FVector Local = Now.Middle + Now.Direction * (Kind == EAOEWeaponKind::Sword ? BladeLength : (Kind == EAOEWeaponKind::Bow ? 0.0 : TipHeight));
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
	if (bCharging || Wait > 0.f || !Spell || Kind == EAOEWeaponKind::None)
	{
		return;
	}
	bCharging = true;
	Charge = 0.f;
	StartMove(GetChargeMove(), 1.f);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		if (Kind == EAOEWeaponKind::Staff)
		{
			const bool bBlood = Spell->School == EAOESkill::Blood;
			Audio->PlayAt(this, bBlood ? TEXT("gore") : TEXT("fire"), GetTip(), bBlood ? 0.3f : 0.4f, bBlood ? 0.5f : 0.55f);
		}
		else if (Kind == EAOEWeaponKind::Bow)
		{
			Audio->PlayAt(this, TEXT("wood"), GetTip(), 0.25f, 0.6f);
		}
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
	if (Charge < 0.15f || !AOEStaffMoves::Find(Spell->ChargedMove) || (OnSpendAether.IsBound() && !OnSpendAether.Execute(Cost)))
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
	switch (Spell->Delivery)
	{
	case EAOESpellDelivery::Blade: Cut(); break;
	case EAOESpellDelivery::Arrow: Shoot(Aim); break;
	default: CastSpell(Tip, Direction); break;
	}
	Loaded = 0.f;
}

void UAOEStaffComponent::Shoot(const FVector& Aim)
{
	const FTransform& Frame = Body->GetComponentTransform();
	AAOEArrow::Loose(GetWorld(), GetOwner(), *Spell, Frame.TransformPosition(Now.Middle + FVector(0.0, 12.0, 3.0)), Aim, Loaded, Power, BurstBonus);
	Thrum = 1.f;
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("staff"), GetTip(), 0.65f, 1.7f - 0.35f * Loaded);
	}
}

void UAOEStaffComponent::Cut()
{
	const AActor* Man = GetOwner();
	const FVector Here = Man->GetActorLocation() + FVector(0.0, 0.0, 30.0);
	const FVector Ahead = Man->GetActorForwardVector();
	const FTransform& Frame = Body->GetComponentTransform();
	const FVector Swing = Frame.TransformVectorNoScale(Edge);
	const float Reach = Spell->Reach * (1.f + 0.18f * Loaded);
	TArray<FOverlapResult> Near;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOECut), true, Man);
	GetWorld()->OverlapMultiByObjectType(Near, Here, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(Reach + 40.f), Params);
	TArray<AActor*, TInlineAllocator<8>> Struck;
	for (const FOverlapResult& Overlap : Near)
	{
		AActor* Other = Overlap.GetActor();
		IAOEDamageable* Target = Cast<IAOEDamageable>(Other);
		if (!Target || !Target->IsAlive() || Struck.Contains(Other))
		{
			continue;
		}
		const FVector To = Target->GetAimPoint() - Here;
		const double Away = To.Size2D();
		const double Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(To.GetSafeNormal2D(), Ahead), -1.0, 1.0)));
		// Someone pressed right up against him cannot be stepped past.
		if (Away > Reach || Off > (Away < 90.0 ? 110.0 : static_cast<double>(Spell->Arc)))
		{
			continue;
		}
		FHitResult Between;
		if (GetWorld()->LineTraceSingleByObjectType(Between, Here, Target->GetAimPoint(), FCollisionObjectQueryParams(ECC_WorldStatic), Params))
		{
			continue;
		}
		Struck.Add(Other);
		FHitResult Flesh;
		const bool bFound = GetWorld()->SweepSingleByChannel(Flesh, Here, Target->GetAimPoint(), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(8.f), Params) && Flesh.GetActor() == Other;
		FAOEHit Blow;
		Blow.Damage = Spell->Damage * FMath::Lerp(1.f, Spell->ChargeDamage, Loaded) * Power * (Struck.Num() > 1 ? 0.7f : 1.f);
		Blow.Direction = (To.GetSafeNormal2D() * 0.8 + Swing * 0.7).GetSafeNormal(UE_SMALL_NUMBER, Ahead);
		Blow.Point = bFound ? FVector(Flesh.ImpactPoint) : Target->GetAimPoint() - To.GetSafeNormal2D() * 18.0;
		Blow.Push = Spell->Push * (1.f + 1.8f * Loaded);
		// The third of the three, and any great blow, knocks an ordinary one off balance.
		Blow.bStagger = Loaded > 0.5f || Combo == 2;
		Blow.Bone = bFound ? Flesh.BoneName : NAME_None;
		Blow.BurstBonus = BurstBonus + 0.4f * Loaded;
		Blow.School = Spell->School;
		Blow.Attack = Spell->Id;
		// One cut earns once, however many it finds. A great blow was paid for with breath.
		Blow.Aether = Struck.Num() == 1 && Loaded <= 0.f ? Spell->AetherReturn : 0.f;
		Blow.Source = GetOwner();
		Target->ReceiveHit(Blow);
	}
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this); Audio && Struck.Num() > 0)
	{
		Audio->PlayAt(this, TEXT("hit"), GetTip(), 0.85f, 0.95f - 0.2f * Loaded);
	}
}

void UAOEStaffComponent::CastSpell(const FVector& Tip, const FVector& Direction)
{
	const bool bBlood = Spell->Delivery == EAOESpellDelivery::Lance;
	if (bBlood)
	{
		AAOEBloodLance::Throw(GetWorld(), GetOwner(), *Spell, Tip, Direction, Loaded, Power, BurstBonus);
	}
	else
	{
		AAOEFireProjectile::Launch(GetWorld(), GetOwner(), *Spell, Tip, Direction, Loaded, Power, BurstBonus);
	}
	if (Void)
	{
		Void->Surge(1.2f + 5.f * Loaded);
	}
	FAOESpellMoment Left;
	Left.At = Tip;
	Left.Direction = Direction;
	Left.Charge = Loaded;
	FAOESpellVFX::Play(this, *Spell, EAOESpellStage::Release, Left);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, bBlood ? TEXT("staff") : TEXT("fire"), Tip, 0.8f, bBlood ? 0.72f - 0.12f * Loaded : 1.f - 0.25f * Loaded);
		if (bBlood)
		{
			Audio->PlayAt(this, TEXT("gore"), Tip, 0.28f, 1.6f - 0.4f * Loaded);
		}
	}
}

void UAOEStaffComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Body || !Staff || !Spell)
	{
		return;
	}
	if (Kind == EAOEWeaponKind::None)
	{
		if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(Body->GetAnimInstance()))
		{
			Animation->SetHands(FAOEHandTarget(), FAOEHandTarget());
			Animation->SetSpine(0.f, 0.f);
			Animation->SetHips(0.f, FVector::ZeroVector);
		}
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
	else if (bAttacking && Wait <= 0.f && Spell->Moves.Num() > 0 && (!OnSpendAether.IsBound() || OnSpendAether.Execute(Spell->AetherCost)))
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
		Void->SetCharge(bCharging && Kind == EAOEWeaponKind::Staff ? Charge : 0.f);
	}
	UpdateStaff(Step);
	if (Move && !bReleased && !bCharging && MoveTime >= Move->Hit)
	{
		Release();
	}
	if (Kind == EAOEWeaponKind::Staff)
	{
		UpdateFire(Step);
	}
	else if (Kind == EAOEWeaponKind::Sword)
	{
		UpdateSteel(DeltaTime);
	}
}

void UAOEStaffComponent::UpdateStaff(float DeltaTime)
{
	const FVector Velocity = GetOwner()->GetVelocity();
	const double Speed = Velocity.Size2D();
	FAOEStaffKey Goal = AOEStaffMoves::Rest(Kind);
	UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(Body->GetAnimInstance());
	const bool bWeight = Animation && Animation->HasWeight();
	// The hips are a moment ahead of the hands, on the way in and on the way out.
	float Turn = 0.f;
	float Drive = 0.f;
	if (Move && bWeight)
	{
		const FAOEStaffKey Ahead = AOEStaffMoves::Sample(*Move, FMath::Min(MoveTime + 0.07f, Move->Length), Kind);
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
			Goal = AOEStaffMoves::Sample(*Move, MoveTime, Kind);
			if (bCharging)
			{
				// It shakes harder the more it holds.
				const double Shake = 1.0 * Charge * Charge;
				Goal.Middle += FVector(FMath::Sin(Life * 53.f), FMath::Sin(Life * 59.f + 2.f), FMath::Sin(Life * 47.f + 1.f)) * Shake;
				Goal.Direction = (Goal.Direction + FVector(FMath::Sin(Life * 3.1f), FMath::Cos(Life * 3.1f), 0.0) * (Kind == EAOEWeaponKind::Staff ? 0.10 : 0.015)).GetSafeNormal();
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

	if (Kind == EAOEWeaponKind::Sword)
	{
		// The edge goes first. At rest it settles, looking down.
		const FVector Point = Now.Middle + Now.Direction * BladeLength;
		FVector Going = Move ? Point - EdgeFrom : FVector::ZeroVector;
		EdgeFrom = Point;
		Going -= Now.Direction * FVector::DotProduct(Going, Now.Direction);
		const FVector Wanted = Going.Size() > 4.0 ? Going.GetSafeNormal() : (Move ? Edge : FVector(0.0, 0.0, -1.0));
		Edge = FMath::Lerp(Edge, FVector::DotProduct(Wanted, Edge) < -0.2 && Move ? -Wanted : Wanted, 1.0 - FMath::Exp(-DeltaTime * (Move ? 26.0 : 5.0)));
		Edge = (Edge - Now.Direction * FVector::DotProduct(Edge, Now.Direction)).GetSafeNormal(UE_SMALL_NUMBER, FVector::YAxisVector);
		Staff->SetRelativeLocationAndRotation(Now.Middle, FRotationMatrix::MakeFromZX(Now.Direction, Edge).ToQuat());
		if (Animation)
		{
			FAOEHandTarget Right;
			Right.Location = Now.Middle;
			Right.Pole = FVector(-0.75, -0.35, -0.75);
			Right.Weight = 1.f;
			FAOEHandTarget Left;
			Left.Location = Now.Middle - Now.Direction * 11.0;
			Left.Pole = FVector(0.85, -0.20, -0.65);
			Left.Weight = Now.BothHands;
			Right.Shaft = Left.Shaft = Now.Direction;
			Animation->SetHands(Right, Left);
			Animation->SetSpine(Now.Twist - HipTurn, Now.Lean);
			Animation->SetHips(HipTurn, FVector(0.0, HipDrive * 42.0, -FMath::Abs(HipDrive) * 22.0 - FMath::Abs(HipTurn) * 5.0));
		}
		return;
	}
	if (Kind == EAOEWeaponKind::Bow)
	{
		UpdateBow(DeltaTime);
		return;
	}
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

void UAOEStaffComponent::UpdateBow(float DeltaTime)
{
	// The limbs bend towards him, so the string stands behind his left hand. Its middle is wherever his right hand has taken it.
	const FQuat Held = FRotationMatrix::MakeFromZX(Now.Direction, FVector::XAxisVector).ToQuat();
	Staff->SetRelativeLocationAndRotation(Now.Middle, Held);
	const bool bDrawing = Move && (bCharging || !bReleased);
	StringHand = FMath::FInterpTo(StringHand, bDrawing ? 1.f : 0.f, DeltaTime, bDrawing ? 16.f : 7.f);
	Thrum = FMath::Max(0.f, Thrum - DeltaTime * 4.5f);
	const double Draw = bDrawing ? Now.BothHands : 0.0;
	const FVector Nock = Now.Middle + Held.RotateVector(FVector(1.6 * Thrum * FMath::Sin(Life * 190.f), -BowBrace - BowDraw * Draw, 0.0));
	for (int32 Half = 0; Half < 2; ++Half)
	{
		// The bow is one stiff piece, so the ends of the string stay on its ends.
		const FVector End = Now.Middle + Held.RotateVector(FVector(0.0, -BowBrace, (Half == 0 ? 1.0 : -1.0) * BowHalf));
		const FVector Along = End - Nock;
		Strings[Half]->SetRelativeLocationAndRotation((End + Nock) * 0.5, FRotationMatrix::MakeFromZ(Along).ToQuat());
		Strings[Half]->SetRelativeScale3D(FVector(0.0045, 0.0045, Along.Size() / 100.0));
	}
	Nocked->SetVisibility(bDrawing && StringHand > 0.35f);
	// Made with its middle at the origin and its point upwards.
	const FVector Way = (Now.Middle + Held.RotateVector(FVector(0.0, 0.0, 3.0)) - Nock).GetSafeNormal(UE_SMALL_NUMBER, FVector::YAxisVector);
	Nocked->SetRelativeLocationAndRotation(Nock + Way * 39.0, FRotationMatrix::MakeFromZ(Way).ToQuat());

	if (UAOEAnimInstance* Animation = Cast<UAOEAnimInstance>(Body->GetAnimInstance()))
	{
		FAOEHandTarget Left;
		Left.Location = Now.Middle;
		Left.Pole = FVector(0.65, -0.20, -0.85);
		Left.Weight = 1.f;
		FAOEHandTarget Right;
		Right.Location = Nock + FVector(-1.5, -2.0, 0.0);
		// The elbow stays high and goes straight back.
		Right.Pole = FVector(-0.80, -0.65, 0.15);
		Right.Weight = StringHand;
		Right.Shaft = Left.Shaft = Now.Direction;
		Animation->SetHands(Right, Left);
		Animation->SetSpine(Now.Twist - HipTurn, Now.Lean);
		Animation->SetHips(HipTurn, FVector(0.0, HipDrive * 20.0, -FMath::Abs(HipTurn) * 5.0));
	}
}

void UAOEStaffComponent::UpdateSteel(float DeltaTime)
{
	// The air it cuts, for as long as a blink. The blade itself is too quick to be seen whole.
	const FVector Tip = GetTip();
	const FVector Root = Body->GetComponentTransform().TransformPosition(Now.Middle);
	const FVector Blade = (Tip - Root).GetSafeNormal();
	constexpr float Lasts = 0.13f;
	for (FSwept& One : Swept)
	{
		One.Age += DeltaTime;
	}
	Swept.RemoveAll([](const FSwept& One) { return One.Age > Lasts; });
	const double Quick = (Tip - LastTip).Size() / FMath::Max(DeltaTime, 0.001f);
	// Only a cut leaves anything behind it: not a step, not a turn, not the arm coming back.
	Slash = FMath::FInterpTo(Slash, Move && !bCharging ? FMath::Clamp(static_cast<float>((Quick - 420.0) / 900.0), 0.f, 1.f) : 0.f, DeltaTime, Move && Quick > 420.0 ? 40.f : 16.f);
	if (UAOEFxSubsystem* Fx = Slash > 0.03f && Swept.Num() > 0 ? UAOEFxSubsystem::Get(this) : nullptr)
	{
		// Turned about the axis of its last stretch, and as far back as it came round that axis.
		const FVector Before = Swept.Last().Blade;
		const FVector Axis = FVector::CrossProduct(Swept.Num() > 1 ? Swept[Swept.Num() - 2].Blade : Before, Blade).GetSafeNormal();
		double Span = FMath::Acos(FMath::Clamp(FVector::DotProduct(Before, Blade), -1.0, 1.0));
		for (int32 Index = Swept.Num() - 1; Index > 0; --Index)
		{
			Span += FMath::Acos(FMath::Clamp(FVector::DotProduct(Swept[Index - 1].Blade, Swept[Index].Blade), -1.0, 1.0));
		}
		if (!Axis.IsNearlyZero() && Span > 0.12)
		{
			Fx->Sweep(Root, Blade, Axis, static_cast<float>((Tip - Root).Size()) * 1.03f, static_cast<float>(FMath::Min(Span, 2.7)), Slash * (0.75f + 0.45f * Loaded));
		}
	}
	Swept.Add({ Blade, 0.f });
	LastTip = Tip;
}

void UAOEStaffComponent::UpdateFire(float DeltaTime)
{
	const FVector Tip = GetTip();
	const FVector Swing = (Tip - LastTip) / FMath::Max(DeltaTime, 0.001f);

	// How much fire is on the staff: a pilot flame at rest, more as a spell comes together.
	const bool bGathering = Move && !bReleased && !bCharging;
	const float Held = bCharging ? 0.35f + 0.65f * Charge : (bGathering ? FMath::Clamp(MoveTime / FMath::Max(Move->Hit, 0.05f), 0.f, 1.f) : 0.f);
	FAOESpellMoment Moment;
	Moment.At = Tip;
	Moment.Before = LastTip;
	Moment.Held = Held;
	Moment.bCharging = bCharging;
	Moment.Speed = Move ? static_cast<float>(Swing.Length()) : 0.f;
	Moment.Direction = Swing;
	Moment.Age = Life;
	Moment.Step = DeltaTime;
	FAOESpellVFX::Play(this, *Spell, EAOESpellStage::Gather, Moment, Trace);
	LastTip = Tip;

	if (Glow)
	{
		// Above the crystal: any closer to him and it burns a gold patch into his breastplate.
		Glow->SetWorldLocation(Tip + FVector(0.0, 0.0, 60.0));
		Glow->SetLightColor(Spell->Colour);
		const float Flicker = 1.f + 0.16f * FMath::Sin(Life * 23.f) + 0.10f * FMath::Sin(Life * 41.f + 1.f);
		// Blood is no lamp, and neither is stone: just enough to see the staff by, and steady.
		Glow->SetIntensity(Spell->School == EAOESkill::Blood || Spell->School == EAOESkill::Earth ? 0.7f + 1.6f * Held : (2.4f + 20.f * Held) * Flicker);
	}
	if (Staff)
	{
		Staff->SetScalarParameterValueOnMaterials(TEXT("Heat"), Spell->School == EAOESkill::Blood || Spell->School == EAOESkill::Earth ? 0.05f : 0.35f + 2.2f * Held);
	}
}

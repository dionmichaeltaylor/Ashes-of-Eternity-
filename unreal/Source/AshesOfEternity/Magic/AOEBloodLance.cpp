#include "Magic/AOEBloodLance.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Combat/AOEDamageable.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Magic/AOESpellDefinition.h"

namespace
{
	/** How many it can go through, and what each one leaves of its strength. */
	constexpr int32 MostRunThrough = 4;
	constexpr float KeptThrough = 0.78f;
	/** From the middle of the model to its point. */
	constexpr double HalfPoint = 52.0;
}

AAOEBloodLance::AAOEBloodLance()
{
	PrimaryActorTick.bCanEverTick = true;
	Lance = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lance"));
	Lance->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Lance->SetReceivesDecals(false);
	SetRootComponent(Lance);
}

AAOEBloodLance* AAOEBloodLance::Throw(UWorld* World, AActor* Caster, const UAOESpellDefinition& InSpell, const FVector& From, const FVector& Direction, float InCharge, float InPower, float InBurstBonus)
{
	if (!World)
	{
		return nullptr;
	}
	FActorSpawnParameters How;
	How.Owner = Caster;
	How.Instigator = Cast<APawn>(Caster);
	How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAOEBloodLance* One = World->SpawnActor<AAOEBloodLance>(From, FRotationMatrix::MakeFromZ(Direction).Rotator(), How);
	if (One)
	{
		One->Spell = &InSpell;
		One->Way = Direction;
		One->Speed = InSpell.Speed * (1.f + 0.2f * InCharge);
		One->Charge = InCharge;
		One->Power = InPower;
		One->BurstBonus = InBurstBonus;
		// Grown by the charge, and from nothing in the first moments: it is still hardening as it leaves the staff.
		One->SetActorScale3D(FVector(0.35 + 0.3 * InCharge));
		// It is a liquid now, drawn by the spell's own look (EAOEFxKind::Gout). The hard model it used to be shows only where that is missing.
		if (!LoadObject<UObject>(nullptr, TEXT("/Game/FX/M_FxGout.M_FxGout"), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			One->Lance->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Magic/SM_BloodLance.SM_BloodLance"), nullptr, LOAD_NoWarn | LOAD_Quiet));
		}
	}
	return One;
}

void AAOEBloodLance::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bBroken || !Spell)
	{
		return;
	}
	Age += DeltaTime;
	const double Grown = FMath::Lerp(0.35, 1.0, static_cast<double>(FMath::Clamp(Age / 0.07f, 0.f, 1.f))) * (1.0 + 0.45 * Charge);
	SetActorScale3D(FVector(Grown));
	// It turns as it goes, like anything thrown well.
	SetActorRotation(FRotationMatrix::MakeFromZ(Way).ToQuat() * FQuat(FVector::UpVector, Age * 9.0));

	const FVector Here = GetActorLocation();
	// The first look starts at his own chest, so someone standing against the staff is still run through.
	const FVector From = bFirstTick && GetOwner() ? FVector(GetOwner()->GetActorLocation().X, GetOwner()->GetActorLocation().Y, Here.Z) : Here + Way * HalfPoint * Grown * 0.6;
	bFirstTick = false;
	const FVector To = Here + Way * (Speed * DeltaTime + HalfPoint * Grown);

	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEBloodLance), true, this);
	Params.AddIgnoredActor(GetOwner());
	FHitResult Wall;
	const bool bWall = GetWorld()->LineTraceSingleByChannel(Wall, From, To, ECC_Visibility, Params);
	const FVector Reach = bWall ? FVector(Wall.ImpactPoint) : To;
	for (const TWeakObjectPtr<AActor>& Other : Run)
	{
		Params.AddIgnoredActor(Other.Get());
	}
	// One after another, in the order it meets them.
	FHitResult Body;
	while (Run.Num() < MostRunThrough && GetWorld()->SweepSingleByChannel(Body, From, Reach, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(12.f + 7.f * Charge), Params))
	{
		AActor* Other = Body.GetActor();
		if (!Other)
		{
			break;
		}
		Params.AddIgnoredActor(Other);
		const IAOEDamageable* Target = Cast<IAOEDamageable>(Other);
		if (!Target || !Target->IsAlive())
		{
			continue;
		}
		Pierce(Body);
		if (Run.Num() >= MostRunThrough)
		{
			Break(Body.ImpactPoint, FVector::ZeroVector, true);
			return;
		}
	}
	if (bWall)
	{
		Break(Wall.ImpactPoint, Wall.ImpactNormal, false);
		return;
	}
	const FVector Next = Here + Way * Speed * DeltaTime;
	if (Age > Spell->Lifetime)
	{
		Break(Next, FVector::ZeroVector, true);
		return;
	}
	SetActorLocation(Next);

	FAOESpellMoment Now;
	Now.At = Next - Way * HalfPoint * Grown * 0.75;
	Now.Before = Here - Way * HalfPoint * Grown * 0.75;
	Now.Direction = Way;
	Now.Charge = Charge;
	Now.Age = Age;
	Now.Step = DeltaTime;
	FAOESpellVFX::Play(this, *Spell, EAOESpellStage::Travel, Now, Trace);
}

void AAOEBloodLance::Pierce(const FHitResult& Hit)
{
	AActor* Other = Hit.GetActor();
	IAOEDamageable* Target = Cast<IAOEDamageable>(Other);
	FAOEHit Blow;
	Blow.Damage = Spell->Damage * FMath::Lerp(1.f, Spell->ChargeDamage, Charge) * Power * FMath::Pow(KeptThrough, static_cast<float>(Run.Num()));
	Blow.Direction = Way;
	Blow.Point = Hit.ImpactPoint;
	Blow.Push = Spell->Push * (1.f + 1.4f * Charge);
	Blow.bStagger = Charge > 0.6f;
	Blow.BleedSeconds = Spell->BleedSeconds * (1.f + 0.5f * Charge);
	Blow.Bone = Hit.BoneName;
	Blow.BurstBonus = BurstBonus + 0.35f + 0.5f * Charge;
	Blow.School = Spell->School;
	Blow.Attack = Spell->Id;
	// One throw earns once, however many it goes through.
	Blow.Aether = Run.IsEmpty() ? Spell->AetherReturn : 0.f;
	Blow.Source = GetOwner();
	Run.Add(Other);
	Target->ReceiveHit(Blow);

	FAOESpellMoment Now;
	Now.At = Hit.ImpactPoint;
	Now.Direction = Way;
	Now.Normal = Hit.ImpactNormal;
	Now.Charge = Charge;
	Now.bFlesh = true;
	Now.bThrough = true;
	FAOESpellVFX::Play(this, *Spell, EAOESpellStage::Impact, Now);
}

void AAOEBloodLance::Break(const FVector& At, const FVector& Normal, bool bFlesh)
{
	bBroken = true;
	FAOESpellMoment Now;
	Now.At = At;
	Now.Direction = Way;
	Now.Normal = Normal;
	Now.Charge = Charge;
	Now.bFlesh = bFlesh;
	FAOESpellVFX::Play(this, *Spell, EAOESpellStage::Impact, Now);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, TEXT("gore"), At, 0.45f + 0.2f * Charge, 1.35f - 0.25f * Charge);
	}
	Destroy();
}

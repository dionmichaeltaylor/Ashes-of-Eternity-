#include "Weapons/AOEArrow.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Combat/AOEDamageable.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/AOEFxSubsystem.h"
#include "Magic/AOESpellDefinition.h"

namespace
{
	constexpr float Fall = 520.f;
	constexpr double ShaftLength = 78.0;
}

AAOEArrow::AAOEArrow()
{
	PrimaryActorTick.bCanEverTick = true;
	Shaft = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Shaft"));
	Shaft->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shaft->SetReceivesDecals(false);
	SetRootComponent(Shaft);
	InitialLifeSpan = 9.f;
}

AAOEArrow* AAOEArrow::Loose(UWorld* World, AActor* Archer, const UAOESpellDefinition& Shot, const FVector& From, const FVector& At, float InCharge, float InPower, float InBurstBonus)
{
	const float Speed = Shot.Speed * FMath::Lerp(1.f, 1.45f, InCharge);
	FVector Way = At - From;
	// Aimed over the mark by as much as it will drop.
	const float Time = static_cast<float>(Way.Size()) / Speed;
	Way = (Way + FVector(0.0, 0.0, 0.5 * Fall * Time * Time)).GetSafeNormal(UE_SMALL_NUMBER, Archer->GetActorForwardVector());
	FActorSpawnParameters How;
	How.Owner = Archer;
	How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAOEArrow* Arrow = World->SpawnActor<AAOEArrow>(From, FRotationMatrix::MakeFromZ(Way).Rotator(), How);
	if (Arrow)
	{
		Arrow->Shot = &Shot;
		Arrow->Velocity = Way * Speed;
		Arrow->Charge = InCharge;
		Arrow->Power = InPower;
		Arrow->BurstBonus = InBurstBonus;
		Arrow->Shaft->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Weapons/Starter/SM_Arrow.SM_Arrow"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	}
	return Arrow;
}

void AAOEArrow::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bLanded || !Shot)
	{
		return;
	}
	Velocity.Z -= Fall * DeltaTime;
	// The first look starts at his own chest, so someone standing against the bow is still hit.
	const FVector From = bFirstTick && GetOwner() ? FMath::Lerp(GetActorLocation(), GetOwner()->GetActorLocation() + FVector(0.0, 0.0, 30.0), 0.8) : GetActorLocation();
	bFirstTick = false;
	const FVector To = GetActorLocation() + Velocity * DeltaTime;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AOEArrow), true, this);
	Params.AddIgnoredActor(GetOwner());
	FHitResult Body;
	FHitResult Wall;
	const bool bBody = GetWorld()->SweepSingleByChannel(Body, From, To, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(9.f), Params) && Cast<IAOEDamageable>(Body.GetActor());
	const bool bWall = GetWorld()->LineTraceSingleByChannel(Wall, From, To, ECC_Visibility, Params);
	if (bBody || bWall)
	{
		const bool bFlesh = bBody && (!bWall || Body.Distance <= Wall.Distance);
		Land(bFlesh ? Body : Wall, bFlesh);
		return;
	}
	SetActorLocationAndRotation(To, FRotationMatrix::MakeFromZ(Velocity).Rotator());
	if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this))
	{
		// The air it cut, seen for a blink. Without it a fast arrow is only there in one picture out of three.
		FAOEFxBurst Air;
		Air.Kind = EAOEFxKind::Smoke;
		Air.Count = 1;
		Air.Direction = Velocity;
		Air.ConeDegrees = 1.f;
		Air.Speed = 30.f;
		Air.SizeStart = 5.f;
		Air.SizeEnd = 11.f;
		Air.Life = 0.16f;
		Air.Colour = FLinearColor(0.20f, 0.20f, 0.21f, 0.10f + 0.12f * Charge);
		for (int32 Index = 0; Index < 3; ++Index)
		{
			Fx->Burst(FMath::Lerp(From, To, (Index + 0.5) / 3.0), Air);
		}
	}
}

void AAOEArrow::Land(const FHitResult& Hit, bool bBody)
{
	bLanded = true;
	SetActorTickEnabled(false);
	const FVector Way = Velocity.GetSafeNormal();
	const FVector At = Hit.ImpactPoint;
	SetActorLocationAndRotation(At - Way * (ShaftLength * (bBody ? 0.30 : 0.36)), FRotationMatrix::MakeFromZ(Way).Rotator());
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, bBody ? TEXT("hit") : TEXT("wood"), At, bBody ? 0.7f : 0.5f, 1.25f);
	}
	if (!bBody)
	{
		if (UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this))
		{
			FAOEFxBurst Dust;
			Dust.Kind = EAOEFxKind::Smoke;
			Dust.Count = 3;
			Dust.Direction = Hit.ImpactNormal;
			Dust.ConeDegrees = 50.f;
			Dust.Speed = 90.f;
			Dust.Drag = 3.f;
			Dust.SizeStart = 7.f;
			Dust.SizeEnd = 26.f;
			Dust.Life = 0.5f;
			Dust.Colour = FLinearColor(0.10f, 0.085f, 0.065f, 0.22f);
			Fx->Burst(At, Dust);
		}
		return;
	}
	// It goes down with the body, and is gone when the body is.
	if (USceneComponent* Flesh = Hit.GetComponent())
	{
		AttachToComponent(Flesh, FAttachmentTransformRules::KeepWorldTransform, Hit.BoneName);
	}
	if (IAOEDamageable* Target = Cast<IAOEDamageable>(Hit.GetActor()); Target && Target->IsAlive())
	{
		FAOEHit Blow;
		Blow.Damage = Shot->Damage * FMath::Lerp(1.f, Shot->ChargeDamage, Charge) * Power;
		Blow.Direction = Way;
		Blow.Point = At;
		Blow.Push = Shot->Push * (1.f + 1.5f * Charge);
		Blow.bStagger = Charge > 0.8f;
		Blow.Bone = Hit.BoneName;
		Blow.BurstBonus = BurstBonus;
		Blow.School = Shot->School;
		Blow.Attack = Shot->Id;
		Blow.Aether = Charge > 0.f ? 0.f : Shot->AetherReturn;
		Blow.Source = GetOwner();
		Target->ReceiveHit(Blow);
	}
}

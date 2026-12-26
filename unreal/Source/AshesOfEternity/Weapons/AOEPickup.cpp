#include "Weapons/AOEPickup.h"

#include "Audio/AOEAudioSubsystem.h"
#include "Characters/AOECharacter.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "FX/AOEFxSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Progression/AOEProgressionCatalogue.h"
#include "Progression/AOEProgressionComponent.h"
#include "Weapons/AOEStaffComponent.h"

AAOEPickup::AAOEPickup()
{
	PrimaryActorTick.bCanEverTick = true;
	Reach = CreateDefaultSubobject<USphereComponent>(TEXT("Reach"));
	Reach->SetSphereRadius(50.f);
	Reach->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Reach->SetCollisionObjectType(ECC_Destructible);
	Reach->SetCollisionResponseToAllChannels(ECR_Ignore);
	Reach->SetGenerateOverlapEvents(false);
	SetRootComponent(Reach);
	Piece = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Piece"));
	Piece->SetupAttachment(Reach);
	Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void AAOEPickup::BeginPlay()
{
	Super::BeginPlay();
	const TCHAR* const Asset = Weapon == EAOEWeaponKind::Sword ? TEXT("/Game/Weapons/Starter/SM_Sword.SM_Sword")
		: (Weapon == EAOEWeaponKind::Bow ? TEXT("/Game/Weapons/Starter/SM_Bow.SM_Bow") : TEXT("/Game/Weapons/Staff/SM_Staff.SM_Staff"));
	Piece->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Asset, nullptr, LOAD_NoWarn | LOAD_Quiet));
}

bool AAOEPickup::IsHis(const APawn* Pawn) const
{
	const AAOECharacter* Hero = Cast<AAOECharacter>(Pawn);
	const FAOEClassDefinition* Class = Hero ? FAOEProgressionCatalogue::Get().FindClass(Hero->GetProgression()->GetRecord().ClassId) : nullptr;
	return Class && Class->Weapon == Weapon && Hero->GetStaff()->GetWeapon() == EAOEWeaponKind::None;
}

void AAOEPickup::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const AAOECharacter* Hero = Cast<AAOECharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Hero)
	{
		return;
	}
	// The one in his hands is not lying here as well.
	const bool bGone = Hero->GetStaff()->GetWeapon() == Weapon;
	if (Piece->IsVisible() == bGone)
	{
		Piece->SetVisibility(!bGone);
	}
	if (!IsHis(Hero))
	{
		return;
	}
	Glint -= DeltaTime;
	UAOEFxSubsystem* Fx = UAOEFxSubsystem::Get(this);
	if (Fx && Glint <= 0.f)
	{
		// A few warm motes, so the eye finds it in the grass.
		Glint = 0.22f;
		FAOEFxBurst Mote;
		Mote.Count = 1;
		Mote.Direction = FVector::UpVector;
		Mote.ConeDegrees = 25.f;
		Mote.Speed = 26.f;
		Mote.Drag = 0.4f;
		Mote.Rise = 10.f;
		Mote.Swirl = 40.f;
		Mote.Radius = 30.f;
		Mote.SizeStart = 1.5f;
		Mote.SizeEnd = 0.4f;
		Mote.Life = 1.8f;
		Fx->Burst(GetActorLocation() + FVector(0.0, 0.0, 8.0), Mote);
	}
}

FText AAOEPickup::GetInteractionPrompt_Implementation(const APawn* InstigatorPawn) const
{
	if (!IsHis(InstigatorPawn))
	{
		return FText::GetEmpty();
	}
	switch (Weapon)
	{
	case EAOEWeaponKind::Sword: return NSLOCTEXT("AOE", "TakeSword", "Take the sword");
	case EAOEWeaponKind::Bow: return NSLOCTEXT("AOE", "TakeBow", "Take the bow");
	default: return NSLOCTEXT("AOE", "TakeStaff", "Take the staff");
	}
}

void AAOEPickup::Interact_Implementation(APawn* InstigatorPawn)
{
	AAOECharacter* Hero = Cast<AAOECharacter>(InstigatorPawn);
	if (!Hero || !IsHis(Hero))
	{
		return;
	}
	Hero->SetWeapon(Weapon);
	if (UAOEAudioSubsystem* Audio = UAOEAudioSubsystem::Get(this))
	{
		Audio->PlayAt(this, Weapon == EAOEWeaponKind::Sword ? TEXT("armour0") : TEXT("wood"), GetActorLocation(), 0.7f);
	}
}

#include "World/AOEOpening.h"

#include "Characters/AOECharacter.h"
#include "Core/AOEPlayerController.h"
#include "Engine/World.h"
#include "Progression/AOEProgressionComponent.h"
#include "UI/AOEHUD.h"
#include "Weapons/AOEStaffComponent.h"
#include "World/AOEStory.h"

namespace
{
	constexpr float DarkSeconds = 1.4f;
	constexpr float LyingSeconds = 4.2f;
	constexpr float RisingSeconds = 3.4f;
}

AAOEOpening::AAOEOpening()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AAOEOpening::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	StepTime += DeltaTime;
	AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetWorld()->GetFirstPlayerController());
	AAOECharacter* Hero = Player ? Cast<AAOECharacter>(Player->GetPawn()) : nullptr;
	AAOEHUD* HUD = Player ? Player->GetHUD<AAOEHUD>() : nullptr;
	if (!Hero || !HUD || Step == EStep::Done)
	{
		return;
	}
	if (AOEStory::Has(this, AOEStory::Awake) && Step < EStep::Armed)
	{
		// A game that has been played before, or a film that begins later. A saved game may be loaded in the middle of this, too.
		if (Step != EStep::Waiting)
		{
			Player->SetIgnoreMoveInput(false);
		}
		HUD->Darken(0.f, 0.f);
		Go(EStep::Done);
		return;
	}
	switch (Step)
	{
	case EStep::Waiting:
		// The title shows the field with nobody standing in it.
		Hero->LieDown();
		HUD->Darken(1.f, 0.f);
		StepTime = AOEStory::IsHeld() ? 0.f : StepTime;
		if (!HUD->IsTitleShown() && StepTime > 0.4f)
		{
			Player->SetIgnoreMoveInput(true);
			Hero->SetWeapon(EAOEWeaponKind::None);
			Go(EStep::Dark);
		}
		break;
	case EStep::Dark:
		if (StepTime > DarkSeconds)
		{
			HUD->Darken(0.f, 3.6f);
			Go(EStep::Lying);
		}
		break;
	case EStep::Lying:
		if (StepTime > LyingSeconds)
		{
			Hero->ComeTo();
			Go(EStep::Rising);
		}
		break;
	case EStep::Rising:
		if (StepTime > RisingSeconds)
		{
			HUD->ShowMessage(TEXT("You do not remember how you came here"), 4.5f);
			Go(EStep::Choosing);
		}
		break;
	case EStep::Choosing:
		if (!Hero->GetProgression()->GetRecord().ClassId.IsNone())
		{
			Player->SetIgnoreMoveInput(false);
			AOEStory::Set(this, AOEStory::Awake);
			Go(EStep::Armed);
		}
		else if (StepTime > 2.6f && !HUD->GetMenu().IsOpen())
		{
			// Closing it without choosing only puts it off for a moment.
			Player->ToggleMenu();
			StepTime = 1.2f;
		}
		break;
	case EStep::Armed:
		if (Hero->GetStaff()->GetWeapon() != EAOEWeaponKind::None)
		{
			Go(EStep::Done);
		}
		break;
	default:
		break;
	}
}

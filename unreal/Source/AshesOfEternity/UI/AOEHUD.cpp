#include "UI/AOEHUD.h"

#include "Characters/AOEAttributeSet.h"
#include "Characters/AOECharacter.h"
#include "Enemies/AOEEnemy.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Core/AOEPlayerController.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Interaction/AOEInteractionComponent.h"
#include "Progression/AOEProgressionCatalogue.h"
#include "Progression/AOEProgressionComponent.h"
#include "Weapons/AOEStaffComponent.h"

void AAOEHUD::ShowMessage(const FString& Message, float Seconds)
{
	CurrentMessage = Message;
	MessageEndTime = GetWorld()->GetRealTimeSeconds() + Seconds;
}

void AAOEHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}

	const AAOECharacter* Character = Cast<AAOECharacter>(GetOwningPawn());
	if (Character && Menu.IsOpen())
	{
		DrawMenu(*Character->GetProgression());
		return;
	}

	if (bTitle)
	{
		DrawTitle();
		return;
	}

	const float CentreX = Canvas->ClipX * 0.5f;
	const float CentreY = Canvas->ClipY * 0.5f;
	const AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetOwningPlayerController());
	FVector2D Cursor;
	if (Player && Player->GetCursor(Cursor))
	{
		DrawReticle(Cursor);
	}
	else if (!Player || !Player->bShowMouseCursor)
	{
		DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.7f), CentreX - 1.5f, CentreY - 1.5f, 3.f, 3.f);
	}

	if (Character)
	{
		DrawEnemies(*Character);
		DrawVitals(*Character);
		DrawLevel(*Character->GetProgression());
		const FText Prompt = Character->GetInteraction()->GetFocusedPrompt();
		if (!Prompt.IsEmpty())
		{
			DrawCentredText(TEXT("[E]  ") + Prompt.ToString(), CentreY + 40.f, FLinearColor::White);
		}
	}

	if (GetWorld()->GetRealTimeSeconds() < MessageEndTime)
	{
		DrawCentredText(CurrentMessage, Canvas->ClipY * 0.15f, FLinearColor(1.f, 0.75f, 0.4f));
	}
}

void AAOEHUD::DrawReticle(const FVector2D& At)
{
	// A pointed diamond of old gold, dark underneath so it holds on snow and on mud.
	const float X = static_cast<float>(At.X);
	const float Y = static_cast<float>(At.Y);
	const float Size = Canvas->ClipY * 0.012f;
	const auto Diamond = [this, X, Y](float Radius, float Thick, const FLinearColor& Colour)
	{
		DrawLine(X, Y - Radius, X + Radius * 0.72f, Y, Colour, Thick);
		DrawLine(X + Radius * 0.72f, Y, X, Y + Radius, Colour, Thick);
		DrawLine(X, Y + Radius, X - Radius * 0.72f, Y, Colour, Thick);
		DrawLine(X - Radius * 0.72f, Y, X, Y - Radius, Colour, Thick);
	};
	Diamond(Size, 4.f, FLinearColor(0.f, 0.f, 0.f, 0.75f));
	Diamond(Size, 1.6f, FLinearColor(0.86f, 0.66f, 0.34f, 1.f));
	DrawRect(FLinearColor(0.95f, 0.82f, 0.55f, 1.f), X - 1.f, Y - 1.f, 2.f, 2.f);
}

void AAOEHUD::SetTitleShown(bool bShown)
{
	bTitle = bShown;
	TitleFade = 0.f;
}

void AAOEHUD::DrawTitle()
{
	TitleFade = FMath::Min(1.f, TitleFade + RenderDelta * 0.5f);
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	UFont* Font = GEngine->GetLargeFont();
	const FString Name = TEXT("ASHES OF ETERNITY");
	const float Scale = Canvas->ClipY / 270.f;
	float Width = 0.f;
	float Height = 0.f;
	GetTextSize(Name, Width, Height, Font, Scale);
	DrawText(Name, FLinearColor(0.80f, 0.72f, 0.60f, TitleFade), (Canvas->ClipX - Width) * 0.5f, Canvas->ClipY * 0.34f, Font, Scale);
	const float Breath = 0.55f + 0.35f * FMath::Sin(GetWorld()->GetRealTimeSeconds() * 2.f);
	DrawCentredText(TEXT("Press any button"), Canvas->ClipY * 0.72f, FLinearColor(0.80f, 0.76f, 0.70f, Breath * TitleFade));
}

void AAOEHUD::DrawBar(float X, float Y, float Width, float Height, float Share, float Trail, const FLinearColor& Colour)
{
	DrawRect(FLinearColor(0.30f, 0.27f, 0.23f, 0.75f), X - 2.f, Y - 2.f, Width + 4.f, Height + 4.f);
	DrawRect(FLinearColor(0.012f, 0.010f, 0.010f, 0.92f), X, Y, Width, Height);
	DrawRect(FLinearColor(0.65f, 0.55f, 0.42f, 0.85f), X, Y, Width * FMath::Clamp(Trail, 0.f, 1.f), Height);
	DrawRect(Colour, X, Y, Width * FMath::Clamp(Share, 0.f, 1.f), Height);
	DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.07f), X, Y, Width * FMath::Clamp(Share, 0.f, 1.f), Height * 0.35f);
}

void AAOEHUD::DrawVitals(const AAOECharacter& Character)
{
	// Red closing in from the edges after a blow.
	if (Character.GetHurt() > 0.f)
	{
		const float Alpha = 0.10f * Character.GetHurt();
		for (int32 Ring = 0; Ring < 6; ++Ring)
		{
			const float Depth = Canvas->ClipY * 0.022f * static_cast<float>(Ring + 1);
			const FLinearColor Red(0.30f, 0.f, 0.f, Alpha);
			DrawRect(Red, 0.f, 0.f, Canvas->ClipX, Depth);
			DrawRect(Red, 0.f, Canvas->ClipY - Depth, Canvas->ClipX, Depth);
			DrawRect(Red, 0.f, Depth, Depth, Canvas->ClipY - Depth * 2.f);
			DrawRect(Red, Canvas->ClipX - Depth, Depth, Depth, Canvas->ClipY - Depth * 2.f);
		}
	}

	const UAOEAttributeSet* Stats = Character.GetAttributes();
	const float Health = Stats->GetHealth() / FMath::Max(Stats->GetMaxHealth(), 1.f);
	HealthTrail = Health > HealthTrail ? Health : FMath::FInterpTo(HealthTrail, Health, RenderDelta, 2.2f);
	// Health in the middle, thin lines of mana and stamina under it, held between two points of old gold.
	const float Unit = Canvas->ClipY / 1080.f;
	const float Middle = Canvas->ClipX * 0.5f;
	const float Foot = Canvas->ClipY - 62.f * Unit;
	for (int32 Band = 0; Band < 14; ++Band)
	{
		const float Rise = 11.f * Unit * static_cast<float>(Band);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.055f), Middle - 520.f * Unit + Rise * 1.6f, Canvas->ClipY - 154.f * Unit + Rise, 1040.f * Unit - Rise * 3.2f, 154.f * Unit - Rise);
	}
	const auto Line = [this, Middle](float Y, float Half, float Tall, float Share, float Trail, const FLinearColor& Deep, const FLinearColor& Bright)
	{
		DrawRect(FLinearColor(0.42f, 0.31f, 0.16f, 0.95f), Middle - Half - 2.f, Y - 1.5f, Half * 2.f + 4.f, 1.5f);
		DrawRect(FLinearColor(0.20f, 0.15f, 0.09f, 0.95f), Middle - Half - 2.f, Y + Tall, Half * 2.f + 4.f, 1.5f);
		DrawRect(FLinearColor(0.008f, 0.007f, 0.008f, 0.90f), Middle - Half, Y, Half * 2.f, Tall);
		// Drains towards the middle from both ends.
		DrawRect(FLinearColor(0.62f, 0.50f, 0.36f, 0.8f), Middle - Half * Trail, Y, Half * 2.f * Trail, Tall);
		DrawRect(Deep, Middle - Half * Share, Y, Half * 2.f * Share, Tall);
		DrawRect(Bright, Middle - Half * Share, Y, Half * 2.f * Share, Tall * 0.38f);
	};
	const auto Point = [this, Unit](float X, float Y, float Size, const FLinearColor& Fill)
	{
		for (float Row = -Size; Row <= Size; Row += 1.f)
		{
			const float Half = (Size - FMath::Abs(Row)) * 0.62f;
			DrawRect(FLinearColor(0.52f, 0.39f, 0.20f, 1.f), X - Half, Y + Row, Half * 2.f, 1.f);
			const float Inner = Half - 2.2f * Unit;
			if (Inner > 0.f)
			{
				DrawRect(Fill, X - Inner, Y + Row, Inner * 2.f, 1.f);
			}
		}
	};
	const float Wide = 330.f * Unit;
	Line(Foot - 20.f * Unit, Wide, 16.f * Unit, FMath::Clamp(Health, 0.f, 1.f), FMath::Clamp(HealthTrail, 0.f, 1.f), FLinearColor(0.20f, 0.006f, 0.006f), FLinearColor(0.42f, 0.030f, 0.020f));
	Line(Foot + 4.f * Unit, Wide * 0.80f, 6.f * Unit, FMath::Clamp(Stats->GetMana() / FMath::Max(Stats->GetMaxMana(), 1.f), 0.f, 1.f), 0.f, FLinearColor(0.055f, 0.022f, 0.22f), FLinearColor(0.16f, 0.08f, 0.46f));
	Line(Foot + 17.f * Unit, Wide * 0.60f, 3.f * Unit, FMath::Clamp(Stats->GetStamina() / FMath::Max(Stats->GetMaxStamina(), 1.f), 0.f, 1.f), 0.f, FLinearColor(0.16f, 0.13f, 0.06f), FLinearColor(0.34f, 0.28f, 0.14f));
	Point(Middle - Wide - 16.f * Unit, Foot - 12.f * Unit, 22.f * Unit, FLinearColor(0.10f, 0.004f, 0.004f));
	Point(Middle + Wide + 16.f * Unit, Foot - 12.f * Unit, 22.f * Unit, FLinearColor(0.035f, 0.014f, 0.12f));

	if (Character.GetStaff()->IsCharging())
	{
		const float Long = Canvas->ClipX * 0.08f;
		DrawBar((Canvas->ClipX - Long) * 0.5f, Canvas->ClipY * 0.56f, Long, 4.f, Character.GetStaff()->GetCharge(), 0.f, FLinearColor(1.f, 0.42f, 0.10f, 1.f));
	}
	if (!Character.IsAlive())
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.5f), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
		DrawCentredText(TEXT("The void takes you back"), Canvas->ClipY * 0.45f, FLinearColor(0.62f, 0.10f, 0.08f));
	}
}

void AAOEHUD::DrawEnemies(const AAOECharacter& Character)
{
	for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
	{
		// Only the ones being fought: a bar over every head would spoil an ambush.
		const float Since = It->GetTimeSinceHurt();
		if (!It->GetDefinition() || Since > 5.f || (!It->IsAlive() && Since > 0.7f) || FVector::Dist(It->GetActorLocation(), Character.GetActorLocation()) > 2500.0)
		{
			continue;
		}
		const FVector Screen = Project(It->GetActorLocation() + FVector(0.0, 0.0, 112.0));
		if (Screen.Z <= 0.0)
		{
			continue;
		}
		const float X = static_cast<float>(Screen.X);
		const float Y = static_cast<float>(Screen.Y);
		DrawBar(X - 42.f, Y, 84.f, 5.f, It->GetHealthShare(), 0.f, FLinearColor(0.40f, 0.02f, 0.015f, 1.f));
		const FString Name = It->GetDefinition()->DisplayName.ToString();
		float Width = 0.f;
		float Height = 0.f;
		GetTextSize(Name, Width, Height, GEngine->GetSmallFont());
		DrawText(Name, FLinearColor(0.80f, 0.74f, 0.66f, 0.9f), X - Width * 0.5f, Y - Height - 4.f, GEngine->GetSmallFont());
	}
}

void AAOEHUD::DrawLevel(const UAOEProgressionComponent& Progression)
{
	const FAOEProgressionRecord& Record = Progression.GetRecord();
	const float Unit = Canvas->ClipY / 1080.f;
	const float Width = 396.f * Unit;
	const float Left = (Canvas->ClipX - Width) * 0.5f;
	const float Top = Canvas->ClipY - 24.f * Unit;
	const float Share = FMath::Clamp(Record.XP / FAOEProgressionCatalogue::XPToNextLevel(Record.Level), 0.f, 1.f);
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.6f), Left, Top, Width, 2.f);
	DrawRect(FLinearColor(0.60f, 0.45f, 0.22f, 0.9f), Left, Top, Width * Share, 2.f);

	// Only when there is something to do about it.
	if (Record.ClassId.IsNone() || Record.PerkPoints > 0 || Record.AttributePoints > 0)
	{
		const FString Text = Record.ClassId.IsNone() ? TEXT("K   Choose your path") : TEXT("K   Points to spend");
		float TextWidth = 0.f;
		float TextHeight = 0.f;
		GetTextSize(Text, TextWidth, TextHeight, GEngine->GetSmallFont());
		DrawText(Text, FLinearColor(0.60f, 0.50f, 0.34f, 0.85f), Canvas->ClipX - TextWidth - 28.f * Unit, Canvas->ClipY - 40.f * Unit, GEngine->GetSmallFont());
	}
}

void AAOEHUD::DrawMenu(const UAOEProgressionComponent& Progression)
{
	const FLinearColor Bright(0.92f, 0.88f, 0.80f);
	const FLinearColor Dim(0.52f, 0.49f, 0.45f);
	const FLinearColor Owned(0.80f, 0.62f, 0.32f);
	UFont* Title = GEngine->GetLargeFont();
	UFont* Body = GEngine->GetMediumFont();

	const float Left = Canvas->ClipX * 0.12f;
	const float Right = Canvas->ClipX * 0.88f;
	DrawRect(FLinearColor(0.008f, 0.007f, 0.007f, 0.93f), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);

	float Y = Canvas->ClipY * 0.08f;
	const FAOEProgressionRecord& Record = Progression.GetRecord();
	DrawText(Menu.GetPageTitle(Progression).ToString(), Bright, Left, Y, Title, 1.4f);
	DrawText(FString::Printf(TEXT("Level %d    Perk points %d"), Record.Level, Record.PerkPoints), Owned, Right - 260.f, Y, Body);
	Y += 58.f;

	const TArray<FAOECharacterMenu::FRow> Rows = Menu.BuildRows(Progression);
	const float RowHeight = FMath::Min(52.f, Canvas->ClipY * 0.74f / static_cast<float>(FMath::Max(Rows.Num(), 1)));
	for (int32 Index = 0; Index < Rows.Num(); ++Index)
	{
		const FAOECharacterMenu::FRow& Row = Rows[Index];
		if (Index == Menu.GetSelectedRow())
		{
			DrawRect(FLinearColor(0.20f, 0.018f, 0.018f, 0.85f), Left - 14.f, Y - 4.f, Right - Left + 28.f, RowHeight - 4.f);
		}
		const FLinearColor Colour = Row.bOwned ? Owned : (Row.bAvailable ? Bright : Dim);
		DrawText(Row.Title.ToString(), Colour, Left, Y, Body);
		DrawText(Row.Value.ToString(), Colour, Left + (Right - Left) * 0.30f, Y, Body);
		DrawText(Row.Status.ToString(), Dim, Left + (Right - Left) * 0.72f, Y, Body);
		DrawText(Row.Detail.ToString(), Dim, Left, Y + 20.f, GEngine->GetSmallFont());
		Y += RowHeight;
	}

	DrawCentredText(TEXT("Arrow keys to move     Enter to choose     K to close"), Canvas->ClipY * 0.94f, Dim);
}

void AAOEHUD::DrawCentredText(const FString& Text, float Y, const FLinearColor& Colour)
{
	UFont* Font = GEngine->GetMediumFont();
	float Width = 0.f;
	float Height = 0.f;
	GetTextSize(Text, Width, Height, Font);
	DrawText(Text, Colour, (Canvas->ClipX - Width) * 0.5f, Y, Font);
}

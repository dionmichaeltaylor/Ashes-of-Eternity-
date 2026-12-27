#include "UI/AOEHUD.h"

#include "Characters/AOEAttributeSet.h"
#include "Characters/AOECharacter.h"
#include "Enemies/AOEEnemy.h"
#include "Enemies/AOEEnemyDefinition.h"
#include "Core/AOEPlayerController.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Interaction/AOEInteractionComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Progression/AOEProgressionCatalogue.h"
#include "Progression/AOEProgressionComponent.h"
#include "Equipment/AOEWardrobeComponent.h"
#include "Magic/AOESpellDefinition.h"
#include "Weapons/AOEStaffComponent.h"
#include "World/AOEOpening.h"
#include "World/AOEPrologue.h"
#include "World/AOESiege.h"

namespace
{
	struct FAOELetter
	{
		int32 Code;
		int32 X;
		int32 Y;
		int32 Wide;
		int32 Tall;
		int32 Left;
		int32 Top;
		float Step;
	};

	struct FAOEKern
	{
		int32 First;
		int32 Second;
		float Step;
	};

#include "UI/AOELetters.inl"

	const FAOELetter* FindLetter(TCHAR Letter)
	{
		static const TMap<int32, const FAOELetter*> Table = []
		{
			TMap<int32, const FAOELetter*> Made;
			for (const FAOELetter& One : Letters)
			{
				Made.Add(One.Code, &One);
			}
			return Made;
		}();
		const FAOELetter* const* Found = Table.Find(static_cast<int32>(Letter));
		return Found ? *Found : nullptr;
	}

	float GetKern(TCHAR First, TCHAR Second)
	{
		static const TMap<uint32, float> Table = []
		{
			TMap<uint32, float> Made;
			for (const FAOEKern& One : Kerns)
			{
				Made.Add((static_cast<uint32>(One.First) << 16) | static_cast<uint32>(One.Second), One.Step);
			}
			return Made;
		}();
		return Table.FindRef((static_cast<uint32>(First) << 16) | static_cast<uint32>(Second));
	}

	// The pictures have empty room round them, up to a size Unreal can make smaller copies of. This much more than the piece itself.
	constexpr float KeyRoom = 256.f / 168.f;
	constexpr float CornerRoom = 512.f / 320.f;

	const FLinearColor Pale(0.78f, 0.70f, 0.57f);
	const FLinearColor OldGold(0.62f, 0.43f, 0.18f);

	UTexture2D* LoadPicture(const TCHAR* Name)
	{
		return LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/UI/T_HUD_%s.T_HUD_%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

void AAOEHUD::BeginPlay()
{
	Super::BeginPlay();
	Frame = LoadPicture(TEXT("Frame"));
	EnemyFrame = LoadPicture(TEXT("Enemy"));
	Key = LoadPicture(TEXT("Key"));
	Corner = LoadPicture(TEXT("Corner"));
	Rule = LoadPicture(TEXT("Rule"));
	Sheet = LoadPicture(TEXT("Letters"));
	const auto Live = [this](const TCHAR* Name) -> UMaterialInstanceDynamic*
	{
		UMaterialInterface* Look = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/UI/M_HUD_%s.M_HUD_%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
		return Look ? UMaterialInstanceDynamic::Create(Look, this) : nullptr;
	};
	Vial = Live(TEXT("Vial"));
	Stone = Live(TEXT("Stone"));
	Wound = Live(TEXT("Wound"));
	TitleLook = Live(TEXT("Title"));
}

float AAOEHUD::GetUnit() const
{
	return Canvas->ClipY / 1080.f;
}

void AAOEHUD::Picture(UTexture2D* Image, float X, float Y, float Wide, float Tall, float Alpha, int32 Turn)
{
	if (Image)
	{
		const bool bAcross = (Turn & 1) != 0;
		const bool bDown = (Turn & 2) != 0;
		DrawTexture(Image, X - Wide * 0.5f, Y - Tall * 0.5f, Wide, Tall, bAcross ? 1.f : 0.f, bDown ? 1.f : 0.f, bAcross ? -1.f : 1.f, bDown ? -1.f : 1.f, FLinearColor(1.f, 1.f, 1.f, Alpha), BLEND_Translucent);
	}
}

void AAOEHUD::Living(UMaterialInterface* Look, float X, float Y, float Wide, float Tall)
{
	if (Look)
	{
		DrawMaterialSimple(Look, X - Wide * 0.5f, Y - Tall * 0.5f, Wide, Tall);
	}
}

float AAOEHUD::ScriptWidth(const FString& Text, float Size) const
{
	float Wide = 0.f;
	for (int32 Index = 0; Index < Text.Len(); ++Index)
	{
		const FAOELetter* One = FindLetter(Text[Index]);
		Wide += One ? One->Step : LetterSize * 0.25f;
		if (Index + 1 < Text.Len())
		{
			Wide += GetKern(Text[Index], Text[Index + 1]);
		}
	}
	return Wide * Size / LetterSize;
}

void AAOEHUD::Script(const FString& Text, float X, float Y, float Size, const FLinearColor& Colour, EHold Hold)
{
	if (!Sheet)
	{
		UFont* Font = Size > 40.f ? GEngine->GetLargeFont() : (Size > 20.f ? GEngine->GetMediumFont() : GEngine->GetSmallFont());
		float Wide = 0.f;
		float Tall = 0.f;
		GetTextSize(Text, Wide, Tall, Font);
		DrawText(Text, Colour, X - (Hold == EHold::Middle ? Wide * 0.5f : (Hold == EHold::Right ? Wide : 0.f)), Y, Font);
		return;
	}
	const float Scale = Size / LetterSize;
	const float Start = X - (Hold == EHold::Left ? 0.f : ScriptWidth(Text, Size) * (Hold == EHold::Middle ? 0.5f : 1.f));
	// First its shade, a little lower and softer, then the letters.
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		const float Off = Pass == 0 ? FMath::Max(1.f, Size * 0.055f) : 0.f;
		const FLinearColor Ink = Pass == 0 ? FLinearColor(0.f, 0.f, 0.f, 0.85f * Colour.A) : Colour;
		float Pen = Start + Off;
		for (int32 Index = 0; Index < Text.Len(); ++Index)
		{
			const FAOELetter* One = FindLetter(Text[Index]);
			if (One && One->Wide > 0)
			{
				// One pixel more on every side, so the soft edge of the letter is not cut.
				DrawTexture(Sheet, Pen + (One->Left - 1) * Scale, Y + Off + (LetterRise + One->Top - 1) * Scale, (One->Wide + 2) * Scale, (One->Tall + 2) * Scale,
					(One->X - 1) / LetterSheetWide, (One->Y - 1) / LetterSheetTall, (One->Wide + 2) / LetterSheetWide, (One->Tall + 2) / LetterSheetTall, Ink, BLEND_Translucent);
			}
			Pen += (One ? One->Step : LetterSize * 0.25f) * Scale;
			if (Index + 1 < Text.Len())
			{
				Pen += GetKern(Text[Index], Text[Index + 1]) * Scale;
			}
		}
	}
}

void AAOEHUD::ShowMessage(const FString& Message, float Seconds)
{
	CurrentMessage = Message;
	MessageEndTime = GetWorld()->GetRealTimeSeconds() + Seconds;
}

void AAOEHUD::FitPicture()
{
	// The world is drawn with 1080 lines at the most and enlarged to a finer screen, which is what the graphics card can carry. Letters and bars are drawn as fine as the screen is.
	const UGameViewportClient* Client = GetWorld()->GetGameViewport();
	const int32 Lines = Client && Client->Viewport ? Client->Viewport->GetSizeXY().Y : 0;
	if (Lines <= 0 || Lines == FittedTo)
	{
		return;
	}
	FittedTo = Lines;
	if (IConsoleVariable* Share = IConsoleManager::Get().FindConsoleVariable(TEXT("r.SecondaryScreenPercentage.GameViewport")))
	{
		Share->Set(Lines > 1200 ? 108000.f / static_cast<float>(Lines) : 0.f, ECVF_SetByCode);
	}
}

void AAOEHUD::DrawHUD()
{
	FitPicture();
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}

	const AAOECharacter* Character = Cast<AAOECharacter>(GetOwningPawn());
	const AAOEPlayerController* Player = Cast<AAOEPlayerController>(GetOwningPlayerController());
	bPad = Player && Player->IsUsingPad();
	Menu.SetPad(bPad);
	// A film plays itself and needs telling nothing.
	if (Character && Player && !bTitle && !Player->ScriptedCursor.IsSet() && !(Opening.IsValid() && Opening->IsAsleep()))
	{
		Guidance.Tick(*Character, Menu.IsOpen(), RenderDelta);
	}
	if (Dark != DarkGoal && DarkRate > 0.f)
	{
		Dark = FMath::FInterpConstantTo(Dark, DarkGoal, FMath::Min(RenderDelta, 0.1f), DarkRate);
	}
	if (!Opening.IsValid())
	{
		for (TActorIterator<AAOEOpening> It(GetWorld()); It; ++It)
		{
			Opening = *It;
		}
	}
	const bool bAsleep = Opening.IsValid() && Opening->IsAsleep();
	if (!bTitle && IsFilmShown())
	{
		DrawFilm();
		return;
	}
	if (Character && Shop.IsOpen())
	{
		DrawShop(*Character);
		return;
	}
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

	FVector2D Cursor;
	if (!bAsleep && Player && Player->GetCursor(Cursor))
	{
		DrawReticle(Cursor);
	}

	if (Character && !bAsleep)
	{
		DrawStory();
		DrawEnemies(*Character);
		DrawVitals(*Character);
		DrawLevel(*Character->GetProgression());
		// Nobody reads the board with a creature at his throat. Without a weapon he is always told what lies before him.
		bool bPressed = false;
		for (TActorIterator<AAOEEnemy> It(GetWorld()); It && !bPressed && Character->GetStaff()->GetWeapon() != EAOEWeaponKind::None; ++It)
		{
			bPressed = It->IsFighting() && FVector::DistSquared2D(It->GetActorLocation(), Character->GetActorLocation()) < FMath::Square(1000.0);
		}
		if (!bPressed)
		{
			DrawPrompt(Character->GetInteraction()->GetFocusedPrompt().ToString());
		}
		DrawCoins(*Character);
		DrawSpell(*Character);
		if (Player && !Player->ScriptedCursor.IsSet())
		{
			DrawGuidance();
		}
	}

	if (Dark > 0.001f)
	{
		// Eased, so it neither starts nor ends with a jump.
		DrawRect(FLinearColor(0.f, 0.f, 0.f, FMath::SmoothStep(0.f, 1.f, Dark)), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	}

	if (GetWorld()->GetRealTimeSeconds() < MessageEndTime)
	{
		// Fades as it leaves.
		const float Left = static_cast<float>(MessageEndTime - GetWorld()->GetRealTimeSeconds());
		DrawCentredText(CurrentMessage, Canvas->ClipY * 0.15f, FLinearColor(0.86f, 0.62f, 0.30f, FMath::Min(1.f, Left * 1.6f)), 34.f);
	}
}

bool AAOEHUD::IsFilmShown() const
{
	return Opening.IsValid() && Opening->GetPrologue() != nullptr;
}

void AAOEHUD::DrawFilm()
{
	const FAOEPrologueScreen& Film = Opening->GetPrologue()->GetScreen();
	const float Wide = Canvas->ClipX;
	const float Tall = Canvas->ClipY;
	const float Unit = GetUnit();
	for (int32 Index = 0; Index < Film.Plates.Num(); ++Index)
	{
		if (UTexture2D* Plate = Film.Plates[Index].Get())
		{
			// We go slowly into the distance: what is near grows faster than what is far, and sinks a little out of the way.
			const float Near = 1.f + (0.020f + 0.050f * Index) * Film.Push + 0.03f;
			const float Share = 1.f / Near;
			DrawTexture(Plate, 0.f, 0.f, Wide, Tall, (1.f - Share) * 0.5f, (1.f - Share) * FMath::Max(0.10f, 0.52f - 0.10f * Index), Share, Share, FLinearColor::White, Index == 0 ? BLEND_Opaque : BLEND_Translucent);
		}
	}
	if (Film.Black > 0.001f)
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, Film.Black), 0.f, 0.f, Wide, Tall);
	}
	const float Bar = Tall * Film.Bars;
	DrawRect(FLinearColor::Black, 0.f, 0.f, Wide, Bar);
	DrawRect(FLinearColor::Black, 0.f, Tall - Bar, Wide, Bar + 1.f);
	if (Film.LineShown > 0.f && !Film.Line.IsEmpty())
	{
		// In the bar under the picture, where nothing is behind it. Too long for one line, it is broken near its middle.
		const float Size = 33.f * Unit;
		const FLinearColor Ink(0.90f, 0.86f, 0.77f, Film.LineShown);
		FString First = Film.Line;
		FString Second;
		if (ScriptWidth(First, Size) > Wide * 0.62f)
		{
			int32 Best = INDEX_NONE;
			for (int32 Index = 0; Index < First.Len(); ++Index)
			{
				if (First[Index] == TEXT(' ') && (Best == INDEX_NONE || FMath::Abs(Index - First.Len() / 2) < FMath::Abs(Best - First.Len() / 2)))
				{
					Best = Index;
				}
			}
			if (Best != INDEX_NONE)
			{
				Second = First.Mid(Best + 1);
				First.LeftInline(Best);
			}
		}
		const float Middle = Tall - Bar * 0.5f;
		Script(First, Wide * 0.5f, Middle - (Second.IsEmpty() ? 0.60f : 1.16f) * Size, Size, Ink, EHold::Middle);
		if (!Second.IsEmpty())
		{
			Script(Second, Wide * 0.5f, Middle - 0.02f * Size, Size, Ink, EHold::Middle);
		}
	}
	if (Film.Hint > 0.f)
	{
		Script(bPad ? TEXT("A again to skip") : TEXT("Space again to skip"), Wide - 46.f * Unit, Bar * 0.5f - 14.f * Unit, 26.f * Unit, FLinearColor(0.80f, 0.70f, 0.50f, Film.Hint), EHold::Right);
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

void AAOEHUD::DrawPrompt(const FString& Text)
{
	if (Text.IsEmpty())
	{
		PromptShown = 0.f;
		LastPrompt.Reset();
		return;
	}
	if (Text != LastPrompt)
	{
		PromptShown = 0.f;
		LastPrompt = Text;
	}
	PromptShown = FMath::Min(1.f, PromptShown + RenderDelta * 5.f);
	const float Unit = GetUnit();
	const float Size = 27.f * Unit;
	const float Plate = 50.f * Unit;
	const float Wide = Plate + 14.f * Unit + ScriptWidth(Text, Size);
	const float Left = (Canvas->ClipX - Wide) * 0.5f;
	const float Y = Canvas->ClipY * 0.66f + (1.f - PromptShown) * 8.f * Unit;
	Picture(Key, Left + Plate * 0.5f, Y, Plate * KeyRoom, Plate * KeyRoom, PromptShown);
	Script(bPad ? TEXT("X") : TEXT("E"), Left + Plate * 0.5f, Y - 15.f * Unit, 25.f * Unit, FLinearColor(0.84f, 0.66f, 0.36f, PromptShown), EHold::Middle);
	Script(Text, Left + Plate + 14.f * Unit, Y - 17.f * Unit, Size, FLinearColor(Pale.R, Pale.G, Pale.B, PromptShown));
}

void AAOEHUD::DrawGuidance()
{
	const FAOEGuidance::FLine Line = Guidance.GetLine(bPad);
	if (Line.Alpha <= 0.f)
	{
		return;
	}
	// Bottom left, clear of him, of whatever he is fighting and of his own blood.
	const float Unit = GetUnit();
	const float Plate = 44.f * Unit;
	const float Y = Canvas->ClipY - 118.f * Unit;
	float X = 62.f * Unit;
	const float Size = 27.f * Unit;
	const float Wide = Plate * 1.08f * static_cast<float>(Line.Keys.Num()) + 12.f * Unit + ScriptWidth(Line.Text, Size);
	// A shade behind it that thins out at its edges, so it reads on snow as well as on mud.
	for (int32 Band = 0; Band < 24; ++Band)
	{
		const float Step = static_cast<float>(Band);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.034f * Line.Alpha), 0.f, Y - (46.f - 1.1f * Step) * Unit, X + Wide * (1.45f - 0.034f * Step), (118.f - 2.2f * Step) * Unit);
	}
	for (const FString& One : Line.Keys)
	{
		Picture(Key, X + Plate * 0.5f, Y, Plate * KeyRoom, Plate * KeyRoom, Line.Alpha);
		Script(One, X + Plate * 0.5f, Y - 13.f * Unit, 22.f * Unit, FLinearColor(0.84f, 0.66f, 0.36f, Line.Alpha), EHold::Middle);
		X += Plate * 1.08f;
	}
	X += Line.Keys.Num() > 0 ? 12.f * Unit : 0.f;
	Script(Line.Text, X, Y - 17.f * Unit, Size, FLinearColor(Pale.R, Pale.G, Pale.B, Line.Alpha));
	Script(bPad ? TEXT("D-pad down to hide") : TEXT("Down arrow to hide"), 64.f * Unit, Y + 27.f * Unit, 19.f * Unit, FLinearColor(0.50f, 0.45f, 0.38f, Line.Alpha));
}

void AAOEHUD::DrawCoins(const AAOECharacter& Character)
{
	// Only for a moment after it changes. The rest of the time it is in his purse.
	if (CoinsShown != Character.GetCoins())
	{
		CoinsLeft = CoinsShown < 0 ? 0.f : 3.5f;
		CoinsShown = Character.GetCoins();
	}
	CoinsLeft -= RenderDelta;
	if (CoinsLeft > 0.f)
	{
		const float Unit = GetUnit();
		Script(FString::Printf(TEXT("%d coins"), CoinsShown), Canvas->ClipX - 62.f * Unit, Canvas->ClipY - 118.f * Unit, 27.f * Unit, FLinearColor(0.72f, 0.48f, 0.18f, FMath::Min(1.f, CoinsLeft)), EHold::Right);
	}
}

void AAOEHUD::DrawSpell(const AAOECharacter& Character)
{
	// Named when it changes, and then no more: after that the staff itself shows which it is.
	const UAOESpellDefinition* Spell = Character.GetStaff()->GetWeapon() == EAOEWeaponKind::Staff ? Character.GetStaff()->GetSpell() : nullptr;
	const FName Now = Spell ? Spell->Id : FName();
	if (SpellShown != Now)
	{
		SpellShown = Now;
		SpellLeft = Spell ? 2.8f : 0.f;
	}
	SpellLeft -= RenderDelta;
	if (Spell && SpellLeft > 0.f)
	{
		const float Unit = GetUnit();
		FLinearColor Ink = Spell->School == EAOESkill::Blood ? FLinearColor(0.52f, 0.10f, 0.08f) : FLinearColor(0.78f, 0.44f, 0.16f);
		Ink.A = FMath::Min(1.f, SpellLeft * 1.6f);
		Script(Spell->DisplayName.ToString(), Canvas->ClipX * 0.5f, Canvas->ClipY - 196.f * Unit, 31.f * Unit, Ink, EHold::Middle);
	}
}

void AAOEHUD::DrawTitle()
{
	TitleFade = FMath::Min(1.f, TitleFade + RenderDelta * 0.5f);
	const float Unit = GetUnit();
	const float Middle = Canvas->ClipX * 0.5f;
	const float Now = GetWorld()->GetRealTimeSeconds();
	// The village goes on behind it: darker above and below, never quite gone.
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.38f), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	for (int32 Band = 0; Band < 24; ++Band)
	{
		const float Tall = Canvas->ClipY * 0.018f * static_cast<float>(24 - Band);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.045f), 0.f, 0.f, Canvas->ClipX, Tall);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.045f), 0.f, Canvas->ClipY - Tall, Canvas->ClipX, Tall);
	}
	if (TitleLook)
	{
		TitleLook->SetScalarParameterValue(TEXT("Shown"), TitleFade);
		const float Drift = 5.f * Unit * FMath::Sin(Now * 0.55f);
		Living(TitleLook, Middle, Canvas->ClipY * 0.44f + Drift, 1262.f * Unit, 631.f * Unit);
	}
	else
	{
		Script(TEXT("Ashes of Eternity"), Middle, Canvas->ClipY * 0.34f, 120.f * Unit, FLinearColor(0.80f, 0.72f, 0.60f, TitleFade), EHold::Middle);
	}
	const float Breath = 0.60f + 0.32f * FMath::Sin(Now * 2.f);
	Picture(Rule, Middle, Canvas->ClipY * 0.775f, 768.f * Unit, 48.f * Unit, TitleFade * 0.9f);
	DrawCentredText(TEXT("Press any button"), Canvas->ClipY * 0.81f, FLinearColor(Pale.R, Pale.G, Pale.B, Breath * TitleFade), 34.f);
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
	if (Wound)
	{
		const UAOEAttributeSet* Now = Character.GetAttributes();
		const float Left = Now->GetHealth() / FMath::Max(Now->GetMaxHealth(), 1.f);
		const float Near = Character.IsAlive() ? FMath::Clamp((0.32f - Left) / 0.32f, 0.f, 1.f) : 0.f;
		const float Shown = FMath::Max(Character.GetHurt(), Near * (0.66f + 0.10f * FMath::Sin(GetWorld()->GetRealTimeSeconds() * 4.2f)));
		if (Shown > 0.01f)
		{
			Wound->SetScalarParameterValue(TEXT("Shown"), FMath::Min(Shown, 1.f));
			DrawMaterialSimple(Wound, 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
		}
	}
	else if (Character.GetHurt() > 0.f)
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
	const float Unit = GetUnit();
	const float Middle = Canvas->ClipX * 0.5f;
	const float Foot = Canvas->ClipY - 62.f * Unit;
	const float Aether = FMath::Clamp(Stats->GetAether() / FMath::Max(Stats->GetMaxAether(), 1.f), 0.f, 1.f);
	const float Stamina = FMath::Clamp(Stats->GetStamina() / FMath::Max(Stats->GetMaxStamina(), 1.f), 0.f, 1.f);
	AetherShown = FMath::FInterpTo(AetherShown, Aether, RenderDelta, 9.f);
	if (Frame && Vial && Stone)
	{
		// Blood in two glass arms that empties towards the middle, a cracked stone of aether between them, and a thread of breath under each arm.
		const float Scale = 0.86f * Unit;
		const float Y = Canvas->ClipY - 104.f * Unit;
		Vial->SetScalarParameterValue(TEXT("Share"), FMath::Clamp(Health, 0.f, 1.f));
		Vial->SetScalarParameterValue(TEXT("Trail"), FMath::Clamp(HealthTrail, 0.f, 1.f));
		for (const float Side : { -1.f, 1.f })
		{
			const float From = Middle + Side * 60.f * Scale;
			const float Long = 312.f * Scale;
			const float Tall = 25.f * Scale;
			// The left arm is the right one seen in a mirror.
			DrawMaterial(Vial, Side > 0.f ? From : From - Long, Y - Tall * 0.5f, Long, Tall, Side > 0.f ? 0.f : 1.f, 0.f, Side, 1.f);
			const float Thread = 238.f * Scale;
			const float Root = Middle + Side * 68.f * Scale;
			const float Under = Y + 23.5f * Scale;
			DrawRect(FLinearColor(0.010f, 0.009f, 0.008f, 0.85f), Side > 0.f ? Root : Root - Thread, Under, Thread, 4.f * Scale);
			DrawRect(FLinearColor(0.40f, 0.29f, 0.12f, 0.95f), Side > 0.f ? Root : Root - Thread * Stamina, Under + 0.7f * Scale, Thread * Stamina, 2.4f * Scale);
		}
		Stone->SetScalarParameterValue(TEXT("Share"), AetherShown);
		Living(Stone, Middle, Y, 92.f * Scale, 92.f * Scale);
		Picture(Frame, Middle, Y, 1024.f * Scale, 256.f * Scale);
	}
	else
	{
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
	Line(Foot + 4.f * Unit, Wide * 0.80f, 6.f * Unit, FMath::Clamp(Stats->GetAether() / FMath::Max(Stats->GetMaxAether(), 1.f), 0.f, 1.f), 0.f, FLinearColor(0.055f, 0.022f, 0.22f), FLinearColor(0.16f, 0.08f, 0.46f));
	Line(Foot + 17.f * Unit, Wide * 0.60f, 3.f * Unit, FMath::Clamp(Stats->GetStamina() / FMath::Max(Stats->GetMaxStamina(), 1.f), 0.f, 1.f), 0.f, FLinearColor(0.16f, 0.13f, 0.06f), FLinearColor(0.34f, 0.28f, 0.14f));
	Point(Middle - Wide - 16.f * Unit, Foot - 12.f * Unit, 22.f * Unit, FLinearColor(0.10f, 0.004f, 0.004f));
	Point(Middle + Wide + 16.f * Unit, Foot - 12.f * Unit, 22.f * Unit, FLinearColor(0.035f, 0.014f, 0.12f));

	}

	if (Character.GetStaff()->IsCharging())
	{
		const float Long = 150.f * Unit;
		DrawBar(Middle - Long * 0.5f, Canvas->ClipY * 0.56f, Long, 4.f * Unit, Character.GetStaff()->GetCharge(), 0.f, FLinearColor(1.f, 0.42f, 0.10f, 1.f));
	}
	if (!Character.IsAlive())
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.5f), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
		DrawCentredText(TEXT("The void takes you back"), Canvas->ClipY * 0.44f, FLinearColor(0.50f, 0.055f, 0.040f), 74.f);
	}
}

void AAOEHUD::DrawEnemies(const AAOECharacter& Character)
{
	for (TActorIterator<AAOEEnemy> It(GetWorld()); It; ++It)
	{
		// Only the ones being fought: a bar over every head would spoil an ambush.
		const float Since = It->GetTimeSinceHurt();
		if (!It->GetDefinition() || It->GetDefinition()->bBoss || Since > 5.f || (!It->IsAlive() && Since > 0.7f) || FVector::Dist(It->GetActorLocation(), Character.GetActorLocation()) > 2500.0)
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
		const float Unit = GetUnit();
		const float Gone = FMath::Clamp((5.f - Since) * 2.f, 0.f, 1.f);
		if (EnemyFrame)
		{
			const float Half = 48.f * Unit;
			DrawRect(FLinearColor(0.008f, 0.006f, 0.006f, 0.85f * Gone), X - Half, Y - 3.5f * Unit, Half * 2.f, 7.f * Unit);
			DrawRect(FLinearColor(0.23f, 0.010f, 0.008f, Gone), X - Half, Y - 3.5f * Unit, Half * 2.f * It->GetHealthShare(), 7.f * Unit);
			DrawRect(FLinearColor(0.44f, 0.035f, 0.022f, Gone), X - Half, Y - 3.f * Unit, Half * 2.f * It->GetHealthShare(), 2.f * Unit);
			Picture(EnemyFrame, X, Y, 170.7f * Unit, 42.7f * Unit, Gone);
		}
		else
		{
			DrawBar(X - 42.f, Y, 84.f, 5.f, It->GetHealthShare(), 0.f, FLinearColor(0.40f, 0.02f, 0.015f, 1.f));
		}
		Script(It->GetDefinition()->DisplayName.ToString(), X, Y - 42.f * Unit, 21.f * Unit, FLinearColor(Pale.R, Pale.G, Pale.B, 0.95f * Gone), EHold::Middle);
	}
}

void AAOEHUD::DrawLevel(const UAOEProgressionComponent& Progression)
{
	const FAOEProgressionRecord& Record = Progression.GetRecord();
	const float Unit = GetUnit();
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
		Script(Text.RightChop(4), Canvas->ClipX - 34.f * Unit, Canvas->ClipY - 58.f * Unit, 23.f * Unit, FLinearColor(Pale.R, Pale.G, Pale.B, 0.85f), EHold::Right);
		const float Plate = Canvas->ClipX - 34.f * Unit - ScriptWidth(Text.RightChop(4), 23.f * Unit) - 30.f * Unit;
		Picture(Key, Plate, Canvas->ClipY - 43.f * Unit, 42.f * Unit * KeyRoom, 42.f * Unit * KeyRoom);
		Script(TEXT("K"), Plate, Canvas->ClipY - 56.f * Unit, 21.f * Unit, FLinearColor(0.84f, 0.66f, 0.36f), EHold::Middle);
	}
}

void AAOEHUD::DrawPage(const FString& Heading, const FString& LeftNote, const FString& RightNote, const TArray<FAOECharacterMenu::FRow>& Rows, int32 Selected, const FString& Below)
{
	const FLinearColor Dim(0.36f, 0.32f, 0.27f);
	const FLinearColor Owned(0.72f, 0.48f, 0.18f);
	const float Unit = GetUnit();
	const float Middle = Canvas->ClipX * 0.5f;
	const float Half = FMath::Min(700.f * Unit, Canvas->ClipX * 0.46f);
	const float Top = 60.f * Unit;
	const float Foot = Canvas->ClipY - 60.f * Unit;
	const float Left = Middle - Half;
	const float Right = Middle + Half;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.62f), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	DrawRect(FLinearColor(0.0075f, 0.0070f, 0.0078f, 0.95f), Left, Top, Half * 2.f, Foot - Top);
	for (int32 Band = 0; Band < 10; ++Band)
	{
		// Light falling from above onto old slate.
		DrawRect(FLinearColor(0.10f, 0.085f, 0.075f, 0.010f), Left, Top, Half * 2.f, (Foot - Top) * 0.045f * static_cast<float>(Band + 1));
	}
	const float Iron = 3.f * Unit;
	for (const float Edge : { Top, Foot - Iron })
	{
		DrawRect(FLinearColor(0.035f, 0.032f, 0.033f), Left, Edge, Half * 2.f, Iron);
	}
	for (const float Edge : { Left, Right - Iron })
	{
		DrawRect(FLinearColor(0.035f, 0.032f, 0.033f), Edge, Top, Iron, Foot - Top);
	}
	const float In = 150.f * Unit * 0.5f - 14.f * Unit;
	const float Piece = 150.f * Unit * CornerRoom;
	Picture(Corner, Left + In, Top + In, Piece, Piece, 1.f, 0);
	Picture(Corner, Right - In, Top + In, Piece, Piece, 1.f, 1);
	Picture(Corner, Left + In, Foot - In, Piece, Piece, 1.f, 2);
	Picture(Corner, Right - In, Foot - In, Piece, Piece, 1.f, 3);

	Script(Heading, Middle, Top + 26.f * Unit, 48.f * Unit, Pale, EHold::Middle);
	Picture(Rule, Middle, Top + 126.f * Unit, 1216.f * Unit, 76.f * Unit);
	Script(LeftNote, Left + 92.f * Unit, Top + 52.f * Unit, 26.f * Unit, Owned);
	Script(RightNote, Right - 92.f * Unit, Top + 52.f * Unit, 26.f * Unit, Owned, EHold::Right);

	const float Start = Top + 172.f * Unit;
	const float RowHeight = FMath::Min(96.f * Unit, (Foot - 74.f * Unit - Start) / static_cast<float>(FMath::Max(Rows.Num(), 1)));
	const float Type = FMath::Clamp(RowHeight * 0.36f, 15.f * Unit, 30.f * Unit);
	const float Inner = Left + 74.f * Unit;
	const float Outer = Right - 74.f * Unit;
	float Y = Start;
	for (int32 Index = 0; Index < Rows.Num(); ++Index)
	{
		const FAOECharacterMenu::FRow& Row = Rows[Index];
		const bool bChosen = Index == Selected;
		if (bChosen)
		{
			// Dried blood, strongest at the left.
			for (int32 Band = 0; Band < 40; ++Band)
			{
				DrawRect(FLinearColor(0.12f, 0.007f, 0.006f, 0.032f), Inner - 20.f * Unit, Y - 5.f * Unit, (Outer - Inner + 40.f * Unit) * (1.f - 0.0235f * static_cast<float>(Band)), RowHeight - 6.f * Unit);
			}
			DrawRect(OldGold, Inner - 20.f * Unit, Y - 5.f * Unit, 2.5f * Unit, RowHeight - 6.f * Unit);
		}
		else if (Index > 0)
		{
			DrawRect(FLinearColor(0.10f, 0.085f, 0.07f, 0.35f), Inner, Y - 5.f * Unit, Outer - Inner, FMath::Max(1.f, Unit));
		}
		const FLinearColor Colour = Row.bOwned ? Owned : (Row.bAvailable || bChosen ? Pale : Dim);
		const float Wide = Outer - Inner;
		Script(Row.Title.ToString(), Inner, Y, Type, Colour);
		Script(Row.Value.ToString(), Inner + Wide * 0.34f, Y, Type * 0.86f, Colour);
		Script(Row.Status.ToString(), Outer, Y, Type * 0.80f, bChosen && Row.bAvailable ? OldGold : Dim, EHold::Right);
		Script(Row.Detail.ToString(), Inner, Y + Type * 1.22f, Type * 0.72f, bChosen ? FLinearColor(0.50f, 0.45f, 0.38f) : Dim);
		Y += RowHeight;
	}

	DrawCentredText(Below, Foot - 54.f * Unit, Dim, 22.f);
}

void AAOEHUD::DrawMenu(const UAOEProgressionComponent& Progression)
{
	const FAOEProgressionRecord& Record = Progression.GetRecord();
	DrawPage(Menu.GetPageTitle(Progression).ToString(), FString::Printf(TEXT("Level %d"), Record.Level), FString::Printf(TEXT("Perk points %d"), Record.PerkPoints),
		Menu.BuildRows(Progression), Menu.GetSelectedRow(),
		bPad ? TEXT("D-pad to move   \u00B7   B to choose   \u00B7   View to close") : TEXT("Arrows to move   \u00B7   Enter to choose   \u00B7   K to close"));
}

void AAOEHUD::DrawShop(const AAOECharacter& Character)
{
	DrawPage(TEXT("Trade"), FString::Printf(TEXT("Armour %d"), FMath::RoundToInt32(Character.GetWardrobe()->GetArmour())), FString::Printf(TEXT("%d coins"), Character.GetCoins()),
		Shop.BuildRows(Character), Shop.GetSelectedRow(),
		bPad ? TEXT("D-pad to move   \u00B7   B to buy or put on   \u00B7   View to leave") : TEXT("Arrows to move   \u00B7   Enter to buy or put on   \u00B7   K to leave"));
}

void AAOEHUD::Darken(float To, float Seconds)
{
	DarkGoal = To;
	DarkRate = Seconds > 0.f ? 1.f / Seconds : 0.f;
	if (Seconds <= 0.f)
	{
		Dark = To;
	}
}

void AAOEHUD::DrawStory()
{
	if (!Siege.IsValid())
	{
		for (TActorIterator<AAOESiege> It(GetWorld()); It; ++It)
		{
			Siege = *It;
		}
	}
	const float Unit = GetUnit();
	const FString Now = Siege.IsValid() ? Siege->GetObjective().ToString() : FString();
	if (!Now.IsEmpty())
	{
		LastObjective = Now;
	}
	ObjectiveShown = FMath::Clamp(ObjectiveShown + RenderDelta * (Now.IsEmpty() ? -1.5f : 0.8f), 0.f, 1.f);
	if (ObjectiveShown > 0.f)
	{
		// Top left, small, with one short line of old gold beside it.
		const float X = 62.f * Unit;
		const float Y = 54.f * Unit;
		const float Wide = ScriptWidth(LastObjective, 27.f * Unit);
		for (int32 Band = 0; Band < 20; ++Band)
		{
			const float Step = static_cast<float>(Band);
			DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.030f * ObjectiveShown), 0.f, Y - (26.f - 0.9f * Step) * Unit, X + Wide * (1.40f - 0.034f * Step), (84.f - 1.8f * Step) * Unit);
		}
		DrawRect(FLinearColor(OldGold.R, OldGold.G, OldGold.B, ObjectiveShown), X - 14.f * Unit, Y, 2.5f * Unit, 32.f * Unit);
		Script(LastObjective, X, Y, 27.f * Unit, FLinearColor(Pale.R, Pale.G, Pale.B, ObjectiveShown));
	}
	if (const float Door = Siege.IsValid() ? Siege->GetDoorShare() : -1.f; Door >= 0.f)
	{
		// What is left of the tavern's door: old wood, not blood.
		const float Middle = Canvas->ClipX * 0.5f;
		const float Y = 108.f * Unit;
		const float Half = 210.f * Unit;
		Script(TEXT("The tavern's door"), Middle, Y - 46.f * Unit, 26.f * Unit, Pale, EHold::Middle);
		DrawRect(FLinearColor(0.035f, 0.032f, 0.033f, 1.f), Middle - Half - 3.f * Unit, Y - 3.f * Unit, Half * 2.f + 6.f * Unit, 16.f * Unit);
		DrawRect(FLinearColor(0.006f, 0.005f, 0.005f, 1.f), Middle - Half, Y, Half * 2.f, 10.f * Unit);
		DrawRect(FLinearColor(0.155f, 0.083f, 0.036f, 1.f), Middle - Half, Y, Half * 2.f * Door, 10.f * Unit);
		DrawRect(FLinearColor(0.260f, 0.155f, 0.075f, 1.f), Middle - Half, Y + 1.f * Unit, Half * 2.f * Door, 3.f * Unit);
	}
	const AAOEEnemy* Leader = Siege.IsValid() ? Siege->GetLeader() : nullptr;
	if (Leader && Leader->GetDefinition() && Leader->GetTimeSinceHurt() >= 0.f && (Leader->IsAlive() || LeaderTrail > 0.01f))
	{
		const float Share = Leader->GetHealthShare();
		LeaderTrail = Share > LeaderTrail ? Share : FMath::FInterpTo(LeaderTrail, Share, RenderDelta, 1.8f);
		const float Middle = Canvas->ClipX * 0.5f;
		const float Y = 108.f * Unit;
		const float Half = 330.f * Unit;
		Script(Leader->GetDefinition()->DisplayName.ToString(), Middle, Y - 52.f * Unit, 30.f * Unit, Pale, EHold::Middle);
		DrawRect(FLinearColor(0.035f, 0.032f, 0.033f, 1.f), Middle - Half - 3.f * Unit, Y - 3.f * Unit, Half * 2.f + 6.f * Unit, 19.f * Unit);
		DrawRect(FLinearColor(0.006f, 0.005f, 0.005f, 1.f), Middle - Half, Y, Half * 2.f, 13.f * Unit);
		DrawRect(FLinearColor(0.52f, 0.40f, 0.26f, 0.9f), Middle - Half, Y, Half * 2.f * LeaderTrail, 13.f * Unit);
		DrawRect(FLinearColor(0.20f, 0.007f, 0.006f, 1.f), Middle - Half, Y, Half * 2.f * Share, 13.f * Unit);
		DrawRect(FLinearColor(0.40f, 0.028f, 0.018f, 1.f), Middle - Half, Y + 1.f * Unit, Half * 2.f * Share, 4.f * Unit);
		// Where he calls the others.
		DrawRect(FLinearColor(0.35f, 0.26f, 0.13f, 1.f), Middle - 1.f * Unit, Y - 3.f * Unit, 2.f * Unit, 19.f * Unit);
	}
}

void AAOEHUD::DrawCentredText(const FString& Text, float Y, const FLinearColor& Colour, float Size)
{
	Script(Text, Canvas->ClipX * 0.5f, Y, Size * GetUnit(), Colour, EHold::Middle);
}

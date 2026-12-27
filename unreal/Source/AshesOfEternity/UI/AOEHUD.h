#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "Trade/AOEShop.h"
#include "UI/AOECharacterMenu.h"
#include "UI/AOEGuidance.h"
#include "AOEHUD.generated.h"

class AAOECharacter;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UTexture2D;

/**
 * Everything drawn on the glass: cursor, health and aether, prompts, messages, title and character screen.
 *
 * Forged iron and old gold, modelled and lit by Tools/Art/hud_art.py, with the two liquids drawn live by materials.
 * Sizes are pixels of a 1080-line screen. Without the pictures (stage "screen" of setup_project.py) it falls back to plain bars and letters.
 */
UCLASS()
class ASHESOFETERNITY_API AAOEHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void DrawHUD() override;

	FAOECharacterMenu& GetMenu() { return Menu; }
	FAOEShop& GetShop() { return Shop; }
	FAOEGuidance& GetGuidance() { return Guidance; }

	/** Covers the world with the title until a button is pressed. */
	void SetTitleShown(bool bShown);
	bool IsTitleShown() const { return bTitle; }

	/** The whole picture to black, 1, or back, 0, over so many seconds. */
	void Darken(float To, float Seconds);
	/** While a film runs there is nothing on the screen but the film. */
	bool IsFilmShown() const;

	void ShowMessage(const FString& Message, float Seconds = 2.5f);

private:
	void DrawTitle();
	void DrawFilm();
	void DrawReticle(const FVector2D& At);
	void DrawVitals(const AAOECharacter& Character);
	void DrawEnemies(const AAOECharacter& Character);
	void DrawBar(float X, float Y, float Width, float Height, float Share, float Trail, const FLinearColor& Colour);
	void DrawLevel(const UAOEProgressionComponent& Progression);
	void DrawMenu(const UAOEProgressionComponent& Progression);
	void DrawShop(const AAOECharacter& Character);
	/** The ironbound page both of them are written on. */
	void DrawPage(const FString& Heading, const FString& Left, const FString& Right, const TArray<FAOECharacterMenu::FRow>& Rows, int32 Chosen, const FString& Foot);
	/** What there is to do, and the one who leads them. */
	void FitPicture();
	int32 FittedTo = 0;
	void DrawStory();
	void DrawCentredText(const FString& Text, float Y, const FLinearColor& Colour, float Size = 26.f);

	/** One line in the game's own lettering. Size is the height of the type; X is its left end, its middle or its right end. */
	enum class EHold : uint8 { Left, Middle, Right };
	void Script(const FString& Text, float X, float Y, float Size, const FLinearColor& Colour, EHold Hold = EHold::Left);
	float ScriptWidth(const FString& Text, float Size) const;
	/** A picture with its middle at X, Y. Turn 1 mirrors it left to right, 2 top to bottom, 3 both. */
	void Picture(UTexture2D* Image, float X, float Y, float Wide, float Tall, float Alpha = 1.f, int32 Turn = 0);
	void Living(UMaterialInterface* Look, float X, float Y, float Wide, float Tall);
	float GetUnit() const;
	void DrawPrompt(const FString& Text);
	void DrawGuidance();
	void DrawCoins(const AAOECharacter& Character);
	void DrawSpell(const AAOECharacter& Character);

	FAOECharacterMenu Menu;
	FAOEGuidance Guidance;
	FAOEShop Shop;
	float Dark = 0.f;
	float DarkGoal = 0.f;
	float DarkRate = 0.f;
	FString LastObjective;
	float ObjectiveShown = 0.f;
	float LeaderTrail = 1.f;
	int32 CoinsShown = -1;
	float CoinsLeft = 0.f;
	TWeakObjectPtr<class AAOESiege> Siege;
	TWeakObjectPtr<class AAOEOpening> Opening;
	/** A pad was touched last. */
	bool bPad = false;
	FString CurrentMessage;
	double MessageEndTime = 0.0;
	/** What was there a moment ago, so a blow can be seen draining away. */
	float HealthTrail = 1.f;
	float TitleFade = 0.f;
	bool bTitle = false;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Frame;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> EnemyFrame;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Key;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Corner;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Rule;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Sheet;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Vial;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Stone;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Wound;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> TitleLook;

	/** How long the thing in reach has been in reach, so its prompt can rise into view. */
	float PromptShown = 0.f;
	FString LastPrompt;
	float AetherShown = 1.f;
	FName SpellShown;
	float SpellLeft = 0.f;
};

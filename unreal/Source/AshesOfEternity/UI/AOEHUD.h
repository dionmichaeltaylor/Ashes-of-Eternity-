#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "UI/AOECharacterMenu.h"
#include "AOEHUD.generated.h"

class AAOECharacter;

/** Placeholder canvas HUD: crosshair, interaction prompt, level, messages and the character screen. UMG replaces it later. */
UCLASS()
class ASHESOFETERNITY_API AAOEHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

	FAOECharacterMenu& GetMenu() { return Menu; }

	/** Covers the world with the title until a button is pressed. */
	void SetTitleShown(bool bShown);
	bool IsTitleShown() const { return bTitle; }

	void ShowMessage(const FString& Message, float Seconds = 2.5f);

private:
	void DrawTitle();
	void DrawReticle(const FVector2D& At);
	void DrawVitals(const AAOECharacter& Character);
	void DrawEnemies(const AAOECharacter& Character);
	void DrawBar(float X, float Y, float Width, float Height, float Share, float Trail, const FLinearColor& Colour);
	void DrawLevel(const UAOEProgressionComponent& Progression);
	void DrawMenu(const UAOEProgressionComponent& Progression);
	void DrawCentredText(const FString& Text, float Y, const FLinearColor& Colour);

	FAOECharacterMenu Menu;
	FString CurrentMessage;
	double MessageEndTime = 0.0;
	/** What was there a moment ago, so a blow can be seen draining away. */
	float HealthTrail = 1.f;
	float TitleFade = 0.f;
	bool bTitle = false;
};

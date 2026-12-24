#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Progression/AOEProgressionTypes.h"
#include "AOEProgressionComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAOEProgressionChangedSignature);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAOELevelUpSignature, int32, NewLevel);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAOESkillUpSignature, EAOESkill, Skill, int32, NewSkillLevel);

/**
 * The player's class, level, attributes, skills and perks.
 *
 * It holds only choices and progress. Final numbers come from GetStat(), which adds up
 * attributes, class and perks, so nothing can drift out of step with a save file.
 */
UCLASS(ClassGroup = (AOE), meta = (BlueprintSpawnableComponent))
class ASHESOFETERNITY_API UAOEProgressionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAOEProgressionComponent();

	/** Every attribute starts here before class and spent points. */
	static constexpr int32 BaseAttribute = 5;

	/** Chosen once per character. Returns false if a class is already set. */
	UFUNCTION(BlueprintCallable, Category = "Progression")
	bool ChooseClass(FName ClassId);

	/** Experience from kills, quests and discoveries. */
	UFUNCTION(BlueprintCallable, Category = "Progression")
	void AddXP(float Amount);

	/** Practice: call when a weapon or spell is used well. */
	UFUNCTION(BlueprintCallable, Category = "Progression")
	void AddSkillXP(EAOESkill Skill, float Amount);

	UFUNCTION(BlueprintCallable, Category = "Progression")
	bool SpendAttributePoint(EAOEAttribute Attribute);

	/** OutReason explains a refusal in words that can go straight on screen. */
	bool CanBuyPerk(FName PerkId, FText& OutReason) const;

	UFUNCTION(BlueprintCallable, Category = "Progression")
	bool BuyPerk(FName PerkId);

	UFUNCTION(BlueprintPure, Category = "Progression")
	int32 GetPerkRank(FName PerkId) const;

	UFUNCTION(BlueprintPure, Category = "Progression")
	int32 GetAttribute(EAOEAttribute Attribute) const;

	UFUNCTION(BlueprintPure, Category = "Progression")
	int32 GetSkillLevel(EAOESkill Skill) const;

	/** Total from attributes, class and perks. Weapon and spell perks count only for their own skill. */
	UFUNCTION(BlueprintPure, Category = "Progression")
	float GetStat(EAOEStat Stat, EAOESkill ForSkill = EAOESkill::None) const;

	const FAOEProgressionRecord& GetRecord() const { return Record; }
	void SetRecord(const FAOEProgressionRecord& InRecord);

	/** Fires after any change. Listeners re-read whatever they need. */
	UPROPERTY(BlueprintAssignable, Category = "Progression")
	FAOEProgressionChangedSignature OnChanged;

	UPROPERTY(BlueprintAssignable, Category = "Progression")
	FAOELevelUpSignature OnLevelUp;

	UPROPERTY(BlueprintAssignable, Category = "Progression")
	FAOESkillUpSignature OnSkillUp;

private:
	FAOEProgressionRecord Record;
};

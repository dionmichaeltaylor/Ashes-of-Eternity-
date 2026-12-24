#include "Combat/Gore/AOEGoreProfile.h"

void UAOEGoreProfile::SetupHumanoid()
{
	const auto Add = [this](const TCHAR* Limb, const TCHAR* Bone, const TCHAR* Parent, float MaxDamage, float Radius, bool bFatal)
	{
		FAOELimbDefinition& Definition = Limbs.AddDefaulted_GetRef();
		Definition.Limb = FName(Limb);
		Definition.Bone = FName(Bone);
		Definition.ParentLimb = FName(Parent);
		Definition.MaxDamage = MaxDamage;
		Definition.Radius = Radius;
		Definition.bFatal = bFatal;
	};

	Limbs.Reset();
	Add(TEXT("Head"), TEXT("head"), TEXT(""), 50.f, 11.f, true);
	Add(TEXT("LeftArm"), TEXT("upperarm_l"), TEXT(""), 60.f, 8.f, false);
	Add(TEXT("LeftForearm"), TEXT("lowerarm_l"), TEXT("LeftArm"), 40.f, 6.f, false);
	Add(TEXT("RightArm"), TEXT("upperarm_r"), TEXT(""), 60.f, 8.f, false);
	Add(TEXT("RightForearm"), TEXT("lowerarm_r"), TEXT("RightArm"), 40.f, 6.f, false);
	Add(TEXT("LeftLeg"), TEXT("thigh_l"), TEXT(""), 90.f, 11.f, true);
	Add(TEXT("LeftShin"), TEXT("calf_l"), TEXT("LeftLeg"), 55.f, 8.f, false);
	Add(TEXT("RightLeg"), TEXT("thigh_r"), TEXT(""), 90.f, 11.f, true);
	Add(TEXT("RightShin"), TEXT("calf_r"), TEXT("RightLeg"), 55.f, 8.f, false);
}

const FAOELimbDefinition* UAOEGoreProfile::FindLimb(FName Limb) const
{
	return Limbs.FindByPredicate([Limb](const FAOELimbDefinition& Definition) { return Definition.Limb == Limb; });
}

#include "Core/AOEGameSettings.h"

#include "Engine/Engine.h"
#include "HAL/IConsoleManager.h"

namespace
{
	TAutoConsoleVariable<int32> CVarGore(
		TEXT("AOE.Gore"),
		-1,
		TEXT("-1: what the player chose. 0: no blood. 1: reduced. 2: full."),
		ECVF_Default);
}

UAOEGameSettings* UAOEGameSettings::Get()
{
	return GEngine ? Cast<UAOEGameSettings>(GEngine->GetGameUserSettings()) : nullptr;
}

EAOEGoreLevel UAOEGameSettings::GetGoreLevel() const
{
	const int32 Forced = CVarGore.GetValueOnGameThread();
	return static_cast<EAOEGoreLevel>(FMath::Clamp(Forced >= 0 ? Forced : GoreLevel, 0, 2));
}

void UAOEGameSettings::SetGoreLevel(EAOEGoreLevel Level)
{
	GoreLevel = static_cast<int32>(Level);
	SaveConfig();
}

void UAOEGameSettings::SetGuidanceShown(bool bShown)
{
	bGuidance = bShown;
	if (bShown)
	{
		Learned = 0;
	}
	SaveConfig();
}

void UAOEGameSettings::SetLearned(int32 Lesson)
{
	Learned |= 1 << Lesson;
	SaveConfig();
}

void UAOEGameSettings::SetFlashReduced(bool bReduced)
{
	bReducedFlash = bReduced;
	SaveConfig();
}

void UAOEGameSettings::SetCaptionsShown(bool bShown)
{
	bCaptions = bShown;
	SaveConfig();
}

void UAOEGameSettings::SetFillsScreen(bool bFill)
{
	SetFullscreenMode(bFill ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed);
	SetScreenResolution(bFill ? GetDesktopResolution() : FIntPoint(1920, 1080));
	ApplyResolutionSettings(false);
	SaveSettings();
}

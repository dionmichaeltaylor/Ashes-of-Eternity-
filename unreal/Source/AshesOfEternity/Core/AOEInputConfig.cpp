#include "Core/AOEInputConfig.h"

#include "InputAction.h"
#include "InputCoreTypes.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"

namespace
{
	UInputAction* MakeAction(UObject* Outer, const TCHAR* Name, EInputActionValueType ValueType)
	{
		UInputAction* Action = NewObject<UInputAction>(Outer, Name);
		Action->ValueType = ValueType;
		return Action;
	}

	/** Binds one key to one direction of a 2D axis. X is right, Y is forward. */
	void MapAxisKey(UInputMappingContext* Context, const UInputAction* Action, FKey Key, bool bAxisY, bool bNegate)
	{
		FEnhancedActionKeyMapping& Mapping = Context->MapKey(Action, Key);
		if (bAxisY)
		{
			// The default swizzle order, YXZ, moves the key's value from X to Y.
			Mapping.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Context));
		}
		if (bNegate)
		{
			Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(Context));
		}
	}
}

UAOEInputConfig* UAOEInputConfig::CreateDefault(UObject* Outer)
{
	UAOEInputConfig* Config = NewObject<UAOEInputConfig>(Outer);

	Config->Move = MakeAction(Config, TEXT("IA_Move"), EInputActionValueType::Axis2D);
	Config->Pointer = MakeAction(Config, TEXT("IA_Pointer"), EInputActionValueType::Axis2D);
	Config->AimStick = MakeAction(Config, TEXT("IA_AimStick"), EInputActionValueType::Axis2D);
	Config->Jump = MakeAction(Config, TEXT("IA_Jump"), EInputActionValueType::Boolean);
	Config->Sprint = MakeAction(Config, TEXT("IA_Sprint"), EInputActionValueType::Boolean);
	Config->Walk = MakeAction(Config, TEXT("IA_Walk"), EInputActionValueType::Boolean);
	Config->Attack = MakeAction(Config, TEXT("IA_Attack"), EInputActionValueType::Boolean);
	Config->ChargedAttack = MakeAction(Config, TEXT("IA_ChargedAttack"), EInputActionValueType::Boolean);
	Config->Dodge = MakeAction(Config, TEXT("IA_Dodge"), EInputActionValueType::Boolean);
	Config->Interact = MakeAction(Config, TEXT("IA_Interact"), EInputActionValueType::Boolean);
	Config->NextSpell = MakeAction(Config, TEXT("IA_NextSpell"), EInputActionValueType::Boolean);
	Config->ZoomStep = MakeAction(Config, TEXT("IA_ZoomStep"), EInputActionValueType::Boolean);
	Config->Zoom = MakeAction(Config, TEXT("IA_Zoom"), EInputActionValueType::Axis1D);
	Config->QuickSave = MakeAction(Config, TEXT("IA_QuickSave"), EInputActionValueType::Boolean);
	Config->QuickLoad = MakeAction(Config, TEXT("IA_QuickLoad"), EInputActionValueType::Boolean);
	Config->Menu = MakeAction(Config, TEXT("IA_Menu"), EInputActionValueType::Boolean);
	Config->MenuLeft = MakeAction(Config, TEXT("IA_MenuLeft"), EInputActionValueType::Boolean);
	Config->MenuRight = MakeAction(Config, TEXT("IA_MenuRight"), EInputActionValueType::Boolean);
	Config->MenuUp = MakeAction(Config, TEXT("IA_MenuUp"), EInputActionValueType::Boolean);
	Config->MenuDown = MakeAction(Config, TEXT("IA_MenuDown"), EInputActionValueType::Boolean);
	Config->MenuConfirm = MakeAction(Config, TEXT("IA_MenuConfirm"), EInputActionValueType::Boolean);

	// The character screen pauses the game, so its keys must keep working while paused.
	for (const TObjectPtr<UInputAction>& MenuAction : { Config->Menu, Config->MenuLeft, Config->MenuRight, Config->MenuUp, Config->MenuDown, Config->MenuConfirm })
	{
		MenuAction->bTriggerWhenPaused = true;
	}

	UInputMappingContext* Context = NewObject<UInputMappingContext>(Config, TEXT("IMC_Default"));
	Config->MappingContext = Context;

	MapAxisKey(Context, Config->Move, EKeys::W, true, false);
	MapAxisKey(Context, Config->Move, EKeys::S, true, true);
	MapAxisKey(Context, Config->Move, EKeys::A, false, true);
	MapAxisKey(Context, Config->Move, EKeys::D, false, false);
	Context->MapKey(Config->Move, EKeys::Gamepad_Left2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(Context));

	Context->MapKey(Config->Pointer, EKeys::Mouse2D);
	Context->MapKey(Config->AimStick, EKeys::Gamepad_Right2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(Context));

	Context->MapKey(Config->Jump, EKeys::SpaceBar);
	Context->MapKey(Config->Jump, EKeys::Gamepad_FaceButton_Bottom);
	Context->MapKey(Config->Sprint, EKeys::LeftShift);
	Context->MapKey(Config->Sprint, EKeys::Gamepad_LeftThumbstick);
	Context->MapKey(Config->Walk, EKeys::LeftAlt);
	Context->MapKey(Config->Attack, EKeys::LeftMouseButton);
	Context->MapKey(Config->Attack, EKeys::Gamepad_RightTrigger);
	Context->MapKey(Config->ChargedAttack, EKeys::RightMouseButton);
	Context->MapKey(Config->ChargedAttack, EKeys::Gamepad_RightShoulder);
	Context->MapKey(Config->Dodge, EKeys::LeftControl);
	Context->MapKey(Config->Dodge, EKeys::Gamepad_FaceButton_Right);
	Context->MapKey(Config->Interact, EKeys::E);
	Context->MapKey(Config->Interact, EKeys::Gamepad_FaceButton_Left);
	Context->MapKey(Config->NextSpell, EKeys::Q);
	Context->MapKey(Config->NextSpell, EKeys::Gamepad_LeftShoulder);
	Context->MapKey(Config->ZoomStep, EKeys::Z);
	Context->MapKey(Config->ZoomStep, EKeys::Gamepad_RightThumbstick);
	Context->MapKey(Config->Zoom, EKeys::MouseWheelAxis);

	// F5 and F9 are engine debug keys (shader complexity, screenshot), so saving uses F6 and F7.
	Context->MapKey(Config->QuickSave, EKeys::F6);
	Context->MapKey(Config->QuickLoad, EKeys::F7);

	Context->MapKey(Config->Menu, EKeys::K);
	Context->MapKey(Config->Menu, EKeys::Gamepad_Special_Left);
	Context->MapKey(Config->MenuLeft, EKeys::Left);
	Context->MapKey(Config->MenuLeft, EKeys::Gamepad_DPad_Left);
	Context->MapKey(Config->MenuRight, EKeys::Right);
	Context->MapKey(Config->MenuRight, EKeys::Gamepad_DPad_Right);
	Context->MapKey(Config->MenuUp, EKeys::Up);
	Context->MapKey(Config->MenuUp, EKeys::Gamepad_DPad_Up);
	Context->MapKey(Config->MenuDown, EKeys::Down);
	Context->MapKey(Config->MenuDown, EKeys::Gamepad_DPad_Down);
	Context->MapKey(Config->MenuConfirm, EKeys::Enter);
	Context->MapKey(Config->MenuConfirm, EKeys::Gamepad_FaceButton_Right);

	return Config;
}

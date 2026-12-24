using UnrealBuildTool;

public class AshesOfEternityEditorTarget : TargetRules
{
	public AshesOfEternityEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("AshesOfEternity");
	}
}

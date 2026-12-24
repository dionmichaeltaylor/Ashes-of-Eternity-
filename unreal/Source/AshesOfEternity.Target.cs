using UnrealBuildTool;

public class AshesOfEternityTarget : TargetRules
{
	public AshesOfEternityTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("AshesOfEternity");
	}
}

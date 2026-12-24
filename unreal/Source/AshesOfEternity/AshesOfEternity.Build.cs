using UnrealBuildTool;

public class AshesOfEternity : ModuleRules
{
	public AshesOfEternity(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		// Lets every file include by folder, e.g. "World/AOEWorldStateSubsystem.h".
		PublicIncludePaths.Add(ModuleDirectory);

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core", "CoreUObject", "Engine", "InputCore",
			"EnhancedInput", "GameplayAbilities", "GameplayTags", "GameplayTasks"
		});

		// RHI and RenderCore supply the GPU and render-thread timings used by the benchmark.
		PrivateDependencyModuleNames.AddRange(new string[] { "RHI", "RenderCore", "ImageCore", "PhysicsCore", "Slate", "SlateCore" });
	}
}

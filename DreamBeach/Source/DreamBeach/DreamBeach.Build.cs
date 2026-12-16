// Copyright Epic Games, Inc. All Rights Reserved.

using UnrealBuildTool;

public class DreamBeach : ModuleRules
{
	public DreamBeach(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "Water", "Landscape" });
	}
}

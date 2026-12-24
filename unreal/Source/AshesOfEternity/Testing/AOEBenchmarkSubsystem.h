#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AOEBenchmarkSubsystem.generated.h"

/**
 * Measures frame times and appends them to Saved/Benchmarks/benchmarks.csv.
 *
 * Console:
 *   AOE.Benchmark [Seconds=30] [Label]   Frame cap and VSync are lifted during the run.
 *   AOE.SpawnDebris [Count=100]          Drops physics cubes in front of the player (500 maximum).
 */
UCLASS()
class ASHESOFETERNITY_API UAOEBenchmarkSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	void Start(float Seconds, const FString& InLabel);

	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

private:
	void Finish();
	void RestoreFrameLimits();

	bool bRunning = false;
	double StartTime = 0.0;
	double LastFrameTime = 0.0;
	double Duration = 0.0;
	float PreviousMaxFPS = 0.f;
	float PreviousVSync = 0.f;
	FString Label;

	TArray<float> FrameMs;
	double TotalGameMs = 0.0;
	double TotalRenderMs = 0.0;
	double TotalGpuMs = 0.0;
};

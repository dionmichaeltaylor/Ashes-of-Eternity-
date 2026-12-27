#include "Testing/AOEBenchmarkSubsystem.h"

#include "Components/StaticMeshComponent.h"
#include "Core/AshesOfEternity.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RenderTimer.h"
#include "UnrealClient.h"
#include "Widgets/SWindow.h"

namespace
{
	constexpr double WarmUpSeconds = 2.0;
	constexpr float TargetFrameMs = 1000.f / 60.f;

	float ReadCVar(const TCHAR* Name)
	{
		const IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name);
		return Variable ? Variable->GetFloat() : 0.f;
	}

	void WriteCVar(const TCHAR* Name, float Value)
	{
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Variable->Set(Value, ECVF_SetByConsole);
		}
	}

	void RunBenchmark(const TArray<FString>& Args, UWorld* World)
	{
		UAOEBenchmarkSubsystem* Benchmark = (World && World->IsGameWorld()) ? World->GetSubsystem<UAOEBenchmarkSubsystem>() : nullptr;
		if (!Benchmark)
		{
			UE_LOG(LogAOE, Warning, TEXT("AOE.Benchmark only works while the game is running."));
			return;
		}
		const float Seconds = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 30.f;
		Benchmark->Start(Seconds, Args.Num() > 1 ? Args[1] : FString(TEXT("unlabelled")));
	}

	void SpawnDebris(const TArray<FString>& Args, UWorld* World)
	{
		const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
		UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
		if (!Pawn || !Cube)
		{
			UE_LOG(LogAOE, Warning, TEXT("AOE.SpawnDebris only works while the game is running."));
			return;
		}

		const int32 Count = FMath::Clamp(Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 100, 1, 500);
		const FVector Origin = Pawn->GetActorLocation() + Pawn->GetActorForwardVector() * 700.0;
		for (int32 Index = 0; Index < Count; ++Index)
		{
			// Stacked in 8 x 8 layers.
			const FVector Cell(Index % 8 - 4, (Index / 8) % 8 - 4, Index / 64);
			AStaticMeshActor* Debris = World->SpawnActor<AStaticMeshActor>(Origin + Cell * 60.0 + FVector(0.0, 0.0, 100.0), FRotator::ZeroRotator);
			if (!Debris)
			{
				continue;
			}
			UStaticMeshComponent* Mesh = Debris->GetStaticMeshComponent();
			Mesh->SetMobility(EComponentMobility::Movable);
			Mesh->SetStaticMesh(Cube);
			Mesh->SetWorldScale3D(FVector(0.3));
			Mesh->SetCollisionProfileName(TEXT("PhysicsActor"));
			Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
			Mesh->SetSimulatePhysics(true);
			Debris->SetLifeSpan(60.f);
		}
	}

	FAutoConsoleCommandWithWorldAndArgs BenchmarkCommand(
		TEXT("AOE.Benchmark"),
		TEXT("Measures frame times. Usage: AOE.Benchmark [Seconds] [Label]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&RunBenchmark));

	FAutoConsoleCommandWithWorldAndArgs DebrisCommand(
		TEXT("AOE.SpawnDebris"),
		TEXT("Drops physics cubes in front of the player. Usage: AOE.SpawnDebris [Count]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&SpawnDebris));
}

void UAOEBenchmarkSubsystem::Start(float Seconds, const FString& InLabel)
{
	if (bRunning)
	{
		UE_LOG(LogAOE, Warning, TEXT("A benchmark is already running."));
		return;
	}

	Duration = FMath::Clamp(Seconds, 5.f, 600.f);
	Label = InLabel.Replace(TEXT(","), TEXT(" "));
	FrameMs.Reset();
	TotalGameMs = TotalRenderMs = TotalGpuMs = 0.0;

	// A capped run would hide how much headroom there really is.
	PreviousMaxFPS = ReadCVar(TEXT("t.MaxFPS"));
	PreviousVSync = ReadCVar(TEXT("r.VSync"));
	WriteCVar(TEXT("t.MaxFPS"), 0.f);
	WriteCVar(TEXT("r.VSync"), 0.f);

	// Somebody who plays has the game in front of him. A test started from a script may open behind whatever was in front.
	// On the 27th of December the same build cost 5 ms a frame more in some runs than in others, with the card's own time unchanged.
	if (!FApp::HasFocus() && GEngine && GEngine->GameViewport && GEngine->GameViewport->GetWindow().IsValid())
	{
		GEngine->GameViewport->GetWindow()->HACK_ForceToFront();
	}
	StartTime = LastFrameTime = FPlatformTime::Seconds();
	bRunning = true;
	UE_LOG(LogAOE, Display, TEXT("Benchmark '%s' started: %.0f s warm-up, then %.0f s. The game is %s."), *Label, WarmUpSeconds, Duration, FApp::HasFocus() ? TEXT("in front") : TEXT("behind another window"));
}

void UAOEBenchmarkSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bRunning)
	{
		return;
	}

	// Wall clock, because the engine can clamp or smooth DeltaTime.
	const double Now = FPlatformTime::Seconds();
	const double FrameSeconds = Now - LastFrameTime;
	LastFrameTime = Now;

	const double Elapsed = Now - StartTime - WarmUpSeconds;
	if (Elapsed < 0.0)
	{
		return;
	}

	FrameMs.Add(static_cast<float>(FrameSeconds * 1000.0));
	TotalGameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
	TotalRenderMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
	TotalGpuMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());

	if (Elapsed >= Duration)
	{
		Finish();
	}
}

void UAOEBenchmarkSubsystem::Finish()
{
	bRunning = false;
	RestoreFrameLimits();

	const int32 Count = FrameMs.Num(); // At least one: Finish only runs after a frame is added.
	double Total = 0.0;
	int32 OverBudget = 0;
	for (const float Ms : FrameMs)
	{
		Total += Ms;
		OverBudget += Ms > TargetFrameMs ? 1 : 0;
	}
	FrameMs.Sort();

	const auto Percentile = [this, Count](double Fraction)
	{
		return FrameMs[FMath::Min(Count - 1, FMath::FloorToInt32(Count * Fraction))];
	};
	const double AverageMs = Total / Count;
	const float P95Ms = Percentile(0.95);
	const float P99Ms = Percentile(0.99);
	const float WorstMs = FrameMs.Last();
	const double MissedPercent = 100.0 * OverBudget / Count;
	const double GameMs = TotalGameMs / Count;
	const double RenderMs = TotalRenderMs / Count;
	const double GpuMs = TotalGpuMs / Count;
	const double UsedMB = static_cast<double>(FPlatformMemory::GetStats().UsedPhysical) / (1024.0 * 1024.0);

	FIntPoint Resolution(0, 0);
	if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
	{
		Resolution = GEngine->GameViewport->Viewport->GetSizeXY();
	}

	UE_LOG(LogAOE, Display, TEXT("Benchmark '%s' at %dx%d: average %.2f ms (%.1f FPS), 95%% %.2f ms, 99%% %.2f ms, worst %.2f ms."),
		*Label, Resolution.X, Resolution.Y, AverageMs, 1000.0 / AverageMs, P95Ms, P99Ms, WorstMs);
	UE_LOG(LogAOE, Display, TEXT("  Game thread %.2f ms, render thread %.2f ms, GPU %.2f ms, memory %.0f MB, %.1f%% of frames missed 60 FPS."),
		GameMs, RenderMs, GpuMs, UsedMB, MissedPercent);

	const FString Path = FPaths::ProjectSavedDir() / TEXT("Benchmarks/benchmarks.csv");
	FString Row;
	if (!IFileManager::Get().FileExists(*Path))
	{
		Row = TEXT("Date,Label,Editor,Width,Height,ScreenPercentage,Frames,AvgMs,P95Ms,P99Ms,WorstMs,GameMs,RenderMs,GpuMs,MemoryMB,MissedBudgetPercent\n");
	}
	Row += FString::Printf(TEXT("%s,%s,%s,%d,%d,%.0f,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.0f,%.1f\n"),
		*FDateTime::Now().ToIso8601(), *Label, GIsEditor ? TEXT("yes") : TEXT("no"), Resolution.X, Resolution.Y,
		ReadCVar(TEXT("r.ScreenPercentage")), Count, AverageMs, P95Ms, P99Ms, WorstMs, GameMs, RenderMs, GpuMs, UsedMB, MissedPercent);

	const bool bWritten = FFileHelper::SaveStringToFile(Row, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
	UE_CLOG(bWritten, LogAOE, Display, TEXT("  Appended to %s"), *FPaths::ConvertRelativePathToFull(Path));
	UE_CLOG(!bWritten, LogAOE, Error, TEXT("  Could not write %s"), *Path);
}

void UAOEBenchmarkSubsystem::RestoreFrameLimits()
{
	WriteCVar(TEXT("t.MaxFPS"), PreviousMaxFPS);
	WriteCVar(TEXT("r.VSync"), PreviousVSync);
}

void UAOEBenchmarkSubsystem::Deinitialize()
{
	if (bRunning)
	{
		bRunning = false;
		RestoreFrameLimits();
	}
	Super::Deinitialize();
}

TStatId UAOEBenchmarkSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAOEBenchmarkSubsystem, STATGROUP_Tickables);
}

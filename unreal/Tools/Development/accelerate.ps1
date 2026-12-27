# Ashes of Eternity development accelerator. Windows PowerShell 5.1+.
# No deletion of caches, no auto-import and no process termination.
[CmdletBinding()]
param(
    [ValidateSet('Baseline','Build','QuickPlay','Report')]
    [string]$Mode = 'Report',
    [string]$EngineRoot = '',
    [ValidateSet('/Game/Maps/Greyhaven_Lane','/Game/Maps/Greyhaven')]
    [string]$Map = '/Game/Maps/Greyhaven_Lane',
    [ValidateRange(1,5)][int]$Repeats = 3
)
$ErrorActionPreference = 'Stop'
$ProjectDir = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$Project = Join-Path $ProjectDir 'AshesOfEternity.uproject'
if (!(Test-Path -LiteralPath $Project)) { throw "Project missing: $Project" }
$Output = Join-Path $ProjectDir 'Saved\DevelopmentBenchmarks'
New-Item -ItemType Directory -Force -Path $Output | Out-Null
$RunId = (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '-' + $PID
$Commit = 'unknown'
if (Get-Command git -ErrorAction SilentlyContinue) {
    $value = & git -C $ProjectDir rev-parse HEAD 2>$null
    if ($LASTEXITCODE -eq 0) { $Commit = ($value | Select-Object -First 1) }
}
function Find-Engine {
    if ($EngineRoot) { $candidates = @($EngineRoot) }
    else {
        $reg = Get-ItemProperty -Path 'HKLM:\SOFTWARE\EpicGames\Unreal Engine\5.9' -ErrorAction SilentlyContinue
        $candidates = @($env:AOE_UE_ROOT, $reg.InstalledDirectory,
            (Join-Path $env:ProgramFiles 'Epic Games\UE_5.9'),
            (Join-Path $env:USERPROFILE 'Epic Games\UE_5.9'))
    }
    foreach ($p in $candidates) {
        if ($p -and (Test-Path -LiteralPath (Join-Path $p 'Engine\Build\BatchFiles\Build.bat')) -and
            (Test-Path -LiteralPath (Join-Path $p 'Engine\Binaries\Win64\UnrealEditor.exe'))) {
            return (Resolve-Path -LiteralPath $p).Path
        }
    }
    throw 'UE 5.9 installation not found. Supply -EngineRoot with the installed engine directory.'
}
function Write-Record([string]$Phase,[double]$Seconds,[int]$Code,[string]$Log) {
    $row = [ordered]@{ Date=(Get-Date).ToString('o'); RunId=$RunId; Commit=$Commit;
        Mode=$Mode; Phase=$Phase; Seconds=[Math]::Round($Seconds,3); ExitCode=$Code; Log=$Log }
    [pscustomobject]$row | Export-Csv -LiteralPath (Join-Path $Output 'development.csv') -Append -NoTypeInformation
    Write-Host ("{0}: {1:N2} s, exit {2}" -f $Phase,$Seconds,$Code)
}
function Invoke-Build([string]$Phase) {
    $log = Join-Path $Output ($RunId + '-' + $Phase + '.log')
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    $code = -1
    try {
        & $BuildScript AshesOfEternityEditor Win64 Development "-Project=$Project" '-WaitMutex' '-NoHotReloadFromIDE' "-Log=$log"
        $code = $LASTEXITCODE
    } finally {
        $timer.Stop()
        Write-Record $Phase $timer.Elapsed.TotalSeconds $code $log
    }
    if ($code -ne 0) { throw "Build failed; see $log" }
}
if ($Mode -eq 'Report') {
    $csv = Join-Path $Output 'development.csv'
    if (Test-Path -LiteralPath $csv) {
        Import-Csv -LiteralPath $csv | Select-Object -Last 25 | Format-Table Date,Commit,Phase,Seconds,ExitCode -AutoSize
    } else { Write-Host 'No local development timings have been recorded.' }
    $runtime = Join-Path $ProjectDir 'Saved\Benchmarks\benchmarks.csv'
    if (Test-Path -LiteralPath $runtime) {
        Import-Csv -LiteralPath $runtime | Select-Object -Last 12 | Format-Table Label,Width,Height,ScreenPercentage,AvgMs,P99Ms,WorstMs,GameMs,RenderMs,GpuMs,MissedBudgetPercent -AutoSize
    } else { Write-Host 'No local runtime benchmark CSV found.' }
    Write-Host "Results folder: $Output"
    return
}
$UE = Find-Engine
$BuildScript = Join-Path $UE 'Engine\Build\BatchFiles\Build.bat'
$Editor = Join-Path $UE 'Engine\Binaries\Win64\UnrealEditor.exe'
if ($Mode -in @('Baseline','Build')) {
    if (Get-Process -Name UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
        throw 'Close Unreal Editor/game normally before conventional builds. No process was terminated.'
    }
    if ($Mode -eq 'Baseline') {
        Invoke-Build 'as-is-build'
        for ($i=1; $i -le $Repeats; $i++) { Invoke-Build ("unchanged-build-" + $i) }
    } else { Invoke-Build 'incremental-build' }
    Write-Host "Timings recorded: $Output\development.csv"
    return
}
# Explicitly launch current binaries only. Never launch unverified stale code silently.
$binary = Join-Path $ProjectDir 'Binaries\Win64\UnrealEditor-AshesOfEternity.dll'
if (!(Test-Path -LiteralPath $binary)) { throw 'Existing editor module missing; use -Mode Build first.' }
$mapFile = Join-Path $ProjectDir ('Content\' + $Map.Substring(6).Replace('/','\') + '.umap')
if (!(Test-Path -LiteralPath $mapFile)) { throw "Map not present locally: $Map" }
Write-Warning 'QuickPlay intentionally skips compile/import; use only if current binaries and content are correct.'
$log = Join-Path $Output ($RunId + '-game.log')
$arguments = @('"' + $Project + '"', $Map, '-game', '-windowed', '-ResX=1920','-ResY=1080','-EnableHighDPI',('-abslog="' + $log + '"'))
$timer = [System.Diagnostics.Stopwatch]::StartNew()
$proc = Start-Process -FilePath $Editor -ArgumentList $arguments -WorkingDirectory $ProjectDir -PassThru
$timer.Stop()
Write-Record 'launch-dispatch-only-not-ready-time' $timer.Elapsed.TotalSeconds 0 $log
Write-Host ("Launched PID {0}; this does not measure time to playable. Use the game log and a stopwatch for readiness." -f $proc.Id)

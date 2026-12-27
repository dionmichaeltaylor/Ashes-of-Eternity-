@echo off
rem Starts the game as it was last built. It builds nothing and imports nothing. "Build and Open.bat" does that.
setlocal
cd /d "%~dp0"
if exist "%~dp0Packaged\Windows\AshesOfEternity.exe" if /i "%~1"=="packaged" (start "" "%~dp0Packaged\Windows\AshesOfEternity.exe" & exit /b 0)
set "UE="
for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%B"
if defined UE if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" set "UE="
if not defined UE if exist "%USERPROFILE%\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not defined UE set "UE=C:\Program Files\Epic Games\UE_5.9"
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject" /Game/Maps/Greyhaven_Lane -game -windowed -ResX=1920 -ResY=1080 -EnableHighDPI -abslog="%~dp0GameLog.txt"

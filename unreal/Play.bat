@echo off
rem Starts the game as it was last built. It builds nothing and imports nothing. "Build and Open.bat" does that.
rem   Play.bat            fills the screen
rem   Play.bat window     in a window of 1920 by 1080
rem   Play.bat packaged   the copy that needs no Unreal, if it has been made
setlocal
cd /d "%~dp0"
set "HOW=-fullscreen"
if /i "%~1"=="window" set "HOW=-windowed -ResX=1920 -ResY=1080"
if /i "%~1"=="packaged" if exist "%~dp0Packaged\Windows\AshesOfEternity.exe" (start "" "%~dp0Packaged\Windows\AshesOfEternity.exe" %HOW% & exit /b 0)
set "UE="
for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%B"
if defined UE if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" set "UE="
if not defined UE if exist "%USERPROFILE%\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not defined UE set "UE=C:\Program Files\Epic Games\UE_5.9"
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject" /Game/Maps/Greyhaven_Lane -game %HOW% -EnableHighDPI -abslog="%~dp0GameLog.txt"

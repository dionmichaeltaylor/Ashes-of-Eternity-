@echo off
rem Starts the game. It builds nothing and imports nothing. "Build and Open.bat" does that.
rem   Play.bat            fills the screen. Takes the packaged copy if it is as new as the last build, because it starts and runs faster
rem   Play.bat window     in a window of 1920 by 1080
rem   Play.bat packaged   the packaged copy, whatever its age
rem   Play.bat editor     through Unreal, whatever there is
setlocal
cd /d "%~dp0"
set "HOW=-fullscreen"
if /i "%~1"=="window" set "HOW=-windowed -ResX=1920 -ResY=1080"
set "COPY_PAK=%~dp0Packaged\Windows\AshesOfEternity\Content\Paks\AshesOfEternity-Windows.pak"
set "NEW_A=%~dp0Binaries\Win64\UnrealEditor-AshesOfEternity.dll"
set "NEW_B=%~dp0SetupLog.txt"
set "COPY=%~dp0Packaged\Windows\AshesOfEternity.exe"
if not exist "%COPY%" goto unreal
if /i "%~1"=="editor" goto unreal
if /i "%~1"=="packaged" goto packaged
rem Older than the last build or the last import: then it is not the game as it is now.
powershell -NoProfile -Command "$c=(Get-Item -LiteralPath $env:COPY_PAK -ErrorAction SilentlyContinue).LastWriteTime; if(-not $c){exit 1}; foreach($f in $env:NEW_A,$env:NEW_B){$n=(Get-Item -LiteralPath $f -ErrorAction SilentlyContinue).LastWriteTime; if($n -and $n -gt $c){exit 1}}; exit 0"
if errorlevel 1 goto unreal
:packaged
start "" "%COPY%" %HOW%
exit /b 0
:unreal
set "UE="
for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%B"
if defined UE if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" set "UE="
if not defined UE if exist "%USERPROFILE%\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not defined UE set "UE=C:\Program Files\Epic Games\UE_5.9"
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject" /Game/Maps/Greyhaven_Lane -game %HOW% -EnableHighDPI -abslog="%~dp0GameLog.txt"

@echo off
setlocal
cd /d "%~dp0"
title Ashes of Eternity - build
set "UE="
for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%B"
if not defined UE set "UE=C:\Program Files\Epic Games\UE_5.9"
if not exist "%UE%\Engine\Build\BatchFiles\Build.bat" goto noengine

echo Building the game. The first time can take 10 to 40 minutes. Leave this window open.
echo.
call "%UE%\Engine\Build\BatchFiles\Build.bat" AshesOfEternityEditor Win64 Development -Project="%~dp0AshesOfEternity.uproject" -WaitMutex -Log="%~dp0BuildLog.txt"
if errorlevel 1 goto failed

echo.
echo BUILD SUCCEEDED. Opening Unreal...
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject"
pause
exit /b 0

:failed
echo.
echo BUILD FAILED. Send Claude the file BuildLog.txt from this folder.
pause
exit /b 1

:noengine
echo Could not find Unreal Engine 5.9 in "%UE%".
echo Send Claude a screenshot of this window.
pause
exit /b 1

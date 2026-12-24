@echo off
setlocal
cd /d "%~dp0"
title Ashes of Eternity
set "UE="
for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%B"
if defined UE if not exist "%UE%\Engine\Build\BatchFiles\Build.bat" set "UE="
if not defined UE if exist "%USERPROFILE%\Epic Games\UE_5.9\Engine\Build\BatchFiles\Build.bat" set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not defined UE set "UE=C:\Program Files\Epic Games\UE_5.9"
if not exist "%UE%\Engine\Build\BatchFiles\Build.bat" goto noengine

if exist "%~dp0_unpack\code.zip" (
  echo Unpacking the game files...
  for %%Z in ("%~dp0_unpack\*.zip") do tar -xf "%%Z" -C "%~dp0." || goto nounpack
  ren "%~dp0_unpack" "_unpacked_can_be_deleted"
)
del "%~dp0BuildResult.txt" 2>nul
set "HERE=%~dp0"
set "HERE=%HERE:\=/%"

echo Step 1 of 3: building the game. The first time can take 10 to 40 minutes. Leave this window open.
echo.
call "%UE%\Engine\Build\BatchFiles\Build.bat" AshesOfEternityEditor Win64 Development -Project="%~dp0AshesOfEternity.uproject" -WaitMutex -NoHotReloadFromIDE -Log="%~dp0BuildLog.txt"
if errorlevel 1 goto failed
echo BUILD SUCCEEDED > "%~dp0BuildResult.txt"

if not exist "%~dp0Tools\setup_project.py" goto opengame
echo.
echo Step 2 of 3: importing the art. Unreal opens by itself, works, and closes again. Do not click in it.
start "" /wait "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject" -ExecutePythonScript="%HERE%Tools/setup_project.py" -nosplash -unattended -log -abslog="%~dp0SetupLog.txt"

:opengame
echo.
echo Step 3 of 3: starting the game.
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject" -game -windowed -ResX=1600 -ResY=900 -abslog="%~dp0GameLog.txt"
exit /b 0

:failed
echo BUILD FAILED > "%~dp0BuildResult.txt"
echo.
echo BUILD FAILED. Tell Claude: it can read BuildLog.txt from this folder.
pause
exit /b 1

:noengine
echo Could not find Unreal Engine 5.9 in "%UE%".
echo Send Claude a screenshot of this window.
pause
exit /b 1

:nounpack
echo Could not unpack the game files. Send Claude a screenshot of this window.
pause
exit /b 1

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

for %%Z in ("%~dp0_unpack\*.zip") do (
  echo Unpacking %%~nxZ
  tar -xf "%%Z" -C "%~dp0." || goto nounpack
  move /y "%%Z" "%%Z.done" >nul
)
rem Close a test game left over from last time. Only the game window has this title, not the editor.
taskkill /fi "IMAGENAME eq UnrealEditor.exe" /fi "WINDOWTITLE eq AshesOfEternity (64-bit*" >nul 2>nul && timeout /t 6 /nobreak >nul
taskkill /im AshesOfEternity.exe >nul 2>nul && timeout /t 6 /nobreak >nul
del "%~dp0BuildResult.txt" 2>nul
rem Logs of earlier runs go where logs belong, or nobody finds Play.bat among them.
if not exist "%~dp0Saved\Logs\Old" mkdir "%~dp0Saved\Logs\Old"
for %%P in (BuildLog GameLog SetupLog PackageBuildLog) do move /y "%~dp0%%P-backup-*" "%~dp0Saved\Logs\Old\" >nul 2>nul
if not exist "%~dp0Saved\DevelopmentBenchmarks" mkdir "%~dp0Saved\DevelopmentBenchmarks"
set "STEPS=%~dp0Saved\DevelopmentBenchmarks\steps.csv"
rem Tools\run_clean.txt: throw away what the tests and the packaging made here themselves: films already looked at, the packaging's own copies, packages already unpacked.
if exist "%~dp0Tools\run_clean.txt" (
  del /q "%~dp0Saved\Film\*.mjpeg" 2>nul
  del /q "%~dp0_unpack\*.done" 2>nul
  if exist "%~dp0Saved\StagedBuilds" rmdir /s /q "%~dp0Saved\StagedBuilds"
  if exist "%~dp0Saved\Cooked" rmdir /s /q "%~dp0Saved\Cooked"
  del "%~dp0Tools\run_clean.txt"
)
for /f "tokens=3" %%F in ('dir /-c "%~dp0." ^| find "bytes free"') do echo %DATE% %TIME%,free on the disk: %%F bytes>>"%STEPS%"
rem Tools\run_watch.txt: how many seconds to write down processor, memory and graphics card use, once a second.
if exist "%~dp0Tools\run_watch.txt" (
  for /f "usebackq" %%S in ("%~dp0Tools\run_watch.txt") do start "" /b typeperf -cf "%~dp0Tools\Speed\counters.txt" -si 1 -sc %%S -f CSV -o "%~dp0Saved\DevelopmentBenchmarks\machine.csv" -y >nul
  rem The names that belong to the numbers in it. Names only.
  tasklist /fo csv /nh > "%~dp0Saved\DevelopmentBenchmarks\tasks.csv"
  del "%~dp0Tools\run_watch.txt"
)
rem Tools\run_dev.txt: how many builds to time with nothing changed. It only measures. (Tools\Development\accelerate.ps1 does the same, but this computer
rem does not let PowerShell run scripts, and that is for its owner to change.)
if exist "%~dp0Tools\run_dev.txt" (
  call "%~dp0Tools\Speed\look.cmd" > "%~dp0Saved\DevelopmentBenchmarks\tools.txt" 2>&1
  for /f "usebackq" %%N in ("%~dp0Tools\run_dev.txt") do for /l %%I in (1,1,%%N) do call :unchanged %%I
  del "%~dp0Tools\run_dev.txt"
)
set "HERE=%~dp0"
set "HERE=%HERE:\=/%"

echo Step 1 of 3: building the game. The first time can take 10 to 40 minutes. Leave this window open.
echo.
echo %DATE% %TIME%,build begins>>"%STEPS%"
call "%UE%\Engine\Build\BatchFiles\Build.bat" AshesOfEternityEditor Win64 Development -Project="%~dp0AshesOfEternity.uproject" -WaitMutex -NoHotReloadFromIDE -Log="%~dp0BuildLog.txt"
if errorlevel 1 goto failed
echo %DATE% %TIME%,build ends>>"%STEPS%"
echo BUILD SUCCEEDED > "%~dp0BuildResult.txt"

if not exist "%~dp0Tools\run_setup.txt" goto opengame
echo.
echo Step 2 of 3: importing the art. Unreal opens by itself, works, and closes again. Do not click in it.
echo %DATE% %TIME%,import begins>>"%STEPS%"
start "" /wait "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject" -ExecutePythonScript="%HERE%Tools/setup_project.py" -nosplash -unattended -log -abslog="%~dp0SetupLog.txt"

echo %DATE% %TIME%,import ends>>"%STEPS%"
del "%~dp0Tools\run_setup.txt"

:opengame
echo.
echo Step 3 of 3: starting the game.
rem Until the art is imported there is no Greyhaven, so start in the empty map.
set "MAP=/Engine/Maps/Templates/Template_Default"
if exist "%~dp0Content\Maps\Greyhaven.umap" set "MAP=/Game/Maps/Greyhaven"
if exist "%~dp0Content\Maps\Greyhaven_Lane.umap" set "MAP=/Game/Maps/Greyhaven_Lane"
rem Tools\run_queue.txt: one line for each film or test, done one after another without anybody at the keyboard. The log of each is kept as Logs\Run1.txt and so on.
if exist "%~dp0Tools\run_queue.txt" (
  move /y "%~dp0Tools\run_queue.txt" "%~dp0Tools\run_queue.now" >nul
  set "RUN=0"
  for /f "usebackq delims=" %%L in ("%~dp0Tools\run_queue.now") do call :play "%%L"
  del "%~dp0Tools\run_queue.now"
  goto :queuedone
)
rem Tools\run_package.txt: make a copy of the game that runs without Unreal, in Packaged\Windows. It takes long the first time.
if exist "%~dp0Tools\run_package.txt" goto package
set "EXTRA="
if exist "%~dp0Tools\run_compare.txt" set /p EXTRA=<"%~dp0Tools\run_compare.txt"
del "%~dp0Tools\run_compare.txt" 2>nul
echo %DATE% %TIME%,game is started>>"%STEPS%"
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject" %MAP% %EXTRA% -game -windowed -ResX=1920 -ResY=1080 -EnableHighDPI -abslog="%~dp0GameLog.txt"
exit /b 0

:queuedone
echo %DATE% %TIME%,queue ends>>"%STEPS%"
if exist "%~dp0Tools\run_package.txt" goto package
exit /b 0

:package
del "%~dp0Tools\run_package.txt"
echo.
echo Making a copy of the game that runs without Unreal. This can take an hour the first time. Leave this window open.
echo %DATE% %TIME%,package begins>>"%STEPS%"
rem Built on its own first: an Unreal editor left open for another project would otherwise stop the packaging.
call "%UE%\Engine\Build\BatchFiles\Build.bat" AshesOfEternity Win64 Development -Project="%~dp0AshesOfEternity.uproject" -WaitMutex -NoHotReloadFromIDE -Log="%~dp0PackageBuildLog.txt"
if errorlevel 1 (
  echo %DATE% %TIME%,package failed>>"%STEPS%"
  exit /b 1
)
echo %DATE% %TIME%,package is built>>"%STEPS%"
call "%UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="%~dp0AshesOfEternity.uproject" -noP4 -utf8output -unattended -platform=Win64 -clientconfig=Development -nocompile -nocompileeditor -skipbuildeditor -cook -stage -pak -iostore -compressed -archive -archivedirectory="%~dp0Packaged" > "%~dp0PackageLog.txt" 2>&1
if errorlevel 1 (echo %DATE% %TIME%,package failed>>"%STEPS%") else (echo %DATE% %TIME%,package ends>>"%STEPS%")
exit /b 0

:play
set /a RUN+=1
echo Run %RUN%: %~1
echo %DATE% %TIME%,run %RUN% begins %~1>>"%STEPS%"
set "WIN=-windowed"
echo %~1 | find "-fullscreen" >nul && set "WIN="
rem -AOEPackaged in the line plays the packaged copy instead, which keeps its films in its own Saved folder.
echo %~1 | find "-AOEPackaged" >nul
if not errorlevel 1 (
  start "" /wait "%~dp0Packaged\Windows\AshesOfEternity.exe" %~1 %WIN% -ResX=1920 -ResY=1080 -abslog="%~dp0Saved\Logs\Run%RUN%.txt"
  echo %DATE% %TIME%,run %RUN% ends>>"%STEPS%"
  exit /b 0
)
start "" /wait "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0AshesOfEternity.uproject" %MAP% %~1 -game %WIN% -ResX=1920 -ResY=1080 -EnableHighDPI -abslog="%~dp0Saved\Logs\Run%RUN%.txt"
echo %DATE% %TIME%,run %RUN% ends>>"%STEPS%"
goto :eof

:unchanged
echo %DATE% %TIME%,unchanged build %1 begins>>"%STEPS%"
call "%UE%\Engine\Build\BatchFiles\Build.bat" AshesOfEternityEditor Win64 Development -Project="%~dp0AshesOfEternity.uproject" -WaitMutex -NoHotReloadFromIDE -Log="%~dp0Saved\DevelopmentBenchmarks\unchanged%1.log"
echo %DATE% %TIME%,unchanged build %1 ends>>"%STEPS%"
goto :eof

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

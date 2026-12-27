@echo off
rem What the development tools need, and whether it is here. It only looks.
echo python:
where python py 2>nul
python --version 2>&1
echo node:
where node 2>nul
node --version 2>&1
echo git:
where git 2>nul
echo powershell scripts:
powershell -NoProfile -Command "Get-ExecutionPolicy"
echo python that came with Unreal:
"%UE%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -c "import sys; print(sys.version); import tkinter; print('tkinter', tkinter.TkVersion)" 2>&1
echo processor:
wmic cpu get name,numberofcores,numberoflogicalprocessors /format:list 2>nul | find "="
wmic computersystem get totalphysicalmemory /format:list 2>nul | find "="

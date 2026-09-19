@echo off
setlocal
set "TURKU_PROJECT=%~dp0"
set "TURKU_EDITOR=%ProgramFiles%\Unity\Hub\Editor\6000.3.10f1\Editor\Unity.exe"
if exist "%TURKU_EDITOR%" goto launch
echo Unity 6000.3.10f1 was not found in its usual installation folder.
echo Install that version in Unity Hub, or paste the full path to its Unity.exe below.
set /p "TURKU_EDITOR=Unity.exe path: "
set "TURKU_EDITOR=%TURKU_EDITOR:"=%"
if exist "%TURKU_EDITOR%" goto launch
echo Could not find Unity.exe. Add this project in Unity Hub instead.
pause
exit /b 1
:launch
echo Opening the saved Turku world. Allow the first import to finish.
start "" "%TURKU_EDITOR%" -projectPath "%TURKU_PROJECT%." -openfile "%TURKU_PROJECT%Assets\Turku\Scenes\TurkuWorld.unity"
exit /b 0

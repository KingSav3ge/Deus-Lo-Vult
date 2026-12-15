@echo off
rem Deus Lo Vult: Ascendance launcher (1180 campaign)
rem Same command the Campaign Editor's "Start the game" runs, following the
rem stock M2EX launchers (Crusades.bat, Teutonic.bat...). Keep this file in the
rem Medieval II Total War folder next to M2EX.exe.
setlocal
set "GAME=%~dp0"
set "MOD=mods/Deus_Lo_Vult_Ascendance_Beta_1180"

if not exist "%GAME%M2EX.exe" (
  echo M2EX.exe not found next to this file: %GAME%
  pause & exit /b 1
)
if not exist "%GAME%%MOD%\data" (
  echo DLVA mod folder not found: %GAME%%MOD%
  pause & exit /b 1
)
tasklist /FI "IMAGENAME eq M2EX.exe" 2>nul | find /I "M2EX.exe" >nul && (
  echo M2EX is already running. Close it first.
  pause & exit /b 1
)

rem M2EX always writes system.log.txt next to the exe and overwrites it on
rem every start. Keep a copy of the previous run (last 10) in logs\DLVA.
if exist "%GAME%system.log.txt" (
  if not exist "%GAME%logs\DLVA" mkdir "%GAME%logs\DLVA"
  for /f %%T in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH-mm-ss"') do (
    copy /y "%GAME%system.log.txt" "%GAME%logs\DLVA\system.log.%%T.txt" >nul
  )
  for /f "skip=10 delims=" %%F in ('dir /b /o-d "%GAME%logs\DLVA\system.log.*.txt" 2^>nul') do del "%GAME%logs\DLVA\%%F"
)

start "" /D "%GAME%." "%GAME%M2EX.exe" --features.mod=%MOD%
endlocal

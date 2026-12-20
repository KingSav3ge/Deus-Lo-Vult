@echo off
rem Builds DLVA_Launcher.exe with the C# compiler that ships with Windows (.NET Framework 4.x, C# 5).
rem Run it from this folder. The exe and its .config land in bin\.
setlocal
cd /d "%~dp0"
set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%CSC%" ( echo The .NET Framework 4 C# compiler was not found. & pause & exit /b 1 )
set "NET=%WINDIR%\Microsoft.NET\Framework\v4.0.30319"
if not exist bin mkdir bin
set RES=
for %%F in (art\*) do call set "RES=%%RES%% /resource:art\%%~nxF,art.%%~nxF"
"%CSC%" /nologo /target:winexe /platform:anycpu /optimize+ /out:bin\DLVA_Launcher.exe /win32icon:art\dlva.ico ^
  /r:System.dll /r:System.Core.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll ^
  /r:"%NET%\System.IO.Compression.dll" /r:"%NET%\System.IO.Compression.FileSystem.dll" %RES% /resource:presets.dat,presets.zip src\*.cs
if errorlevel 1 ( pause & exit /b 1 )
copy /y app.config bin\DLVA_Launcher.exe.config >nul
echo Built bin\DLVA_Launcher.exe
endlocal

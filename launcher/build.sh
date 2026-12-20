#!/bin/sh
# Builds DLVA_Launcher.exe with Mono's C# compiler (C# 5, .NET Framework 4.5). On Windows use build_launcher.bat.
set -e
cd "$(dirname "$0")"
mkdir -p bin
RES=""
for f in art/*; do n=$(basename "$f"); RES="$RES -resource:$f,art.$n"; done
mcs -langversion:5 -sdk:4.5 -target:winexe -platform:anycpu -optimize+ -out:bin/DLVA_Launcher.exe \
  -win32icon:art/dlva.ico -r:System.dll -r:System.Core.dll -r:System.Drawing.dll -r:System.Windows.Forms.dll \
  -r:System.IO.Compression.dll -r:System.IO.Compression.FileSystem.dll $RES -resource:presets.dat,presets.zip src/*.cs
cp app.config bin/DLVA_Launcher.exe.config

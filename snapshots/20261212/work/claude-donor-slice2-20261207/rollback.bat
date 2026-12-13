@echo off
rem DLVA donor slice 2 rollback: grain back to v1 (backup), shocks removed.
set M=C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules
set W=%~dp0
copy /Y "%W%backup\dlva_grain.nut" "%M%\dlva_grain.nut" && echo dlva_grain.nut restored to v1
if exist "%M%\dlva_shocks.nut" (del "%M%\dlva_shocks.nut" && echo Removed dlva_shocks.nut)

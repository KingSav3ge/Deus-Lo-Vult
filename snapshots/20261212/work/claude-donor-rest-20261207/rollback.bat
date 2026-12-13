@echo off
rem DLVA donor mechanics part 2 rollback: trade_war back to its backup, ventures removed.
set M=C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules
set W=%~dp0
copy /Y "%W%backup\dlva_trade_war.nut" "%M%\dlva_trade_war.nut" && echo dlva_trade_war.nut restored
if exist "%M%\dlva_ventures.nut" (del "%M%\dlva_ventures.nut" && echo Removed dlva_ventures.nut)

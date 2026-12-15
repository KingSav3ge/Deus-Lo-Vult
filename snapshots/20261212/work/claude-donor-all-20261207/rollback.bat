@echo off
rem DLVA donor mechanics (all) rollback: grain back to the live v1 backup, new modules removed.
set M=C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules
set W=%~dp0
copy /Y "%W%backup\dlva_grain.nut" "%M%\dlva_grain.nut" && echo dlva_grain.nut restored
for %%F in (dlva_01_incidents dlva_crown dlva_history dlva_settlements dlva_shocks dlva_trade_war) do if exist "%M%\%%F.nut" (del "%M%\%%F.nut" && echo Removed %%F.nut)

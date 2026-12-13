@echo off
rem Grain v4 + realm sector tuning rollback: restores the two backed-up live files.
set M=C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules
set W=%~dp0
copy /Y "%W%backup\dlva_grain.nut" "%M%\dlva_grain.nut" && echo dlva_grain.nut restored
copy /Y "%W%backup\dlva_realm.nut" "%M%\dlva_realm.nut" && echo dlva_realm.nut restored

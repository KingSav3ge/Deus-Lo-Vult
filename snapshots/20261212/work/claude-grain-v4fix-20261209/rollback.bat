@echo off
rem Grain v4.1 rollback: restores the backed-up live grain (v4).
copy /Y "%~dp0backup\dlva_grain.nut" "C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules\dlva_grain.nut" && echo dlva_grain.nut restored

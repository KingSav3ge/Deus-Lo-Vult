@echo off
rem DLVA grain slice rollback: removes the one new file this slice installs.
set F=C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules\dlva_grain.nut
if exist "%F%" (del "%F%" && echo Removed dlva_grain.nut) else (echo dlva_grain.nut not installed)

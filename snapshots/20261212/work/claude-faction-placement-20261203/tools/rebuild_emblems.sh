#!/bin/sh
# 15 original emblems on LIVE logo pages (root + culture copies) + repoint in descr_sm_factions.
set -e
MD="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
B=stage-emblems/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; rm -rf stage-emblems; mkdir -p $B
python tools/place_emblems15.py "$MD" emblems15 $B | head -2
python tools/mkbase_combined.py stage-emblems | tail -1

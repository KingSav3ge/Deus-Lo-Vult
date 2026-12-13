#!/bin/sh
# BB-style logos for all factions, on LIVE: crop live logos -> restyle -> place on dlva pages -> stage.
set -e
MD="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
python tools/live_logo_sheet.py
python tools/bb_restyle.py bbstyle/out2
B=stage-bblogos/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; rm -rf stage-bblogos; mkdir -p $B
python tools/place_bb_logos.py "$MD" bbstyle/out2 $B
python tools/mkbase_combined.py stage-bblogos | tail -1

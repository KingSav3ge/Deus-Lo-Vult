#!/bin/sh
# Strat army standards for all factions + DLV UI colours, on LIVE (needs bbstyle/out3 from rebuild_herald.sh).
set -e
MD="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
B=stage-standards/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; rm -rf stage-standards; mkdir -p $B
python tools/build_standards.py "$MD" "C:/Users/ian_c/Documents/DLVA/Sources/DLV 6.0/DLV 6.0/data" bbstyle/out3 $B 2>/dev/null
mv $B/../standards-preview.png bbstyle/
python tools/mkbase_combined.py stage-standards | tail -1

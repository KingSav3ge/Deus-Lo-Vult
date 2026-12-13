#!/bin/sh
# Accurate arms for factions that shared logo art: redraw their BB_ sprites in place on LIVE pages.
set -e
MD="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
python tools/herald_charges.py herald/charges
python tools/herald_render.py herald/charges bbstyle/out2 bbstyle/out3
B=stage-herald/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; rm -rf stage-herald; mkdir -p $B
python tools/replace_logo_sprites.py "$MD" bbstyle/out3 $B
python tools/mkbase_combined.py stage-herald | tail -1

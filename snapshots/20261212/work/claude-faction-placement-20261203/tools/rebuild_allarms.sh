#!/bin/sh
# All 187 logos, DLVA painted style on BB basis + Religious War bronze rim: redraw BB_ sprites in place on LIVE pages.
set -e
MD="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
python tools/herald_charges.py herald/charges
python tools/herald_render.py herald/charges bbstyle/out2 bbstyle/out5
B=stage-allarms/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; rm -rf stage-allarms; mkdir -p $B
python tools/replace_logo_sprites.py "$MD" bbstyle/out5 $B
python tools/mkbase_combined.py stage-allarms | tail -1

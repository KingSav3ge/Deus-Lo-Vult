#!/bin/sh
# Assemble stage-combined4 (game-root layout) from stage-batch4 + logos-stage4, hash against LIVE.
set -e
R=mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; S=stage-combined4
keep=$(mktemp -d); cp $S/NOTES.md $keep/ 2>/dev/null || true
rm -rf $S; mkdir -p $S/$R/ui; cp -r stage-batch4/data/* $S/$R/; cp logos-stage4/* $S/$R/ui/
for c in african eastern_european greek mesoamerican middle_eastern nativeindian northern_european southern_european steppe; do mkdir -p $S/$R/ui/$c/interface; cp logos-stage4/stratpage_dlva_01.tga logos-stage4/sharedpage_dlva_01.tga $S/$R/ui/$c/interface/; done
cp stage-batch4/data/world/maps/campaign/imperial_campaign/descr_strat.txt $S/; cp $keep/NOTES.md $S/ 2>/dev/null || true
python tools/mkbase_combined.py stage-combined4

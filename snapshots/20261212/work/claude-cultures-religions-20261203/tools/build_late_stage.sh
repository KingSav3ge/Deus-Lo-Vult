#!/bin/sh
# One install for: virgin_soil EDB tag + dlva_missions.nut + updated dlva_orders.nut (leader spawn, give_settlement fallback).
# Rebuild right before install (EDB changes under other threads). usage: sh tools/build_late_stage.sh
set -e
S=stage-late; rm -rf $S stage-missions
python tools/build_virgin_soil.py $S
py -3.13 tools/build_missions_stage.py stage-missions
mkdir -p $S/game-script/modules
cp stage-missions/game-script/modules/dlva_missions.nut script/dlva_orders.nut $S/game-script/modules/
python tools/nut_lint.py $S/game-script/modules/dlva_missions.nut
python tools/nut_lint.py $S/game-script/modules/dlva_orders.nut
ls $S/game-script/modules

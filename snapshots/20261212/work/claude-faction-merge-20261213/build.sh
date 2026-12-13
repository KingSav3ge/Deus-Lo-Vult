#!/bin/bash
# rebuild stage-merge1 on the live files (run again right before installing)
set -e
D="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"; R=stage-merge1/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data
rm -rf stage-merge1 stage-merge1-BASE.json; python letters.py "$D" $R; python rebels.py $R | tail -1
T=../claude-faction-placement-20261203/tools; python $T/mkbase_combined.py stage-merge1; python $T/install_combined.py stage-merge1 stage-merge1-BASE.json --dry-run

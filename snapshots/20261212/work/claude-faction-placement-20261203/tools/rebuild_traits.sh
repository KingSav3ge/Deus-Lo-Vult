#!/bin/sh
# Starting traits on LIVE strat: adds one `traits` line after every character line (nothing else changes).
set -e
G="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War"; MD="$G/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"; C=world/maps/campaign/imperial_campaign
B=stage-traits/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; rm -rf stage-traits; mkdir -p $B/$C
python tools/starting_traits.py "$MD" "$MD/$C/descr_strat.txt" $B/$C/descr_strat.txt stage-traits/TRAITS-REPORT.txt | grep -E "^\{|errors|not found"
diff <(grep -v '^traits' $B/$C/descr_strat.txt) "$MD/$C/descr_strat.txt" >/dev/null && echo "diff: only traits lines added"
python tools/mkbase_combined.py stage-traits | tail -1

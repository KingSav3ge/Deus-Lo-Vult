#!/bin/bash
# Rebuild stage-globefac on the live strat: globe_factions -> fix_stacks_1750 -> strip_rebels -> greenland_creator
set -e; cd "$(dirname "$0")/.."
L="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
T=$(cygpath -m "${TMPDIR:-/tmp}")/globefac; rm -rf "$T"; mkdir -p "$T"
python tools/globe_factions.py "$L" strip_owners.tsv "$T/a/data" > globefac-log.txt
python tools/fix_stacks_1750.py "$L" "$T/b/data" "$T/a/data" >> globefac-log.txt
python tools/strip_rebels.py "$L" strip_owners.tsv "$T/b/data" >> globefac-log.txt
cp "$L/descr_sm_factions.txt" "$T/b/data/"
rm -rf stage-globefac; python tools/greenland_creator.py "$T/b/data" "$(pwd -W)/stage-globefac/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data" >> globefac-log.txt
python tools/mkbase_combined.py stage-globefac >> globefac-log.txt

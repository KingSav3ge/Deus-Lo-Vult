#!/bin/sh
# Build batch-1 new-faction families + origin markers on placement's stage-batch1 descr_strat.
# usage: build_batch1.sh <placement descr_strat> <placement descr_names> <live data dir> <workdir>
set -e
T=$(cd "$(dirname "$0")/.." && pwd)
S="$1"; N="$2"; L="$3"; W="$4"
mkdir -p "$W"
python3 "$T/transfer_characters.py" "$S" "$W/strat-1.txt" --spec "$T/batch1/transfer.json"
python3 -c "
import json,sys; sys.path.insert(0,'$T'); import new_factions_1180 as n
json.dump({'schema':'dlva-royal-families/1','as_of':'1180-04-14','display':{},'factions':n.NEW_FACTIONS},open('$W/FAMILIES-b1.json','w'),indent=1)
s=json.load(open('$T/batch1/family-spec-base.json')); d=s['dynasty']; d.update(n.DYNASTY)
json.dump({'dynasty':d},open('$W/spec-b1.json','w'),indent=1)"
rm -rf "$W/apply"
python3 "$T/apply_royal_families.py" --families "$W/FAMILIES-b1.json" --strat "$W/strat-1.txt" --descr-names "$N" \
  --names-txt "$L/text/names.txt" --names-txt "$L/text/english/names.txt" --out "$W/apply"
python3 "$T/batch1/moved_names.py" "$W/apply/descr_names.txt"
python3 "$T/family_patch.py" "$W/apply/descr_strat.txt" "$W/strat-2.txt" --spec "$W/spec-b1.json" --nicknames "$W/NAME-RESTORE-TABLE.json"
python3 "$T/make_family_names_nut.py" "$W/NAME-RESTORE-TABLE.json" "$W/dlva_family_names.nut"
python3 "$T/origin_ancillaries.py" --strat "$W/strat-2.txt" "$W/descr_strat.txt" \
  --eda "$L/export_descr_ancillaries.txt" "$W/export_descr_ancillaries.txt" --text "$L/text/export_ancillaries.txt" "$W/export_ancillaries.txt"

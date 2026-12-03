#!/bin/sh
# Build batch-2 new-faction families on placement's stage-batch2 descr_strat.
# usage: build_batch2.sh <placement descr_strat> <placement descr_names> <live data dir (names, EDA, text)> <workdir>
set -e
T=$(cd "$(dirname "$0")/.." && pwd)
S="$1"; N="$2"; L="$3"; W="$4"
mkdir -p "$W"
python3 "$T/fix_regions_tail.py" "$S" "$W/strat-0.txt" austria
python3 "$T/transfer_characters.py" "$W/strat-0.txt" "$W/strat-1.txt" --spec "$T/batch1/transfer-b2.json"
python3 -c "
import json,sys; sys.path.insert(0,'$T'); import new_factions_1180 as n1, new_factions_b2 as n2
json.dump({'schema':'dlva-royal-families/1','as_of':'1180-04-14','display':{},'factions':n2.NEW_FACTIONS_B2},open('$W/FAMILIES-b2.json','w'),indent=1)
s=json.load(open('$T/batch1/family-spec-base.json')); d=s['dynasty']; d.update(n1.DYNASTY); d.update(n2.DYNASTY_B2)
json.dump({'dynasty':d},open('$W/spec-b2.json','w'),indent=1)"
rm -rf "$W/apply"
python3 "$T/apply_royal_families.py" --families "$W/FAMILIES-b2.json" --strat "$W/strat-1.txt" --descr-names "$N" \
  --names-txt "$L/text/names.txt" --names-txt "$L/text/english/names.txt" --out "$W/apply"
python3 "$T/family_patch.py" "$W/apply/descr_strat.txt" "$W/strat-2.txt" --spec "$W/spec-b2.json" --nicknames "$W/NAME-RESTORE-TABLE.json"
python3 "$T/make_family_names_nut.py" "$W/NAME-RESTORE-TABLE.json" "$W/dlva_family_names.nut"
python3 "$T/origin_ancillaries.py" --strat "$W/strat-2.txt" "$W/descr_strat.txt" \
  --eda "$L/export_descr_ancillaries.txt" "$W/export_descr_ancillaries.txt" --text "$L/text/export_ancillaries.txt" "$W/export_ancillaries.txt"

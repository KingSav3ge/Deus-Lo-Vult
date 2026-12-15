# Roster parity: merged version (parity4), 12-07. STAGED, not installed

Ian's card at 23:29Z: "Build merged version now". It is built on parity2 + phase 3. No two records may play the same way. A faction that ends up sharing a record keeps its own unit name.

## What "true duplicate" turned out to mean

I took a true duplicate to be two records with the same stats, attributes, model, officers and mount, differing only in name, owners, art or voice. Parity3 had **93** of these, not the 11 I estimated earlier. Nearly all came from the parity builds themselves:

- **Regional records cloned from one donor with the same tweak.** Examples: Holkan Spearmen, Palisade Defenders, Cacique Spearmen and others all came out identical.
- **Signatures whose tweak landed exactly on another record.** For example, the Chimor signature played exactly like its own Chimu Mace Guard.
- **Grants of a record to a faction that already owned an identical one.** Mesoamericans were given Americas Bowmen and Spear Warriors on top of Aztec Archers and Spearmen.

Live had only 2 such pairs before parity: the england/brittany and sicily/tripoli signatures.

## Rules applied (build_parity2.py, env PARITY_MERGE=1)

1. **Regional record identical to an existing one: not created (41).** Its factions get the existing record instead, with their regional name kept through local names (156 names, LNADD.json). The model is the same, and cards come from the same donor art, so nothing looks different.
2. **Grant of a unit a faction already has an identical copy of: skipped (14).** These copies padded the count.
3. **Signature identical to anything: re-tweaked (50).** The build tries other tweaks until the signature is unique. All 126 signatures are now unique.

I left these alone on purpose:

- **Mesnaderos and Teulu** are faction-identity names (Ian: don't cut unique units). Mailed Knights is already shown as "Mesnaderos" to Aragon, Navarre, Castile and León.
- **The 2 live signature pairs.** Each one is a faction's own unit.
- **Aztec X vs Americas X live pairs.** They no longer share any owner.

None of the merged-away names appear in any live file: descr_strat, EDB rcg_ lines, rebel factions, advice, voices, upkeep json, the .nut scripts, mercenaries, EDCT/EDAN/campaign_script. Every one of them was a record or grant created inside the parity stage. So the only live reference change is the local-names patch.

## Numbers

- **Records:** live 552 → parity3 746 → **merged 705**.
- **Count per faction:** min 13, p10 15, median 25, max 47, the same as parity3.
- **Ability:** min 35.0, median 41.0, the same as parity3.
- **Factions whose count fell (duplicates removed):**

  | Faction(s) | Before | After |
  |---|---|---|
  | mexica, tarascans, tlaxcalans | 18 | 15 |
  | mixtec, zapotecs | 19 | 17 |
  | tututepec, cholula | 20 | 17 |
  | culhuacan | 19 | 16 |
  | igbo_ukwu | 18 | 14 |

  Their median ability is unchanged or slightly higher.
- **AI templates and PLAYSTYLES** were regenerated on the merged stage. build_armies.py: 195 factions, 2,042 templates (1,224 core, 585 quick, 233 naval), 0 notes, 0 problems.

## Files

- **Map:** `parity4/consolidation_map.csv` (merged_away, kept, how, factions, local_name).
- **Stage:** `parity4/stage/data`, PLAN2.json, LNADD.json, rescore/.
- **Install:** `install_chain.py --merged` (`--check` / `--rollback`). It replaces EDB, EDU, modeldb and export_units, and patches `script/modules/dlva_local_names.nut`, inserting entries only. It adds art. It re-derives on live and verifies before writing.

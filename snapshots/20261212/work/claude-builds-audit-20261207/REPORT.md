# Builds and units audit of live, 2026-12-07

Read-only audit of the live Steam mod after Codex's 12-05..12-07 roster passes and the 12-07 writing pass.
Fixes are STAGED only. Nothing in the mod was changed.

Tools: `audit.py` (writes `audit/*.csv`, `audit.json`, `HASHES.json`), `build_stage.py` (stage from live), `install.py`.

## 1. Live hashes (short SHA-256)

| file | sha |
|---|---|
| export_descr_unit.txt | 041ac552 |
| export_descr_buildings.txt | e3b1c360 at audit; d190dd07 now (Map thread port/roads fix) |
| unit_models/battle_models.modeldb | ac65f97d |
| descr_sm_factions.txt | 14e4950c |
| descr_strat.txt (imperial_campaign) | 2e6a9bb4 |
| text/english/export_units.txt | 9e394a70 |
| text/english/export_buildings.txt | 547129fd |

## 2. Ownership (196 factions, 552 EDU types)

| check | result |
|---|---|
| factions with no bodyguard unit | 0 |
| factions with no recruitable infantry in EDB | 0 (6 Americas communities have only 2: Americas Bowmen, Americas Spear Warriors) |
| EDB recruit lines naming a unit not in EDU | 0 |
| EDU ownership naming a faction that does not exist | 0 |
| descr_strat units not in EDU or not owned by their faction | 0 |
| EDB recruit lines listing a faction that does not own the unit | 139 (70 lines) — the 139 BuildingRegistry errors in system.log. FIX STAGED on d190dd07. |
| modeldb: EDU model with no modeldb entry | 0 |
| modeldb: owning faction with no texture entry (ships excluded) | 82, in 31 models (list below). FIX STAGED (section 6). |

The 139 non-owner tokens: Arab Cavalry (ife, benin, kilwa), Dismounted Arab Cavalry (same), Sipahis (cumans, volga_bulgaria),
ME Ballista/Catapult/Mangonel (ife, benin), Halberd Militia (estonians, semigallians, prussians, perm, mordvins).
The engine already ignores these, so removing them changes no gameplay. If any of these factions should get the unit, add it to EDU ownership instead.

modeldb texture gaps (owning faction has no texture entry in that model):
- EE siege crews (ballista, bombard, catapult, mangonel, trebuchet): bohemia, estonians, mordvins, moscow, perm, prussians, russia, semigallians, vladimir.
- GR siege crews (same five): alania, duklja, georgia.
- Upgrade models: Norman Knights' third model Feudal_Knights_ug1 (sicily), Peasants_ug1 (ireland, scotland), Pike_Militia_ug1–3 (norway),
  Southern_Peasants_ug1 (serbia), CE_Wagon_Fort_ug1 (lithuania).
- Rebels (slave) on Byzantine and other units: Acritae_ug1, Alamanoi_ug1, Castrophilakae (+ug1), Athanatoi (Greek Bodyguard), Latinikon (+ug1),
  byzantine_heavy_spear_ug1, Mounted_Acritae_ug1, Mourtatoi_ug1/ug2, SE_Bodyguard_ug1, Siphonatores_ug1, Varangian_Guard_ug1.
- Full list: `audit/modeldb-missing-texture.csv`.


## 3. Art (unit card + info pic per EDU type x owning faction, with the game's fallback)

Counted as present if found in the mod, the base data folder or the vanilla packs, under the faction folder (mercenaries also under `mercs`).

- Gaps: 60 files, 20 units.
  - 54: three new African factions (upemba, igbo_ukwu, ntusi) lack the dhow card and info, and 17 mercenary info pics.
  - 4: castile lacks the León signature units' card and info (DLVA_Sig_leon_Town_Militia, DLVA_Sig_leon_Knights_of_Santiago).
  - 2: Monaspa_Lancers info pic for georgia and alania.
- STAGED: 58 add-only files (ROCSS 33, DLV BB 4.36 18, DLV 6.0 3, mod same-culture 4).
- NEEDS THE ART CHAT: Monaspa_Lancers_info.tga (no source anywhere), and a real wise_man picture (see 5).

## 4. Text

- Units: every EDU dictionary has name, _descr and _descr_short in text/english/export_units.txt (Ghulams_descr is on its continuation line, which the game reads).
- Buildings: every EDB level has a name and a desc key for every culture that can build it (culture key or the generic fallback).
- Quality of the text is covered by the Codex writing handoff, not here.

## 5. system.log errors (last run, 12-07 09:40 local)

- 4 x "Target building level not allowed" (Mowachaht/Haida port, Guayabo roads): c_port and c_roads were not opened to the three
  factions that port and hinterland_roads were. The Map thread installed that fix (live EDB now d190dd07), so it is NOT in this stage.
- Missing ui/ancillaries/wise_man.tga: the Ancillaries thread points wise_man at academic_scholar.tga in EDAN, so no stand-in is staged.
  A real wise_man picture is still an art-chat item.

## 6. modeldb fix (82 entries)

For each EDU model x owning faction with no texture entry, `modeldb/modeldb_fix.py` copies the texture entry and the attachment
entry of a donor already listed in that model, and raises the section counts. Donor = same culture first, then a faction that
owns the unit, then the faction whose textures most often match the target's in other models; rebels (slave) take the owner's look.
- EE siege crews: moscow, vladimir from halych; russia from novgorod; bohemia from poland; the Baltic and Finnic peoples from lithuania.
- GR siege crews: duklja from serbia; georgia and alania from byzantine_empire.
- Feudal_Knights_ug1 sicily from papal_states; Peasants_ug1 ireland/scotland from england; Pike_Militia_ug1-3 norway from france;
  Southern_Peasants_ug1 serbia; CE_Wagon_Fort_ug1 lithuania from poland; SE_Bodyguard_ug1 slave from leon; 13 Byzantine models slave from byzantine_empire.
- Full list with donors: stage-plan.json ("modeldb").
- Checks: every copied texture file exists (mod, base data or vanilla packs): 0 missing. `modeldb/validate.py`: header unchanged,
  all 985 parseable models parse in live and stage, existing entries byte-identical, staged = live + planned entries, counts match: 0 errors.
  Re-audit of the staged file: 0 non-ship gaps left (the 120 that remain are ships' placeholder "Peasants" crew, not used in battle).

## 7. Stage and install

- Replaces `export_descr_buildings.txt` (live must be d190dd07): 70 recruit lines lose their 139 non-owner faction tokens. No other line changes.
- Replaces `unit_models/battle_models.modeldb` (live must be ac65f97d): +82 texture entries (+32 KB).
- Adds 58 unit cards / info pics.
- `install.py` refuses if the game is running, if system.log does not end with a clean shutdown, if either live hash differs,
  or if an added file already exists. It backs up both files, verifies hashes and writes INSTALL-RECEIPT.json.
- Install: `py -3.13 install.py`   Rollback: `py -3.13 install.py --rollback`
- If the EDB or modeldb changes first, rerun `py -3.13 build_stage.py` then `py -3.13 modeldb/validate.py` (it rebuilds on live).

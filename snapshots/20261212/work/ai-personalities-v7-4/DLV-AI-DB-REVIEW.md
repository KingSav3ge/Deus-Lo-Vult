# DLV campaign AI db and formations: review (read-only)

Claude, 2026-12-05. I changed and installed nothing. The working scripts are in my scratchpad. Hashes are the first 8 hex digits of sha256.

## 1. Which AI db does M2EX load?

**Only `descr_campaign_ai_db_ex.xml`.**
- M2EX.exe contains `Failed to load descr_campaign_ai_db_ex.xml` and `Failed to parse ...`.
- There are 0 hits for the plain `descr_campaign_ai_db.xml` name, in both the live exe and the clean exe.
- The live mod ships only the _ex file: 6aaa6db8, 1.74 MB.
- A plain-named DLV file dropped into data\ would be ignored. DLV's file is useful only as source material that we port into _ex.
- The exe does load `descr_formations_ai.txt` (it holds that string). The mod has none, so the game falls back to the base `data\descr_formations_ai.txt`, which is f16aa5af, identical to vanilla and M2EX.

## 2. DLV's campaign AI db against vanilla and our asc_ labels

| file | hash | header | labels | decision entries |
|---|---|---|---|---|
| vanilla 1.05, which is also M2EX's `source\descr_campaign_ai_db_ex.xml` | 6305ae0f | CA | 4 (default, papal_faction, catholic, slave_faction) | 160 |
| DLV 6.0 `data\descr_campaign_ai_db.xml` | 3957b0a0 | "Ultimate AI modification by Mesut aka GrandViZ, v1.6" | 9 (+islam, orthodox, mongols, aztecs, kill_human) | 609 |
| DLV BB 4.35/4.36 | 9daca81f | "BB3.0 based on BC 2.0's Campaign AI by GrandViZ" | 9 (+islam, orthodox, pagan, kill_human, is_human) | 1034 |
| **live DLVA _ex** | 6aaa6db8 | vanilla globals + Ascendance builder | 143 (4 vanilla + 139 asc_) | 1359 (types and vanilla labels only) |

The 6.1/6.2 patches do not touch either file.

### Global values

| global | vanilla / live | DLV 6.0 | BB 4.36 |
|---|---|---|---|
| trusted_ally_fs / target_fs | 0.5 / 0.5 | 0.6 / 0.6 | 0.4 / -0.5 |
| trusted_ally_target_human_fs | 0.0 | 0.4 | -1.0 |
| trusted_ally_gs / target_gs | -0.1 / -0.1 | 0.2 / 0.2 | -1.0 / -1.0 |
| use_cheat_overrides | live false (vanilla true) | false | true |
| invade_priority_fs / gs modifier | -400 / -200 | -400 / -200 | -300 / 0 |
| invade_priority_assistance_offset | 200 | 200 | 3000 |
| invade_priority_min / max | 50 / 1500 | 100 / 1500 | 0 / 4000 |
| merge_fort_priority_offset | none | none | 250 |

- DLV 6.0 is stricter about who counts as a trusted ally: fewer, steadier alliances, and less dragging-in.
- BB treats almost anyone as a trusted ally and gives allies a huge assistance offset (3000). This is the "allies pile in" behaviour, and it would swamp our per-type priorities.

### What DLV's decision entries do

- **DLV 6.0, GrandViZ:**
  - 125 rebel (`slave`) entries, tiered by frontline_balance.
  - One early **rebel rush**: a neighbouring rebel target, turn ≤ 40 and no enemies gives invade_immediate at priority 1500.
  - Religion splits are shallow (43 catholic, 22 islam, 12 orthodox).
  - A few hard-coded factions (papal_states, venice, turks, timurids, sicily, russia, milan) from vanilla's roster.
  - Heavy use of `continue="true"`, which stacks entries, plus `pts_alliance` and `pts_desire`.
  - Defend lists are short (12-14).
- **BB:**
  - A full religion cross-matrix: catholic, islam, orthodox and pagan, about 70 entries each.
  - `difficulty` conditions: the same entry at easy, medium, hard and very_hard, about 20 each.
  - Very long defend lists (88-89).
  - Large negative invade_priority steps (-100 to -500) used as brakes.
- **Both:**
  - `kill_human` / `is_human` labels that aim AI aggression at the player.
  - **No siege, naval or crusade logic.**
    - The campaign AI db has no fields for those. The only naval hook is `can_force_invade`, which we already set.
    - Crusade and jihad behaviour is hard-coded, or driven from campaign_script.
    - Siege behaviour lives in battle config and formations, not here.

### What our asc_ labels already have

- The vanilla vocabulary, and more condition types than either DLV file (54 against 50 and 47).
- A full religion matrix: catholic 105, islam 61, orthodox 70, pagan 68.
- 587 rebel entries, 290 papal entries, and a turn-30 rebel rush in 3 entries.
- `continue="true"` 116 times, `pts_alliance` 100-150.
- 396 `invade_none` brakes.
- Per-faction rivals: england, byzantine_empire, france, ayyubids, and others.
- Every `ai_label` used in descr_strat (111 distinct) exists in the db.

### Worth folding in (my judgement)

1. **The DLV 6.0 early rebel rush.** Apply it to every asc_type, not only 3 entries: neighbour rebel, turn ≤ 30-40, 0 enemies, invade_immediate at about 1200-1500, `continue="false"`. With 900+ settlements and many rebel-held regions, this gets the AI to take its own back yard before wandering off. **Highest value; small change.**
2. **The DLV 6.0 trusted-ally globals** (0.6 / 0.6 / 0.4 / 0.2 / 0.2) and invade_priority_min 100.
   - Steadier alliances suit v7.4, where betrayal is already handled per faction through `set_ai_personality` and invadePriority.
   - This is a 5-line global change, but it shifts every faction, so it needs a campaign test.
3. **Optional: difficulty scaling from BB.** Use a `difficulty` min/max on 1-2 aggression entries per type, so very-hard AIs press harder. The exe accepts it (BB ran on the same engine family). It is low priority.

**Do not take:**
- `kill_human` / `is_human`. Player-targeting goes against the historical-AI goal.
- BB's global block (assistance offset 3000, trusted thresholds around -1). It would flatten our 139 personalities.
- DLV's hard-coded faction entries. They use vanilla names that are mostly not DLVA factions.
- Wholesale replacement of the db. The plain file is not loaded, and either DLV db would erase all 139 asc_ labels.

## 3. descr_formations_ai.txt

| file | hash | formations |
|---|---|---|
| vanilla = M2EX = base data (what DLVA uses now) | f16aa5af | 19 |
| DLV 6.0 | f82a0f39 | the same 19, 13 edited |
| DLV BB 4.35/4.36 | 42fcfd33 | 18 (drops `ai_triple_missiles_in_front_easy`), 17 edited |

**What DLV 6.0 changes** (no formations are added or removed):
- **Field line (`ai_triple_missiles_in_front` and `_easy`):**
  - Adds `default_melee_state`: missiles `fire_at_will_and_skirmish`, the infantry line `defend`, flanks `engage_at_will`.
  - Widens the melee blocks (20 → 30-45 men).
  - Narrows the missile blocks (30 → 20).
  - Re-weights the unit-type priorities.
- **River crossings:** adds `not_general` to the assault, block and defend front blocks, so the general is not put in the first wave.
- **Wall and gate assault:** adds an extra infantry block with ladders or rams and more unit types.
- **`deployment_siege` and `ai_settlement_attack_reform`:** re-laid out, with more unit types.
- **Settlement defence (plaza, breach, street, street artillery):** adds spearmen and other unit types.

**Is it safe to restore as-is?**
- **DLV 6.0: probably yes, but test-load it first.**
  - It shipped and ran for years on the 1.05 parser, and M2EX keeps that parser.
  - Every melee state but one appears verbatim in M2EX.exe. The exception is `defend_and_fire_at_will`, used once; its parts do appear.
  - It uses 2-token unit types such as `cavalry 0.2` (no class), which the vanilla doc does not describe but the 1.05 parser evidently accepted.
  - It is a battle-AI file, separate from the campaign AI db, so it cannot touch personalities.
- **BB: not as-is.**
  - It uses `skirmisher infantry`, which is not a unit class; `skirmisher` does not appear in M2EX.exe.
  - It has doubled melee states such as `..._and_skirmish_and_skirmish`.
  - It removes the `_easy` formation.
- **Restore method:** copy f82a0f39 into `mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\descr_formations_ai.txt`. There is no live file to back up; rollback means deleting it. Then load one custom battle and one siege, and check system.log for formation parse errors.
- It touches no file another thread owns.

## Recommendation

1. Leave the campaign AI db file choice as it is (_ex only).
2. Port two things from DLV 6.0 into the asc_ builder as a v7.5 stage:
   - the early rebel rush for every asc_type;
   - optionally, the stricter trusted-ally globals plus invade_priority_min 100.
3. Restore DLV 6.0's `descr_formations_ai.txt` as a separate small stage, after one test battle and one test siege. Skip BB's formations.
4. Nothing here is needed for the 1.16 launch test. It is all battle-feel and expansion-pace tuning.

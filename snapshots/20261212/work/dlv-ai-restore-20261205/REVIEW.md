# DLV AI and battle config restore: review (stage only, not installed)

Claude, 2026-12-05. Hashes are the first 8 hex digits of sha256.

## Where the vanilla copies come from

The vanilla copies were extracted from the base `packs\data_0.pack` (`extract_vanilla.py` → `vanilla\`).

What the live mod loads today:
- **Mod `data\`:** none of the five files.
- **Base `data\`:** M2EX's own `descr_formations_ai.txt` f16aa5af and `descr_faction_standing.txt` 82874e77. The second is vanilla 3de1c006 with one trigger body commented out.
- **Packs:** for the other three, the vanilla pack copies: `descr_diplomacy.xml` 063397af, `battle_config.xml` 4ab7f371, `config_ai_battle.xml` 80c7c3d2.

## Table

| file | source staged | what DLV changes | M2EX reads it? | verdict | test needed |
|---|---|---|---|---|---|
| `descr_diplomacy.xml` | DLV 6.0, 90df8169, as-is | Alliances and ceasefires cost almost nothing (0.001 and 0.0001) but give a big standing boost (alliance ×50). Marriages, trade rights and map exchange build standing. Demands for military access or an attack are cheaper. Demeanour thresholds are much wider, so the AI is less twitchy in talks. It names no factions. | Yes. The exe has `Failed to parse descr_diplomacy.xml` and no _ex variant. Mod data comes first. | **safe** | Open 3-4 diplomacy sessions (alliance, marriage, ceasefire) and confirm offers and answers look sane. |
| `battle_config.xml` | DLV 6.0, 1295a4c5, as-is | Missile accuracy against cavalry and elephants rises (0.56/0.39 → 1.0). Skirmishers keep 2-3× more range and react faster. Missiles can overshoot range by 40%. Phalanx intercept range is 15. Ladder, siege-tower and corridor queues are 4-5× longer, so wall assaults keep flowing. Plaza capture needs a 1.5 soldier ratio. One odd value is carried as shipped: `finish-proportion-cavalry 28.0` (vanilla 0.4, BB 0.87). | Yes (`reloads the battle_config.xml`). All its tags, including the Kingdoms-era `intercept-range` and `max-missile-range-extension`, are in the exe. | **safe** | One field battle with horse archers and skirmishers, and one wall assault. If cavalry charges look wrong, set 28.0 to 0.87. |
| `config_ai_battle.xml` | DLV 6.0, 85652476, as-is | Settlement defence is rebuilt: 157 `defend-settlement` threat values, gates and breaches weighted higher, fewer men on walls. Infantry engages at 4.5× range and cavalry at 2×. Assault distance goes from 20 to 60. Outflanking is attempted at a much lower strength ratio. Artillery stalls are shorter. It adds per-class outflank priorities (`vs-cavalry` and so on), which the exe builds from `vs-` + class. The formation entries are left to engine defaults. | Yes (`reloads the config_ai_battle.xml`). Its three formation names exist in both formation files. | **safe** | The same test battle and siege, with the AI defending a city. |
| `descr_formations_ai.txt` | DLV 6.0, f82a0f39, as-is | All 19 formations are kept and 13 are edited. In the field line, missiles fire and skirmish, the infantry holds and the flanks engage at will. Melee blocks are wider. The general is kept out of crossing front blocks. Wall and gate assault get an extra ladder or ram infantry block. Siege and town defence use more unit types. | Yes (string present). Mod data comes first. | **safe** | The same battle and siege. Check system.log for formation errors. |
| `descr_faction_standing.txt` | DLV 6.0 f14bd598 **adapted** → 355c475a (`adapt_faction_standing.py`) | DLV replaces vanilla's 23 church triggers with 86 per-building faith triggers (churches, masjids, synagogues, monastic orders, Baltic temples). Each shifts standing with the Papacy and with each faith bloc. It adds crusade and jihad triggers: arriving at or taking a target, attacking crusaders, crusading against Orthodox Christians. It retunes transgressions and the papal triggers, and drops vanilla's war, alliance and normalise drift triggers. | Yes. The exe has `No max_faction_standing provided in descr_faction_standing.txt` and so on. Without a mod copy, M2EX's base 82874e77 loads now. | **adapt** (done) | Load a campaign and check system.log. Build a church and see that Papal relations move. |

## How descr_faction_standing was adapted

DLV named 15 factions that DLVA does not have (hre, byzantium, spain, moors, egypt, turks, kiev, lit, elo, hedjaz, timurids and others). The script replaces each of DLV's fixed name lists with `religion` handles. These follow every live faction automatically and never name a missing one:

| DLV list | becomes |
|---|---|
| 18 catholic crowns | `religion catholic` |
| byzantium russia kiev armenia timurids | `religion orthodox` + `religion oriental` (DLV had Armenia here) |
| moors egypt turks mongols hedjaz | `religion islam` + `shia` + `ibadi` |
| lit mongols (Baltic temple triggers) | `religion pagan` + `tengriism` |
| the 23 non-pagan crowns | catholic + orthodox + oriental + islam + shia + ibadi |
| papal_states teutons elo | `factions { papal_states teutonic_order }` (elo has no DLVA faction) |
| papal_states | unchanged |

- **New faiths:** shia and ibadi react like Sunni Islam; oriental reacts like Orthodoxy; tengriism reacts like pagans (as DLV's Mongols did).
- **No reaction:** african, spirit, sun, judaism, protestant and nestorian, as in DLV, which had no such factions. African realms could be added to the pagan bloc later.
- **Oriental copies:** the three "crusade attacks Orthodox" triggers get an `_Oriental` copy. The crusade-invasion censure also spares oriental Christians.
- **Renamed:** DLV's two duplicate trigger names now carry a `_2` suffix.
- **Known side effect:** `religion catholic` includes the Papal States, so the Papacy gets DLV's papal value plus the small catholic value (for example +0.02 +0.001).

**Checks:**
- Every faction (papal_states, teutonic_order) and faith (8 of the live 15) the file names exists in the live `descr_sm_factions.txt` (186 + slave) and `descr_religions.txt`.
- All 44 building levels exist in the live EDB.
- The settlement `Rome` exists.
- All 32 conditions and 31 events are in M2EX.exe.
- 211 triggers.

## Not staged

- **BB 4.35/4.36 versions.**
  - Formations: `skirmisher infantry` is not a unit class, and the file drops `_easy`.
  - `config_ai_battle`: it names BB units (`carroccio_standard_m`, `great_cross`) and `time-to-shield_wall`, none of which are in the exe.
  - Diplomacy and standing: BB's diplomacy values are more extreme, and its standing has the same name problem.
- **Compatibility notes:**
  - The live EDU has no `spearmen cavalry`. DLV 6.0's formations already dropped it.
  - `handler` blocks simply stay empty.
  - Two-token `cavalry 0.2` unit types ran in DLV on the same 1.05 parser.

## Install (only after Ian approves, with the game closed)

```powershell
py -3.13 -I -B C:\Users\ian_c\Documents\DLVA\work\dlv-ai-restore-20261205\install.py --check
```
```powershell
py -3.13 -I -B C:\Users\ian_c\Documents\DLVA\work\dlv-ai-restore-20261205\install.py --install
```
- `--only descr_formations_ai.txt,config_ai_battle.xml` installs a subset.
- The install prints its rollback command: `install.py --rollback <run folder>`.
  - It deletes the added files and restores any original.
  - It refuses if a file has changed since the install.
- I tested install and rollback on a fake game folder.

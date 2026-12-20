# DLVA campaign simulation baselines on TWEX 0.8.1 (20 December 2026)

> **Use the TWEX 0.8.2 set in `twex-0.8.2/` first.** This folder is the first set, made with the
> DLVA-side TWEX 0.8.1, whose campaign AI reading is `cai_scale` in 0.8.2 (`--without cai --with
> cai_scale` reproduces it). The 0.8.2 rerun led to a retuned Holy wars preset: `holy_war` here is the
> retuned one, rerun on 0.8.1 too, and `holy_war_v1` is the first version.

Rough medians from TWEX's campaign simulator, so a test in the game can be compared against what
the simulator expects, and so the gaps can teach the TWEX Agent and the simulator where they differ
from play.

## How these were made
- **Tool:** TWEX 0.8.1 (`twex sim run MOD --turns T --seed N`), with every part on. New in 0.8.1: the
  simulator reads each faction's campaign AI label, so the presets now change what it does.
- **Mod:** DLVA `snapshots/20261215` (live-mod + live-script) with the TWEX pass fixes, one copy per
  preset with that preset's `descr_campaign_ai_db_ex.xml`.
- **Runs:** seeds 1 to 6 for every preset, 60 turns (summer 1180 to winter 1209). The base preset also
  has a 20-turn checkpoint (`own_t20`, to winter 1189). 72 runs in all, with both holy war versions.
- **Presets:** `orig` (the 15 December files, no fixes), `own_prebalance` (fixes, old unit prices),
  `own` (fixes and new prices: what the pass installs), then the launcher presets `relaxed`,
  `hardened`, `warring`, `peaceful`, `holy_war`, `safe_realm`.

## Files
| File | What it is |
|---|---|
| `medians_<preset>.csv` | One row per faction: median of the 6 runs for regions, units, money, income, upkeep, wars, conquests, revolts, alliances and more; `alive_share` is the share of runs it survived |
| `medians.json` | The same for every preset in one file, with the world totals and each preset's run settings and the simulator's stated assumptions |
| `ingame_comparison.csv` | A sheet to fill from the game: the sim's numbers for every faction at turns 20 and 60 on the base preset, and blank columns for what you see |
| `reprice_effect.csv` | Factions that own repriced units: medians before and after the repricing |
| `runs/<preset>/s<seed>_t<turns>.json` | One record per run (kept in the project files, not in this repository) |

## The world after 60 turns (medians of 6 runs)
| Preset | Wars | Peace | Alliances | Conquests | Revolts | Eliminated | Alive | Leader |
|---|---|---|---|---|---|---|---|---|
| orig (no fixes) | 92.5 | 49 | 74.5 | 1058 | 231.5 | 51 | 111.5 | Almohads |
| own_prebalance | 92.5 | 49 | 74.5 | 1058 | 231.5 | 51 | 111.5 | Almohads |
| **own (installed)** | 89 | 47.5 | 76.5 | 1183.5 | 221.5 | 43.5 | 117 | Holy Roman Empire |
| relaxed | 95.5 | 54.5 | 76 | 1132.5 | 220.5 | 43.5 | 119.5 | Almohads |
| hardened | same as own (only changes how realms treat a human) |||||||
| warring | 119 | 63 | 67.5 | 1481.5 | 258 | 55 | 108.5 | Almohads |
| peaceful | 69.5 | 37.5 | 81 | 831.5 | 205.5 | 37.5 | 123 | Byzantine Empire |
| holy_war (retuned) | 98.5 | 54.5 | 68.5 | 1234.5 | 246 | 43.5 | 117.5 | Almohads |
| holy_war_v1 | 89 | 44.5 | 72.5 | 1249.5 | 231.5 | 45 | 117 | Almohads |
| safe_realm | same as own (only changes how realms treat a human) |||||||
| own at turn 20 | 36.5 | 13.5 | 0 | 474.5 | 91.5 | 16.5 | 143.5 | Byzantine Empire |

What to read from it:
- **The fixes alone change nothing in the simulator** (`orig` and `own_prebalance` match run for run).
  That's the expected result: the removed campaign AI entries could never be reached.
- **The unit repricing is what moves the world.** The 35 Americas factions with four or more repriced
  units field about a third more units (median 48 to 64) and sit on less unspent money (median 1,491
  to 935). Their survival is unchanged on average (alive share 0.80 both ways: 9 rose, 6 fell, the rest
  held). Across the whole map, fewer factions die (51 to 43.5) and more ground changes hands.
- **The presets move the world in the direction they say:** `warring` gives about a third more wars and a
  quarter more conquests than `own`, `peaceful` about a quarter fewer of both, `relaxed` a little more peace-making. This reading barely shows
  faith targeting, so the holy war presets are judged on the 0.8.2 set.

## Known limits on DLVA (read before comparing with the game)
- **Money hoarding.** Many factions end with large unspent treasuries (Byzantium over 100,000). The
  simulator's spending rule is simpler than the game's AI; expect the game to show much less money and
  more buildings.
- **Excommunication** happens more often than in play, and Catholic powers are excommunicated for wars
  the game's Pope would more often let pass.
- **Early revolts.** Public order is modelled roughly; the first 20 turns lose more settlements to
  revolt than a real start usually does.
- **The map is a stand-in.** The live map files aren't in the repository, so the simulator used the
  older root `map_regions.tga`: 102 regions have no settlement and are left out, and neighbours follow
  that older map.
- **Scripts.** The 93 Squirrel files don't run. Only the safe part of the campaign script runs (201
  opening lines); 80 blocks that need a player are skipped. Labels a script switches later (the dated
  `asc_*` phases) are not followed.
- **No human player.** So `hardened` and `safe_realm` simulate like `own`.
- **No tactical battles.** Battles are resolved from army strength, so the battle AI presets, the
  formation fix and the script options presets are not simulated.
- **Six seeds** give rough medians. One faction's number can swing a lot between seeds; compare
  directions and sizes, not exact values.

## Using the in-game sheet
Play the base preset (`own`) as any faction, note your campaign and battle difficulty, and at turn 20
and turn 60 fill in the `game_` columns for the factions you can see (diplomacy screen and faction
rankings). Where the game and the simulator disagree by a lot, that row is what to bring back to
improve the simulator and the TWEX Agent.

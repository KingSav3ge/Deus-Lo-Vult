# Script module status, 22 December 2026

## Builds

- Installed: `M2EX.exe` `bbb82ec2`, engine commit `bd8ece75a`.
- Newest here: M2EX branch `2022` plus our patches, `dc34773d`. Not installed. No DLVA script has run on it.

The scripts were checked against the script listing and binding source of both. The listing (`api.d.nut`) dates from 17 December, older than both builds.

## Installed modules

All 71 passed the same checks: they compile with Quirrel 4.41.0, brackets balance, and every engine table, member and event name was looked up. The names not found are covered under Faults or sit behind a fallback.

All 71 loaded in the DLVA run of 22 December, 00:10 to 00:27, about 13 turns on the installed build, with no failed module. "Lines" counts what a module wrote to the log in that run. One or two is usually only its "loaded" line, so it shows that the module started, **not** that its feature worked.

| Module | sha256 | 22 Dec run | Lines |
|---|---|---|---|
| `avoid_growth` | `aa5fae3b` | loaded | 4 |
| `dlva_00_ui_compat` | `c21070d9` | loaded | no log tag |
| `dlva_01_incidents` | `b2506fb4` | loaded | 1405 |
| `dlva_02_options` | `0882995a` | loaded | 3 |
| `dlva_access` | `11ed90f3` | loaded | 3 |
| `dlva_ai2` | `1f60095b` | loaded | 434 |
| `dlva_ai_armies` | `be7f058d` | loaded | 2293 |
| `dlva_ai_horde` | `cf50da46` | loaded | 2 |
| `dlva_ai_navy` | `a0b1c24d` | loaded | 5 |
| `dlva_ai_rebelpush` | `4f277ef7` | loaded | 71 |
| `dlva_ai_warwatch` | `eda25db1` | loaded | 31 |
| `dlva_ai_watch` | `76abca0f` | loaded | 23 |
| `dlva_ambitions` | `9c304c62` | loaded | 2 |
| `dlva_annals` | `b3f3360e` | loaded | 1 |
| `dlva_annex` | `5bd56bf7` | loaded | 1 |
| `dlva_asen` | `ece9d2a9` | loaded | 1 |
| `dlva_baptism` | `fd6a59b5` | loaded | 2 |
| `dlva_breakaways` | `327c717d` | loaded | 0 |
| `dlva_building_reserve_pilot` | `45e448b9` | loaded | no log tag |
| `dlva_clients` | `d3a26fa1` | loaded | 1 |
| `dlva_climes` | `23d9d40c` | loaded | 1 |
| `dlva_community_homelands` | `4ea5c68d` | loaded | no log tag |
| `dlva_court` | `558c308a` | loaded | 1 |
| `dlva_crown` | `09b9680d` | loaded | 2 |
| `dlva_culture_depth` | `7f67ed41` | loaded | 1 |
| `dlva_cultures` | `5176c348` | loaded | 22 |
| `dlva_faith_ways` | `94779c62` | loaded | 35 |
| `dlva_faiths` | `4f20708b` | loaded | 33 |
| `dlva_family_names` | `bdbbe63d` | loaded | 10 |
| `dlva_favour` | `d62993cd` | loaded | 1 |
| `dlva_formables` | `36d3266a` | loaded | 1 |
| `dlva_goods` | `a7415f99` | loaded | 1 |
| `dlva_grain` | `08273e55` | loaded | 99 |
| `dlva_history` | `65dd723c` | loaded | 2 |
| `dlva_host` | `91f4cb3e` | loaded | 14 |
| `dlva_houses` | `26c5c57d` | loaded | 88 |
| `dlva_ledger` | `61cc1bab` | loaded | 1 |
| `dlva_lives` | `b34c0ac5` | loaded | 1 |
| `dlva_local_names` | `ffd28858` | loaded | no log tag |
| `dlva_minimap` | `9070de5e` | loaded | 3 |
| `dlva_missions` | `e12d19b9` | loaded | 2 |
| `dlva_offices` | `89f9457b` | loaded | 1 |
| `dlva_orders` | `19aa322a` | loaded | 1 |
| `dlva_people` | `e59239ed` | loaded | 2 |
| `dlva_pretenders` | `207d827f` | loaded | 0 |
| `dlva_prologue` | `443a63fa` | loaded | 2 |
| `dlva_province` | `dc1c0ce6` | loaded | 14 |
| `dlva_provinces` | `386e5117` | loaded | 1 |
| `dlva_purse` | `f1e5349f` | loaded | 12 |
| `dlva_realm` | `90724d5f` | loaded | 16 |
| `dlva_revival` | `f213653f` | loaded | 1 |
| `dlva_settlements` | `db3a0d62` | loaded | 2 |
| `dlva_shocks` | `dc4e55d8` | loaded | 1 |
| `dlva_solvency` | `d463c974` | loaded | 88 |
| `dlva_stories` | `2484d57c` | loaded | 4 |
| `dlva_succession` | `07f6ada3` | loaded | 7 |
| `dlva_switch` | `a302eed5` | loaded | 2 |
| `dlva_tech` | `95a0471f` | loaded | 11 |
| `dlva_tidings` | `9b8d8fc7` | loaded | 1 |
| `dlva_titles` | `2f35bf27` | loaded | 3 |
| `dlva_titles_shown` | `a14cba80` | loaded | no log tag |
| `dlva_trade_war` | `f4991dad` | loaded | 2 |
| `dlva_unions` | `7fd2e9bb` | loaded | 1 |
| `dlva_upgrades` | `b6badab7` | loaded | 9 |
| `dlva_ventures` | `29a81592` | loaded | 2 |
| `dlva_victories` | `47bf2803` | loaded | 2 |
| `dlva_waymarks` | `9c0c64cb` | loaded | 16 |
| `dlva_wonders` | `9544c591` | loaded | 2 |
| `raze_settlement` | `4cc0c8f1` | loaded | 2 |
| `recruit_order` | `21a87e1f` | loaded | 15 |
| `zz_ui_framework` | `d596898d` | loaded | 133 |

`dlva_ai_armies` and `dlva_ai_navy` ran in dry mode: they logged orders and gave none.

`dlva/battle_stats.nut` (`66192c60`) and `ui/dlva/scrolls.nut` were installed at 00:27, after that run, so these versions have not run in the game. The battle report's mock test passes.

## Staged modules

| Module | sha256 | Checks | In the game |
|---|---|---|---|
| [event-chains-v1](../integration/event-chains-v1/README.md): `dlva_chains` | `0114a935` | pass | never |
| `dlva_chains_1180` | `774dfc1e` | pass | never |
| `dlva_estates` | `dd4bf9da` | pass | never |
| `dlva_ranks` | `86b63bc4` | pass | never |
| `dlva_vassal_duties` | `2989e2e5` | pass after two fixes (was `2161f658`) | never |
| `dlva_02_options` | `f3be933b` | pass | never in this version |
| [holy-cities-v1](../integration/holy-cities-v1/README.md): `dlva_holy_cities` | `8b73c260` | pass | never |
| [regional-cultures-v1](../integration/regional-cultures-v1/README.md): `dlva_culture_depth` with DLVA's own data | `62056476` | pass | never |
| [layered-peoples-v1](../integration/layered-peoples-v1/README.md), built on that | `b50dbd8e` | pass | never |
| [vassal-and-formables-fix-v1](../integration/vassal-and-formables-fix-v1/README.md): `dlva_annex`, `dlva_ambitions`, `dlva_clients`, `dlva_formables`, `dlva_community_homelands` | `239c6fc6`, `73d9f84f`, `71cd3418`, `952d209e`, `ba2b26ec` | pass | never |

Checks: compile, brackets, free variables, engine names, a mock campaign of up to 300 turns, and TWEX's script check on a copy.

The mock tests ran with invented factions around a real event engine. They cannot show engine timing, drawing or speed.

## Faults in installed scripts (fixed in staged versions only)

- `dlva_clients`, `dlva_annex` and one goal in `dlva_ambitions` read `Faction.protectorId`, which does not exist. No vassal can be annexed and that goal cannot be met. `dlva_clients` does nothing, and has nothing to do: the engine frees the vassals of a dead realm itself.
- `dlva_formables` keeps `dlva_form_name` and `dlva_form_force` private to its file, so `dlva_breakaways` and `dlva_unions` cannot call them: a union never forms its nation.
- `dlva_culture_depth` keeps `dlva_peoples_probe` and `dlva_peoples_toggle` private in the same way, so the console cannot reach them. Fixed in the staged version.
- `dlva_community_homelands` calls `::println`, which does not exist: M2EX gives `println` to each file, not to the root table.
- The crash of 17 December is an engine fault that no script can prevent. See [the fix's notes](../integration/vassal-and-formables-fix-v1/README.md).

## Not a fault

`dlva_culture_depth` lists peoples such as `turkmen` and `kipchak` under region keys like `DLVA8_EA_Angola_Zambia_05_Region`. That is right: these keys are reused placeholders for land in the east. That one is shown in the game as Saryesik, with Qayaliq as its town.

## Not checked

- Whether each installed feature does what it should in play.
- Any script on the newest build.
- The mod's data files, which are not part of this change.

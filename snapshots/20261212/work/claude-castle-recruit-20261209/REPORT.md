# Castle recruitment for the historical castles: STAGED 12-09 (not installed)

**Base.** Live EDB 61b29261 (which already includes the early-recruit fix and the EBII units) and the castles stage strat 8eaefa27 (`work/claude-castles-20261209`).

**Stage.** `stage/export_descr_buildings.txt` (e5d26e0d) adds 58 faction-gated pool lines for 43 owners. Each pool sits at a castle's starting level, behind a `; DLVA castle-recruit 12-09` comment line. All rcg_ lines (5,118) are kept. Details are in `ADDED.csv`, and every castle is listed in `PER-CASTLE.csv`.

## What the 56 castles recruit by turn 6 (live EDB vs stage)
| | Before | After |
|---|---|---|
| Castles recruiting no land unit | 4 (Tartus, Polotsk's Region_269, Riga, Manzikert) | 0 |
| Castles with under 3 land types | 32 | 5 |
| Mean land types per castle | 2.3 | 3.5 |

**The common gap.** Most castles' castle barracks (mustering hall) gave only peasants. Each such owner now gets its first proper foot unit at the mustering hall, brought down from garrison quarters (or the drill square where garrison quarters has none) as a slow pool (1, 0.25, 2). Examples: Sergeant Spearmen for French and German owners, Armored Sergeants for England and Wales, Muslim Swordsmen for the Muslim owners, Viking Raiders for the Norse, Woodsmen for the Rus, Highlanders for Scotland, Scoutatoi for Byzantium.

**Nothing at all.** In these cases the owner had a pool at that level that its religion or resource gate blocked, so I copied it for the owner only:
- Tripoli, Polotsk, Volhynia, Ahlatshahs, Lithuania, Poland, Georgia, Serbia: peasants or levies.
- Lithuanian Cavalry, Polish Shooters, Aznaurs, Kazaks, Mounted Acritae, Mounted Sergeants: stables.

**Rules followed.** Knights are never pulled down from barons' stables, and no missiles tree exists at the start (a cheap build is needed for it).

**Still under 3 land types.**
- Karak (Jerusalem): Sergeant Spearmen and Mounted Sergeants.
- Four village castles with no stables: Costobocum (Halych), Riga (Volhynia), Scythian Camp (Chernihiv), Manzikert (Ahlatshahs). Each has peasants plus one proper foot unit.

## Early-recruit check and templates (castle strat + this EDB)
**Templates.** `templates-castles/templates/army_templates.json` (c0320e5d).
- It keeps all 2,042 templates, each with `settlement_type`.
- It has 207 start cores and 207 start quicks, up from 166, because 41 castle owners now also get castle-typed start armies.
- 165 of 165 factions with land have a fully recruitable early core and quick. Serbia's city still has nothing by turn 6; its armies sit at Ras.

**Turn-6 unit-slot share of existing early templates** (starting buildings plus one cheap build):

| Templates | Before | After | At 0% | Fully recruitable |
|---|---|---|---|---|
| Castle owners, castle-typed (166) | 27% | 56% | 22 → 0 | 0 → 2 |
| Castle owners, all early (258) | 31% | 56% | 28 → 1 | 0 → 5 |
| Others (875) | 38% | 38% (unchanged) | | |
| All | 36% | 42% (median 26% → 37%) | 303 → 276 | |

**`build_armies.py` validation.** Run on the live EDU with `--mod-data validate-data` (castle strat plus this EDB): 0 problems, 0 notes, 195 factions, 1,431 core / 792 quick / 233 naval templates, 576 units required. Settlement types: castle 1,134, city 794, either 528. Nut: 3e1b9d8a, in `validate/`.

Builder role share, best early core per faction (starting buildings only):

| | Before | After |
|---|---|---|
| Fully recruitable | 120 of 165 | 142 of 165 |
| Mean share | 0.91 | 0.95 |

## Install (after Ian's typed approval, game closed)
1. Castles stage: `py -3.13 install_stage.py stage/data stage/BASE.json`, from `work/claude-castles-20261209`.
2. This stage: `py -3.13 -B install.py`. It re-derives on the live EDB and reads castles from the live strat once that has them. Commands: `--check` / install / `--rollback`.

The order doesn't matter: the pools are faction-gated and do nothing until the castles exist. The templates belong to the AI thread, which rebuilds the AI armies nut from `templates-castles/templates/army_templates.json`.

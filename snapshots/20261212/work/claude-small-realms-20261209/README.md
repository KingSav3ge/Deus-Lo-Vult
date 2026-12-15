# Small-realm purse (12-09 7-turn test). STAGED

Symptom: Ireland (one town) earned about 1,550 a turn against 2,000 upkeep and was broke from turn 4. Cilicia (one town) ran about 200 short.

Cause:
- Ireland paid no tribute to England in this test; only Scotland (<7>) did.
- The gap is the -25% income cut meeting a one-town realm's fixed household, its leader and heir with their bodyguards.
- descr_strat sets no `denari_kings_purse` for any faction, so small realms have no royal income to fall back on.

Fix: a new `script/modules/dlva_purse.nut` that sets `Faction.kingsPurse` to the realm's own purse plus a stipend, re-applied every quarter and on load.

| Settlements | Stipend per turn |
|---|---|
| 1 | +600 |
| 2 | +400 |
| 3 | +200 |
| 4 or more | none |

The stipend fades out as a realm grows. Rebels are excluded. It doesn't touch descr_strat, which Factions owns, or settlement_mechanics.

Checkers are clean. Install with the game closed: `py -3.13 tools/install_purse.py [--dry]`. In game: `sq ::dlva_purse_probe()` and `[PURSE]` lines in the log.

`immortality` (62 log lines): this is not a DLVA reference. The engine itself (character.cpp, at births and marriages) looks up a trait of that name, and neither DLVA's EDCT nor the base game defines it. The log line is info-level and harmless. Defining an empty trait `immortality` in EDCT would silence it, but EDCT belongs to the careers/traits work.

# Roster parity 2: Americas, Africa, Baltic/Finnic, Cumans, colonies (STAGED 12-07, not installed)

Ian's rule: every faction can succeed; rosters are equal in count and ability (not every faction beats every faction).
This pass adds units only. Nothing was trimmed.

## What the stage adds

| Change | Count |
|---|---|
| Existing units granted to more factions (EDU ownership plus a culture-mate recruit line) | 295 grants, 54 ownership lines |
| New regional units (`DLVA_Reg_*`, cloned from a donor with a small stat tweak) | 68 |
| New signature units, one per faction (`DLVA <faction> <base>`) | 57 |
| Units placed on a recruit line (owned but never recruitable) | 4 (Native Archers, Native Levy Archers, Aztec Peasants, Innu Levy Archers) |
| Colonies given their parent's mid/late roster (capped at 18) | usa, north_america_colony, haiti, Spanish colonies, brazil |
| modeldb texture entries | +328 (0 problems) |
| Unit cards and info pictures | +1,160 (2 missing: Monaspa info pictures) |

The design is in `design.py` and the build log in `PLAN2.json`. The stage was built on the staged chain: builds-audit EDB+modeldb, then the recruit additions, then parity2.

## Before and after (land units an AI or player can recruit without a merc or locked gate)

| Measure | Live now | parity2 stage |
|---|---|---|
| Unit count min / median / max | 2 / 24 / 47 | 12 / 24 / 47 |
| Count p10 / p90 | — | 15 / 39 |
| Ability (mean of best unit per role) min / median / max | 19.5 / 38.7 / 49.8 | 28.9 / 40.9 / 49.8 |
| Factions below 80% of the median count (19.2) | 89 | 78 |
| Factions above 120% of the median count | 61 | 61 |
| Factions with ability below 85% of the median | 14 | 5 |
| Factions with no late-tier unit | 14 | 3 |
| Factions with fewer than 6 of the 9 roles | 70 | 53 |

Samples: haida 2→16, upemba 2→13, ife 8→16, chimor 6→15, apachean 9→15, mexica 11→18, estonians 11→25, cumans 12→15, usa 5→18.

## Still outside the band

- **Count, below 19.2 (78):** nativeindian 25, mesoamerican 20, african 13, southern_european 9, east_african 5, northern_european 3, steppe 2, north_african 1.
  Americas rosters are infantry-only (spear, melee, missile, general), so a strict count band would need padding with near-duplicates. They now reach 13-18 types with a regional set and a signature unit each.
- **Ability, below 85% of the median (5):** cumans 31.4, makuria 28.9, daju 28.9, zagwe 33.7, kilwa 34.3.
- **Above 120% (61):** the big Catholic, Byzantine and Islamic rosters (up to 47 types). No trims, per the brief.

## Proposed phase 3 (needs a decision)

1. African, east African and Middle Eastern factions at 14-16 types (makuria, zagwe, kilwa, daju, and others) get a regional set and a signature unit each. These were outside this brief.
2. 69 factions share an identical AI roster with at least one other faction (19 groups, e.g. 13 Persian/Iranian dynasties, 8 Rus principalities, 7 Spanish colonies). PLAYSTYLES splits them by doctrine only. One signature unit each would make them really distinct.
3. Southern European small states (9) below the band: give them the Italian/Iberian militia set.

## Risk to know before installing

- **EDU record count.** Live has 552 unit types. The stage adds 125, making 677. Records past index 510 parse, but whether they are usable in battle and recruitment is the open M2EX question (M2EX-CAPABILITIES T1, untested). Live already has 42 past 510. Recommend a T1 test first: start a campaign and recruit one of the new units (e.g. a `DLVA_Reg_` unit in a native settlement), then fight a battle with it.
- New cards are copies of the donor's card (a placeholder). New art can be done later.
- Old saves: adding EDU records breaks old saves, as with earlier unit additions.

## Install

`py -3.13 ..\install_chain.py` installs builds audit + recruit additions + parity2 in one step (game closed, after Ian's approval).
`--check` rebuilds and verifies without writing; `--rollback` restores. If another thread changed the EDB, EDU, modeldb or export_units first, the installer re-derives every edit on the live files and verifies them (see install_chain.py). It refuses if anything would be lost.
The separate builds-audit and recruit-additions installers still work alone but are superseded by the chain.

# Roster parity audit, 2026-12-07

Ian's rule: every faction can be successful. Rosters should be equal in count and ability overall. Different strengths are fine; a weaker roster is not.

Live files: EDU 041ac552, EDB d190dd07, descr_sm_factions 14e4950c. Read-only audit by `parity.py`. Safe fixes staged, nothing installed.

## How it was measured

- **Recruitable** = a unit the faction owns in EDU and that some EDB recruit_pool line allows it. Lines gated only by the presence
  counters (governor, banneret, knight, commander, grandcross), religion, a resource or "player only" count as open.
  Lines gated by other event counters, "AI only" or `_never` count as gated. Mercenaries and ships are left out.
  Generals come from ownership (bodyguards are granted, not recruited).
- **Roles** (9 land roles): general, spear/pike, melee infantry, missile infantry, gunpowder, light cavalry, shock cavalry, missile cavalry, siege.
- **Tier**: position of the recruiting level in its building chain (first third early, middle mid, last third late; gunpowder lines are late).
- **Ability** per unit: melee (attack + half charge) + 0.8 x (armour + defence + shield) + 0.6 x missile (attack x range x ammo)
  + 0.4 x morale, scaled by hit points. Faction ability = mean of the best unit in each combat role it has. Value = ability x men per upkeep.
- Files: `faction_scores.csv` (one row per faction), `faction_roles.csv` (faction x role: count, best, median, units), `units.csv` (every unit's role and scores).

## Results (195 playable factions)

| | min | 10% | median | 90% | max |
|---|---|---|---|---|---|
| open land units | 2 | 5 | 24 | 39 | 47 |
| ability (best-per-role mean) | 19.5 | 33.6 | 38.7 | 46.2 | 49.8 |

Roles filled: 9 roles 36 factions, 8 roles 64, 7 roles 23, 6 roles 2, 5 roles 6, 4 roles 43, 3 roles 21.

The rosters do not meet the rule yet. Old-world kingdoms sit at 25–47 units with 7–9 roles. Four groups fall far below:

| group | factions | units | roles | ability | gap |
|---|---|---|---|---|---|
| African communities (upemba, igbo_ukwu, ntusi) | 3 | 2 | 3 | 19.5 | weakest in the game: ME Spear Militia + ME Archer Militia only, no late tier |
| Pacific/Americas communities (mowachaht_yuquot, haida, musqueam, aztalan, guayabo, upper_xingu) | 6 | 2 | 3 | 31.6 | Americas Bowmen + Spear Warriors only, no late tier |
| Andean, Caribbean and Mesoamerican chiefdoms (chimor, wanka, cajamarca, taino, miskito, mayapan, cihuatan ...) | 13 | 6–7 | 4 | 33.6 | one generic roster, no siege |
| North American peoples (apachean, utes, cahokia, caddo, pawnee, pueblo, iroquoian, mikmaq ...) | 20 | 9 | 4 | 34.9 | one generic roster, no siege |
| Ife, Benin | 2 | 8 | 4 | 25.3 | no cavalry of any kind, ME Peasants as only melee |
| Baltic/Finnic (estonians, semigallians, prussians, perm, mordvins) | 5 | 11 | 5 | ~40 | no siege, no late tier; own 9–11 EE units they cannot recruit |
| Post-1180 colonies/republics (usa, mexico, brazil, peru ... 12) | 12 | 5 | 4 | 38.4 | dormant spawn slots; tiny late-only rosters |

Other notes:
- The 9 community factions match each other within their group, but they are the bottom of the game, not equal to their neighbours.
- New African factions: Ife and Benin match each other but are far below Kanem, Ghana and Mali (14–16 units, 7–8 roles).
- Steppe: Cumans 12 units, ability 27.5 (no light cavalry counted, no gunpowder); Volga Bulgaria 14. Both below the median.
- Top of the range: Rum, Karaman, Saltuqids, Mengujekids (ability 49.8); the Rus principalities (48.0); France 47 units, HRE and Venice 45.
  These are strong but not out of line with each other; trim only if testing shows them rolling over neighbours.
- No late tier: 14 factions (the 5 Baltic/Finnic peoples and the 9 communities).
- The no-horse rule correctly leaves Americas factions without cavalry. Their compensation is too thin: 1 spear unit and at most 4 missile units,
  against 6–12 melee and 6 missile units for a European kingdom.
- 275 units are owned by a faction in EDU but have no recruit line for it (examples: 9–11 EE units for each Baltic people, Native Archers
  for the Maya, Aztec Peasants for the Nahua states, Arabc Gunners for the Arabian emirates).

## Parity target

- Count: every faction within median ±20% (19–29 open land units), counting early, mid and late.
- Roles: every role its culture allows (Americas: no cavalry; instead at least 2 spear, 4 melee, 3 missile and 1 elite "shock" infantry).
- Ability: within 15% of the median (33–45), with at least one late-tier unit.

## Staged now (safe: no EDU change, no new units)

`build_stage.py` adds recruit access to units a faction already owns but cannot recruit. Only factions below the band (under 19.2 units) qualify.
It copies the faction into the existing recruit lines that a culture-mate uses, so it gets the same building, level and gates.
- 12 factions gain 28 unit lines (134 recruit lines touched): estonians, semigallians, prussians +5 each; perm, mordvins +3;
  hejaz, nabhani, hadramawt, hamdanids, volga_bulgaria, ife, benin +1.
- Skipped: 25 siege-crew additions for the Baltic/Finnic peoples (they wait for the modeldb fix in the builds-audit stage), and 26 owned
  units with no recruit line anywhere in the mod (Native Archers, Native Levy Archers, Aztec Peasants, Arabc Gunners, Innu Levy Archers,
  Dismounted Lithuanian Cavalry). These need a placement decision.
- `install.py` re-applies the change to the live EDB at install time. It accepts d190dd07 or the builds-audit EDB, checks the result hash,
  refuses if the game is open or the log has no clean shutdown, backs up the EDB, and `--rollback` restores it.
  Install order: builds-audit first, then this. (If this goes first, builds-audit must be rebuilt.)

This lifts the Baltic peoples to 14–16 units. It does not fix the four bottom groups: they need units they do not own yet.

## Proposed next steps (need Ian's OK; not staged)

1. **Americas and the 9 communities (phase 2, recommended first).** Give each Americas faction ownership of the Americas units it lacks.
   Those units already exist: Club Warriors, Veteran Warriors, Village Levy, Dart Throwers, War Chief Guard, Sinew-Backed Archers,
   Woodland Stalkers, Heavy Atlatl Warriors, Bronze Axe Nobles. Add recruit lines in their native buildings, with tiers early→late.
   This is an EDU ownership edit plus modeldb texture entries and unit cards for each new owner. The builds-audit tooling can generate all three.
   Target: 6 communities from 2 to ~19 units; chiefdoms and North American peoples from 6–9 to ~19.
2. **African communities, Ife, Benin.** Give them West African units of their own sphere (Sudanese Javelinmen, Nubian Spearmen and Archers,
   Desert Archers, and Arab Cavalry where historically right) instead of generic ME militia. Add 2–3 signature units cloned from DLV donors
   (for example a forest-zone shield infantry, Benin brass-armoured guard, Ife court guard) with tuned stats.
3. **Steppe and Baltic.** Cumans: steppe light horse and late heavy lancers. Baltic peoples: one late unit each (for example Prussian/Sambian
   nobles from the Lithuanian line) once the siege crews have textures.
4. **Placement for units with no recruit line.** Native Archers and Native Levy Archers for the Maya, Aztec Peasants for the Nahua states,
   Arabc Gunners (late, gunpowder) for the Arabian emirates.
5. **Colonies and republics.** These are dormant spawn slots. Give each one its parent culture's late roster (around 15–20 units) before any of them can appear.
6. **Over-strong check.** No trims now. After phase 2, compare the top 10% (Rum group, Rus principalities, France) in auto-resolve and battle tests before cutting anything.

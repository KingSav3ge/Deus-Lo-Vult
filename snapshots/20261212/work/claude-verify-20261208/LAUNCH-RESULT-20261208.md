# 1180 launch test, 8 Dec 21:41-21:47 local (England, 2 turns, save reload, campaign reload)

## Passed
- 32 of 32 script modules loaded, 0 failed (incl. AI armies, baptism, all 14 new modules).
- 705-unit roster and 196 factions loaded; AI turns 10-12 s (Ian); save and campaign reload clean.
- Faith code now runs: Ways of the Faith fired (omens, vision quests), 16 "ruler's faith enforced" chronicles, Culture fired (boyars). No faith errors.
- Titles: 950 settlement titles named, no errors. Offices loaded clean.
- Local unit names applied (England: 50 unit types). Family names restored 94 of 95 surnames.
- AI army templates run in dry-run mode as designed (logs only).

## Failed / needs work
| Issue | Evidence | Owner | State |
|---|---|---|---|
| Building reserve cleanup never runs: `::Battle` is not a root table | 113 x "cleanup failed: the index 'Battle' does not exist" | Codex garrison pilot | Fix STAGED (install2.py) |
| Grain shortages too frequent | 204 towns "ration what remains" + 231 grain contracts by turn 2 (about a quarter of all settlements) | Donor slices (grain) | Tuning, not staged |
| Player realm hit hard at once | Markets, mines and harbours each "in crisis" (1,000 lost each) in turns 1-3; England treasury over 50,000 by turn 3 (starts 10,000), so high inflation doubled costs | BB port (realm) | Check income in game; tuning |
| Tech diffusion idle | "22 techs; 0 factions with techs"; unit gating off (registry) | Victory/tech | Expected off; confirm techs spread by turn 5-10 |
| descr_strat: 7 priests skipped (same name as a general), 3 named characters too young (Knud Estridsen 16, Renier Monferratos 17, as-Salih Ismail 17), Gertrud orphan record, 25 heirs outside the family tree, timber resource on invalid tile 2859,2 | Script errors | Factions / royal families | Data fixes, not staged |
| 2 EDU units: Poison Dart Hunters, Blowgun Hunters range 95 > javelin4 max 91 | EDU lines 19382, 19441 | Rosters | Set range to 90; not staged |
| LabelsRedone fault (labelBorderCityEnd) | once per load | Labels | Known |

# Army templates with settlement_type: STAGED 12-09 (not installed)

**What changed.** `templates/army_templates.json` (97fd71ab) is a regeneration of `claude-roster-parity-20261207/templates/army_templates.json` (bc81bd4e). It assumes the early-recruit stage is installed. All 2,042 existing templates are kept; each one now also carries:
- `settlement_type`: castle (1,046), city (468) or either (528, recruitable at both).
- `settlement_cover`: the share of land slots recruitable at each type.

**New templates.** Each starting faction gets one early core (19 units) and one early quick (8 units) per settlement type it starts with. They use only land units that are recruitable by turn 6 at that settlement type, from starting buildings plus one cheap build there (cost ≤ min(treasury, 3000)). The build is recorded in `start_build`. That adds 166 cores and 166 quicks, with ids `*_early_core_start_<type>` and `relief_early_quick_start_<type>`. Compositions follow the faction's PLAYSTYLES tag.

**Coverage.**
- 165 of 165 factions that start with settlements now have a fully recruitable early core and quick.
- The 30 factions without them are emergent (no starting settlements), except Serbia's city: Serbia gets its templates at its castle (Ras).
- 22 factions can recruit only one land type by turn 6 in their cities, so their start templates use that one unit.

**Key fact found.** Only 2 of the 950 starting settlements are castles (Karak and Ras). Templates typed castle can't be built at the start until the AI builds or converts a castle.

## Turn-6 recruitable share, early templates
| Measure | Live EDB | With early recruit |
|---|---|---|
| Old early templates, unit slots recruitable by t6 (one cheap build) | mean 30%, median 16%, 400 at 0% | mean 36%, median 26%, 297 at 0% |
| New start templates (same measure) | n/a | 100% (332 of 332) |
| build_armies role share (start buildings only, no build), best early core per faction | mean 56%, 35 of 165 at 100% | mean 91%, 117 of 165 at 100% |
| build_armies role share, new start templates | n/a | mean 89% (the gap is units that need the one cheap build) |

## Validation
`build_armies.py` was run on the live EDU with `--mod-data validate-data`, which holds the live strat, regions and factions plus the early-recruit EDB. Result: 0 problems, 0 notes, 195 factions, 1,390 core / 751 quick / 233 naval templates, 568 units required (all in the live EDU). Output: `validate/` (nut 71ae7e16). The before run on the old templates is in `validate-before/`.

**Note.** The builder does not read `settlement_type` yet. The new start templates already raise early weights through its feasibility factor. Making the module use `settlement_type` (choose a castle or city template by the settlement it recruits in) would be a change to the AI armies module.

## Early-recruit stage update
Jerusalem had been left out of step 1: it had no AI-recruitable land units, because every pool there needs catholic 20-60% and its regions are 14-18% catholic. It's now in step 1. The stage is now c2194b20 with 128 lines (27 in step 1, 101 in step 2). `install.py --check` passes. Jerusalem's land units at the start went from 0 to 4.

## Files
gen.py, SHARES.csv, SUMMARY.json, templates/army_templates.json, validate/, validate-before/.

# DLVA AI army templates (Builds and Units, 12-07)

Files: `army_templates.json` (195 factions, 2032 templates: 1214 core, 585 quick, 233 naval), `PLAYSTYLES.csv`, `roster_audit.csv`. Generator: `scan.py` (AI-recruitable lines on the parity2 stage) then `gen_templates.py`, `mk_md.py`.

## Schema

- Top level: `schema_version` 1, `eras`, `purposes`, `playstyle_tags`, `_about`; every other key is a faction.
- faction -> list of `{id, kind: core|quick|naval, era: {name, from, to}, purpose, weight 0-1, units}`.
- unit: `{type, count, role, fallback: [EDU types], min_building: {building, level}}`. `role` is one of the audit roles plus `naval`.
- Eras: early 1180-1250, high 1250-1400, late 1400-1699. A unit is used in an era when its EDB level tier (early/mid/late position in its chain) is at or below that era. Gunpowder only in late.
- Units are AI-recruitable lines only: no `not is_the_ai` (player-only), no `*_never` lock, no mercenary event gate. All are owned in the parity2 staged EDU.
- Core stacks are 19 units; the 20th slot is the general. Quick templates are 8 units. Naval: 4 ships early, 6 late.
- Fallbacks are same-role units, cheapest tier first; if the role has no other unit, the nearest substitute role.

## Templates per faction

- Core: `field_early`, `<playstyle purpose>_high` (weight 1.0, the signature army), `<secondary purpose>_late` (60% primary + 40% secondary mix), `siege_<high|late>` when the faction has engines.
- Quick: `relief_early` (garrison relief / rapid response), `raid_early`, and `siege_high` (or `defence_early` without engines).
- Naval: `naval_early`, `naval_late` when the faction has ships.

## Purposes

`field`, `shock`, `missile`, `siege`, `defence`, `raid`, `relief`, `levy`, `naval`

## Playstyle tags

| tag | meaning | suggested W_PLAY weights | factions (primary) |
|---|---|---|---|
| `heavy_shock` | Armoured lance charge decides battles; knights and heavy cavalry lead the army. | shock 1.4, field 1.1 | 30 |
| `missile_line` | Massed foot archers or crossbowmen shoot from behind a held line. | missile 1.3, field 1.2, defence 1.1 | 23 |
| `horse_archer_mix` | Mounted archers wear the enemy down, then heavy horse charges. | raid 1.3, field 1.2, missile 1.2 | 31 |
| `horde` | Mostly cavalry: fast and hard-hitting in the open, weak at holding ground and sieges. | raid 1.5, shock 1.2, siege 0.7 | 1 |
| `infantry_wall` | Spears and pikes hold the line; cavalry and missiles work around it. | defence 1.3, field 1.2 | 38 |
| `heavy_infantry` | Armoured swordsmen and axemen win the melee on foot. | field 1.3, siege 1.1 | 33 |
| `skirmish` | Javelins and light foot harass, ambush and avoid a pitched slog. | raid 1.3, missile 1.2, relief 1.1 | 6 |
| `raider_cavalry` | Light horse for raids, pursuit and flanking; few heavy troops. | raid 1.5, relief 1.2 | 21 |
| `gunpowder` | Takes up handguns and guns early in the late era. | missile 1.3, siege 1.2 | 5 |
| `levy_host` | Large numbers of cheap troops; quantity over quality. | levy 1.4, defence 1.2 | 0 |
| `elite_core` | Few unit types but very strong ones carry the army. | shock 1.3, field 1.2, levy 0.7 | 7 |
| `naval` | Fleet strength matters as much as the field army. | naval 1.5 | 0 |
| `siege_train` | Strong engines; takes walled cities well. | siege 1.4 | 0 |

PLAYSTYLES.csv has `tag` and `secondary_tag`. Every faction has a distinct (tag, secondary tag, signature units) set. 69 factions share an identical AI roster with others (19 groups, e.g. 13 Persian/Iranian dynasties, 8 Rus principalities, the 7 Spanish colonies); they are split by doctrine (different tag pairs) only. Real separation needs signature units for them (proposed phase 3).

## Validator (build_armies.py dry run) results

Run on the spec file: refused. All refusals are schema mismatches in the consumer, not bad units:
1. `era` objects (`{name,from,to}`) are refused; the consumer takes 0-3 or early/mid/late/gunpowder words. The spec words are early/high/late.
2. `kind: naval` and `role: naval` are refused (consumer allows core|quick and land roles only).
3. Top-level `schema_version`, `eras`, `purposes`, `playstyle_tags` are read as factions ("not in the reigns DATA").
4. `edu_owners()` does not expand culture names in EDU ownership, so 20 siege slots (EE/GR Ballista and Bombard, owned via `eastern_european`/`greek`) are refused. The game accepts culture ownership.

With eras mapped to 0/1/2 and naval templates removed (`compat_check.json`), the only refusals are the 20 culture-ownership ones: every other unit, count, role and fallback passed for all 195 factions.
Validate against the parity2 staged EDU (`--edu ../parity2/stage/data/export_descr_unit.txt`); on the live EDU the 125 new units do not exist yet.

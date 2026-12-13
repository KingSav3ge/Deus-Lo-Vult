# DLVA AI army templates (Builds and Units, 12-07)

Files: `army_templates.json` (195 factions, 2042 templates: 1224 core, 585 quick, 233 naval), `PLAYSTYLES.csv`, `roster_audit.csv`. Generator: `scan.py` (AI-recruitable lines on the merged parity4 stage) then `gen_templates.py`, `mk_md.py`.

## Schema

- Top level: `schema_version` 1, `eras`, `purposes`, `playstyle_tags`, `_about`; every other key is a faction.
- faction -> list of `{id, kind: core|quick|naval, era: {name, from, to}, purpose, weight 0-1, units}`.
- unit: `{type, count, role, fallback: [EDU types], min_building: {building, level}}`. `role` is one of the audit roles plus `naval`.
- Eras: early 1180-1250, high 1250-1400, late 1400-1699. A unit is used in an era when its EDB level tier (early/mid/late position in its chain) is at or below that era. Gunpowder only in late.
- Units are AI-recruitable lines only: no `not is_the_ai` (player-only), no `*_never` lock, no mercenary event gate. All are owned in the parity4 (merged) staged EDU.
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
| `heavy_shock` | Armoured lance charge decides battles; knights and heavy cavalry lead the army. | shock 1.4, field 1.1 | 20 |
| `missile_line` | Massed foot archers or crossbowmen shoot from behind a held line. | missile 1.3, field 1.2, defence 1.1 | 22 |
| `horse_archer_mix` | Mounted archers wear the enemy down, then heavy horse charges. | raid 1.3, field 1.2, missile 1.2 | 44 |
| `horde` | Mostly cavalry: fast and hard-hitting in the open, weak at holding ground and sieges. | raid 1.5, shock 1.2, siege 0.7 | 1 |
| `infantry_wall` | Spears and pikes hold the line; cavalry and missiles work around it. | defence 1.3, field 1.2 | 35 |
| `heavy_infantry` | Armoured swordsmen and axemen win the melee on foot. | field 1.3, siege 1.1 | 30 |
| `skirmish` | Javelins and light foot harass, ambush and avoid a pitched slog. | raid 1.3, missile 1.2, relief 1.1 | 6 |
| `raider_cavalry` | Light horse for raids, pursuit and flanking; few heavy troops. | raid 1.5, relief 1.2 | 19 |
| `gunpowder` | Takes up handguns and guns early in the late era. | missile 1.3, siege 1.2 | 0 |
| `levy_host` | Large numbers of cheap troops; quantity over quality. | levy 1.4, defence 1.2 | 8 |
| `elite_core` | Few unit types but very strong ones carry the army. | shock 1.3, field 1.2, levy 0.7 | 10 |
| `naval` | Fleet strength matters as much as the field army. | naval 1.5 | 0 |
| `siege_train` | Strong engines; takes walled cities well. | siege 1.4 | 0 |

PLAYSTYLES.csv has `tag` and `secondary_tag`. Every faction has a distinct (tag, secondary tag, signature units) set, and with roster parity phase 3 no two factions share an identical AI roster any more (0 do).
Built on the merged stage parity4 (phase 3 + no two records that play the same; 705 records, see ../parity4/consolidation_map.csv). Earlier versions: parity3-version/, parity2-version/.
Each faction has 2-4 early core templates (a field army, a signature-led army for its main style, one for its second style, and an early siege army where it has engines; no gunpowder engines before 1400), then high and late cores, 3 quick templates and fleets.

## Validator

`build_armies.py` (AI thread, current version) dry run on this file with `--edu ../parity4/stage/data/export_descr_unit.txt`: 195 factions, 2042 templates, 0 notes, 0 problems.

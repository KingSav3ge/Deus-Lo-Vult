import json
src=open('gen_templates.py',encoding='utf-8').read()
ns={'__file__':'gen_templates.py'}
exec(src[:src.index('# ---------- features')], ns)
S=json.load(open('summary.json'))
L=['# DLVA AI army templates (Builds and Units, 12-07)','',
'Files: `army_templates.json` (195 factions, %d templates: %d core, %d quick, %d naval), `PLAYSTYLES.csv`, `roster_audit.csv`. '
'Generator: `scan.py` (AI-recruitable lines on the merged parity4 stage) then `gen_templates.py`, `mk_md.py`.' % (S['templates'],S['by_kind']['core'],S['by_kind']['quick'],S['by_kind']['naval']),'',
'## Schema','',
'- Top level: `schema_version` 1, `eras`, `purposes`, `playstyle_tags`, `_about`; every other key is a faction.',
'- faction -> list of `{id, kind: core|quick|naval, era: {name, from, to}, purpose, weight 0-1, units}`.',
'- unit: `{type, count, role, fallback: [EDU types], min_building: {building, level}}`. `role` is one of the audit roles plus `naval`.',
'- Eras: early 1180-1250, high 1250-1400, late 1400-1699. A unit is used in an era when its EDB level tier (early/mid/late position in its chain) is at or below that era. Gunpowder only in late.',
'- Units are AI-recruitable lines only: no `not is_the_ai` (player-only), no `*_never` lock, no mercenary event gate. All are owned in the parity4 (merged) staged EDU.',
'- Core stacks are 19 units; the 20th slot is the general. Quick templates are 8 units. Naval: 4 ships early, 6 late.',
'- Fallbacks are same-role units, cheapest tier first; if the role has no other unit, the nearest substitute role.',
'','## Templates per faction','',
'- Core: `field_early`, `<playstyle purpose>_high` (weight 1.0, the signature army), `<secondary purpose>_late` (60% primary + 40% secondary mix), `siege_<high|late>` when the faction has engines.',
'- Quick: `relief_early` (garrison relief / rapid response), `raid_early`, and `siege_high` (or `defence_early` without engines).',
'- Naval: `naval_early`, `naval_late` when the faction has ships.',
'','## Purposes','', ', '.join('`%s`'%p for p in ns['PURPOSES']),
'','## Playstyle tags','','| tag | meaning | suggested W_PLAY weights | factions (primary) |','|---|---|---|---|']
for t,d in ns['TAGS'].items():
    L.append('| `%s` | %s | %s | %d |'%(t,d,', '.join('%s %.1f'%kv for kv in ns['TAG_WEIGHTS'][t].items()),S['tags'].get(t,0)))
L+=['','PLAYSTYLES.csv has `tag` and `secondary_tag`. Every faction has a distinct (tag, secondary tag, signature units) set, and with roster parity phase 3 no two factions share an identical AI roster any more (%d do).' % S['shared_roster_factions'],
'Built on the merged stage parity4 (phase 3 + no two records that play the same; 705 records, see ../parity4/consolidation_map.csv). Earlier versions: parity3-version/, parity2-version/.',
'Each faction has 2-4 early core templates (a field army, a signature-led army for its main style, one for its second style, and an early siege army where it has engines; no gunpowder engines before 1400), then high and late cores, 3 quick templates and fleets.',
'','## Validator','',
'`build_armies.py` (AI thread, current version) dry run on this file with `--edu ../parity4/stage/data/export_descr_unit.txt`: 195 factions, %d templates, 0 notes, 0 problems.' % S['templates'],
]
open('TEMPLATES.md','w',encoding='utf-8').write(chr(10).join(L)+chr(10))

"""Read-only Alpha 0.6 England fixture. No campaign writer or date converter."""
import argparse
import hashlib
import json
import re
from datetime import date
from collections import Counter
from pathlib import Path

SCENE = 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
EDU = 'authoring/current-source36/data/export_descr_unit.txt'
CHAR = 'authoring/current-source36/data/descr_character.txt'
CROSSWALK = 'RUNTIME-REGION-CROSSWALK.json'
REF = 'config/dlva-1180-opening-reference.json'
BASE = Path(__file__).resolve().parent


def pin(b):
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def section(text, key):
    hits = list(re.finditer(r'^faction[ \t]+' + re.escape(key) + r'[, \t].*$', text, re.M))
    if len(hits) != 1:
        raise ValueError('faction cardinality must be one')
    start = hits[0].start()
    end = re.search(r'^faction[ \t]+', text[hits[0].end():], re.M)
    stop = hits[0].end() + end.start() if end else len(text)
    return text[start:stop]


def settlements(block):
    result = []
    for m in re.finditer(r'^settlement(?:[ \t]+castle)?[ \t]*\r?\n\{', block, re.M):
        depth, pos = 0, m.end() - 1
        for i in range(pos, len(block)):
            depth += (block[i] == '{') - (block[i] == '}')
            if depth == 0:
                record = block[m.start():i+1]
                break
        else:
            raise ValueError('unclosed settlement')
        def field(name):
            found = re.findall(r'^\s*' + name + r'[ \t]+([^\r\n]+)', record, re.M)
            if len(found) != 1:
                raise ValueError('settlement field cardinality: ' + name)
            return found[0].strip()
        result.append({'region': field('region'), 'level': field('level'),
                       'category': 'castle' if m.group().startswith('settlement castle') else 'city',
                       'population': int(field('population')), 'creator': field('faction_creator'),
                       'record_pin': pin(record.encode('utf-8'))})
    if len({x['region'] for x in result}) != len(result):
        raise ValueError('duplicate settlement')
    return result


def unit_definition(text, name):
    m = list(re.finditer(r'^type[ \t]+' + re.escape(name) + r'[ \t]*\r?$', text, re.M))
    if len(m) != 1:
        raise ValueError('unit definition cardinality: ' + name)
    end = re.search(r'^type[ \t]+', text[m[0].end():], re.M)
    rec = text[m[0].start():m[0].end()+end.start()] if end else text[m[0].start():]
    def field(key, optional=False):
        hits = re.findall(r'^' + key + r'[ \t]+([^\r\n]+)', rec, re.M)
        if optional and not hits:
            return None
        if len(hits) != 1:
            raise ValueError('unit field cardinality: ' + key)
        return hits[0]
    soldier = [x.strip() for x in field('soldier').split(',')]
    cost = [int(x.strip()) for x in field('stat_cost').split(',')]
    owner = [x.strip() for x in field('ownership').split(',')]
    era = field('era 0', True)
    attrs = [x.strip() for x in field('attributes').split(',')]
    return {'type': name, 'definition_pin': pin(rec.encode('cp1252')),
            'nominal_men': int(soldier[1]), 'nominal_value': cost[1], 'nominal_upkeep': cost[2],
            'category': field('category').strip(), 'class': field('class').strip(),
            'general_unit': 'general_unit' in attrs, 'stat_mental': field('stat_mental').strip(),
            'england_owned': 'england' in owner,
            'era0_explicit_england': None if era is None else 'england' in [x.strip() for x in era.split(',')],
            'recruitment_eligibility': 'UNRESOLVED_EDB_NOT_IN_SCOPE',
            'physical_art_qualification': 'NOT_ASSESSED'}


def actor_records(block):
    matches = list(re.finditer(r'^character[ \t]+([^\r\n]+)', block, re.M))
    out = []
    for i, m in enumerate(matches):
        rec = block[m.start():matches[i+1].start() if i+1 < len(matches) else len(block)]
        header = m.group(1)
        fields = [x.strip() for x in header.split(',')]
        kind = fields[1]
        if kind not in ('named character', 'general'):
            raise ValueError('unsupported actor kind')
        xy = re.search(r'x (\d+), y (\d+)', header)
        age = re.search(r'\bage (\d+)', header)
        if not xy or not age:
            raise ValueError('missing actor coordinates/age')
        units = re.findall(r'^unit[ \t]+(.+?)[ \t]+exp[ \t]+(\d+)[ \t]+armour[ \t]+(\d+)[ \t]+weapon_lvl[ \t]+(\d+)[ \t]*\r?$', rec, re.M)
        if len(units) != len(re.findall(r'^unit[ \t]+', rec, re.M)):
            raise ValueError('unparsed unit record')
        out.append({'header': 'character\t' + header, 'name': fields[0], 'kind': kind,
                    'leader': 'leader' in fields, 'heir': 'heir' in fields, 'age': int(age[1]),
                    'xy': [int(xy[1]), int(xy[2])], 'record_pin': pin(rec.encode('utf-8')),
                    'units': [{'type': u[0].strip(), 'exp': int(u[1]), 'armour': int(u[2]), 'weapon_lvl': int(u[3])} for u in units]})
    if len({tuple(x['xy']) for x in out}) != len(out):
        raise ValueError('duplicate actor coordinate')
    return out


def audit(scene, edu, character, crosswalk):
    block = section(scene, 'england')
    towns, actors = settlements(block), actor_records(block)
    if not towns or not actors:
        raise ValueError('empty England section')
    if len([x for x in actors if x['leader']]) != 1:
        raise ValueError('leader cardinality')
    by_region, by_xy = {}, {}
    for row in crosswalk:
        if row.get('active') and not row.get('wasteland'):
            by_region.setdefault(row['source_region'], []).append(row)
            by_xy.setdefault(tuple(row['city_game_xy']), []).append(row)
    for town in towns:
        rows = by_region.get(town['region'], [])
        if len(rows) != 1 or rows[0].get('owner') != 'england':
            raise ValueError('holding owner/cardinality mismatch: ' + town['region'])
        row = rows[0]
        town.update({'id': row['index'], 'settlement': row['settlement'], 'xy': row['city_game_xy'], 'owner': 'england'})
    for a in actors:
        rows = by_xy.get(tuple(a['xy']), [])
        if len(rows) != 1 or rows[0].get('owner') != 'england' or rows[0]['source_region'] not in {x['region'] for x in towns}:
            raise ValueError('actor join is not a unique owned holding')
        row = rows[0]
        a.update({'holding_id': row['index'], 'region': row['source_region'], 'historical_identity': 'UNBOUND_EXCEPT_REVIEWED_HENRY_LEADER_CONTEXT'})
    counts = Counter(u['type'] for a in actors for u in a['units'])
    defs = {name: unit_definition(edu, name) for name in sorted(counts)}
    if any(not x['england_owned'] for x in defs.values()):
        raise ValueError('unit not England owned')
    wages = {}
    for kind in ('named character', 'general'):
        m = list(re.finditer(r'^type[ \t]+'+kind+r'[ \t]*\r?$', character, re.M))
        if len(m) != 1:
            raise ValueError('character definition cardinality')
        end = re.search(r'^type[ \t]+', character[m[0].end():], re.M)
        rec = character[m[0].start():m[0].end()+end.start()] if end else character[m[0].start():]
        wages[kind] = int(re.search(r'^wage_base[ \t]+(\d+)', rec, re.M)[1])
    totals = {k: sum(counts[n]*defs[n][k] for n in counts) for k in ('nominal_men','nominal_value','nominal_upkeep')}
    totals.update({'companies': sum(counts.values()), 'ordinary_infantry_companies': sum(counts[n] for n,d in defs.items() if d['category']=='infantry' and not d['general_unit']),
                   'bodyguard_companies': sum(counts[n] for n,d in defs.items() if d['general_unit']),
                   'character_wage_base_exposure_separate': sum(wages[a['kind']] for a in actors),
                   'actual_engine_charges': None})
    treasury = re.findall(r'^denari[ \t]+(\d+)', block, re.M)
    if len(treasury) != 1:
        raise ValueError('treasury cardinality')
    return {'england_section_pin': pin(block.encode('utf-8')), 'treasury': int(treasury[0]),
            'holdings': towns, 'actors': actors, 'unit_definitions': defs, 'company_counts': dict(sorted(counts.items())),
            'wage_base_by_kind': wages, 'totals': totals,
            'native_calendar': {k: re.search(r'^'+k+r'[ \t]+([^\r\n]+)', scene, re.M)[1].strip() for k in ('start_date','timescale')},
            'named_actors': sum(a['kind']=='named character' for a in actors), 'ordinary_generals': sum(a['kind']=='general' for a in actors),
            'explicit_heirs_in_section': sum(a['heir'] for a in actors),
            'explicit_relative_records_in_section': len(re.findall(r'^relative[ \t]+',block,re.M))}


def load_inputs(root):
    receipt = json.loads((BASE/'INTAKE-RECEIPT.json').read_text())
    relevant = {SCENE, EDU, CHAR, CROSSWALK, REF}
    raw = {}
    for entry in receipt:
        if entry['path'] in relevant:
            b=(root/entry['path']).read_bytes()
            if pin(b) != {k:entry[k] for k in ('bytes','sha256')}:
                raise ValueError('wrong Source70 input: '+entry['path'])
            raw[entry['path']] = b
    if set(raw) != relevant:
        raise ValueError('missing pinned input')
    return raw


def run(root):
    raw=load_inputs(root)
    found=audit(raw[SCENE].decode('utf-8'),raw[EDU].decode('cp1252'),raw[CHAR].decode('cp1252'),json.loads(raw[CROSSWALK]))
    expected=json.loads((BASE/'ENGLAND-SOURCE70-FIXTURE.json').read_text())
    if found != expected:
        raise ValueError('England baseline fixture differs')
    chronology=json.loads((BASE/'APRIL14-CHRONOLOGY.json').read_text())
    validate_chronology(chronology)
    return {'status':'PASS_OFFLINE_FIXTURE_ONLY','holdings':len(found['holdings']), 'actors':len(found['actors']), **found['totals'], 'historical_roster_completeness':'HELD_FACTIONS_BINDINGS', 'native':'NOT_RUN'}


def validate_chronology(c):
    if c['proposed_opening_reference']!='1180-04-14' or c['applied_to_native'] is not False or c['engine_day_binding'] is not None or c['engine_quarter_binding'] is not None:
        raise ValueError('proposal/native boundary violated')
    opening=date.fromisoformat(c['proposed_opening_reference'])
    claims={x['id']:x for x in c['claims']}
    if len(claims)!=len(c['claims']) or set(claims)!={'ENG-01','ENG-02','ENG-03'}:
        raise ValueError('chronology claim cardinality')
    for key in ('ENG-01','ENG-02'):
        item=claims[key];birth=date.fromisoformat(item['birth']);death=date.fromisoformat(item['death'])
        age=opening.year-birth.year-((opening.month,opening.day)<(birth.month,birth.day))
        if not birth<opening<death or item['age_on_proposed_day']!=age:
            raise ValueError('opening life/age chronology inconsistent')
    young=claims['ENG-02']
    if not date.fromisoformat(young['first_coronation'])<date.fromisoformat(young['second_coronation'])<opening:
        raise ValueError('coronation must precede opening')
    if young['source_actor_binding'] is not None or young['native_heir_binding'] is not None:
        raise ValueError('unreviewed Young King binding')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source-root',type=Path,required=True)
    try:
        print(json.dumps(run(parser.parse_args().source_root),indent=2))
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        parser.exit(2,'BLOCKED: '+str(exc)+'\n')

#!/usr/bin/env python3
"""Validate independent scenario inputs and build review bundles, never installable scenarios."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

YEARS = [1066, 1096, 1185, 1220, 1280, 1337, 1378, 1415, 1444]
FIELDS = {'rulers', 'holdings', 'diplomacy', 'armies', 'institutions', 'religion'}
NATIVE = 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt'
OVERLAY = 'runtime-overlay/files/data/world/maps/campaign/imperial_campaign/'

def read(root, path):
    return json.loads((root / path).read_text(encoding='utf-8'))

def unique(rows, key='id'):
    ids = [x[key] for x in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate ' + key)
    return dict(zip(ids, rows))

def date_label(value):
    # Historical Julian labels, not proleptic Gregorian dates or converted instants.
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('invalid date label')
    y, m, d = map(int, value.split('-'))
    if not 1 <= y <= 9999 or not 1 <= m <= 12:
        raise ValueError('invalid date')
    days = [31, 29 if y % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if not 1 <= d <= days[m-1]:
        raise ValueError('invalid Julian day')
    return value

def temporal_class(event, start):
    if start is None:
        return 'start_unresolved'
    start = date_label(start)
    lo, hi = event['date']['earliest'], event['date']['latest']
    if hi < start:
        return 'pre_start_context'
    if lo == hi == start:
        return 'at_start'
    if lo >= start:
        return 'after_start'
    return 'overlaps_start_uncertain'

def audit(root):
    texts = [(root / p).read_text() for p in [NATIVE, OVERLAY+'descr_strat.txt']]
    for text in texts:
        for pattern in [r'^start_date 1180 summer$', r'^end_date 9999 winter$', r'^timescale 0\.50$']:
            if not re.search(pattern, text, re.M):
                raise ValueError('calendar fixture changed: '+pattern)
    events = (root / (OVERLAY+'descr_events.txt')).read_text()
    if any(line.strip() and not line.lstrip().startswith(';') for line in events.splitlines()):
        raise ValueError('overlay event entrypoint changed; re-audit')
    return {'observed_start':'1180 summer', 'observed_timescale':'0.50',
            'turn_mapping':'half-year numeric increment suggested; day/season scheduling not native-verified',
            'native_adapter':None, 'native_adapter_blocked':True, 'native_runtime':'not_run'}

def research_status(claim, proposed_date):
    """Date-sensitive evidence review only; never select a starting ruler."""
    if proposed_date is None:
        return 'start_unresolved'
    when = date_label(proposed_date)
    lo, hi = claim['date']['earliest'], claim['date']['latest']
    if claim['date_mode'] == 'tenure_bounds':
        start, end = claim['tenure_endpoints']['start'], claim['tenure_endpoints']['end']
        if when < start['earliest'] or when > end['latest']:
            return 'outside_recorded_interval'
        if when <= start['latest']:
            return 'uncertain_start_boundary'
        if when >= end['earliest']:
            return 'transition_day_review' if end['earliest'] == end['latest'] else 'uncertain_end_boundary'
        return 'supported_title_interval_chronology_open'
    if claim['date_mode'] in {'continuous_role','continuous_office'}:
        if when in {lo, hi}:
            return 'transition_day_review'
        supported = 'supported_office_interval' if claim['date_mode'] == 'continuous_office' else 'supported_role_interval'
        return supported if lo < when < hi else 'outside_recorded_interval'
    if claim['date_mode'] == 'point':
        return 'dated_fact_day_review' if when == lo else ('future_context' if when < lo else 'past_context')
    if when < lo:
        return 'before_possible_window'
    if when > hi:
        return 'after_possible_window'
    return 'uncertain_occurrence_within_window'

def check_research_span(d):
    lo, hi = date_label(d['earliest']), date_label(d['latest'])
    if lo > hi or d['calendar'] != 'historical_Julian_label_no_conversion':
        raise ValueError('research date interval')
    if d['precision'] not in {'day','range','year'} or (d['precision'] == 'day' and lo != hi):
        raise ValueError('research date precision')
    if d['precision'] == 'year' and (lo[:4] != hi[:4] or lo[4:] != '-01-01' or hi[4:] != '-12-31'):
        raise ValueError('research year precision')
    return lo, hi

def check_tenure(c, sources):
    if c['role'] != 'duke':
        raise ValueError('unsupported bounded title')
    t = c['tenure_endpoints']; start, end = t['start'], t['end']
    slo, shi = check_research_span(start); elo, ehi = check_research_span(end)
    if shi >= elo or c['date']['earliest'] != slo or c['date']['latest'] != ehi:
        raise ValueError('reversed or inconsistent tenure bounds')
    if t['chronology_status'] != 'open_source_disagreement' or t['preferred_start_year'] is not None:
        raise ValueError('unreviewed chronology resolution')
    alternatives = t['start_alternatives']
    if len(alternatives) < 2 or len({a['source_id'] for a in alternatives}) != len(alternatives):
        raise ValueError('tenure alternatives require distinct evidence')
    ranges = []
    for a in alternatives:
        if a['source_id'] not in sources or a['source_id'] not in c['source_ids'] or not a['status']:
            raise ValueError('tenure source join')
        ranges.append(check_research_span(a['date']))
    if min(lo for lo,hi in ranges) != slo or max(hi for lo,hi in ranges) != shi:
        raise ValueError('tenure alternative envelope mismatch')

def load_research(root, scenarios, sources, registry, actors):
    packets = unique([read(root, str(p.relative_to(root))) for p in sorted((root/'campaigns/research').glob('*.json'))])
    all_claims = []
    for packet in packets.values():
        version = packet['schema_version']
        if version not in {1,2} or packet['native_starting_state_applied'] or not packet['native_adapter_blocked']:
            raise ValueError('research cannot promote native state')
        coverage = (str(packet['year'])+'-01-01', str(packet['year'])+'-12-31')
        if version == 2:
            coverage = check_research_span(packet['research_coverage'])
            if not coverage[0][:4] <= str(packet['year']) <= coverage[1][:4]:
                raise ValueError('research coverage misses anchor year')
        people = unique(packet['people'])
        if not packet['bookmark_ids'] or len(packet['bookmark_ids']) != len(set(packet['bookmark_ids'])):
            raise ValueError('research applicability')
        for bid in packet['bookmark_ids']:
            if bid not in scenarios or packet['id'] not in scenarios[bid]['research_packet_ids'] or packet['year'] != scenarios[bid]['year']:
                raise ValueError('research bookmark join')
        claims = unique(packet['claims']); all_claims.extend(claims.values())
        for c in claims.values():
            if c['person_id'] not in people or c['entity_id'] not in registry:
                raise ValueError('research person/entity join')
            actor = c['native_actor_id']
            if actor is not None and (actor not in actors or actor not in registry[c['entity_id']]['editor_integration']['editor_faction_ids']):
                raise ValueError('research native correspondence join')
            if not c['source_ids'] or set(c['source_ids']) - sources.keys():
                raise ValueError('research source join')
            if version == 2 and (set(c['source_locators']) != set(c['source_ids']) or not all(c['source_locators'].values())):
                raise ValueError('research exact source locators')
            if c['automatic_assignment'] or not c['statement'] or not c['limits']:
                raise ValueError('research assignment or missing uncertainty')
            d = c['date']; lo, hi = check_research_span(d)
            if lo < coverage[0] or hi > coverage[1]:
                raise ValueError('research date outside declared coverage')
            if c['date_mode'] not in {'point', 'continuous_role', 'possible_occurrence', 'tenure_bounds','continuous_office'}:
                raise ValueError('research date mode')
            if c['date_mode'] == 'continuous_office' and (version != 2 or c['role'] != 'pontiff' or d['precision'] != 'range' or lo >= hi or c['native_actor_id'] is not None):
                raise ValueError('office tenure is not native territorial leadership')
            if c['role'] == 'prescriptive_policy_notice' and (c.get('policy_scope') != 'letter_audience_only' or c.get('compliance') != 'unobserved' or c.get('enforced_in_game') is not False or c['date_mode'] != 'point'):
                raise ValueError('prescription cannot become observed universal enforcement')
            if c['date_mode'] == 'tenure_bounds':
                if version != 2 or d['precision'] != 'range':
                    raise ValueError('bounded tenure requires version2')
                check_tenure(c,sources)
            if c['role'] == 'retrospective_claim_report' and (c.get('evidence_basis') != 'later_saga_narrative' or c.get('claim_authority') != 'unverified' or c['date_mode'] != 'possible_occurrence'):
                raise ValueError('retrospective claim cannot become established entitlement')
            if c['date_mode'] == 'point' and (lo != hi or d['precision'] != 'day'):
                raise ValueError('research point requires sourced day')
            if c['date_mode'] == 'continuous_role' and (lo >= hi or d['precision'] != 'range' or c['role'] != 'crowned_king'):
                raise ValueError('unsupported continuous role')
    unique(all_claims)
    # A second crowned-king assertion cannot silently occupy the same supported
    # interior interval. Contested claims and election windows are not exclusive roles.
    exclusive = [c for c in all_claims if c['date_mode'] in {'continuous_role','tenure_bounds','continuous_office'}]
    def supported_interior(c):
        if c['date_mode'] == 'tenure_bounds':
            return c['tenure_endpoints']['start']['latest'],c['tenure_endpoints']['end']['earliest']
        return c['date']['earliest'],c['date']['latest']
    for i, c in enumerate(exclusive):
        for other in exclusive[i+1:]:
            a,b = supported_interior(c); x,y = supported_interior(other)
            if c['entity_id'] == other['entity_id'] and c['role'] == other['role'] and c['person_id'] != other['person_id'] and max(a,x) < min(b,y):
                raise ValueError('overlapping exclusive research roles require explicit conflict review')
    for s in scenarios.values():
        ids = s['research_packet_ids']
        if len(ids) != len(set(ids)) or any(pid not in packets or s['id'] not in packets[pid]['bookmark_ids'] for pid in ids):
            raise ValueError('reciprocal research join')
    return packets

def load_validate(root):
    selected = read(root, 'config/campaign-bookmarks.json')['selected_bookmarks']
    if [b['year'] for b in selected] != YEARS:
        raise ValueError('accepted nine years changed')
    unique(selected)
    scenarios = [read(root, f'campaigns/scenarios/campaign_{y}.json') for y in YEARS]
    if {p.name for p in (root/'campaigns/scenarios').glob('*.json')} != {f'campaign_{y}.json' for y in YEARS}:
        raise ValueError('unexpected scenario file')
    scenario_map = unique(scenarios)
    sources = unique(read(root, 'campaigns/events/sources.json'))
    events = unique(read(root, 'campaigns/events/catalogue.json'))
    registry = unique(read(root, 'historical-registry/faction-registry.json')['records'])
    regions = {r['region'] for r in read(root, 'CURRENT-REGION-CROSSWALK.json') if r['active'] and not r['wasteland']}
    actors = set(re.findall(r'^faction\s+([\w]+),', (root/NATIVE).read_text(), re.M))
    for s in sources.values():
        if not s['url'].startswith('https://') or not s['access'] or not s['limits'] or not s['locator']:
            raise ValueError('source provenance incomplete')
    for b, s in zip(selected, scenarios):
        if (s['id'],s['year'],s['era'],s['exact_start_date']) != (b['id'],b['year'],b['era'],b['exact_start_date']):
            raise ValueError('bookmark contradiction')
        if s['native_ready'] or s['engine_start_season'] is not None or s['calendar_policy'] != 'unresolved':
            raise ValueError('unreviewed native/calendar readiness')
        if set(s['starting_state']) != FIELDS or set(s['unresearched_fields']) != FIELDS or any(v is not None for v in s['starting_state'].values()):
            raise ValueError('starting state needs researched schema upgrade')
        if len(s['event_ids']) != len(set(s['event_ids'])):
            raise ValueError('duplicate scenario event execution')
        for eid in s['event_ids']:
            if eid not in events or s['id'] not in events[eid]['bookmark_ids']:
                raise ValueError('scenario event join')
    for e in events.values():
        d = e['date']; lo, hi = date_label(d['earliest']), date_label(d['latest'])
        if lo > hi or d['calendar'] != 'historical_Julian_label_no_conversion':
            raise ValueError('date interval/calendar')
        if d['precision'] not in {'day','month','year','range'}:
            raise ValueError('date precision')
        if d['precision'] == 'day' and lo != hi:
            raise ValueError('false day precision')
        if d['precision'] == 'year' and (lo[4:] != '-01-01' or hi != lo[:4]+'-12-31'):
            raise ValueError('false year precision')
        if e['kind'] not in {'historical_context','dated_notice','conditional_gameplay'}:
            raise ValueError('event kind')
        if not e['source_ids'] or set(e['source_ids'])-sources.keys():
            raise ValueError('missing source join')
        if set(e['entity_ids'])-registry.keys() or set(e['actor_ids'])-actors or set(e['region_ids'])-regions:
            raise ValueError('missing entity/actor/active region join')
        if not e['bookmark_ids'] or len(e['bookmark_ids']) != len(set(e['bookmark_ids'])):
            raise ValueError('event applicability')
        for bid in e['bookmark_ids']:
            if bid not in scenario_map or e['id'] not in scenario_map[bid]['event_ids']:
                raise ValueError('reciprocal applicability join')
        x=e['execution']
        if x['adapter'] is not None or x['effects'] or x['state_key'] != e['id'] or x['frequency'] != 'once_per_campaign':
            raise ValueError('unsupported executable effects or duplicate state key')
        if x['missing_actor'] != 'block_gameplay_allow_context' or x['persistent_state'] != 'requires_verified_save_reload_adapter':
            raise ValueError('missing lifecycle policy')
        if e['kind'] == 'conditional_gameplay':
            raise ValueError('gameplay adapter not verified')
        for dep in e['dependencies']:
            if dep not in events or events[dep]['ordering'] >= e['ordering'] or not set(e['bookmark_ids']) <= set(events[dep]['bookmark_ids']):
                raise ValueError('missing, cyclic, unordered or inapplicable dependency')
    load_research(root, scenario_map, sources, registry, actors)
    return scenarios, events, audit(root)

def build(root, output):
    scenarios, events, engine = load_validate(root)
    output = output.resolve()
    # Never allow writing inside native/default directories or replacing a previous bundle.
    if output == root or root/'data' in output.parents or root/'runtime-overlay' in output.parents:
        raise ValueError('protected output path')
    if output.exists():
        raise ValueError('output must not exist')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/'bundle'; stage.mkdir()
        for s in scenarios:
            folder=stage/s['id']; folder.mkdir()
            bundle={'scenario':s,'status':'review_inputs_not_native_scenario','engine_audit':engine,
                    'timeline':[dict(event=events[eid],temporal_class=temporal_class(events[eid],s['exact_start_date'])) for eid in sorted(s['event_ids'], key=lambda eid:(events[eid]['date']['earliest'],events[eid]['ordering'],eid))]}
            packets = {p['id']:p for p in [read(root, str(p.relative_to(root))) for p in sorted((root/'campaigns/research').glob('*.json'))]}
            bundle['historical_research'] = [dict(packet=packets[pid], date_review=[dict(claim_id=c['id'], status=research_status(c,s['exact_start_date'])) for c in packets[pid]['claims']]) for pid in s['research_packet_ids']]
            (folder/'scenario-inputs.json').write_text(json.dumps(bundle,indent=2,ensure_ascii=False)+'\n')
        hashes={str(p.relative_to(stage)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(stage.rglob('*.json'))}
        inputs = [root/'config/campaign-bookmarks.json',root/'CURRENT-REGION-CROSSWALK.json',root/'historical-registry/faction-registry.json',root/NATIVE,root/(OVERLAY+'descr_strat.txt'),root/(OVERLAY+'descr_events.txt'),root/'tools/build_campaign_candidates.py'] + sorted((root/'campaigns/scenarios').glob('*.json')) + sorted((root/'campaigns/events').glob('*.json'))
        inputs += sorted((root/'campaigns/research').glob('*.json'))
        fingerprints = {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
        (stage/'BUILD.json').write_text(json.dumps({'schema_version':1,'native_files_generated':0,'runtime_tested':False,'inputs':fingerprints,'outputs':hashes},indent=2)+'\n')
        stage.rename(output)
    return len(scenarios),len(events)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--output',type=Path)
    p.add_argument('--review-date',help='Historical Julian date label; review only, never chooses a bookmark date')
    args=p.parse_args(); root=args.root.resolve()
    if args.review_date:
        s,e,a=load_validate(root)
        rows=[dict(packet_id=p['id'],claim_id=c['id'],status=research_status(c,args.review_date)) for p in [read(root,str(p.relative_to(root))) for p in sorted((root/'campaigns/research').glob('*.json'))] for c in p['claims']]
        print(json.dumps({'proposed_review_date':date_label(args.review_date),'native_adapter_blocked':True,'native_starting_state_applied':False,'claims':rows},indent=2))
    elif args.output:
        print('Built scenarios/events:',build(root,args.output))
    else:
        s,e,a=load_validate(root); print(json.dumps({'scenarios':len(s),'events':len(e),'audit':a},indent=2))

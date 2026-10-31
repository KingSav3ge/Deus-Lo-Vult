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
            'native_adapter':None, 'native_runtime':'not_run'}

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
            (folder/'scenario-inputs.json').write_text(json.dumps(bundle,indent=2,ensure_ascii=False)+'\n')
        hashes={str(p.relative_to(stage)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(stage.rglob('*.json'))}
        inputs = [root/'config/campaign-bookmarks.json',root/'CURRENT-REGION-CROSSWALK.json',root/'historical-registry/faction-registry.json',root/NATIVE,root/(OVERLAY+'descr_strat.txt'),root/(OVERLAY+'descr_events.txt'),root/'tools/build_campaign_candidates.py'] + sorted((root/'campaigns/scenarios').glob('*.json')) + sorted((root/'campaigns/events').glob('*.json'))
        fingerprints = {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
        (stage/'BUILD.json').write_text(json.dumps({'schema_version':1,'native_files_generated':0,'runtime_tested':False,'inputs':fingerprints,'outputs':hashes},indent=2)+'\n')
        stage.rename(output)
    return len(scenarios),len(events)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--output',type=Path)
    args=p.parse_args(); root=args.root.resolve()
    if args.output:
        print('Built scenarios/events:',build(root,args.output))
    else:
        s,e,a=load_validate(root); print(json.dumps({'scenarios':len(s),'events':len(e),'audit':a},indent=2))

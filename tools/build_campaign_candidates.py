#!/usr/bin/env python3
"""Validate independent scenario inputs and build review bundles, never installable scenarios."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import importlib.util

YEARS = [1060, 1100, 1180, 1225, 1280, 1330, 1380, 1428, 1444]
SUPERSEDED = {1066: 1060, 1096: 1100, 1185: 1180, 1220: 1225, 1337: 1330, 1378: 1380, 1415: 1428}
FIELDS = {'rulers', 'holdings', 'diplomacy', 'armies', 'institutions', 'religion'}
NATIVE = 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt'
OVERLAY = 'runtime-overlay/files/data/world/maps/campaign/imperial_campaign/'
ERAS = ['early_medieval']*3 + ['middle_medieval']*3 + ['late_medieval']*3

def load_calendar(root):
    """An absent policy retains the old fixture workflow; a present policy is strict."""
    root=Path(root).resolve()
    path=root/'config/campaign-calendar.json'
    if not path.exists():return None,None
    module_path=root/'tools/campaign_calendar.py'
    if not module_path.is_file():raise ValueError('calendar policy requires campaign_calendar.py')
    spec=importlib.util.spec_from_file_location('dlva_calendar_model',module_path)
    calendar=importlib.util.module_from_spec(spec);spec.loader.exec_module(calendar)
    return calendar,calendar.validate_policy(read(root,'config/campaign-calendar.json'))

def fields(row, schema, where):
    if type(row) is not dict:
        raise ValueError(where + ' must be an object')
    for key, kind in schema.items():
        if key not in row or type(row[key]) is not kind:
            raise ValueError(where + '.' + key + ' has invalid type')
        if kind is str and not row[key].strip():
            raise ValueError(where + '.' + key + ' must be nonempty text')

def identifier(value):
    if type(value) is not str or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*',value):
        raise ValueError('unsafe or invalid identifier')
    return value

def text_list(value, where, ids=False):
    if type(value) is not list or any(type(x) is not str or not x.strip() for x in value):
        raise ValueError(where + ' must be a list of text')
    if len(value) != len(set(value)):
        raise ValueError(where + ' contains duplicates')
    if ids:
        for x in value: identifier(x)

def start_date(value, year):
    if value is not None and date_label(value)[:4] != str(year):
        raise ValueError('bookmark start date outside selected year')

def reference_scenarios(root):
    """Explicit immutable research references are not additional selected starts."""
    config=read(root,'config/campaign-bookmarks.json')
    if type(config.get('schema_version')) is not int or config['schema_version']!=2:
        raise ValueError('campaign bookmark schema version2 required')
    refs=config.get('superseded_bookmarks')
    if type(refs) is not list or len(refs)!=len(SUPERSEDED):
        raise ValueError('superseded bookmark inventory changed')
    result={}
    for ref,(year,replacement) in zip(refs,SUPERSEDED.items()):
        expected={'id':f'campaign_{year}','year':year,'era':ERAS[[1066,1096,1185,1220,1280,1337,1378,1415,1444].index(year)],
                  'scenario_file':f'campaigns/scenarios/campaign_{year}.json',
                  'replacement_id':f'campaign_{replacement}','status':'superseded_research_reference_only'}
        if type(ref) is not dict or set(ref)!=set(expected)|{'scenario_sha256'} or any(type(ref[k]) is not type(v) or ref[k]!=v for k,v in expected.items()):
            raise ValueError('superseded bookmark identity or role changed')
        raw=(root/ref['scenario_file']).read_bytes()
        if type(ref['scenario_sha256']) is not str or hashlib.sha256(raw).hexdigest()!=ref['scenario_sha256']:
            raise ValueError('superseded scenario bytes changed')
        scenario=read(root,ref['scenario_file'])
        if (scenario.get('id'),scenario.get('year'),scenario.get('era'))!=(ref['id'],year,ref['era']):
            raise ValueError('superseded scenario identity changed')
        result[ref['id']]=scenario
    return result

def scenario_shape(s):
    fields(s,{'schema_version':int,'id':str,'year':int,'era':str,'native_ready':bool,'calendar_policy':str,'starting_state':dict,'unresearched_fields':list,'event_ids':list,'research_packet_ids':list},'scenario')
    if s['schema_version']!=1 or 'exact_start_date' not in s or 'engine_start_season' not in s:
        raise ValueError('missing scenario schema/calendar fields')
    start_date(s['exact_start_date'],s['year'])
    for key in ['unresearched_fields','event_ids','research_packet_ids']:
        text_list(s[key],'scenario.'+key,ids=key!='unresearched_fields')

def validate_input_shapes(root):
    """Reject malformed JSON before joins, truthiness checks or path generation."""
    config=read(root,'config/campaign-bookmarks.json')
    fields(config,{'selected_bookmarks':list,'selected_campaign_groups':list},'bookmarks')
    development=config.get('installed_editor_baseline',{})
    if (development.get('campaign_role')!='selected_1180_campaign_under_development'
            or development.get('historical_placeholders_certified') is not False
            or development.get('start_date')!='1180 summer'
            or development.get('approved_as_final_playable_bookmark') is not False):
        raise ValueError('1180 development contract altered')
    if len(config['selected_bookmarks']) != len(YEARS):
        raise ValueError('expected nine bookmarks')
    groups=config['selected_campaign_groups']
    if len(groups) != 3:
        raise ValueError('expected three accepted groups')
    for n,g in enumerate(groups):
        fields(g,{'id':str,'label':str,'years':list},'group')
        if g['id'] != ERAS[n*3] or any(type(y) is not int for y in g['years']) or g['years'] != YEARS[n*3:n*3+3]:
            raise ValueError('accepted group years changed')
    for n,b in enumerate(config['selected_bookmarks']):
        fields(b,{'id':str,'year':int,'era':str,'runtime_verified_playable':bool},'bookmark')
        if b['id'] != f'campaign_{YEARS[n]}' or b['year'] != YEARS[n] or b['era'] != ERAS[n] or b['runtime_verified_playable'] is not False:
            raise ValueError('canonical bookmark identity or readiness changed')
        if 'exact_start_date' not in b: raise ValueError('missing bookmark date')
        start_date(b['exact_start_date'],b['year'])
        s=read(root,f'campaigns/scenarios/campaign_{YEARS[n]}.json')
        fields(s,{'schema_version':int,'id':str,'year':int,'era':str,'native_ready':bool,'calendar_policy':str,'starting_state':dict,'unresearched_fields':list,'event_ids':list,'research_packet_ids':list},'scenario')
        if s['schema_version'] != 1 or s['id'] != b['id'] or s['year'] != b['year'] or s['era'] != b['era']:
            raise ValueError('canonical scenario identity changed')
        if 'exact_start_date' not in s or 'engine_start_season' not in s: raise ValueError('missing scenario calendar fields')
        start_date(s['exact_start_date'],s['year'])
        for key in ['unresearched_fields','event_ids','research_packet_ids']:
            text_list(s[key],'scenario.'+key,ids=key!='unresearched_fields')
    for scenario in reference_scenarios(root).values():scenario_shape(scenario)
    sources=read(root,'campaigns/events/sources.json')
    unique(sources)
    for s in sources:
        fields(s,dict.fromkeys(['id','url','title','kind','access','locator','accessed_utc','limits'],str),'source')
    events=read(root,'campaigns/events/catalogue.json');unique(events)
    for e in events:
        fields(e,{'id':str,'title':str,'kind':str,'date':dict,'summary':str,'review':str,'ordering':int,'execution':dict},'event')
        if e['ordering'] < 0: raise ValueError('negative event order')
        for key in ['bookmark_ids','source_ids','entity_ids','actor_ids','region_ids','dependencies']:
            text_list(e.get(key),'event.'+key,ids=True)
        fields(e['date'],dict.fromkeys(['precision','earliest','latest','calendar'],str),'event.date')
        x=e['execution'];fields(x,{'state_key':str,'frequency':str,'missing_actor':str,'pre_start':str,'on_boundary':str,'persistent_state':str,'effects':list},'execution')
        if 'adapter' not in x: raise ValueError('missing adapter field')
    for path in sorted((root/'campaigns/research').glob('*.json')):
        p=read(root,path.relative_to(root).as_posix())
        fields(p,{'schema_version':int,'id':str,'year':int,'native_adapter_blocked':bool,'native_starting_state_applied':bool,'people':list,'claims':list,'bookmark_ids':list,'unresearched_fields':list},'research packet')
        identifier(p['id'])
        text_list(p['bookmark_ids'],'research.bookmark_ids',ids=True)
        text_list(p['unresearched_fields'],'research.unresearched_fields')
        if p['schema_version']==2: check_research_span(p.get('research_coverage'))
        unique(p['people']);unique(p['claims'])
        for person in p['people']: fields(person,{'id':str,'name':str},'research person')
        for c in p['claims']:
            fields(c,dict.fromkeys(['id','person_id','entity_id','role','date_mode','statement','limits','review'],str)|{'date':dict,'automatic_assignment':bool,'source_ids':list},'research claim')
            for key in ['person_id','entity_id']: identifier(c[key])
            if 'native_actor_id' not in c: raise ValueError('missing research actor field')
            if c['native_actor_id'] is not None: identifier(c['native_actor_id'])
            text_list(c['source_ids'],'research.source_ids',ids=True)
            check_research_span(c['date'])
            if p['schema_version']==2 or 'source_locators' in c:
                fields(c,{'source_locators':dict},'research claim')
                for key,value in c['source_locators'].items():
                    identifier(key)
                    if type(value) is not str or not value.strip(): raise ValueError('research locator must be text')
            if c['date_mode']=='tenure_bounds':
                t=c.get('tenure_endpoints');fields(t,{'start':dict,'end':dict,'start_alternatives':list,'chronology_status':str},'tenure')
                if 'preferred_start_year' not in t: raise ValueError('missing tenure preference')
                for a in t['start_alternatives']: fields(a,{'source_id':str,'date':dict,'status':str},'tenure alternative')

def read(root, path):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result: raise ValueError('duplicate JSON key: '+key)
            result[key]=value
        return result
    def constant(value):
        raise ValueError('nonfinite JSON value: '+value)
    def finite_float(value):
        result=float(value)
        if not math.isfinite(result): raise ValueError('nonfinite JSON number')
        return result
    return json.loads((root / path).read_text(encoding='utf-8'),object_pairs_hook=pairs,parse_constant=constant,parse_float=finite_float)

def unique(rows, key='id'):
    if type(rows) is not list: raise ValueError('records must be a list')
    for row in rows:
        if type(row) is not dict or key not in row: raise ValueError('invalid record identity')
        identifier(row[key])
    ids = [x[key] for x in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate ' + key)
    return dict(zip(ids, rows))

def date_label(value):
    # Historical Julian labels, not proleptic Gregorian dates or converted instants.
    if type(value) is not str or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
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

def audit(root, fixture_mode=None):
    if fixture_mode is None:
        _,policy=load_calendar(root)
        fixture_mode=policy['fixture_mode'] if policy else 'legacy_2tpy'
    scales={'annual_1tpy':'1.00','legacy_2tpy':'0.50','quarterly_4tpy':'0.25'}
    if type(fixture_mode) is not str or fixture_mode not in scales:
        raise ValueError('unsupported fixture calendar mode')
    scale=scales[fixture_mode]
    texts = [(root / p).read_text(encoding='utf-8') for p in [NATIVE, OVERLAY+'descr_strat.txt']]
    for text in texts:
        expected={'start_date':['1180','summer'],'end_date':['9999','winter'],'timescale':[scale]}
        found={key:[] for key in expected}
        for line in text.splitlines():
            tokens=line.partition(';')[0].split()
            if tokens and tokens[0].lower() in expected:
                if tokens[0] not in expected: raise ValueError('unverified calendar directive spelling')
                found[tokens[0].lower()].append(tokens[1:])
        if any(found[key] != [value] for key,value in expected.items()):
            raise ValueError('calendar fixture changed or duplicated')
    events = (root / (OVERLAY+'descr_events.txt')).read_text(encoding='utf-8')
    if any(line.strip() and not line.lstrip().startswith(';') for line in events.splitlines()):
        raise ValueError('overlay event entrypoint changed; re-audit')
    result={'observed_start':'1180 summer', 'observed_timescale':scale,
            'turn_mapping':'half-year numeric increment suggested; day/season scheduling not native-verified' if fixture_mode=='legacy_2tpy' else 'declared numeric scale audited; historical day/native season mapping unverified',
            'native_adapter':None, 'native_adapter_blocked':True, 'native_runtime':'not_run'}
    if fixture_mode!='legacy_2tpy':result['fixture_mode']=fixture_mode
    return result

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
    fields(d,dict.fromkeys(['earliest','latest','precision','calendar'],str),'research date')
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
    packets = unique([read(root, p.relative_to(root).as_posix()) for p in sorted((root/'campaigns/research').glob('*.json'))])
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
    root=Path(root).resolve()
    calendar,policy=load_calendar(root)
    validate_input_shapes(root)
    selected = read(root, 'config/campaign-bookmarks.json')['selected_bookmarks']
    if [b['year'] for b in selected] != YEARS:
        raise ValueError('accepted nine years changed')
    unique(selected)
    scenarios = [read(root, f'campaigns/scenarios/campaign_{y}.json') for y in YEARS]
    references=reference_scenarios(root)
    if {p.name for p in (root/'campaigns/scenarios').glob('*.json')} != {f'campaign_{y}.json' for y in YEARS}|{key+'.json' for key in references}:
        raise ValueError('unexpected scenario file')
    scenario_map = unique(scenarios+list(references.values()))
    sources = unique(read(root, 'campaigns/events/sources.json'))
    events = unique(read(root, 'campaigns/events/catalogue.json'))
    registry = unique(read(root, 'historical-registry/faction-registry.json')['records'])
    regions = {r['region'] for r in read(root, 'CURRENT-REGION-CROSSWALK.json') if r['active'] and not r['wasteland']}
    actors = set(re.findall(r'^faction\s+([\w]+),', (root/NATIVE).read_text(), re.M))
    for s in sources.values():
        if not s['url'].startswith('https://') or not s['access'] or not s['limits'] or not s['locator']:
            raise ValueError('source provenance incomplete')
    for b,s in zip(selected,scenarios):
        expected_season='summer' if b['year']==1180 else None
        if b.get('development_season')!=expected_season or s.get('development_season')!=expected_season:
            raise ValueError('selected development season changed')
    for s in references.values():
        if s.get('development_season') is not None:raise ValueError('historical reference gained development season')
    for b, s in [(b,s) for b,s in zip(selected,scenarios)]+[(s,s) for s in references.values()]:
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
        if x['pre_start'] != 'context_only' or x['on_boundary'] != 'review_only':
            raise ValueError('unsupported pre-start or boundary policy')
        if e['kind'] == 'conditional_gameplay':
            raise ValueError('gameplay adapter not verified')
        for dep in e['dependencies']:
            if dep not in events or events[dep]['ordering'] >= e['ordering'] or not set(e['bookmark_ids']) <= set(events[dep]['bookmark_ids']):
                raise ValueError('missing, cyclic, unordered or inapplicable dependency')
    load_research(root, scenario_map, sources, registry, actors)
    engine=audit(root,policy['fixture_mode'] if policy else 'legacy_2tpy')
    if policy:
        engine['calendar_contract']=policy
        engine['selected_calendar']={'mode':policy['selected_mode'],**calendar.mode_spec(policy['selected_mode'])}
        engine['fixture_matches_selected_calendar']=calendar.fixture_matches_selected(policy)
    return scenarios, events, engine

def calendar_preview(root, bookmark_id, proposed_date=None):
    root=Path(root).resolve()
    scenarios,events,engine=load_validate(root)
    calendar,policy=load_calendar(root)
    if not policy:raise ValueError('calendar preview requires an explicit calendar policy')
    matching=[s for s in scenarios if s['id']==bookmark_id]
    if not matching:raise ValueError('unknown selected bookmark')
    scenario=matching[0]
    when=scenario['exact_start_date'] if proposed_date is None else proposed_date
    start_date(when,scenario['year'])
    return {'status':'review_only_not_native_scenario','official_start_date':scenario['exact_start_date'],
            'proposed_review_date':proposed_date,'engine_audit':engine,
            'calendar':calendar.plan(bookmark_id,when,[events[eid] for eid in scenario['event_ids']],policy,
                'explicit_review_proposal' if proposed_date is not None else 'official_start' if when else 'official_unresolved')}

def review_bundle(root,s,events,engine):
    bundle={'scenario':s,'status':'review_inputs_not_native_scenario','engine_audit':engine,
            'timeline':[dict(event=events[eid],temporal_class=temporal_class(events[eid],s['exact_start_date'])) for eid in sorted(s['event_ids'], key=lambda eid:(events[eid]['date']['earliest'],events[eid]['ordering'],eid))]}
    packets = {p['id']:p for p in [read(root, p.relative_to(root).as_posix()) for p in sorted((root/'campaigns/research').glob('*.json'))]}
    bundle['historical_research'] = [dict(packet=packets[pid], date_review=[dict(claim_id=c['id'], status=research_status(c,s['exact_start_date'])) for c in packets[pid]['claims']]) for pid in s['research_packet_ids']]
    if 'calendar_contract' in engine:
        calendar,_=load_calendar(root)
        bundle['review_calendar']=calendar.plan(s['id'],s['exact_start_date'],
            [row['event'] for row in bundle['timeline']],engine['calendar_contract'],
            'official_start' if s['exact_start_date'] else 'official_unresolved')
    return bundle

def reference_review(root,bookmark_id):
    """Read retained dated evidence; never emit an extra campaign folder."""
    root=Path(root).resolve()
    _,events,engine=load_validate(root)
    refs=reference_scenarios(root)
    if bookmark_id not in refs:raise ValueError('unknown superseded reference')
    result=review_bundle(root,refs[bookmark_id],events,engine)
    result['status']='superseded_research_reference_not_selected_start'
    result['replacement_id']=next(r['replacement_id'] for r in read(root,'config/campaign-bookmarks.json')['superseded_bookmarks'] if r['id']==bookmark_id)
    return result

def build(root, output):
    root=Path(root).resolve()
    scenarios, events, engine = load_validate(root)
    ids=[s['id'] for s in scenarios]
    if len(ids) != len(YEARS) or set(ids) != {f'campaign_{year}' for year in YEARS}:
        raise ValueError('builder requires exactly nine canonical identities')
    output = output.resolve()
    # Never allow writing inside native/default directories or replacing a previous bundle.
    if output == root or root in output.parents:
        raise ValueError('protected output path')
    if output.exists():
        raise ValueError('output must not exist')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/'bundle'; stage.mkdir()
        for s in scenarios:
            if s['id'] != f"campaign_{s['year']}" or type(s['year']) is not int or s['year'] not in YEARS:
                raise ValueError('noncanonical builder identity')
            identifier(s['id'])
            folder=stage/s['id']
            if folder.resolve().parent != stage.resolve(): raise ValueError('bundle path escapes stage')
            folder.mkdir()
            bundle=review_bundle(root,s,events,engine)
            (folder/'scenario-inputs.json').write_text(json.dumps(bundle,indent=2,ensure_ascii=False,allow_nan=False)+'\n', encoding='utf-8', newline='\n')
        hashes={p.relative_to(stage).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(stage.rglob('*.json'))}
        expected={f'campaign_{year}/scenario-inputs.json' for year in YEARS}
        if set(hashes) != expected or {p.name for p in stage.iterdir()} != {f'campaign_{year}' for year in YEARS}:
            raise ValueError('generated bundle inventory differs from nine accepted scenarios')
        inputs = [root/'config/campaign-bookmarks.json',root/'CURRENT-REGION-CROSSWALK.json',root/'historical-registry/faction-registry.json',root/NATIVE,root/(OVERLAY+'descr_strat.txt'),root/(OVERLAY+'descr_events.txt'),root/'tools/build_campaign_candidates.py'] + sorted((root/'campaigns/scenarios').glob('*.json')) + sorted((root/'campaigns/events').glob('*.json'))
        inputs += sorted((root/'campaigns/research').glob('*.json'))
        if 'calendar_contract' in engine:
            inputs += [root/'config/campaign-calendar.json',root/'tools/campaign_calendar.py']
        fingerprints = {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
        manifest={'schema_version':1,'native_files_generated':0,'runtime_tested':False,'bundle_count':len(hashes),'inputs':fingerprints,'outputs':hashes}
        if 'calendar_contract' in engine:manifest['calendar_contract']=engine['calendar_contract']
        (stage/'BUILD.json').write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n', encoding='utf-8', newline='\n')
        stage.rename(output)
    return len(hashes),len(events)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--output',type=Path)
    p.add_argument('--review-date',help='Historical Julian date label; review only, never chooses a bookmark date')
    p.add_argument('--review-bookmark',help='Preview the configured calendar for one selected bookmark; optional --review-date remains a proposal')
    args=p.parse_args(); root=args.root.resolve()
    if args.review_bookmark:
        if args.output:p.error('calendar preview cannot also write a bundle output')
        print(json.dumps(calendar_preview(root,args.review_bookmark,args.review_date),indent=2))
    elif args.review_date:
        s,e,a=load_validate(root)
        rows=[dict(packet_id=p['id'],claim_id=c['id'],status=research_status(c,args.review_date)) for p in [read(root,p.relative_to(root).as_posix()) for p in sorted((root/'campaigns/research').glob('*.json'))] for c in p['claims']]
        print(json.dumps({'proposed_review_date':date_label(args.review_date),'native_adapter_blocked':True,'native_starting_state_applied':False,'claims':rows},indent=2))
    elif args.output:
        print('Built scenarios/events:',build(root,args.output))
    else:
        s,e,a=load_validate(root); print(json.dumps({'scenarios':len(s),'events':len(e),'audit':a},indent=2))

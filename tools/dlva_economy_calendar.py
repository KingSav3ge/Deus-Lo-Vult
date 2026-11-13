"""Deterministic economy/calendar core, independent of engine callbacks.

Consumes Campaigns' authoritative date model. Computes model settlements and
quotes only; it never edits native prices, treasury, clocks or game saves.
"""
import copy
import hashlib
import json
from pathlib import Path

import campaign_calendar as calendar
import dlva_treasury_inflation as inflation

SCHEMA = 'dlva-economy-calendar-state/1'
CONFIG_SCHEMA = 'dlva-economy-calendar/1'
MAX = 2**31-1
MIN = -2**31


def require(value, message):
    if not value: raise ValueError(message)


def integer(value, lo=0, hi=MAX):
    require(type(value) is int and lo<=value<=hi, 'Explicit in-range integer required')
    return value


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True)


def digest(value): return hashlib.sha256(canonical(value).encode()).hexdigest()


def dependencies():
    pins={name:hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
          for name,module in [('calendar',calendar),('inflation',inflation)]}
    runtime=Path(__file__).resolve().parents[1]/'runtime/dlva_economy_math.nut'
    pins['runtime_arithmetic']=hashlib.sha256(runtime.read_bytes()).hexdigest()
    return pins


def validate_config(config):
    require(type(config) is dict and set(config)=={'schema','campaign_id','historical_start','global_turn_origin','calendar_mode','rates','inflation_factions','cost_baselines'}, 'Economy/calendar config fields differ')
    require(config['schema']==CONFIG_SCHEMA,'Wrong economy/calendar schema')
    require(type(config['campaign_id']) is str and config['campaign_id'].strip(),'Explicit campaign identity required')
    calendar.date_label(config['historical_start'])
    integer(config['global_turn_origin'])
    spec=calendar.mode_spec(config['calendar_mode'])
    require(type(config['rates']) is dict and config['rates'],'Explicit faction rate ledger required')
    for faction,rates in config['rates'].items():
        require(type(faction) is str and faction.strip() and type(rates) is dict,'Stable faction and flow identities required')
        for name,rate in rates.items():
            require(type(name) is str and name.strip() and type(rate) is dict
                    and set(rate)=={'amount','basis','direction'},'Explicit economic flow definition required')
            integer(rate['amount'])
            require(rate['basis'] in ('annual','per_turn'),'Economic rate must explicitly be annual or per_turn')
            require(rate['direction'] in ('credit','debit'),'Economic direction must be credit or debit')
    actors=config['inflation_factions']
    require(type(actors) is list and all(type(a) is str for a in actors)
            and len(set(actors))==len(actors) and set(actors)<=set(config['rates']),'Explicit unique inflation faction subset required')
    require(type(config['cost_baselines']) is dict and all(type(k) is str and k for k in config['cost_baselines']), 'Explicit stable cost baselines required')
    for amount in config['cost_baselines'].values():inflation.scale_cost(amount,0)
    return spec


def new_state(config):
    validate_config(config)
    return {'schema':SCHEMA,'binding':{'config':digest(config),'dependencies':dependencies()},
            'config':copy.deepcopy(config),'last_global_turn':None,
            'factions':{f:{'last_turn':None,'carry':{n:0 for n in rates},
                'totals':{n:0 for n in rates},'quote':None} for f,rates in config['rates'].items()}}


def validate_state(state, expected_config=None):
    require(type(state) is dict and set(state)=={'schema','binding','config','last_global_turn','factions'},'State fields differ')
    require(state['schema']==SCHEMA,'Wrong state schema')
    config=state['config'];spec=validate_config(config);origin=config['global_turn_origin']
    require(state['binding']=={'config':digest(config),'dependencies':dependencies()},'State epoch/policy/dependency binding changed')
    if expected_config is not None:
        validate_config(expected_config)
        require(config==expected_config,'Restored state belongs to another campaign/epoch/policy')
    require(type(state['factions']) is dict and set(state['factions'])==set(config['rates']),'State faction identities differ')
    turns=[]
    for faction,rates in config['rates'].items():
        record=state['factions'][faction]
        require(type(record) is dict and set(record)=={'last_turn','carry','totals','quote'},'Faction state fields differ')
        require(type(record['carry']) is dict and type(record['totals']) is dict
                and set(record['carry'])==set(record['totals'])==set(rates),'State flow identities differ')
        last=record['last_turn']
        if last is not None:
            integer(last,origin);turns.append(last)
            q=record['quote']
            require(type(q) is dict and set(q)=={'treasury','band_percent'},'Turn-start treasury snapshot missing')
            integer(q['treasury'],MIN)
            require(type(q['band_percent']) is int and q['band_percent']==inflation.band_percent(q['treasury']),'Treasury snapshot band differs')
        else:require(record['quote'] is None,'Unobserved faction has a quote')
        elapsed=0 if last is None else last-origin
        for name,rate in rates.items():
            total,carry=divmod(rate['amount']*elapsed,spec['turns_per_year']) if rate['basis']=='annual' else (rate['amount']*elapsed,0)
            require(type(record['totals'][name]) is int and type(record['carry'][name]) is int
                    and record['totals'][name]==total and record['carry'][name]==carry,'Flow totals/carry disagree with elapsed calendar intervals')
    require(state['last_global_turn']==(max(turns) if turns else None),'Global clock and faction observations disagree')
    if state['last_global_turn'] is not None:
        integer(state['last_global_turn'],origin)
        if state['last_global_turn']>origin:
            require(all(r['last_turn'] in (state['last_global_turn'],state['last_global_turn']-1)
                        for r in state['factions'].values()),'Checkpoint has an incomplete or skipped faction-round history')
        calendar.snapshot_from_global_turn(config['historical_start'],state['last_global_turn'],origin,config['calendar_mode'])
    return spec


def observe(state, faction, global_turn, treasury_at_start):
    """Return a new state and model result; failures never mutate the old state.

The initial observation establishes context without charging an extra interval.
Each subsequent completed global round accrues once per configured faction.
"""
    spec=validate_state(state);config=state['config'];origin=config['global_turn_origin']
    integer(global_turn,origin);integer(treasury_at_start,MIN)
    require(type(faction) is str and faction in state['factions'],'Faction absent from the explicit bound ledger')
    high=state['last_global_turn'];old=state['factions'][faction];last=old['last_turn']
    require(high is None or global_turn>=high,'Stale/backward global observation; restore the matching checkpoint first')
    if high is not None and global_turn>high:
        require(all(r['last_turn']==high for r in state['factions'].values()), 'Complete the declared faction round before advancing the shared clock')
    if last is None:require(global_turn==origin,'First faction observation must use the measured origin; no inferred catch-up')
    else:require(global_turn in (last,last+1),'Skipped economic intervals require an explicit recovery decision')
    snapshot=calendar.snapshot_from_global_turn(config['historical_start'],global_turn,origin,config['calendar_mode'])
    if last==global_turn:
        return copy.deepcopy(state),{'status':'duplicate','calendar':snapshot,'calendar_boundary_advanced':False,
            'seasonal_transition':False,'flows':[],'net':0,'treasury_snapshot':copy.deepcopy(old['quote']),
            'native_apply_allowed':False,'token':f"{state['binding']['config']}:{faction}:{global_turn}"}
    updated=copy.deepcopy(state);record=updated['factions'][faction];flows=[];net=0
    if last is not None:
        for name,rate in sorted(config['rates'][faction].items()):
            if rate['basis']=='annual':
                amount,carry=divmod(rate['amount']+record['carry'][name],spec['turns_per_year'])
            else:amount,carry=rate['amount'],0
            signed=amount if rate['direction']=='credit' else -amount
            net+=signed
            record['carry'][name]=carry;record['totals'][name]+=amount
            flows.append({'id':name,'amount':amount,'direction':rate['direction'],'basis':rate['basis'],'carry':carry})
    integer(net,MIN)
    record['last_turn']=global_turn
    record['quote']={'treasury':treasury_at_start,'band_percent':inflation.band_percent(treasury_at_start)}
    updated['last_global_turn']=global_turn
    validate_state(updated)
    return updated,{'status':'initial_context' if last is None else 'interval_settled',
        'calendar':snapshot,'calendar_boundary_advanced':high!=global_turn,
        'seasonal_transition':high!=global_turn and snapshot['transition_from_previous'],
        'interval_start':None if last is None else calendar.turn_date(config['historical_start'],last-origin,config['calendar_mode']),
        'interval_end':snapshot['historical_start'],'flows':flows,'net':net,
        'treasury_snapshot':copy.deepcopy(record['quote']),'native_apply_allowed':False,
        'token':f"{state['binding']['config']}:{faction}:{global_turn}"}


def prices(state, faction, global_turn, identities=None):
    """Quote one-off purchases from clean baselines; never compound or charge them."""
    validate_state(state)
    require(faction in state['factions'],'Unknown faction')
    record=state['factions'][faction]
    require(type(global_turn) is int and record['last_turn']==global_turn==state['last_global_turn'],'Current turn-start quote required')
    baselines=state['config']['cost_baselines']
    if identities is None:identities=sorted(baselines)
    require(type(identities) is list and all(type(k) is str for k in identities)
            and len(set(identities))==len(identities) and set(identities)<=set(baselines),'Quote only bound baseline cost IDs')
    percent=record['quote']['band_percent'] if faction in state['config']['inflation_factions'] else 0
    return {key:inflation.scale_cost(baselines[key],percent) for key in identities}


def checkpoint(state):
    validate_state(state)
    return canonical(state)+'\n'


def restore(raw, expected_config):
    def unique(pairs):
        result={}
        for key,value in pairs:
            require(key not in result,'Duplicate checkpoint JSON key')
            result[key]=value
        return result
    state=json.loads(raw,object_pairs_hook=unique)
    validate_state(state,expected_config)
    return copy.deepcopy(state)

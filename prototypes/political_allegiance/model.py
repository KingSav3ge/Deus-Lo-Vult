"""Deterministic, side-effect-free secular allegiance state transitions.

All values are offline simulation data. JSON roundtrips do not prove M2EX
save/load, diplomacy, AI behavior or API availability. Native activation is absent.
"""
import copy
import hashlib
import json
import re

ACCEPTED_YEARS = (1066, 1096, 1185, 1220, 1280, 1337, 1378, 1428, 1444)
KINDS = {'imperial_membership', 'crown_allegiance'}
POLICY = {'peace_demands', 'deterrence', 'refusal_penalty', 'authority_cost',
          'compliance_reward', 'authority_reward', 'rebellion_ceiling', 'payments', 'military_service'}
EVENT_FIELDS = {
    'war_declared': {'war_id', 'attacker', 'defender'},
    'peace_demand': {'demand_id', 'office', 'issuer', 'reign', 'epoch', 'war_id', 'deadline', 'notice_confirmed'},
    'demand_response': {'demand_id', 'actor', 'response'},
    'advance_turn': {'turn'},
    'replace_sovereign': {'office', 'issuer', 'reign', 'epoch', 'new_holder', 'new_reign', 'new_authority', 'reason'},
    'ban': {'office', 'issuer', 'reign', 'epoch', 'bond'},
    'authorize_enforcement': {'office', 'issuer', 'reign', 'epoch', 'bond'},
    'declare_rebellion': {'bond', 'actor'},
    'religion_changed': {'actor', 'religion'},
    'peace_observed': {'war_id', 'observed_turn', 'observation_id'},
    'conduct_observed': {'war_id', 'observed_turn', 'actor', 'observation_id'},
    'seal_demand': {'demand_id', 'deadline', 'complete_through_turn'},
    'authorize_sanction': {'office', 'issuer', 'reign', 'epoch', 'demand_id', 'actor', 'sanction_key'},
}
OPEN_DEMANDS = {'pending', 'accepted', 'observing'}


def require(value, message):
    if not value:
        raise ValueError(message)


def keys(value, expected, where):
    require(type(value) is dict and set(value) == set(expected), 'Unknown/missing fields: ' + where)


def integer(value, low, high, where):
    require(type(value) is int and low <= value <= high, 'Invalid integer: ' + where)


def token(value, where):
    require(type(value) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,63}', value),
            'Invalid identifier: ' + where)


def native_id(value):
    require(type(value) is str and re.fullmatch(r'[a-z][a-z0-9_]{0,63}', value),
            'Invalid polity/native ID')


def choice(value, allowed, where):
    require(type(value) is str and value in allowed, 'Invalid choice: ' + where)


def mapping(value, where):
    require(type(value) is dict, 'Expected object: ' + where)
    for key in value:
        token(key, where)


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(',', ':'), allow_nan=False)


def _pair(war):
    return frozenset((war['attacker'], war['defender']))


def _bond(state, member, office=None):
    matches = [(key, value) for key, value in state['bonds'].items()
               if value['member'] == member and (office is None or value['office'] == office)]
    require(len(matches) == 1, 'Missing or ambiguous allegiance relationship')
    return matches[0]


def validate_state(state):
    keys(state, {'version', 'scope', 'native_adapter', 'context', 'turn', 'polities',
                 'offices', 'bonds', 'wars', 'war_observations', 'demands', 'sanctions',
                 'bans', 'enforcements', 'processed_events'}, 'state')
    require(type(state['version']) is int and state['version'] == 1, 'Unsupported state version')
    require(state['scope'] == 'synthetic_offline_prototype' and state['native_adapter'] == 'blocked',
            'Native adapter must remain blocked')
    keys(state['context'], {'campaign_year', 'exact_start_date', 'foreign_war_policy'}, 'context')
    year = state['context']['campaign_year']
    require(year is None or type(year) is int and year in ACCEPTED_YEARS,
            'Campaign context must use the authorized years, including1428, or remain null')
    require(state['context']['exact_start_date'] is None, 'Exact historical start remains unresolved')
    require(state['context']['foreign_war_policy'] is None, 'Foreign-war policy must remain explicit null')
    integer(state['turn'], 0, 2**31 - 1, 'turn')
    for name in ('polities', 'offices', 'bonds', 'wars', 'war_observations', 'demands',
                 'sanctions', 'bans', 'enforcements', 'processed_events'):
        mapping(state[name], name)
    require(state['polities'] and state['offices'], 'Polities/offices required')
    for actor, polity in state['polities'].items():
        native_id(actor)
        keys(polity, {'controller', 'religion'}, 'polity')
        choice(polity['controller'], {'human', 'ai'}, 'controller')
        token(polity['religion'], 'religion')
    for office in state['offices'].values():
        keys(office, {'holder', 'reign', 'epoch', 'authority'}, 'office')
        native_id(office['holder'])
        require(office['holder'] in state['polities'], 'Unknown sovereign polity')
        token(office['reign'], 'reign')
        integer(office['epoch'], 1, 2**31 - 1, 'officeholder epoch')
        integer(office['authority'], 0, 100, 'authority')
    members = set()
    for bond in state['bonds'].values():
        keys(bond, {'member', 'office', 'kind', 'constituent_rank', 'status', 'standing',
                    'membership_epoch', 'ruler_epoch', 'refused', 'refusal_context', 'obligations'}, 'bond')
        native_id(bond['member'])
        token(bond['office'], 'bond office')
        require(bond['member'] in state['polities'] and bond['office'] in state['offices'],
                'Unknown member/office')
        require(bond['member'] not in members, 'Multiple-overlord ambiguity is unsupported in increment1')
        members.add(bond['member'])
        choice(bond['kind'], KINDS, 'relationship kind')
        choice(bond['constituent_rank'], {'duchy', 'county', 'unspecified'}, 'constituent rank')
        choice(bond['status'], {'active', 'rebelling'}, 'relationship status')
        integer(bond['standing'], -100, 100, 'secular standing')
        require(type(bond['refused']) is bool, 'Refusal flag must be boolean')
        integer(bond['membership_epoch'], 1, 2**31 - 1, 'membership epoch')
        integer(bond['ruler_epoch'], 1, 2**31 - 1, 'member ruler epoch')
        if bond['refusal_context'] is not None:
            keys(bond['refusal_context'], {'office_epoch', 'membership_epoch', 'ruler_epoch', 'demand_id'}, 'refusal context')
            for key in ('office_epoch', 'membership_epoch', 'ruler_epoch'):
                integer(bond['refusal_context'][key], 1, 2**31 - 1, key)
            token(bond['refusal_context']['demand_id'], 'refusal demand')
        keys(bond['obligations'], POLICY, 'explicit per-relationship obligations')
        require(type(bond['obligations']['peace_demands']) is bool, 'Peace obligation must be explicit boolean')
        require(bond['obligations']['payments'] is None and bond['obligations']['military_service'] is None,
                'Payment/military-service obligations remain uncommitted null')
        for key in POLICY - {'peace_demands', 'payments', 'military_service'}:
            integer(bond['obligations'][key], 0, 100, key)
    active_pairs = set()
    for war in state['wars'].values():
        keys(war, {'attacker', 'defender', 'status', 'started_turn'}, 'war')
        native_id(war['attacker'])
        native_id(war['defender'])
        require(war['attacker'] in state['polities'] and war['defender'] in state['polities']
                and war['attacker'] != war['defender'], 'Unknown or identical war actors')
        choice(war['status'], {'active', 'ended'}, 'war status')
        integer(war['started_turn'], 0, state['turn'], 'war start')
        if war['status'] == 'active':
            require(_pair(war) not in active_pairs, 'Duplicate active bilateral war')
            active_pairs.add(_pair(war))
    require(set(state['war_observations']) == set(state['wars']), 'Conflict observation coverage differs')
    observation_ids = set()
    for war_id, observations in state['war_observations'].items():
        require(type(observations) is list and observations, 'Conflict history required')
        for observation in observations:
            keys(observation, {'kind', 'turn', 'actor', 'observation_id'}, 'conflict observation')
            token(observation['observation_id'], 'observation identity')
            require(observation['observation_id'] not in observation_ids, 'Duplicate observation identity')
            observation_ids.add(observation['observation_id'])
            choice(observation['kind'], {'war', 'peace'}, 'observation kind')
            integer(observation['turn'], state['wars'][war_id]['started_turn'], state['turn'], 'observation time')
            if observation['kind'] == 'war':
                native_id(observation['actor'])
                require(observation['actor'] in _pair(state['wars'][war_id]), 'Wrong observed conflict actor')
            else:
                require(observation['actor'] is None, 'Peace observation cannot blame a subject')
        last = sorted(enumerate(observations), key=lambda row: (row[1]['turn'], row[0]))[-1][1]
        require(state['wars'][war_id]['status'] == ('active' if last['kind'] == 'war' else 'ended'),
                'Current conflict does not match its observation history')
    pending = set()
    for demand in state['demands'].values():
        keys(demand, {'office', 'reign', 'epoch', 'war_id', 'issued_turn', 'deadline', 'status',
                      'responses', 'contexts', 'findings', 'sealed'}, 'demand')
        token(demand['office'], 'demand office')
        token(demand['war_id'], 'demand war')
        require(demand['office'] in state['offices'] and demand['war_id'] in state['wars'], 'Unknown demand reference')
        token(demand['reign'], 'demand reign')
        integer(demand['epoch'], 1, 2**31 - 1, 'demand epoch')
        integer(demand['deadline'], 0, 2**31 - 1, 'deadline')
        integer(demand['issued_turn'], 0, min(demand['deadline'], state['turn']), 'notice time')
        choice(demand['status'], OPEN_DEMANDS | {'complied', 'refused', 'expired', 'suspended', 'invalidated'}, 'demand status')
        require(type(demand['sealed']) is bool, 'Seal flag must be boolean')
        require(type(demand['responses']) is dict and set(demand['responses']) == _pair(state['wars'][demand['war_id']]),
                'Demand targets must match its bilateral war')
        require(type(demand['contexts']) is dict and set(demand['contexts']) == set(demand['responses'])
                and type(demand['findings']) is dict and set(demand['findings']) == set(demand['responses']),
                'Notice subject/context coverage differs')
        for actor, snapshot in demand['contexts'].items():
            keys(snapshot, {'bond', 'membership_epoch', 'ruler_epoch'}, 'notice subject binding')
            token(snapshot['bond'], 'notice bond')
            integer(snapshot['membership_epoch'], 1, 2**31 - 1, 'notice membership epoch')
            integer(snapshot['ruler_epoch'], 1, 2**31 - 1, 'notice ruler epoch')
            choice(demand['findings'][actor], {'pending', 'accepted', 'observing', 'complied', 'refused',
                                              'expired', 'violated', 'suspended', 'invalidated'}, 'subject finding')
        for value in demand['responses'].values():
            choice(value, {'pending', 'accept', 'refuse', 'missed'}, 'response')
        if demand['status'] in OPEN_DEMANDS:
            require(demand['reign'] == state['offices'][demand['office']]['reign']
                    and demand['epoch'] == state['offices'][demand['office']]['epoch'], 'Stale pending sovereign demand')
            require(set(demand['responses'].values()) <= {'pending', 'accept'}
                    and not demand['sealed'], 'Inconsistent open responses')
            for actor, snapshot in demand['contexts'].items():
                bond_id, bond = _bond(state, actor, demand['office'])
                require(snapshot == {'bond': bond_id, 'membership_epoch': bond['membership_epoch'],
                                     'ruler_epoch': bond['ruler_epoch']}, 'Stale member/ruler notice binding')
                require(bond['obligations']['peace_demands'] is True, 'Persisted demand lacks an explicit relationship obligation')
            identity = (demand['office'], demand['war_id'])
            require(identity not in pending, 'Duplicate pending peace demand')
            pending.add(identity)
        if demand['status'] == 'complied':
            require(demand['sealed'] and set(demand['findings'].values()) == {'complied'}, 'Inconsistent compliance')
            require(demand['deadline'] <= state['turn'], 'Compliance cannot precede its deadline')
            history = [(i, x) for i, x in enumerate(state['war_observations'][demand['war_id']])
                       if x['turn'] <= demand['deadline']]
            last = sorted(history, key=lambda row: (row[1]['turn'], row[0]))[-1][1]
            require(last['kind'] == 'peace' and last['turn'] >= demand['issued_turn'],
                    'Compliance lacks qualifying deadline peace evidence')
        if demand['status'] == 'refused':
            require('refuse' in demand['responses'].values(), 'Missing refusal evidence')
        if demand['status'] == 'expired':
            require(demand['sealed'] and demand['deadline'] <= state['turn'],
                    'Inconsistent expiry')
    for bond_id, bond in state['bonds'].items():
        context = bond['refusal_context']
        require(bond['refused'] == (context is not None), 'Inconsistent refusal context flag')
        if context is not None:
            require(context['demand_id'] in state['demands'], 'Orphan refusal context')
            demand = state['demands'][context['demand_id']]
            snapshot = demand['contexts'].get(bond['member'])
            require(demand['office'] == bond['office'] and demand['epoch'] == context['office_epoch']
                    and demand['responses'].get(bond['member']) == 'refuse'
                    and demand['findings'].get(bond['member']) == 'refused'
                    and snapshot == {'bond': bond_id, 'membership_epoch': context['membership_epoch'],
                                     'ruler_epoch': context['ruler_epoch']},
                    'Refusal context lacks an attributable notice finding')
    for sanction in state['sanctions'].values():
        keys(sanction, {'digest', 'demand_id', 'actor', 'office', 'epoch'}, 'sanction authorization')
        require(type(sanction['digest']) is str and re.fullmatch('[0-9a-f]{64}', sanction['digest']), 'Invalid sanction digest')
        require(sanction['demand_id'] in state['demands'] and sanction['actor'] in state['polities']
                and sanction['office'] in state['offices'], 'Unknown sanction reference')
        integer(sanction['epoch'], 1, 2**31 - 1, 'sanction epoch')
    for bond_id, ban in state['bans'].items():
        keys(ban, {'office', 'reign', 'epoch', 'membership_epoch', 'ruler_epoch', 'status'}, 'ban')
        token(ban['office'], 'ban office')
        require(bond_id in state['bonds'] and ban['office'] == state['bonds'][bond_id]['office'], 'Unknown ban relationship')
        token(ban['reign'], 'ban reign')
        integer(ban['epoch'], 1, 2**31 - 1, 'ban epoch')
        integer(ban['membership_epoch'], 1, 2**31 - 1, 'ban membership epoch')
        integer(ban['ruler_epoch'], 1, 2**31 - 1, 'ban member ruler epoch')
        choice(ban['status'], {'active', 'needs_review'}, 'secular ban status')
        if ban['status'] == 'active':
            require(ban['reign'] == state['offices'][ban['office']]['reign']
                    and ban['epoch'] == state['offices'][ban['office']]['epoch'], 'Stale active ban')
            require(ban['membership_epoch'] == state['bonds'][bond_id]['membership_epoch']
                    and ban['ruler_epoch'] == state['bonds'][bond_id]['ruler_epoch'], 'Stale member/ruler ban')
    for entry in state['enforcements'].values():
        keys(entry, {'office', 'reign', 'epoch', 'bond', 'status'}, 'enforcement')
        token(entry['office'], 'enforcement office')
        token(entry['bond'], 'enforcement bond')
        require(entry['office'] in state['offices'] and entry['bond'] in state['bonds'], 'Unknown enforcement reference')
        require(state['bonds'][entry['bond']]['office'] == entry['office'], 'Enforcement relationship belongs to another office')
        token(entry['reign'], 'enforcement reign')
        integer(entry['epoch'], 1, 2**31 - 1, 'enforcement epoch')
        choice(entry['status'], {'authorized', 'superseded'}, 'enforcement status')
        if entry['status'] == 'authorized':
            ban = state['bans'].get(entry['bond'])
            require(ban and ban['office'] == entry['office'] and ban['reign'] == entry['reign']
                    == state['offices'][entry['office']]['reign'] and ban['status'] == 'active',
                    'Enforcement lacks current secular ban')
            require(entry['epoch'] == ban['epoch'] == state['offices'][entry['office']]['epoch'],
                    'Enforcement belongs to a deposed epoch')
    for digest in state['processed_events'].values():
        require(type(digest) is str and re.fullmatch('[0-9a-f]{64}', digest), 'Invalid replay digest')
    return state


def dumps(state):
    validate_state(state)
    return _canonical(state) + '\n'


def decode_json(raw):
    """Decode authored JSON without duplicate keys or nonfinite values."""
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, 'Duplicate persisted JSON key')
            result[key] = value
        return result
    def nonfinite(value):
        raise ValueError('Nonfinite JSON value: ' + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)


def loads(raw):
    return validate_state(decode_json(raw))


def assess_war(state, actor, target):
    """Advice only: every valid explicit war declaration remains recordable."""
    validate_state(state)
    native_id(actor)
    native_id(target)
    require(actor in state['polities'] and target in state['polities'] and actor != target, 'Invalid war advice actors')
    matches = [bond for bond in state['bonds'].values() if bond['member'] == actor
               and state['offices'][bond['office']]['holder'] == target]
    require(len(matches) <= 1, 'Ambiguous sovereign relationship')
    score, reason = 0, 'No sovereign-deterrence rule; other war policy is unresolved'
    defensive = any(w['status'] == 'active' and w['attacker'] == target and w['defender'] == actor
                    for w in state['wars'].values())
    if matches:
        bond = matches[0]
        if bond['status'] == 'rebelling':
            reason = 'Explicit eligible rebellion; no sovereign-deterrence advice'
        elif defensive:
            reason = 'Defensive response to sovereign attack remains possible'
        else:
            score = bond['obligations']['deterrence'] * state['offices'][bond['office']]['authority'] // 100
            reason = 'Secular authority and this explicit allegiance relationship discourage attacking its holder'
    return {'declaration_permitted': True, 'actor': actor, 'target': target,
            'controller': state['polities'][actor]['controller'], 'political_deterrence_score': score,
            'AI_advice': ('strong_reluctance' if score >= 50 else 'reluctance' if score else 'no_sovereign_bias')
                         if state['polities'][actor]['controller'] == 'ai' else 'human_choice_unrestricted',
            'reason': reason, 'foreign_war_policy': None, 'native_AI_behavior_verified': False}


def _issuer(state, event):
    require(event['office'] in state['offices'], 'Unknown office')
    office = state['offices'][event['office']]
    require(event['issuer'] == office['holder'] and event['reign'] == office['reign']
            and event['epoch'] == office['epoch'], 'Stale/deposed sovereign authority')
    return office


def _penalize(state, office_id, actor):
    _, bond = _bond(state, actor, office_id)
    bond['standing'] = max(-100, bond['standing'] - bond['obligations']['refusal_penalty'])
    office = state['offices'][office_id]
    office['authority'] = max(0, office['authority'] - bond['obligations']['authority_cost'])


def _mark_refusal(state, demand_id, actor):
    demand = state['demands'][demand_id]
    _, bond = _bond(state, actor, demand['office'])
    bond['refused'] = True
    bond['refusal_context'] = {'office_epoch': demand['epoch'], 'membership_epoch': bond['membership_epoch'],
                               'ruler_epoch': bond['ruler_epoch'], 'demand_id': demand_id}


def _current_refusal(state, bond):
    context = bond['refusal_context']
    return bool(bond['refused'] and context and context['office_epoch'] == state['offices'][bond['office']]['epoch']
                and context['membership_epoch'] == bond['membership_epoch'] and context['ruler_epoch'] == bond['ruler_epoch'])


def validate_event(event):
    require(type(event) is dict and type(event.get('type')) is str
            and event['type'] in EVENT_FIELDS, 'Unknown event type')
    keys(event, {'id', 'type'} | EVENT_FIELDS[event['type']], 'event')
    token(event['id'], 'event ID')
    for name, value in event.items():
        if name in {'turn', 'deadline', 'new_authority', 'epoch', 'observed_turn', 'complete_through_turn'}:
            integer(value, 0, 2**31 - 1, name)
        elif name == 'notice_confirmed':
            require(type(value) is bool, 'Notice confirmation must be explicit boolean')
        elif name in {'attacker', 'defender', 'actor', 'issuer', 'new_holder'}:
            native_id(value)
        elif name == 'response':
            choice(value, {'accept', 'refuse'}, 'response')
        elif name == 'reason':
            choice(value, {'succession', 'deposition'}, 'sovereign transition reason')
        elif name not in {'type', 'id'}:
            token(value, name)
    return event


def apply_event(state, event):
    """Return a new validated state; errors leave the input untouched.

    Event IDs are idempotent only for the identical canonical payload. A changed
    payload under an existing ID is rejected, including after JSON roundtrips.
    """
    validate_state(state)
    validate_event(event)
    digest = hashlib.sha256(_canonical(event).encode('ascii')).hexdigest()
    if event['id'] in state['processed_events']:
        require(state['processed_events'][event['id']] == digest, 'Conflicting replay payload')
        return copy.deepcopy(state)
    out = copy.deepcopy(state)
    kind = event['type']
    if kind == 'war_declared':
        require(event['war_id'] not in out['wars'], 'War ID already used')
        token(event['war_id'], 'war ID')
        require(event['attacker'] in out['polities'] and event['defender'] in out['polities']
                and event['attacker'] != event['defender'], 'Invalid war actors')
        require(not any(w['status'] == 'active' and _pair(w) == {event['attacker'], event['defender']}
                        for w in out['wars'].values()), 'Bilateral war already active')
        out['wars'][event['war_id']] = {'attacker': event['attacker'], 'defender': event['defender'],
                                       'status': 'active', 'started_turn': out['turn']}
        out['war_observations'][event['war_id']] = [{'kind': 'war', 'turn': out['turn'],
            'actor': event['attacker'], 'observation_id': event['id']}]
        # A fresh conflict ID cannot hide renewal of the same bilateral war
        # during an existing notice window. Closed historical windows remain intact.
        for demand in out['demands'].values():
            if (demand['status'] in OPEN_DEMANDS
                    and _pair(out['wars'][demand['war_id']]) == _pair(out['wars'][event['war_id']])
                    and demand['issued_turn'] <= out['turn'] <= demand['deadline']):
                demand['status'] = 'suspended'
                demand['findings'] = {a: 'violated' if a == event['attacker'] else 'suspended'
                                      for a in demand['findings']}
    elif kind == 'peace_demand':
        _issuer(out, event)
        require(event['notice_confirmed'] is True, 'Confirmed notice required; no partial replacement')
        token(event['demand_id'], 'demand ID')
        require(event['demand_id'] not in out['demands'], 'Demand ID already used')
        require(event['war_id'] in out['wars'] and out['wars'][event['war_id']]['status'] == 'active', 'No active war')
        integer(event['deadline'], out['turn'] + 1, 2**31 - 1, 'future deadline')
        require(not any(d['status'] in OPEN_DEMANDS and d['office'] == event['office'] and d['war_id'] == event['war_id']
                        for d in out['demands'].values()), 'Pending demand already exists')
        actors = sorted(_pair(out['wars'][event['war_id']]))
        for actor in actors:
            _, bond = _bond(out, actor, event['office'])
            require(bond['obligations']['peace_demands'] is True, 'Peace-demand obligation not established')
        out['demands'][event['demand_id']] = {'office': event['office'], 'reign': event['reign'], 'epoch': event['epoch'],
            'war_id': event['war_id'], 'issued_turn': out['turn'], 'deadline': event['deadline'], 'status': 'pending',
            'responses': {actor: 'pending' for actor in actors}, 'sealed': False,
            'findings': {actor: 'pending' for actor in actors},
            'contexts': {actor: {'bond': _bond(out, actor, event['office'])[0],
                        'membership_epoch': _bond(out, actor, event['office'])[1]['membership_epoch'],
                        'ruler_epoch': _bond(out, actor, event['office'])[1]['ruler_epoch']} for actor in actors}}
    elif kind == 'demand_response':
        require(event['demand_id'] in out['demands'], 'Unknown demand')
        demand = out['demands'][event['demand_id']]
        require(demand['status'] in OPEN_DEMANDS and demand['deadline'] >= out['turn'], 'Demand is closed or overdue')
        require(event['actor'] in demand['responses'] and demand['responses'][event['actor']] == 'pending',
                'Actor is not a pending respondent')
        require(event['response'] in {'accept', 'refuse'}, 'Invalid demand response')
        demand['responses'][event['actor']] = event['response']
        demand['findings'][event['actor']] = ('observing' if demand['status'] == 'observing' else 'accepted') if event['response'] == 'accept' else 'refused'
        if event['response'] == 'refuse':
            demand['status'] = 'refused'
            _mark_refusal(out, event['demand_id'], event['actor'])
        elif set(demand['responses'].values()) == {'accept'} and demand['status'] != 'observing':
            demand['status'] = 'accepted'  # Promise only: no peace, rewards or native effects.
    elif kind == 'advance_turn':
        integer(event['turn'], out['turn'], 2**31 - 1, 'nondecreasing turn')
        out['turn'] = event['turn']
        # A clock jump is not evidence of peace or a completed observation feed.
    elif kind == 'replace_sovereign':
        office = _issuer(out, event)
        require(event['new_holder'] in out['polities'], 'Unknown successor polity')
        token(event['new_reign'], 'new reign')
        require(event['new_reign'] != office['reign'] and event['reason'] in {'succession', 'deposition'},
                'New reign and explicit transition reason required')
        integer(event['new_authority'], 0, 100, 'successor authority')
        office.update(holder=event['new_holder'], reign=event['new_reign'],
                      epoch=office['epoch'] + 1, authority=event['new_authority'])
        for demand in out['demands'].values():
            if demand['office'] == event['office'] and demand['status'] in OPEN_DEMANDS | {'suspended'}:
                demand['status'] = 'invalidated'
                demand['findings'] = {a: 'invalidated' for a in demand['findings']}
        for ban in out['bans'].values():
            if ban['office'] == event['office']:
                ban['status'] = 'needs_review'
        for permission in out['enforcements'].values():
            if permission['office'] == event['office']:
                permission['status'] = 'superseded'
    elif kind in {'ban', 'authorize_enforcement'}:
        office = _issuer(out, event)
        require(event['bond'] in out['bonds'], 'Unknown relationship')
        bond = out['bonds'][event['bond']]
        require(bond['office'] == event['office'] and bond['member'] != office['holder'], 'Wrong office or self-sanction')
        if kind == 'ban':
            require(_current_refusal(out, bond) or bond['status'] == 'rebelling', 'No current-context secular ban eligibility')
            out['bans'][event['bond']] = {'office': event['office'], 'reign': event['reign'],
                'epoch': event['epoch'], 'membership_epoch': bond['membership_epoch'],
                'ruler_epoch': bond['ruler_epoch'], 'status': 'active'}
        else:
            ban = out['bans'].get(event['bond'])
            require(ban and ban['status'] == 'active' and ban['reign'] == event['reign']
                    and ban['epoch'] == event['epoch'], 'Current secular ban required')
            require(not any(p['bond'] == event['bond'] and p['reign'] == event['reign'] and p['status'] == 'authorized'
                            for p in out['enforcements'].values()), 'Enforcement already authorized')
            out['enforcements'][event['id']] = {'office': event['office'], 'reign': event['reign'],
                                               'epoch': event['epoch'], 'bond': event['bond'], 'status': 'authorized'}
    elif kind == 'declare_rebellion':
        require(event['bond'] in out['bonds'], 'Unknown relationship')
        bond = out['bonds'][event['bond']]
        require(bond['member'] == event['actor'] and bond['status'] == 'active', 'Wrong or already rebelling member')
        office = out['offices'][bond['office']]
        ban = out['bans'].get(event['bond'])
        eligible = _current_refusal(out, bond) or (ban and ban['status'] == 'active') or office['authority'] <= bond['obligations']['rebellion_ceiling']
        require(eligible and bond['member'] != office['holder'], 'Rebellion eligibility not met')
        bond['status'] = 'rebelling'
    elif kind == 'religion_changed':
        require(event['actor'] in out['polities'], 'Unknown polity')
        token(event['religion'], 'religion')
        out['polities'][event['actor']]['religion'] = event['religion']
    elif kind in {'peace_observed', 'conduct_observed'}:
        require(event['war_id'] in out['wars'], 'Unknown observed conflict')
        war = out['wars'][event['war_id']]
        integer(event['observed_turn'], war['started_turn'], out['turn'], 'observed conflict time')
        actor = event.get('actor')
        if kind == 'conduct_observed':
            require(actor in _pair(war), 'Conduct actor outside conflict')
        observation = {'kind': 'peace' if kind == 'peace_observed' else 'war',
                       'turn': event['observed_turn'], 'actor': actor,
                       'observation_id': event['observation_id']}
        history = out['war_observations'][event['war_id']]
        existing = [(war_id, x) for war_id, rows in out['war_observations'].items()
                    for x in rows if x['observation_id'] == event['observation_id']]
        if existing:
            require(existing == [(event['war_id'], observation)], 'Conflicting observation identity')
        if observation not in history:
            require(not any(d['war_id'] == event['war_id'] and d['sealed'] and event['observed_turn'] <= d['deadline']
                            for d in out['demands'].values()), 'Cannot rewrite a sealed historical window')
            history.append(observation)
            last = sorted(enumerate(history), key=lambda row: (row[1]['turn'], row[0]))[-1][1]
            war['status'] = 'ended' if last['kind'] == 'peace' else 'active'
            for demand in out['demands'].values():
                if (demand['war_id'] == event['war_id'] and demand['status'] in OPEN_DEMANDS
                        and demand['issued_turn'] <= event['observed_turn'] <= demand['deadline']):
                    if kind == 'peace_observed':
                        demand['status'] = 'observing'
                        demand['findings'] = {a: 'observing' for a in demand['findings']}
                    else:
                        demand['status'] = 'suspended'
                        demand['findings'] = {a: 'violated' if a == actor else 'suspended' for a in demand['findings']}
    elif kind == 'seal_demand':
        require(event['demand_id'] in out['demands'], 'Unknown demand seal')
        demand = out['demands'][event['demand_id']]
        require(event['deadline'] == event['complete_through_turn'] == demand['deadline'] <= out['turn'],
                'Seal must attest the exact inclusive deadline, not the current snapshot')
        if not demand['sealed']:
            require(demand['status'] in OPEN_DEMANDS, 'Cannot seal a closed or review-suspended demand')
            history = [(i, x) for i, x in enumerate(out['war_observations'][demand['war_id']])
                       if x['turn'] <= demand['deadline']]
            last = sorted(history, key=lambda row: (row[1]['turn'], row[0]))[-1][1]
            success = last['kind'] == 'peace' and last['turn'] >= demand['issued_turn']
            demand['sealed'] = True
            demand['status'] = 'complied' if success else 'expired'
            demand['findings'] = {a: demand['status'] for a in demand['findings']}
            if not success:
                for actor in demand['responses']:
                    if demand['responses'][actor] == 'pending':
                        demand['responses'][actor] = 'missed'
            if success:
                for actor in demand['responses']:
                    _, bond = _bond(out, actor, demand['office'])
                    bond['standing'] = min(100, bond['standing'] + bond['obligations']['compliance_reward'])
                    office = out['offices'][demand['office']]
                    office['authority'] = min(100, office['authority'] + bond['obligations']['authority_reward'])
    elif kind == 'authorize_sanction':
        _issuer(out, event)
        require(event['demand_id'] in out['demands'], 'Unknown sanction demand')
        demand = out['demands'][event['demand_id']]
        require(demand['office'] == event['office'] and demand['epoch'] == event['epoch']
                and event['actor'] in demand['findings'], 'Wrong or stale sanction context')
        require(demand['findings'][event['actor']] in {'refused', 'expired', 'violated'}, 'No attributable sanction finding')
        snapshot = demand['contexts'][event['actor']]
        bond_id, bond = _bond(out, event['actor'], event['office'])
        require(snapshot == {'bond': bond_id, 'membership_epoch': bond['membership_epoch'], 'ruler_epoch': bond['ruler_epoch']},
                'Stale member/ruler sanction context')
        semantic = {k: v for k, v in event.items() if k != 'id'}
        semantic_digest = hashlib.sha256(_canonical(semantic).encode('ascii')).hexdigest()
        existing = out['sanctions'].get(event['sanction_key'])
        if existing:
            require(existing['digest'] == semantic_digest, 'Conflicting semantic sanction key')
        else:
            require(not any(s['demand_id'] == event['demand_id'] and s['actor'] == event['actor']
                            and s['office'] == event['office'] and s['epoch'] == event['epoch']
                            for s in out['sanctions'].values()), 'Subject finding already sanctioned under another key')
            _penalize(out, event['office'], event['actor'])
            out['sanctions'][event['sanction_key']] = {'digest': semantic_digest, 'demand_id': event['demand_id'],
                'actor': event['actor'], 'office': event['office'], 'epoch': event['epoch']}
    out['processed_events'][event['id']] = digest
    return validate_state(out)

"""Strict authored-envelope admission around the bounded offline domain projection.

Pure cloned transactions and JSON snapshots; no native/durable persistence adapter.
The 13 allowlisted owner cases do not establish complete sovereign-member support.
"""
import copy
import hashlib
import json
import re

from .model import OPEN_DEMANDS, apply_event, validate_state

SCHEMA = 'dlva-admission-projection/1'
MAX_INTEGER = 9007199254740991
ENVELOPE_FIELDS = {'campaign_id', 'event_id', 'seq', 'turn', 'kind', 'payload'}
KINDS = frozenset('ISSUE_DEMAND ACCEPT REFUSE OBSERVE_PEACE OBSERVE_WAR OBSERVE_HOSTILITY SEAL_TURN AUTHORIZE_ESCALATION AUTHORIZE_BAN DECLARE_REBELLION UPDATE_AUTHORITY ASSESS_LOYALTY LEAVE_MEMBERSHIP JOIN_MEMBERSHIP TRANSFER_MEMBERSHIP MEMBER_SUCCESSION HOLDER_SUCCESSION DISPUTE_AUTHORITY RESOLVE_AUTHORITY REISSUE_DEMAND ACTOR_ELIMINATED ACTOR_REINCARNATED WITHDRAW_DEMAND RELUCTANCE_REQUEST FOREIGN_ACTIVITY PAPAL_EVENT UPDATE_PROFILE_TERMS'.split())
BINDING_FIELDS = {'demand_id', 'subject_relation_id', 'target_relation_id', 'conflict_id',
    'conflict_epoch', 'office_id', 'profile_id', 'subject_membership_epoch',
    'target_membership_epoch', 'issuer_authority_epoch', 'subject_member_ruler_epoch',
    'target_member_ruler_epoch', 'subject_actor_incarnation', 'target_actor_incarnation', 'terms_version'}
INTEGER_FIELDS = {'seq', 'turn', 'deadline_turn', 'through_turn', 'watermark', 'observation_seq'}
PAYLOAD_IDS = {'demand_id', 'subject_relation_id', 'target_relation_id', 'conflict_id',
               'office_id', 'profile_id', 'subject_faction_id', 'target_faction_id',
               'relation_id', 'evidence_id'}


class AdmissionError(ValueError):
    def __init__(self, code, detail=''):
        self.code = code
        super().__init__(code + (': ' + detail if detail else ''))


def require(good, code, detail=''):
    if not good:
        raise AdmissionError(code, detail)


def integer(value, minimum=0):
    require(type(value) is int and minimum <= value <= MAX_INTEGER, 'invalid_integer')


def identifier(value):
    require(type(value) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,63}', value),
            'unsupported_schema', 'invalid identifier')


def strict_tree(value, field=None):
    """Validate decoded representation before canonical hashing, with no normalization."""
    if field in INTEGER_FIELDS or field and field != 'schema_version' and field.endswith(('_epoch', '_incarnation', '_version')):
        integer(value)
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        require(abs(value) <= MAX_INTEGER, 'invalid_integer')
    elif type(value) is str:
        require(not any(0xD800 <= ord(c) <= 0xDFFF for c in value), 'unsupported_schema', 'lone surrogate')
    elif type(value) is list:
        for item in value:
            strict_tree(item)
    elif type(value) is dict:
        for key, item in value.items():
            require(type(key) is str, 'unsupported_schema', 'object key')
            strict_tree(key)
            strict_tree(item, key)
    elif type(value) is float:
        raise AdmissionError('invalid_integer', 'floating/nonfinite representation')
    else:
        raise AdmissionError('unsupported_schema', 'non-JSON value')


def canonical(value):
    strict_tree(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def parse_json(raw):
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, 'unsupported_schema', 'duplicate JSON key')
            result[key] = value
        return result
    def noninteger(value):
        raise AdmissionError('invalid_integer', 'floating/nonfinite JSON')
    try:
        if type(raw) is bytes:
            raw = raw.decode('utf-8')
        value = json.loads(raw, object_pairs_hook=unique, parse_float=noninteger, parse_constant=noninteger)
        strict_tree(value)
        return value
    except (UnicodeError, json.JSONDecodeError) as error:
        raise AdmissionError('unsupported_schema', 'invalid UTF-8/JSON') from error


def validate_stream(state, expected_campaign=None):
    strict_tree(state)
    require(type(state) is dict and set(state) == {'schema', 'campaign_id', 'current_turn',
        'sealed_through_turn', 'last_seq', 'event_digests', 'domain'}, 'unsupported_schema')
    require(state['schema'] == SCHEMA, 'unsupported_schema')
    identifier(state['campaign_id'])
    if expected_campaign is not None:
        require(state['campaign_id'] == expected_campaign, 'campaign_mismatch')
    integer(state['current_turn']);integer(state['sealed_through_turn']);integer(state['last_seq'])
    require(state['sealed_through_turn'] <= state['current_turn'], 'unsupported_schema', 'impossible seal')
    ledger = state['event_digests']
    require(type(ledger) is dict and len(ledger) == state['last_seq'], 'unsupported_schema', 'sequence ledger count')
    sequences = []
    for event_id, record in ledger.items():
        identifier(event_id)
        require(type(record) is dict and set(record) == {'sha256', 'seq'}, 'unsupported_schema', 'digest entry')
        require(type(record['sha256']) is str and re.fullmatch('[0-9a-f]{64}', record['sha256']), 'unsupported_schema', 'digest')
        integer(record['seq'], 1);sequences.append(record['seq'])
    require(sorted(sequences) == list(range(1, len(ledger)+1)), 'unsupported_schema', 'noncontiguous ledger')
    domain = state['domain']
    require(type(domain) is dict and set(domain) == {'core', 'subjects'}, 'unsupported_schema', 'projection domain')
    validate_state(domain['core'])
    require(domain['core']['turn'] == state['current_turn'] and type(domain['subjects']) is dict
            and set(domain['subjects']) == set(domain['core']['demands']), 'unsupported_schema', 'domain clock/subject coverage')
    for key, actor in domain['subjects'].items():
        identifier(key);identifier(actor)
        require(actor in domain['core']['demands'][key]['findings'], 'unsupported_schema', 'subject binding')
    return state


def new_stream(campaign, core, sealed_through_turn):
    return validate_stream({'schema': SCHEMA, 'campaign_id': campaign, 'current_turn': core['turn'],
        'sealed_through_turn': sealed_through_turn, 'last_seq': 0, 'event_digests': {},
        'domain': {'core': copy.deepcopy(core), 'subjects': {}}})


def dumps(state):
    validate_stream(state)
    return canonical(state) + '\n'


def loads(raw, expected_campaign):
    return validate_stream(parse_json(raw), expected_campaign)


def _binding(core, payload):
    require(payload['subject_relation_id'] in core['bonds'] and payload['target_relation_id'] in core['bonds'], 'stale_binding')
    subject = core['bonds'][payload['subject_relation_id']]
    target = core['bonds'][payload['target_relation_id']]
    require(subject['office'] == target['office'] == payload['office_id'] and payload['office_id'] in core['offices'], 'stale_binding')
    office = core['offices'][payload['office_id']]
    require(subject['kind'] == target['kind'] == payload['profile_id'], 'stale_binding')
    require(payload['conflict_id'] in core['wars'], 'stale_binding')
    war = core['wars'][payload['conflict_id']]
    require({war['attacker'], war['defender']} == {subject['member'], target['member']}
            and subject['member'] != target['member'], 'stale_binding')
    checks = {'issuer_authority_epoch': office['epoch'],
        'subject_membership_epoch': subject['membership_epoch'], 'target_membership_epoch': target['membership_epoch'],
        'subject_member_ruler_epoch': subject['ruler_epoch'], 'target_member_ruler_epoch': target['ruler_epoch'],
        'subject_actor_incarnation': 1, 'target_actor_incarnation': 1, 'terms_version': 1, 'conflict_epoch': 1}
    require(all(payload[key] == value for key, value in checks.items()), 'stale_binding')
    return subject, target, office


def _transition(domain, event, digest):
    """Only ISSUE/ACCEPT/SEAL are supported here; all domain work is staged."""
    core = apply_event(domain['core'], {'id': 'C'+digest[:63], 'type': 'advance_turn', 'turn': event['turn']})
    payload, kind = event['payload'], event['kind']
    event_id = 'D'+digest[:63]
    if kind == 'ISSUE_DEMAND':
        require(set(payload) == BINDING_FIELDS | {'deadline_turn', 'notice_evidence'}, 'unsupported_schema', 'notice fields')
        subject, target, office = _binding(core, payload)
        notice = payload['notice_evidence']
        require(type(notice) is dict and notice.get('confirmed') is True, 'notice_unconfirmed')
        require(payload['deadline_turn'] > event['turn'], 'deadline_not_future')
        try:
            core = apply_event(core, {'id': event_id, 'type': 'peace_demand', 'demand_id': payload['demand_id'],
                'office': payload['office_id'], 'issuer': office['holder'], 'reign': office['reign'],
                'epoch': office['epoch'], 'war_id': payload['conflict_id'], 'deadline': payload['deadline_turn'],
                'notice_confirmed': True})
        except ValueError as error:
            raise AdmissionError('invalid_transition', str(error)) from error
        domain['subjects'][payload['demand_id']] = subject['member']
    elif kind == 'ACCEPT':
        require(set(payload) == BINDING_FIELDS | {'subject_faction_id'}, 'unsupported_schema', 'accept fields')
        subject, _, _ = _binding(core, payload)
        require(domain['subjects'].get(payload['demand_id']) == subject['member'] == payload['subject_faction_id'], 'stale_binding')
        demand = core['demands'][payload['demand_id']]
        require(demand['office'] == payload['office_id'] and demand['war_id'] == payload['conflict_id']
                and demand['epoch'] == payload['issuer_authority_epoch'], 'stale_binding')
        core = apply_event(core, {'id': event_id, 'type': 'demand_response', 'demand_id': payload['demand_id'],
                                 'actor': subject['member'], 'response': 'accept'})
    elif kind == 'SEAL_TURN':
        require(set(payload) == {'through_turn', 'completeness_confirmed', 'watermark'}, 'unsupported_schema', 'seal fields')
        for index, (key, demand) in enumerate(list(core['demands'].items())):
            if demand['status'] in OPEN_DEMANDS and demand['deadline'] <= payload['through_turn']:
                core = apply_event(core, {'id': 'S'+digest[:54]+str(index), 'type': 'seal_demand',
                    'demand_id': key, 'deadline': demand['deadline'], 'complete_through_turn': demand['deadline']})
    else:
        raise AdmissionError('invalid_transition', 'Recognized but unsupported domain transition: '+kind)
    domain['core'] = core
    return domain


def transact(state, event, *, transport=None):
    """Return a complete new snapshot or reject without consuming any state.

    Transport metadata is intentionally outside the six-field authored envelope.
    This is an in-memory transaction, not a durable-storage/native guarantee.
    """
    validate_stream(state)
    strict_tree(event)
    require(type(event) is dict and set(event) == ENVELOPE_FIELDS and type(event['payload']) is dict,
            'unsupported_schema', 'six-field envelope')
    identifier(event['event_id']);identifier(event['campaign_id'])
    integer(event['seq'], 1);integer(event['turn'])
    require(type(event['kind']) is str, 'unsupported_schema', 'kind')
    for key in PAYLOAD_IDS & set(event['payload']):
        value = event['payload'][key]
        # Conflict observations have an optional notice-consistency hint. The
        # three supported domain transitions require actual identifiers.
        if key == 'demand_id' and value is None and event['kind'] in {'OBSERVE_PEACE', 'OBSERVE_WAR', 'OBSERVE_HOSTILITY'}:
            continue
        identifier(value)
    digest = hashlib.sha256(canonical(event).encode('utf-8')).hexdigest()
    previous = state['event_digests'].get(event['event_id'])
    if previous is not None:
        require(previous['sha256'] == digest, 'event_id_payload_conflict')
        return copy.deepcopy(state)
    require(event['campaign_id'] == state['campaign_id'], 'campaign_mismatch')
    require(event['seq'] == state['last_seq']+1, 'sequence_gap' if event['seq'] > state['last_seq']+1 else 'stale_sequence')
    require(event['turn'] >= state['current_turn'], 'nonmonotonic_turn')
    require(event['turn'] > state['sealed_through_turn'], 'late_event_for_sealed_turn')
    require(event['kind'] in KINDS, 'unknown_event')
    if 'profile_id' in event['payload']:
        require(event['payload']['profile_id'] in {'imperial_membership', 'crown_allegiance'}, 'unknown_profile')
    if event['kind'] == 'SEAL_TURN':
        payload = event['payload']
        require(payload.get('completeness_confirmed') is True, 'unconfirmed_completeness')
        require(payload.get('through_turn') == event['turn'], 'invalid_seal_horizon')
        require(payload.get('watermark') == state['last_seq'], 'unconfirmed_completeness', 'pre-event watermark')
    out = copy.deepcopy(state)
    try:
        out['domain'] = _transition(out['domain'], event, digest)
    except AdmissionError:
        raise
    except ValueError as error:
        raise AdmissionError('invalid_transition', str(error)) from error
    out['current_turn'] = event['turn']
    if event['kind'] == 'SEAL_TURN':
        out['sealed_through_turn'] = event['turn']
    out['last_seq'] = event['seq']
    out['event_digests'][event['event_id']] = {'sha256': digest, 'seq': event['seq']}
    validate_stream(out)
    canonical(out)  # Serialization must succeed before handing the new snapshot to its caller.
    return out

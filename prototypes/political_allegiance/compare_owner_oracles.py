"""Limited subject-finding projection, NOT full owner protocol conformance."""
import copy
import hashlib
import json
from pathlib import Path
from .model import OPEN_DEMANDS, apply_event, decode_json, dumps, loads, validate_state

INPUTS = Path(__file__).with_name('owner-inputs')
IDENTITIES = {
    'CONTRACT.json': (22249, 'e83bf538a9a2d212da4fa5510e4662230190c1288d7425a4d5e70653a505e140'),
    'FIXTURES.json': (155215, '0a7de430f0bfa3a706db1ba1120ae5b39804a971fb5194f14b206a4253db8a76'),
}
SELECTED = {
    'accept_not_peace', 'peace_is_observing_until_seal', 'inclusive_deadline_compliance',
    'boundary_accept_no_peace_expires', 'silence_expires', 'human_can_refuse', 'no_auto_ban',
    'peace_then_subject_rewar', 'peace_then_target_attack_no_presumed_guilt',
    'continued_siege_requires_evidence', 'sibling_war_allowed', 'religion_not_membership',
    'human_rebellion_explicit', 'late_peace_cannot_comply',
}


def pointer(document, path):
    value = document
    for part in path.strip('/').split('/'):
        key = part.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if type(value) is list else value[key]
    return value


def materialize(packet, case):
    """Clone before patching; freeze authored placeholders once, before replay."""
    seed = copy.deepcopy(packet['seeds'][case['seed']])
    for path, value in case['initial_patch'].items():
        parent, leaf = path.rsplit('/', 1)
        pointer(seed, parent)[leaf.replace('~1', '/').replace('~0', '~')] = copy.deepcopy(value)
    events = copy.deepcopy(case['events'])
    previous = seed['last_seq']
    for event in events:
        if event['payload'].get('watermark') == 'PREVIOUS_ACCEPTED_SEQ':
            event['payload']['watermark'] = previous
        # This allowlist contains valid, fresh, contiguous envelopes only.
        # This assertion checks the selected data, NOT reducer admission support.
        assert event['seq'] == previous + 1
        previous = event['seq']
    return seed, events


def seed_projection(seed):
    offices = {key: {'holder': row['holder_faction_id'], 'reign': row['holder_ruler_id'],
                    'epoch': row['authority_epoch'], 'authority': row['authority_score']}
               for key, row in seed['offices'].items()}
    polities = {key: {'controller': row['controller'],
                     'religion': seed['religion_state'].get(key, 'unrecorded')}
                for key, row in seed['actors'].items()}
    bonds = {}
    for key in ('r_a', 'r_b'):
        row = seed['relations'][key]
        assert row['explicit_terms']['ceasefire_jurisdiction'] is True
        bonds[key] = {'member': row['member_faction_id'], 'office': row['sovereign_office_id'],
            'kind': row['profile_id'], 'constituent_rank': 'unspecified', 'status': 'active',
            'standing': row['loyalty_score'], 'membership_epoch': row['membership_epoch'],
            'ruler_epoch': row['member_ruler_epoch'], 'refused': False, 'refusal_context': None,
            'obligations': {'peace_demands': True, 'deterrence': 100, 'refusal_penalty': 0,
                'authority_cost': 0, 'compliance_reward': 0, 'authority_reward': 0,
                'rebellion_ceiling': 0, 'payments': None, 'military_service': None}}
    state = {'version': 1, 'scope': 'synthetic_offline_prototype', 'native_adapter': 'blocked',
        'context': {'campaign_year': None, 'exact_start_date': None, 'foreign_war_policy': None},
        'turn': seed['current_turn'], 'polities': polities, 'offices': offices, 'bonds': bonds,
        'wars': {}, 'war_observations': {}, 'demands': {}, 'sanctions': {}, 'bans': {},
        'enforcements': {}, 'processed_events': {}}
    validate_state(state)
    for key, row in seed['conflicts'].items():
        assert row['state'] == 'war' and row['epoch'] == 1
        state = apply_event(state, {'id': 'seed_' + key, 'type': 'war_declared', 'war_id': key,
                                   'attacker': row['parties'][0], 'defender': row['parties'][1]})
    return state


def compare_case(packet, case):
    seed, events = materialize(packet, case)
    state = seed_projection(seed)
    baseline_polities = copy.deepcopy(state['polities'])
    subjects = {}
    for event in events:
        kind, payload = event['kind'], event['payload']
        assert event['campaign_id'] == seed['campaign_id'] and not case['expected']['error_codes']
        state = apply_event(state, {'id': event['event_id'] + '_clock', 'type': 'advance_turn', 'turn': event['turn']})
        translated = {'id': event['event_id']}
        if kind == 'ISSUE_DEMAND':
            relation = seed['relations'][payload['subject_relation_id']]
            office = state['offices'][payload['office_id']]
            subjects[payload['demand_id']] = relation['member_faction_id']
            translated.update(type='peace_demand', demand_id=payload['demand_id'], office=payload['office_id'],
                issuer=office['holder'], reign=office['reign'], epoch=office['epoch'], war_id=payload['conflict_id'],
                deadline=payload['deadline_turn'], notice_confirmed=payload['notice_evidence']['confirmed'])
        elif kind in {'ACCEPT', 'REFUSE'}:
            translated.update(type='demand_response', demand_id=payload['demand_id'],
                actor=payload['subject_faction_id'], response='accept' if kind == 'ACCEPT' else 'refuse')
        elif kind in {'OBSERVE_PEACE', 'OBSERVE_WAR', 'OBSERVE_HOSTILITY'}:
            translated.update(type='peace_observed' if kind == 'OBSERVE_PEACE' else 'conduct_observed',
                war_id=payload['conflict_id'], observed_turn=event['turn'],
                observation_id=payload.get('evidence_id', event['event_id'] + '_fact'))
            if kind != 'OBSERVE_PEACE':
                translated['actor'] = payload['initiator']
        elif kind == 'DECLARE_REBELLION':
            translated.update(type='declare_rebellion', bond=payload['relation_id'],
                actor=seed['relations'][payload['relation_id']]['member_faction_id'])
        elif kind == 'SEAL_TURN':
            assert payload['completeness_confirmed'] is True and payload['through_turn'] == event['turn']
            # A complete feed through T also covers each deadline <= T. Closed
            # refusals/review findings remain closed; the core seals per envelope.
            for demand_id, demand in list(state['demands'].items()):
                if demand['status'] in OPEN_DEMANDS and demand['deadline'] <= payload['through_turn']:
                    state = apply_event(state, {'id': event['event_id'] + '_' + demand_id,
                        'type': 'seal_demand', 'demand_id': demand_id, 'deadline': demand['deadline'],
                        'complete_through_turn': demand['deadline']})
            continue
        else:
            raise ValueError('Selected adapter lacks event: ' + kind)
        state = loads(dumps(apply_event(state, translated)))
    # A subject-specific contract status is deliberately projected from its
    # finding; this is NOT the core's bilateral envelope status.
    projected = {
        'demands': {key: {'status': row['findings'][subjects[key]]} for key, row in state['demands'].items()},
        'conflicts': {key: {'state': 'war' if row['status'] == 'active' else 'peace'} for key, row in state['wars'].items()},
        'relations': {key: {'political_status': 'rebelling' if row['status'] == 'rebelling' else 'acknowledges_authority'}
                      for key, row in state['bonds'].items()},
        'sanction_count': len(state['sanctions']), 'demand_count': len(state['demands']),
        'native_war_count': 0, 'native_alliance_count': 0,
    }
    actual = {path: pointer(projected, path) for path in case['expected']['assertions']}
    assert actual == case['expected']['assertions'], (case['id'], actual, case['expected'])
    assert state['polities'] == baseline_polities and state['context']['foreign_war_policy'] is None
    assert state['native_adapter'] == 'blocked' and 'alliances' not in state
    return {'id': case['id'], 'status': 'PASS_SUBJECT_FINDING_PROJECTION', 'assertions': actual,
            'owner_error_codes': [], 'native_calls': 0}


def run():
    for name, (length, digest) in IDENTITIES.items():
        raw = (INPUTS / name).read_bytes()
        if len(raw) != length or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('Authored input identity mismatch: ' + name)
    packet = decode_json((INPUTS / 'FIXTURES.json').read_bytes())
    assert packet['declared_case_count'] == len(packet['cases']) == 67
    assert len(packet['serialization_and_integration_scenarios']) == 12
    assert SELECTED <= {row['id'] for row in packet['cases']}
    results = []
    for case in packet['cases']:
        if case['id'] in SELECTED:
            results.append(compare_case(packet, case))
        else:
            results.append({'id': case['id'], 'status': 'NOT_IMPLEMENTED',
                'reason': 'Outside explicit projection allowlist: owner envelope/admission, separate subjects, escalation, recovery or unmodeled context.'})
    return {'status': 'PROJECTED_SUBSET_PASS', 'projected_cases_passed': len(SELECTED),
        'not_implemented_cases': 67 - len(SELECTED), 'full_owner_protocol_cases_passed': 0,
        'recovery_scenarios_executed': 0, 'declared_recovery_scenarios': 12, 'results': results,
        'limits': ['Subject-finding projection only, not owner-demand-state conformance',
                   'Owner seq/campaign admission, failed-event sequence consumption and actor incarnations are not certified',
                   'Explicit neutral zero reward/penalty policy; no sanction/economic equivalence certified',
                   'No native adapter, commands, game save/load or AI behavior'],
        'inputs': {key: {'bytes': value[0], 'sha256': value[1]} for key, value in IDENTITIES.items()}}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
